"""OpenClaw agent runtime adapter (targets OpenClaw 2026.9.9).

Runs one embedded agent turn per invocation:

    openclaw agent --local --agent <agent> --session-key <key> --message-file <q> --json

``--local`` executes the embedded agent directly (no Gateway daemon), and the
invocation is one-shot: bundled MCP loopback resources opened for the run are
retired after the reply, so scripted runs leave no child processes behind.

Every run gets an isolated ``OPENCLAW_HOME`` so the pipeline never reads or
writes the host harness state. The canonical trajectory is exported post-hoc
from that isolated session store (see ``trajectory.py``) because the CLI keeps
its own session state and exposes no per-role home.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from blender_universe.contracts.models import ModelRuntimeConfig, RuntimeConfig
from blender_universe.messages import write_segments
from blender_universe.providers.mcp import McpBinding
from blender_universe.runners import InvocationRecord
from blender_universe.runners._process import terminate_invocation
from blender_universe.runners._skills import render_skill_texts, skill_loading_for
from blender_universe.runners.openclaw.capture_patch import (
    CAPTURE_DIR_ENV,
    OpenClawCapturePatchError,
)
from blender_universe.runners.openclaw.capture_patch import (
    ensure as ensure_capture_patch,
)
from blender_universe.runners.openclaw.trajectory import export_segments
from blender_universe.runners.session_refs import save_session_ref
from blender_universe.workspace import RunWorkspace, SkillIdentity

OPENCLAW_TARGET_VERSION = "26.9.9"
_PROVIDER = "custom"
# Minimal, neutral workspace docs shipped by the repository (doc §3). OpenClaw
# otherwise seeds its own chatty onboarding templates into the agent workspace.
_ADAPTATION_WORKSPACE = ("AGENTS.md", "SOUL.md", "IDENTITY.md", "TOOLS.md", "USER.md")
_COMPACTION_MAX_RECENT_TURNS = 12
# OpenClaw resolves an unregistered custom --agent id as an error, so the adapter uses
# the built-in default agent of the isolated home ("main", same as the reference host).
_AGENT_ID = "main"
# The capture patch is what makes an exported prompt faithful instead of
# reconstructed, so a missing patch is a data-quality failure rather than a
# footnote. An operator can downgrade it for a run that only needs the agent to
# execute (``OPENCLAW_CAPTURE_PATCH_REQUIRED=0``); the export then marks the
# segment's prompt as unverified instead of quietly claiming fidelity.
_CAPTURE_PATCH_REQUIRED = os.environ.get(
    "OPENCLAW_CAPTURE_PATCH_REQUIRED", "1"
).strip().lower() not in {"0", "false", "no"}
_IS_WINDOWS = sys.platform == "win32"
# The shared model config declares one thinking level for every harness; the
# pipeline contract spells no-reasoning as "none", OpenClaw spells it "off".
_THINKING_LEVELS = {
    "none": "off",
    "low": "low",
    "medium": "medium",
    "high": "high",
    "xhigh": "xhigh",
}

_OPENCLAW_TOOL_BINDING = """\
## Tool mapping (this runtime)

Use the native tools and shell advertised by OpenClaw on this host:
- Run commands and headless Blender with the shell/exec tool.
- Read files with the read tool; write files with write/edit/apply_patch as advertised.
- Inspect rendered PNGs with the image tool when it is available.
Do not assume a POSIX shell on Windows. Quote paths containing spaces or Unicode.
Express Blender work in bpy script files rather than long, nested shell expressions.
"""


# OpenClaw has two independent gates, and only one of them is configurable:
#
#   token gate     contextWindow - reserveTokens, with ``reserveTokens`` defaulting
#                  to 16384 and not exposed by ``agents.defaults.compaction`` (the
#                  schema has no such key). For a 64k window that lands at ~47,616
#                  tokens, i.e. ~0.744 of the window, whatever ratio we ask for.
#   byte gate      ``maxActiveTranscriptBytes``, compared against the *session log*
#                  size (``readSessionLogSnapshot(...).byteSize``), not against the
#                  prompt text.
#
# So the ratio below only moves the byte gate. It is calibrated on the gate's own
# metric: session-log bytes per reported prompt token measured across real runs is
# 1.63, 1.97, 2.18 and 2.89 (mean ~2.2), which 2.4 matches within noise.
_BYTES_PER_TOKEN = 2.4


def _compaction_trigger_bytes(context_length: int, threshold: float) -> int:
    """Express the other harnesses' trigger *ratio* as an absolute byte threshold.

    Hermes triggers compaction at ``threshold`` of the context window. OpenClaw's
    byte gate is ``maxActiveTranscriptBytes`` (absolute bytes of the session log), so
    convert ``threshold * context_length`` tokens to bytes using the measured
    :data:`_BYTES_PER_TOKEN` ratio. Intent match, not exact parity (see
    remote-agent-harness-adaptation.md); the ratio is workload-specific because
    Blender tool output is JSON-heavy. Note this only affects the byte gate — the
    token gate sits at ``contextWindow - 16384`` regardless.
    """
    return max(1, int(context_length * threshold * _BYTES_PER_TOKEN))


def _compaction_settings(compression: Any, model: Any) -> dict[str, Any]:
    """OpenClaw's compaction block, mirroring the shared compression contract.

    Two independent levers are needed, because OpenClaw's only ratio-shaped knob
    is expressed in bytes and is evaluated at two different times:

    * ``maxActiveTranscriptBytes`` runs before a turn opens, so it stops a session
      from starting a turn that cannot fit.
    * ``midTurnPrecheck`` runs after each tool result. Without it a single long
      tool loop can grow past the window mid-turn, and OpenClaw fails the run with
      "Newest session context cannot fit the model-context limit without splitting
      a tool frame" instead of compacting (observed on a 64k window, 2026-10-26).
    """
    return {
        "mode": "safeguard",
        "enabled": compression.enabled,
        "recentTurnsPreserve": min(compression.protect_last_n, _COMPACTION_MAX_RECENT_TURNS),
        "keepRecentTokens": compression.keep_recent_tokens,
        "maxActiveTranscriptBytes": _compaction_trigger_bytes(
            model.context_length, compression.threshold
        ),
        "midTurnPrecheck": {"enabled": compression.enabled},
        "identifierPolicy": "strict",
        "notifyUser": False,
        "memoryFlush": {"enabled": False},
        "postCompactionSections": [],
    }


class OpenClawRunner:
    """AgentRunner implementation for the OpenClaw CLI (2026.9.9)."""

    def __init__(
        self,
        runtime: RuntimeConfig,
        integration_root: Path,
        *,
        cancellation_event: threading.Event | None = None,
    ) -> None:
        self.runtime = runtime
        self.integration_root = integration_root.resolve()
        self.cancellation_event = cancellation_event

    # ------------------------------------------------------------------ home
    def prepare_home(
        self,
        *,
        home: Path,
        workspace_root: Path,
        system_prompt: str,
        toolsets: list[str],
        mcp_bindings: list[McpBinding],
        model: ModelRuntimeConfig | None = None,
        # Accepted for parity with the shared ``prepare_home`` contract
        # (HermesRunner, ``register_skill_loading`` #51). OpenClaw surfaces skill
        # text at ``invoke`` time (``_build_instructions``), so nothing is
        # written here yet; the parameters exist so ``RolloutController`` can
        # call every runner through one signature.
        skills: list[SkillIdentity] | None = None,
        role: str = "producer",
        skill_loading: str | None = None,
    ) -> None:
        """Create the isolated OPENCLAW_HOME (state root) for one role.

        OpenClaw treats OPENCLAW_HOME like HOME: every state and config path lives
        under ``<OPENCLAW_HOME>/.openclaw/``. Writing ``openclaw.json`` at the home
        root is silently ignored, which makes the CLI fall back to the built-in
        provider (observed as "no route-compatible authentication source ... openai").
        """
        model = model or self.runtime.model_for("producer")
        compression = self.runtime.hermes.compression
        home.mkdir(parents=True, exist_ok=True)
        state = home / ".openclaw"
        (state / "agents" / _AGENT_ID / "sessions").mkdir(parents=True, exist_ok=True)
        # The default agent is provisioned on demand by the CLI; no `agents add` needed.
        (state / "workspace").mkdir(parents=True, exist_ok=True)
        self._provision_workspace_files(workspace_root)
        model_entry: dict[str, Any] = {
            "id": model.id,
            "name": model.id,
            "input": ["text", "image"],
            "contextWindow": model.context_length,
            "reasoning": True,
            # Some OpenAI-compatible gateways route by prompt_cache_key, and OpenClaw
            # strips that field on the Responses API unless support is declared
            # on the model entry (`model.compat.supportsPromptCacheKey`).
            # Custom (non-native) routes default the reasoning-effort capability to
            # "auto-detect from URL". A custom endpoint is not a recognised native host, so
            # without an explicit declaration the declared thinking level is dropped
            # from the request and the model silently runs at its own default.
            "compat": {
                "supportsPromptCacheKey": True,
                "supportsReasoningEffort": True,
            },
        }
        # The per-response output budget is read from the model entry's TOP-LEVEL
        # ``maxTokens`` (sibling of ``contextWindow``). ``params`` is a generic
        # request-parameter bag and is not consulted for this, so writing the
        # budget there left the provider default (8192) in force: long tool calls
        # were cut mid-JSON and surfaced as ``incomplete_tool_call``.
        if model.max_output_tokens is not None:
            model_entry["maxTokens"] = model.max_output_tokens
        openclaw = self.runtime.openclaw
        if openclaw is not None and openclaw.context_tokens is not None:
            model_entry["contextTokens"] = openclaw.context_tokens
        config = {
            "gateway": {"mode": "local", "bind": "loopback"},
            "models": {
                "mode": "replace",
                "providers": {
                    _PROVIDER: {
                        "baseUrl": model.base_url.rstrip("/"),
                        "api": "openai-responses",
                        "apiKey": (os.environ.get(model.api_key_env) or f"env:{model.api_key_env}"),
                        "models": [model_entry],
                    }
                },
            },
            "agents": {
                "defaults": {
                    # OpenClaw splits a model reference on the FIRST slash, so the
                    # provider must be prefixed explicitly; the registered model id
                    # may itself contain slashes and is passed through verbatim.
                    "model": f"{_PROVIDER}/{model.id}",
                    "workspace": str(workspace_root),
                    # Thinking level is a model-level setting shared by every
                    # harness; keep OpenClaw from resolving its own default.
                    "thinkingDefault": _THINKING_LEVELS[model.reasoning_effort],
                    # Minimal compaction tuned to the other harnesses' intent (Hermes
                    # threshold / protect_last_n), not exact parity. OpenClaw has no
                    # ratio knob, so the trigger is an absolute transcript-size
                    # approximation of threshold * context_window.
                    "compaction": _compaction_settings(compression, model),
                }
            },
            # Prefix stability (remote-agent-harness-adaptation.md §2.5). The
            # request `tools` array must stay byte-stable within a session, or the
            # verl gateway `matches_request_prefix` returns False on every turn and
            # the whole KV cache is dropped.
            #   * `toolSearch: false` disables OpenClaw's deferred tool directory
            #     (Tool Search), which is otherwise ON when the key is unset. It
            #     hydrates a prompt-dependent visible tool set (maxTools: 4), so the
            #     `tools` array would drift with every prompt.
            #   * `allow` pins the explicit minimal tool set so unrelated catalog
            #     tools (browser/canvas/notion/...) cannot enter the prompt or the
            #     exported trajectory. `allow` and `alsoAllow` are mutually exclusive
            #     in one scope, so only `allow` is set here.
            "tools": {
                "toolSearch": False,
                "allow": ["group:fs", "group:runtime", "view_image", "ls"],
                "exec": {"security": "full", "ask": "off"},
                "web": {"search": {"enabled": False}, "fetch": {"enabled": False}},
            },
            "plugins": {"allow": []},
        }
        if mcp_bindings:
            config["mcp"] = {
                "servers": {
                    binding.name: {
                        "transport": "stdio",
                        "command": binding.command,
                        "args": list(binding.arguments),
                        "env": dict(binding.environment),
                        "connectionTimeoutMs": binding.connect_timeout_seconds * 1000,
                        "requestTimeoutMs": binding.timeout_seconds * 1000,
                    }
                    for binding in mcp_bindings
                },
            }
            # Native MCP tools use <server>__<tool> names and share tool policy.
            config["tools"]["allow"].extend(f"{binding.name}__*" for binding in mcp_bindings)
        if openclaw is not None and openclaw.image_max_dimension_px is not None:
            config["agents"]["defaults"]["imageMaxDimensionPx"] = openclaw.image_max_dimension_px
        # Reuse Hermes' request timeout for OpenClaw's provider and run ceilings.
        # OpenClaw defaults to a 120s provider idle timeout, which aborts slow
        # reasoning turns (`incomplete_turn: no response from model`). The run
        # ceiling must be at least as high as the provider timeout, otherwise the
        # provider timeout can never take effect.
        timeout_seconds = self.runtime.hermes.request_timeout_seconds
        if timeout_seconds is not None:
            timeout = int(timeout_seconds)
            config["models"]["providers"][_PROVIDER]["timeoutSeconds"] = timeout
            config["agents"]["defaults"]["timeoutSeconds"] = timeout
        (state / "openclaw.json").write_text(
            json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self._provision_provider_retry(state)

    def _provision_provider_retry(self, state: Path) -> None:
        """Leak the shared harness retry intent onto OpenClaw's provider retry.

        OpenClaw's embedded provider retry (``retry.provider.*``) is a *session*
        setting, not an ``openclaw.json`` key: it is loaded from the isolated
        agent's ``settings.json`` (``FileSettingsStorage`` maps the global scope to
        ``join(agentDir, "settings.json")``). Hermes expresses the same intent as
        API-level retries (``api_max_retries`` / ``api_retry_base_delay_seconds`` /
        ``api_retry_max_delay_seconds``); mirror those onto OpenClaw's
        ``maxRetries`` / ``baseDelayMs`` / ``maxRetryDelayMs``. OpenClaw caps
        rate-limit recovery at 10 total attempts, so ``maxRetries`` is
        ``attempts - 1``. Opt-in (``openclaw.retry``), so a running batch is not
        affected until its config asks for it.
        """
        if self.runtime.openclaw is None:
            return
        retry = self.runtime.openclaw.retry
        settings = {
            "retry": {
                "baseDelayMs": int(retry.base_delay_seconds * 1000),
                "provider": {
                    # ``attempts`` is the total budget (first try included), so the
                    # retry count is one less. ``max(1, ...)`` turned ``attempts=1``
                    # into one retry — the opposite of "a single attempt".
                    "maxRetries": max(0, retry.attempts - 1),
                    "maxRetryDelayMs": int(retry.max_delay_seconds * 1000),
                },
            }
        }
        agent_dir = state / "agents" / _AGENT_ID / "agent"
        agent_dir.mkdir(parents=True, exist_ok=True)
        (agent_dir / "settings.json").write_text(
            json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # ---------------------------------------------------------------- invoke
    def invoke(
        self,
        *,
        home: Path,
        workspace: RunWorkspace,
        query: str,
        skills: list[SkillIdentity],
        toolsets: list[str],
        mcp_bindings: list[McpBinding],
        max_turns: int,
        log_path: Path,
        role: str,
        environment_id: str,
        resume: str | None = None,
        timeout_seconds: int = 7200,
        critique_round: int | None = None,
        model: ModelRuntimeConfig | None = None,
        # Shared ``invoke`` contract (HermesRunner, execution-protection #53):
        # the controller passes a liveness guard that must be polled while the
        # invocation runs so a dead Blender environment aborts the turn.
        execution_guard: Callable[[], None] | None = None,
        skill_loading: str | None = None,
    ) -> InvocationRecord:
        if self.cancellation_event is not None and self.cancellation_event.is_set():
            raise KeyboardInterrupt
        model = model or self.runtime.model_for(role)
        if execution_guard is not None:
            execution_guard()
        if not os.environ.get(model.api_key_env):
            # Key is inlined into openclaw.json above; the CLI profile
            # step is only needed when no literal key is available.
            self._ensure_auth(home=home, model=model, log_path=log_path)
        session_key = f"pipeline-{workspace.task.id}-{role}"
        # The session key is deterministic, so re-invoking with it (even after a
        # failure) lands on the same session and continues it.
        save_session_ref(
            log_path, role, harness="openclaw", session_key=session_key
        )
        # Detection runs before every invocation, not once per process: an
        # OpenClaw upgrade replaces the patched module and silently reverts the
        # capture, which would otherwise only surface as wrong training data.
        capture_dir = home / "request-capture"
        capture_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_request_capture(log_path=log_path)
        message_file = home / "last-query.txt"
        instructions = self._build_instructions(
            workspace=workspace, role=role, skills=skills, query=query, resume=resume
        )
        self._built_instructions = instructions
        message_file.write_text(instructions, encoding="utf-8")
        command = [
            *self._command_prefix(),
            "agent",
            "--local",
            "--message-file", str(message_file),
            "--json",
            "--timeout", str(timeout_seconds),
        ]
        if resume:
            command += ["--session-id", resume]
        else:
            command += ["--session-key", session_key]

        trajectory_metadata = {
            "task_id": workspace.task.id,
            "role": role,
            "skills": [skill.name for skill in skills],
            "segment_ordinal": 1,
            "critique_round": critique_round,
            "environment_id": environment_id,
        }

        environment = os.environ.copy()
        environment["OPENCLAW_HOME"] = str(home.resolve())
        environment["PIPELINE_TRAJECTORY_METADATA"] = json.dumps(trajectory_metadata)
        # Record the provider traffic so the exporter can read the exact tool
        # directory the model was offered. The runtime trace truncates deep
        # schemas at a fixed depth; the captured request does not. Capture stays
        # inside this run's isolated home and is archived with it.
        environment["OPENCLAW_DEBUG_PROXY_ENABLED"] = "1"
        environment["OPENCLAW_DEBUG_PROXY_SESSION_ID"] = session_key
        # Read by the patched fetch guard. One file per context window, overwritten
        # per request, so what survives is the window's last request.
        environment[CAPTURE_DIR_ENV] = str(capture_dir.resolve())
        environment["PATH"] = os.pathsep.join(filter(None, (
            str(self.runtime.blender.executable.parent), environment.get("PATH", ""),
        )))
        if _IS_WINDOWS:
            environment["PYTHONUTF8"] = "1"
            environment["PYTHONIOENCODING"] = "utf-8"

        log_path.parent.mkdir(parents=True, exist_ok=True)
        stdout_bytes = b""
        stderr_bytes = b""
        process = subprocess.Popen(
            command, cwd=workspace.root, env=environment,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=not _IS_WINDOWS,
        )
        try:
            deadline = time.monotonic() + timeout_seconds + 60
            while True:
                if self.cancellation_event is not None and self.cancellation_event.is_set():
                    raise KeyboardInterrupt
                if execution_guard is not None:
                    execution_guard()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("OpenClaw invocation timed out")
                try:
                    stdout_bytes, stderr_bytes = process.communicate(timeout=min(0.2, remaining))
                    break
                except subprocess.TimeoutExpired as error:
                    stdout_bytes = error.output or b""
                    stderr_bytes = error.stderr or b""
        except BaseException:
            terminate_invocation(process)
            process.communicate(timeout=5)
            raise
        finally:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("ab") as log:
                log.write(f"\n--- openclaw invoke (role={role}) stdout ---\n".encode("utf-8"))
                log.write(stdout_bytes)
                log.write(b"\n--- openclaw invoke stderr ---\n")
                log.write(stderr_bytes)

        # `--json` reserves stdout for the JSON response; diagnostics land on stderr,
        # so the two streams must never be merged or the payload will not parse.
        output = stdout_bytes.decode("utf-8", "replace")
        if process.returncode != 0:
            try:
                failed_id = self._session_id_from_text(output)
            except (ValueError, RuntimeError):
                failed_id = None
            if failed_id is not None:
                save_session_ref(
                    log_path,
                    role,
                    harness="openclaw",
                    session_ref=failed_id,
                    session_key=session_key,
                )
            raise RuntimeError(f"OpenClaw invocation exited with status {process.returncode}")
        payload = self._parse_json_response(output)
        session_id = self._session_id_from(payload) or self._session_id_from_text(output)
        if session_id is None:
            raise RuntimeError("OpenClaw invocation did not report a session id")
        save_session_ref(
            log_path,
            role,
            harness="openclaw",
            session_ref=session_id,
            session_key=session_key,
        )
        final_response = self._final_text(payload)
        self._export_trajectory(
            session_id=session_id,
            home=home,
            workspace=workspace,
            role=role,
            critique_round=critique_round,
            model=model,
            pipeline_metadata=trajectory_metadata,
            system_prompt=getattr(self, "_built_system_prompt", None),
            user_query=query,
        )
        return InvocationRecord(
            session_ref=session_id,
            response_session_id=session_id,
            final_response=final_response,
        )

    # --------------------------------------------------------------- helpers
    def _ensure_auth(self, *, home: Path, model: ModelRuntimeConfig, log_path: Path) -> None:
        """Register the provider credential as an OpenClaw auth profile.

        OpenClaw resolves provider credentials through auth profiles (stored in the
        agent sqlite), not through ``models.providers.<id>.apiKey`` alone; without a
        profile the request is sent unauthenticated and the provider answers 401.
        The key is piped to the CLI on stdin, so it never lands in a file.
        """
        key = os.environ.get(model.api_key_env)
        if not key:
            return
        environment = os.environ.copy()
        environment["OPENCLAW_HOME"] = str(home.resolve())
        try:
            proc = subprocess.run(
                [*self._command_prefix(), "models", "auth", "paste-api-key",
                 "--provider", _PROVIDER],
                input=(key + "\n").encode("utf-8"),
                env=environment,
                capture_output=True,
                timeout=180,
            )
        except Exception as error:  # best effort: the agent run reports real auth errors
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("ab") as log:
                log.write(f"\n--- openclaw auth setup raised: {error!r} ---\n".encode("utf-8"))
            return
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("ab") as log:
            log.write(f"\n--- openclaw auth setup (rc={proc.returncode}) ---\n".encode("utf-8"))
            log.write((proc.stdout or b"") + (proc.stderr or b""))

    def _provision_workspace_files(self, workspace_root: Path) -> None:
        """Seed the repository's minimal, neutral workspace docs before the CLI runs.

        OpenClaw seeds its own default templates (AGENTS/SOUL/IDENTITY/BOOTSTRAP/
        USER) into ``agents.defaults.workspace`` when they are missing, which puts
        unrelated personality/onboarding text into the prompt. Pre-writing the
        adaptation copies keeps the default surface minimal (doc §3).
        """
        source = (
            self.integration_root.parent.parent
            / "externals" / "openclaw-adaptation" / "workspace"
        )
        if not source.is_dir():
            return
        workspace_root.mkdir(parents=True, exist_ok=True)
        for name in _ADAPTATION_WORKSPACE:
            candidate = source / name
            if candidate.is_file():
                (workspace_root / name).write_text(
                    candidate.read_text(encoding="utf-8"), encoding="utf-8"
                )

    def _ensure_request_capture(self, *, log_path: Path) -> None:
        """Check the installed OpenClaw for the capture patch and apply it.

        OpenClaw records request headers and responses but never the request
        body, so its own capture cannot answer "what did the model see". The
        patch makes the guarded fetch write that body to ``CAPTURE_DIR_ENV``.
        See ``capture_patch`` for why the seam guarantees fidelity.
        """
        try:
            state, touched = ensure_capture_patch(command_prefix=self._command_prefix())
        except OpenClawCapturePatchError as error:
            message = f"--- openclaw request capture unavailable: {error}"
            if _CAPTURE_PATCH_REQUIRED:
                raise OpenClawCapturePatchError(message) from error
            self._append_log(log_path, message + " (continuing: not required)")
            return
        detail = state.describe()
        if touched:
            detail += " | patched: " + ", ".join(p.name for p in touched)
        self._append_log(log_path, f"--- openclaw request capture: {detail}")

    @staticmethod
    def _append_log(log_path: Path, line: str) -> None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("ab") as log:
            log.write((line + "\n").encode("utf-8"))

    def _command_prefix(self) -> list[str]:
        if _IS_WINDOWS:
            # npm installs only .cmd/.ps1 shims on Windows; the Pipeline must not route
            # through cmd.exe, so invoke the packaged entry point with node directly.
            node = shutil.which("node")
            if node is None:
                raise FileNotFoundError(
                    "node is unavailable on PATH (required to run openclaw.mjs)"
                )
            for launcher in (
                shutil.which("openclaw.cmd"),
                shutil.which("openclaw.ps1"),
                shutil.which("openclaw"),
            ):
                if not launcher:
                    continue
                prefix = Path(launcher).resolve().parent
                for candidate in (
                    prefix / "node_modules" / "openclaw" / "openclaw.mjs",
                    prefix.parent / "node_modules" / "openclaw" / "openclaw.mjs",
                ):
                    if candidate.is_file():
                        return [node, str(candidate)]
            raise FileNotFoundError(
                "OpenClaw CLI (openclaw.mjs) not found under the npm global prefix"
            )
        executable = shutil.which("openclaw")
        if executable is None:
            raise FileNotFoundError("OpenClaw CLI is unavailable on PATH")
        return [executable]

    @staticmethod
    def _parse_json_response(output: str) -> dict[str, Any]:
        """``--json`` reserves stdout for the response; diagnostics go to stderr."""
        start = output.find("{")
        end = output.rfind("}")
        if start < 0 or end <= start:
            return {}
        try:
            parsed = json.loads(output[start:end + 1])
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}

    _SESSION_ID_RE = re.compile(r'"sessionId"\s*:\s*"([0-9a-fA-F-]{8,})"')

    @classmethod
    def _session_id_from_text(cls, output: str) -> str | None:
        """Fallback: pull the session id straight out of the JSON text."""
        match = cls._SESSION_ID_RE.search(output)
        return match.group(1) if match else None

    @staticmethod
    def _session_id_from(payload: dict[str, Any]) -> str | None:
        meta = payload.get("meta") or {}
        for key in ("sessionId", "session_id", "sessionKey", "session_key", "runId"):
            value = meta.get(key) or payload.get(key)
            if isinstance(value, str) and value:
                return value
        return None

    @staticmethod
    def _final_text(payload: dict[str, Any]) -> str:
        payloads = payload.get("payloads")
        if isinstance(payloads, list):
            texts = [p.get("text") for p in payloads if isinstance(p, dict) and p.get("text")]
            if texts:
                return "\n".join(texts).strip()
        for key in ("text", "reply", "finalResponse"):
            value = payload.get(key)
            if isinstance(value, str):
                return value.strip()
        return ""

    def _build_instructions(
        self,
        *,
        workspace: RunWorkspace,
        role: str,
        skills: list[SkillIdentity],
        query: str,
        resume: str | None,
    ) -> str:
        if resume is not None:
            return query
        system_prompt = workspace.system_prompt_path(role).read_text(encoding="utf-8")
        # Kept for the exporter: the trajectory's system message must be the
        # harness system prompt, never the whole ``--message-file`` body (which
        # also carries the skills, the tool binding and the user query).
        self._built_system_prompt = system_prompt
        parts = [
            system_prompt,
            render_skill_texts(
                self.integration_root, skills, skill_loading_for(self.runtime, role)
            ),
            _OPENCLAW_TOOL_BINDING,
            "Host platform: " + sys.platform + "\nBlender executable (literal path): "
            + json.dumps(str(self.runtime.blender.executable), ensure_ascii=False),
            query,
        ]
        return "\n\n".join(part for part in parts if part)

    def _export_trajectory(
        self,
        *,
        session_id: str,
        home: Path,
        workspace: RunWorkspace,
        role: str,
        critique_round: int | None,
        model: ModelRuntimeConfig,
        pipeline_metadata: dict[str, Any] | None = None,
        system_prompt: str | None = None,
        user_query: str | None = None,
    ) -> Path:
        state = home / ".openclaw"
        db_path = state / "agents" / _AGENT_ID / "agent" / "openclaw-agent.sqlite"
        capture_db_path = state / "state" / "openclaw.sqlite"
        if not db_path.is_file():
            raise RuntimeError(
                f"OpenClaw session store not found for {session_id} under {db_path.parent}"
            )
        segments = export_segments(
            db_path=db_path,
            role=role,
            critique_round=critique_round,
            session_id=session_id,
            model_id=model.id,
            provider="openclaw",
            api_mode=model.api_mode,
            system_prompt=system_prompt,
            user_query=user_query,
            agent_id=_AGENT_ID,
            capture_db_path=capture_db_path if capture_db_path.is_file() else None,
            # The fetch patch's recordings: authoritative for the prompt head.
            capture_dir=home / "request-capture",
            media_dir=workspace.trajectory_media_dir,
            pipeline_metadata=pipeline_metadata,
        )
        trajectory_path = workspace.trajectory_path(role)
        write_segments(trajectory_path, segments, atomic=False)
        return trajectory_path
