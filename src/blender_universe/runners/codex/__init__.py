"""Codex agent runtime adapter.

Run the Codex CLI against the configured model provider. Unlike Hermes, the
Codex CLI keeps its own session state under ``CODEX_HOME`` and exposes no
isolated per-role home, so the canonical trajectory is exported post-hoc by
replaying the rollout JSONL (see ``trajectory.py``).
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
from blender_universe.runners.codex.trajectory import export_segments
from blender_universe.runners.session_refs import save_session_ref
from blender_universe.workspace import RunWorkspace, SkillIdentity

_SESSION_ID = re.compile(r"session id:\s*([0-9a-fA-F-]+)")
_PROVIDER = "pipeline"
_AGENT_ID = "main"
_IS_WINDOWS = sys.platform == "win32"

# Codex serves exactly one wire protocol as of the versions this runner targets.
# ``chat`` is still a legal enum value in the binary, but 0.159.2 and 0.162.1 both
# refuse it before sending a request (``wire_api = "chat" is no longer supported``),
# so accepting ``chat_completions`` here only moved the failure from preflight to
# the first paid call.
_WIRE_API = {
    "codex_responses": "responses",
}


def _wire_api_for(api_mode: str) -> str:
    """Map the pipeline api_mode onto a Codex ``wire_api`` value.

    Mapping an unknown mode onto ``responses`` (the previous behaviour) silently
    ran a different protocol than the one the runtime config declared, and
    ``anthropic_messages`` was mapped to a value Codex does not accept at all.
    ``chat`` is rejected at runtime by every Codex version this runner has been
    tested against, so it is rejected here too. Fail at the boundary: an
    unsupported protocol is a configuration error, not a fallback.
    """
    try:
        return _WIRE_API[api_mode]
    except KeyError:
        supported = ", ".join(sorted(_WIRE_API))
        raise ValueError(
            f"Codex CLI cannot serve api_mode={api_mode!r}; supported modes: {supported}"
        ) from None


# Pinning the auto-compact trigger at the full window disables it for practical
# purposes while still leaving Codex's own config coherent (it has no explicit
# ``auto_compact: false``). Used when ``compression.enabled`` is false.
_NO_AUTO_COMPACT_THRESHOLD = 1.0


def _model_overrides(
    model: Any,
    *,
    compact_threshold: float | None = None,
    retry: Any = None,
) -> list[str]:
    """Codex CLI ``-c`` overrides derived from the shared model config.

    ``model_reasoning_effort`` pins Codex's effort; without it Codex falls back
    to the model catalog's ``default_reasoning_level``.

    Codex exposes no per-response output-budget knob: ``model_max_output_tokens``
    is not a recognised config key in codex-cli 0.162.1, and the rendered model
    catalog carries no ``max_output_tokens`` field either. Emitting it would be a
    silently ignored override, so the budget is left to the provider default.

    ``retry`` maps onto Codex's own transport retry. Codex counts *retries* while
    the shared config counts *attempts*, so the budget arrives as ``attempts - 1``.
    There is no backoff-shape key: the delay schedule stays Codex's internal one.
    """
    wire_api = _wire_api_for(model.api_mode)
    base_url = model.base_url.rstrip("/")
    overrides = [
        "-c", f'model="{model.id}"',
        "-c", f'model_provider="{_PROVIDER}"',
        "-c", f'model_providers.{_PROVIDER}.name="{_PROVIDER}"',
        "-c", f'model_providers.{_PROVIDER}.base_url="{base_url}"',
        "-c", f'model_providers.{_PROVIDER}.env_key="{model.api_key_env}"',
        "-c", f'model_providers.{_PROVIDER}.wire_api="{wire_api}"',
        "-c", 'model_reasoning_summary="auto"',
        "-c", f'model_reasoning_effort="{model.reasoning_effort}"',
        # Codex's catalog carries a conservative default context window; the
        # pipeline's model config is the single source of truth for the
        # effective window. Pass it explicitly so all harnesses agree.
        "-c", f"model_context_window={model.context_length}",
    ]
    if compact_threshold is not None:
        # Keep auto-compaction at the shared compression ratio. Codex otherwise
        # falls back to its catalog default (95% of the window).
        limit = max(1, int(model.context_length * compact_threshold))
        overrides.extend(("-c", f"model_auto_compact_token_limit={limit}"))
    if retry is not None:
        # Codex retries the transport itself; leave that budget at its default and
        # the controller's attempt loop only ever sees an already-exhausted run.
        retries = max(0, int(retry.attempts) - 1)
        overrides.extend(
            (
                "-c", f"model_providers.{_PROVIDER}.request_max_retries={retries}",
                "-c", f"model_providers.{_PROVIDER}.stream_max_retries={retries}",
            )
        )
    return overrides


_MODEL_CATALOG_RELATIVE = "runners/codex/model-catalog.json"


def _model_catalog_override(
    catalog: Path, *, model: ModelRuntimeConfig, home: Path,
) -> list[str]:
    """Pin the model catalog to the standard (non-Lite) Responses layout.

    Responses-Lite moves the request ``tools`` into ``input[*].additional_tools``
    and varies them per turn; the standard layout keeps them in the top-level
    ``tools`` field, which is what the canonical data source is defined on
    (docs/data.md; ADR 0013).
    """
    if not catalog.is_file():
        return []
    # Catalog lookup uses the exact provider model ID, including its route.
    # Keep one template instead of hardcoding an entry for each endpoint alias.
    document = json.loads(catalog.read_text(encoding="utf-8"))
    document["models"][0].update(slug=model.id, display_name=model.id)
    target = home / "model-catalog.json"
    target.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return ["-c", f'model_catalog_json="{target}"']


_CODEX_TOOL_BINDING = """\
## Tool mapping (this runtime)

Use the native tools and shell advertised by Codex on this host:
- Write Workspace scripts/files with `apply_patch` or the shell's file-writing syntax.
- Run commands and headless Blender with `exec_command`.
- View rendered PNGs with `view_image`.
- Read files/logs with commands supported by the advertised shell.
- Continue or inspect background shell jobs with `write_stdin`.
Do not assume a POSIX shell on Windows. Quote paths containing spaces or Unicode.
Use PowerShell's call operator (&) for a quoted executable path when using PowerShell;
use ordinary quoted executable paths in POSIX shells. Express Blender work in bpy
script files rather than long, nested shell expressions.
"""


def _mcp_overrides(bindings: list[McpBinding]) -> list[str]:
    """Pass the selected stdio providers through Codex's native MCP config."""
    servers: list[str] = []
    for binding in bindings:
        environment = ", ".join(
            f"{json.dumps(key)} = {json.dumps(value)}"
            for key, value in binding.environment.items()
        )
        server = (
            "{command = " + json.dumps(binding.command)
            + ", args = " + json.dumps(list(binding.arguments))
            + ", env = {" + environment + "}"
            + f", startup_timeout_sec = {binding.connect_timeout_seconds}"
            + f", tool_timeout_sec = {binding.timeout_seconds}" + "}"
        )
        servers.append(f"{json.dumps(binding.name)} = {server}")
    if not bindings:
        return []
    # The native one-second grace period can send the first request before a
    # Python MCP provider has started; zero waits for its configured timeout.
    return [
        "-c", "mcp_servers={" + ", ".join(servers) + "}",
        "-c", "mcp_optional_startup_grace_ms=0",
    ]


class CodexRunner:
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
        # (HermesRunner, #51). Codex surfaces skill text at ``invoke`` time
        # (``_build_instructions``); the parameters exist so
        # ``RolloutController`` can call every runner through one signature.
        skills: list[SkillIdentity] | None = None,
        role: str = "producer",
        skill_loading: str | None = None,
    ) -> None:
        home.mkdir(parents=True, exist_ok=True)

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
        last_message = home / "last-message.txt"
        compression = self.runtime.hermes.compression
        # Honour ``compression.enabled: false``: without this the pipeline pinned
        # Codex's auto-compact trigger to ``threshold * window`` even when the
        # shared config asked for no compaction at all, so the harness compacted
        # against an explicit setting (silently accepted, silently ignored).
        compact_threshold = (
            compression.threshold if compression.enabled else _NO_AUTO_COMPACT_THRESHOLD
        )
        flags = [
            "--skip-git-repo-check",
            *_model_overrides(
                model,
                compact_threshold=compact_threshold,
                retry=self.runtime.codex.retry if self.runtime.codex else None,
            ),
            "-c", 'sandbox_mode="danger-full-access"',
            "-c", 'approval_policy="never"',
            # Prefix/tool-surface stability (remote-agent-harness-adaptation.md §2.5):
            # disable Codex-native dynamic surfaces so the request `tools` array cannot
            # drift within a session (apps / native tool_search, plugins, skill
            # discovery). These default to true; the pipeline configures no apps,
            # plugins, or skill roots, so disabling them only removes would-be
            # deferred tools without affecting the base apply_patch/exec_command/
            # view_image/write_stdin surface.
            "-c", "features.apps=false",
            "-c", "features.plugins=false",
            "-c", "features.skill_search=false",
            # Pipeline-selected skills are already rendered into the prompt.
            "-c", "skills.include_instructions=false",
            "-c", "skills.bundled.enabled=false",
            # Tool-surface minimalism (remote-agent-harness-adaptation.md §3).
            # Hermes' producer surface is seven tools; Codex otherwise injects
            # its own orchestration surface: sub-agent fan-out
            # (``collaboration__*``), goal bookkeeping
            # (``create_goal``/``get_goal``/``update_goal``), a wall-clock
            # reminder (``clock__*``) and an interactive prompt
            # (``request_user_input``). None belong to a Blender task, and all
            # of them make the request ``tools`` array differ from the other
            # harnesses.
            "-c", "features.multi_agent=false",
            "-c", "features.goals=false",
            "-c", "features.current_time_reminder=false",
            "-c", "tools.experimental_request_user_input.enabled=false",
            *_model_catalog_override(
                self.integration_root / _MODEL_CATALOG_RELATIVE, model=model, home=home,
            ),
            *_mcp_overrides(mcp_bindings),
            "-o",
            str(last_message),
        ]
        if resume:
            command = [*self._command_prefix(), "exec", "resume", resume, *flags, "-"]
        else:
            command = [*self._command_prefix(), "exec", *flags, "-"]
        instructions = self._build_instructions(
            workspace=workspace, role=role, skills=skills, query=query, resume=resume
        )
        environment = os.environ.copy()
        environment["TERMINAL_CWD"] = str(workspace.root.resolve())
        # Isolate Codex's own state per run. Concurrent invocations that share a
        # single ``$CODEX_HOME`` contend on its lock/state databases and fail at
        # startup with "failed to initialize in-process app-server client:
        # Resource temporarily unavailable (os error 11)" (EAGAIN). A per-run
        # home keeps each invocation self-contained; every model/provider setting
        # is passed through ``-c`` flags, so the home needs no pre-seeded config.
        codex_home = home / ".codex"
        codex_home.mkdir(parents=True, exist_ok=True)
        environment["CODEX_HOME"] = str(codex_home)
        trajectory_metadata = {
            "task_id": workspace.task.id,
            "role": role,
            "skills": [skill.name for skill in skills],
            "segment_ordinal": 1,
            "critique_round": critique_round,
            "environment_id": environment_id,
        }
        environment["PIPELINE_TRAJECTORY_METADATA"] = json.dumps(trajectory_metadata)
        # Record the exact request payloads; the top-level ``tools`` they carry are
        # the canonical tools source (docs/data.md; ADR 0013).
        trace_root = (home / "rollout-trace").resolve()
        environment["CODEX_ROLLOUT_TRACE_ROOT"] = str(trace_root)
        environment["PATH"] = os.pathsep.join(filter(None, (
            str(self.runtime.blender.executable.parent), environment.get("PATH", ""),
        )))
        if _IS_WINDOWS:
            environment["PYTHONUTF8"] = "1"
            environment["PYTHONIOENCODING"] = "utf-8"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        output_bytes = b""
        process = subprocess.Popen(
            command, cwd=workspace.root, env=environment,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            start_new_session=not _IS_WINDOWS,
        )
        worker: threading.Thread | None = None
        captured: dict[str, Any] = {}
        try:
            deadline = time.monotonic() + timeout_seconds
            # communicate(input=...) owns stdin: it writes the prompt and then closes
            # it, so it must be called exactly once. The previous retry-with-a-short-
            # timeout loop left stdin open whenever the prompt exceeded the pipe
            # buffer and codex exec had not drained it yet, deadlocking the child in
            # Stdin::read_to_end on an EOF that never arrived. Run that single call on
            # a worker thread so the liveness guard is still polled from this thread.

            def _converse() -> None:
                try:
                    captured["output"], _ = process.communicate(
                        input=instructions.encode("utf-8")
                    )
                except BaseException as error:  # surfaced on the calling thread
                    captured["error"] = error

            worker = threading.Thread(target=_converse, name="codex-invoke", daemon=True)
            worker.start()
            while worker.is_alive():
                if self.cancellation_event is not None and self.cancellation_event.is_set():
                    raise KeyboardInterrupt
                if execution_guard is not None:
                    execution_guard()
                if time.monotonic() >= deadline:
                    raise TimeoutError("Codex invocation timed out")
                worker.join(timeout=0.2)
            if "error" in captured:
                raise captured["error"]
            output_bytes = captured.get("output") or b""
        except BaseException:
            terminate_invocation(process)
            if worker is not None:
                worker.join(timeout=5)
            output_bytes = captured.get("output") or output_bytes
            # A timeout still leaves a usable session behind: keep the handle so
            # the caller can resume instead of restarting the task.
            interrupted = _SESSION_ID.search(output_bytes.decode("utf-8", "replace"))
            if interrupted is not None:
                save_session_ref(
                    log_path, role, harness="codex", session_ref=interrupted.group(1)
                )
            raise
        finally:
            with log_path.open("ab") as log:
                log.write(f"\n--- codex invoke (role={role}) ---\n".encode("utf-8"))
                log.write(output_bytes)
        output = output_bytes.decode("utf-8", "replace")
        match = _SESSION_ID.search(output)
        if process.returncode != 0:
            if match is not None:
                save_session_ref(
                    log_path, role, harness="codex", session_ref=match.group(1)
                )
            raise RuntimeError(f"Codex invocation exited with status {process.returncode}")
        if match is None:
            raise RuntimeError("Codex invocation did not report a session id")
        session_id = match.group(1)
        save_session_ref(log_path, role, harness="codex", session_ref=session_id)
        final_response = ""
        if last_message.is_file():
            final_response = last_message.read_text(encoding="utf-8").strip()
        self._export_trajectory(
            session_id=session_id,
            workspace=workspace,
            role=role,
            critique_round=critique_round,
            model=model,
            pipeline_metadata=trajectory_metadata,
            trace_dir=trace_root,
            codex_home=codex_home,
        )
        return InvocationRecord(
            session_ref=session_id,
            response_session_id=session_id,
            final_response=final_response,
        )

    def _command_prefix(self) -> list[str]:
        executable = (shutil.which("codex.exe") if _IS_WINDOWS else None) or shutil.which("codex")
        if executable is None:
            raise FileNotFoundError("Codex CLI is unavailable on PATH")
        if _IS_WINDOWS and Path(executable).suffix.lower() in {".cmd", ".bat"}:
            raise ValueError(
                "Put the native Codex executable (codex.exe) on PATH; "
                "the Pipeline does not invoke batch wrappers through cmd.exe."
            )
        return [executable]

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
        parts = [
            system_prompt,
            render_skill_texts(
                self.integration_root, skills, skill_loading_for(self.runtime, role),
            ),
            _CODEX_TOOL_BINDING,
            "Host platform: " + sys.platform + "\nBlender executable (literal path): "
            + json.dumps(str(self.runtime.blender.executable), ensure_ascii=False),
            query,
        ]
        return "\n\n".join(part for part in parts if part)

    def _export_trajectory(
        self,
        *,
        session_id: str,
        workspace: RunWorkspace,
        role: str,
        critique_round: int | None,
        model: ModelRuntimeConfig,
        pipeline_metadata: dict[str, Any] | None = None,
        trace_dir: Path | None = None,
        codex_home: Path | None = None,
    ) -> Path:
        resolved_home = codex_home or Path(
            os.environ.get("CODEX_HOME", Path.home() / ".codex")
        )
        sessions_dir = resolved_home / "sessions"
        matches = (
            sorted(sessions_dir.rglob(f"rollout-*{session_id}.jsonl"))
            if sessions_dir.is_dir()
            else []
        )
        if not matches:
            raise RuntimeError(f"Codex rollout not found for session {session_id}")
        rollout = matches[-1]
        segments = export_segments(
            rollout,
            role=role,
            critique_round=critique_round,
            session_id=session_id,
            model_id=model.id,
            provider="codex",
            agent_id=_AGENT_ID,
            pipeline_metadata=pipeline_metadata,
            trace_dir=trace_dir,
            media_dir=workspace.trajectory_media_dir,
        )
        trajectory_path = workspace.trajectory_path(role)
        write_segments(trajectory_path, segments, atomic=False)
        return trajectory_path
