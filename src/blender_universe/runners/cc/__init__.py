"""Claude Code (``cc``) agent runtime adapter.

cc keeps its own session state under ``CLAUDE_CONFIG_DIR`` and records every
request it issues in the session transcript (``api-request-shape`` for the
``system`` / ``tools`` arrays, ``system/compact_boundary`` for compactions), so
the canonical trajectory is exported post-hoc by replaying that transcript.
See ``trajectory.py``.

Three properties of cc are load-bearing here and were measured on 2.1.311:

* ``CLAUDE_CODE_MAX_CONTEXT_TOKENS`` is the only knob that changes the window cc
  believes it has. Unset, cc assumes 200000 for an unknown model; the pipeline's
  ``model.context_length`` is the single source of truth, so it is always passed
  explicitly (never auto-detected).
* cc reads the prompt from stdin when no positional prompt is given. This is
  mandatory on Windows: a long query as ``argv`` dies with "Argument list too
  long" before cc starts.
* cc's own tool surface is platform-dependent: the Windows catalogue declares
  ``Glob`` / ``Grep`` inline while the macOS one defers them behind ToolSearch.
  ``--allowedTools`` only grants permission and does *not* shrink the declared
  array (measured: all 23 catalogue tools still declared on Windows), so the
  surface is pinned with ``--tools`` instead.

cc's built-in system prompt (~5.5k chars) is replaced rather than appended to:
most of it is file-based memory, the Claude model catalogue and terminal/pronoun
policy that a managed Blender rollout never uses, and keeping it would make cc's
system message diverge from the other harnesses' for the same task. The retained
behaviour rules live in ``_CC_TOOL_BINDING``. See ADR 0013, "Claude Code 运行时".
"""

from __future__ import annotations

import json
import os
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
from blender_universe.runners.cc.trajectory import export_segments
from blender_universe.runners.session_refs import save_session_ref
from blender_universe.workspace import RunWorkspace, SkillIdentity

_IS_WINDOWS = sys.platform == "win32"

# The comparable capability surface across harnesses: shell + file read/write/edit
# (Read also reads images, which is how the other harnesses' ``view_image`` maps).
# ``--tools`` pins the declared surface exactly. Measured on 2.1.311:
# ``--allowedTools`` is a *permission* list, not a declaration filter — on Windows
# the request still declared all 23 catalogue tools (Glob/Grep included) with
# ``--allowedTools "Bash,Read,Write,Edit"``. Only ``--tools`` collapses the
# declaration, which is what prefix stability and cross-platform comparability
# require. The Windows catalogue carries Glob/Grep inline while the macOS one
# defers them behind ToolSearch, so the default surface differs per platform.
_PINNED_TOOLS = "Bash,Read,Write,Edit"

# Legacy thinking models use a token budget; adaptive models use the named
# effort passed separately in _environment.
_THINKING_BUDGET = {
    "none": 0,
    "low": 1024,
    "medium": 4096,
    "high": 8192,
    "xhigh": 16384,
}

_CC_TOOL_BINDING = """\
## Tool mapping (this runtime)

Use the native tools advertised by Claude Code on this host:
- Run commands and headless Blender with `Bash`.
- Read files with `Read`; create files with `Write`; change them with `Edit`.
- Inspect rendered PNGs with `Read` (it accepts image paths).
- Prefer the dedicated file tools over shell equivalents, and run independent tool
  calls in parallel in one response.
- Tool calls run under the session permission mode; a denied call was declined,
  so adjust it instead of retrying verbatim.
Report outcomes faithfully: state what you actually verified, and say so when a step
failed or was skipped. Do not assume a POSIX shell on Windows. Quote paths containing
spaces or Unicode. Express Blender work in bpy script files rather than long, nested
shell expressions.
"""

# cc prints diagnostics such as ``[claude-code:unrecognized_model] {...}`` before
# the result object, so the result is located by shape, not by line position.


def _result_object(text: str) -> dict[str, Any] | None:
    found: dict[str, Any] | None = None
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and parsed.get("session_id"):
            found = parsed
    return found


class ClaudeRunner:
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
        skills: list[SkillIdentity] | None = None,
        role: str = "producer",
        skill_loading: str | None = None,
    ) -> None:
        # cc gets its system prompt at ``invoke`` time (skills are per-invocation),
        # so nothing is materialised here beyond the isolated config directory.
        (home / ".claude").mkdir(parents=True, exist_ok=True)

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
        execution_guard: Callable[[], None] | None = None,
        skill_loading: str | None = None,
    ) -> InvocationRecord:
        if self.cancellation_event is not None and self.cancellation_event.is_set():
            raise KeyboardInterrupt
        model = model or self.runtime.model_for(role)
        if execution_guard is not None:
            execution_guard()

        claude_home = home / ".claude"
        claude_home.mkdir(parents=True, exist_ok=True)
        query_path = home / "query.txt"
        query_path.write_text(query, encoding="utf-8")
        system_path = home / "append-system-prompt.txt"

        command = [*self._command_prefix(), "-p", "--model", model.id]
        command += [
            "--output-format",
            "json",
            # Autonomous rollout: there is no human to answer a permission prompt.
            # ``acceptEdits`` only auto-approves file edits; Bash calls that need
            # to leave the sandbox (e.g. launching Blender from Applications) are
            # denied, and the model then burns the context retrying variants
            # (observed: 9 denials, then autocompact thrashing). This mirrors the
            # other harnesses' unattended posture (OpenClaw exec.security=full,
            # ask=off).
            "--permission-mode",
            "bypassPermissions",
            # ``--tools`` is the declaration filter; ``--allowedTools`` is not
            # (see the comment on ``_PINNED_TOOLS``).
            "--tools",
            _PINNED_TOOLS,
        ]
        if mcp_bindings:
            mcp_config = home / "mcp.json"
            mcp_config.write_text(json.dumps({
                "mcpServers": {
                    binding.name: {
                        "type": "stdio",
                        "command": binding.command,
                        "args": list(binding.arguments),
                        "env": binding.environment,
                    }
                    for binding in mcp_bindings
                }
            }), encoding="utf-8")
            command += ["--strict-mcp-config", "--mcp-config", str(mcp_config)]
        if resume:
            # A resumed session already carries the system prompt; replacing it
            # again would change the request prefix mid-session.
            command += ["--resume", resume]
        else:
            system_path.write_text(
                self._build_system_prompt(workspace=workspace, role=role, skills=skills),
                encoding="utf-8",
            )
            # ``--system-prompt-file`` *replaces* cc's built-in prompt. Appending
            # keeps ~5.5k chars of guidance that a Blender rollout does not use
            # (file-based memory, the Claude model catalogue, pronoun policy) and
            # diverges from the other harnesses' system message for the same task.
            # See ADR 0013, "Claude Code 运行时", for the assessment.
            command += ["--system-prompt-file", str(system_path)]

        environment = os.environ.copy()
        environment.update(self._environment(model, claude_home, role))
        if mcp_bindings:
            # Claude exposes process-wide MCP timeouts, in milliseconds.
            environment["MCP_TIMEOUT"] = str(
                max(binding.connect_timeout_seconds for binding in mcp_bindings) * 1000
            )
            environment["MCP_TOOL_TIMEOUT"] = str(
                max(binding.timeout_seconds for binding in mcp_bindings) * 1000
            )
        log_path.parent.mkdir(parents=True, exist_ok=True)

        trajectory_metadata = {
            "task_id": workspace.task.id,
            "role": role,
            "skills": [skill.name for skill in skills],
            "segment_ordinal": 1,
            "critique_round": critique_round,
            "environment_id": environment_id,
        }

        output_bytes = b""
        process = subprocess.Popen(
            command,
            cwd=workspace.root,
            env=environment,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=not _IS_WINDOWS,
        )
        worker: threading.Thread | None = None
        captured: dict[str, Any] = {}
        try:
            deadline = time.monotonic() + timeout_seconds

            def _converse() -> None:
                try:
                    captured["output"], _ = process.communicate(input=query.encode("utf-8"))
                except BaseException as error:  # surfaced on the calling thread
                    captured["error"] = error

            worker = threading.Thread(target=_converse, name="cc-invoke", daemon=True)
            worker.start()
            while worker.is_alive():
                if self.cancellation_event is not None and self.cancellation_event.is_set():
                    raise KeyboardInterrupt
                if execution_guard is not None:
                    execution_guard()
                if time.monotonic() >= deadline:
                    raise TimeoutError("Claude Code invocation timed out")
                worker.join(timeout=0.2)
            if "error" in captured:
                raise captured["error"]
            output_bytes = captured.get("output") or b""
        except BaseException:
            terminate_invocation(process)
            if worker is not None:
                worker.join(timeout=5)
            output_bytes = captured.get("output") or output_bytes
            # A timed-out or cancelled run still leaves a resumable session: keep
            # the handle so the controller's retry continues instead of restarting.
            partial = _result_object(output_bytes.decode("utf-8", "replace"))
            session_id = str(partial["session_id"]) if partial is not None else resume
            if session_id is None:
                # JSON output arrives only at completion; interrupted invocations
                # already have a transcript in their isolated per-role home.
                transcripts = list(claude_home.glob("projects/*/*.jsonl"))
                if len(transcripts) == 1:
                    session_id = transcripts[0].stem
            if session_id is not None:
                save_session_ref(log_path, role, harness="cc", session_ref=session_id)
            raise
        finally:
            with log_path.open("ab") as log:
                log.write(f"\n--- cc invoke (role={role}) ---\n".encode("utf-8"))
                log.write(output_bytes)

        output = output_bytes.decode("utf-8", "replace")
        result = _result_object(output)
        if process.returncode != 0:
            if result is not None:
                save_session_ref(
                    log_path, role, harness="cc", session_ref=str(result["session_id"])
                )
            raise RuntimeError(f"Claude Code invocation exited with status {process.returncode}")
        if result is None:
            raise RuntimeError("Claude Code invocation did not report a session id")
        session_id = str(result["session_id"])
        save_session_ref(log_path, role, harness="cc", session_ref=session_id)
        final_response = str(result.get("result") or "").strip()
        self._export_trajectory(
            session_id=session_id,
            claude_home=claude_home,
            workspace=workspace,
            role=role,
            critique_round=critique_round,
            model=model,
            pipeline_metadata=trajectory_metadata,
        )
        return InvocationRecord(
            session_ref=session_id,
            response_session_id=session_id,
            final_response=final_response,
        )

    def _environment(
        self, model: ModelRuntimeConfig, claude_home: Path, role: str
    ) -> dict[str, str]:
        """cc's process environment, derived from the shared model config."""
        api_key = os.environ.get(model.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"cc requires the model credential in ${model.api_key_env}; it is unset"
            )
        compression = self.runtime.hermes.compression
        environment = {
            # cc appends ``/v1/messages`` itself, so the shared base_url's ``/v1``
            # suffix is stripped rather than doubled.
            "ANTHROPIC_BASE_URL": model.base_url.rstrip("/").removesuffix("/v1"),
            # Both names are set because cc reads whichever one the auth mode picks.
            "ANTHROPIC_AUTH_TOKEN": api_key,
            "ANTHROPIC_API_KEY": api_key,
            "CLAUDE_CONFIG_DIR": str(claude_home),
            # The pipeline's model config is the single source of truth for the
            # window; cc otherwise assumes 200000 for an unknown model id.
            "CLAUDE_CODE_MAX_CONTEXT_TOKENS": str(model.context_length),
            # Deferred / progressive tool loading would make the request ``tools``
            # array drift with every prompt and break prefix stability.
            "ENABLE_TOOL_SEARCH": "0",
            "MAX_THINKING_TOKENS": str(
                _THINKING_BUDGET.get(model.reasoning_effort, 4096)
            ),
            "DISABLE_TELEMETRY": "1",
            "DISABLE_ERROR_REPORTING": "1",
            "DISABLE_AUTOUPDATER": "1",
        }
        # Adaptive-thinking models ignore MAX_THINKING_TOKENS for effort.
        if model.reasoning_effort != "none":
            environment["CLAUDE_CODE_EFFORT_LEVEL"] = model.reasoning_effort
        if model.max_output_tokens is not None:
            environment["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(model.max_output_tokens)
        if compression.enabled:
            # Same intent as Codex's ``threshold * window``, expressed as the
            # percentage cc expects.
            environment["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = str(
                max(1, min(100, int(round(compression.threshold * 100))))
            )
        else:
            environment["DISABLE_COMPACT"] = "1"
        if self.runtime.cc is not None:
            # cc counts retries; the shared config counts attempts.
            environment["CLAUDE_CODE_MAX_RETRIES"] = str(
                max(0, int(self.runtime.cc.retry.attempts) - 1)
            )
        if _IS_WINDOWS:
            environment["PYTHONUTF8"] = "1"
            environment["PYTHONIOENCODING"] = "utf-8"
        return environment

    def _build_system_prompt(
        self, *, workspace: RunWorkspace, role: str, skills: list[SkillIdentity]
    ) -> str:
        # The controller stages every role's prompt under the run workspace before
        # invoking; read it from there so cc sees the same text as the other
        # harnesses instead of a runner-local copy.
        system_prompt = workspace.system_prompt_path(role).read_text(encoding="utf-8")
        parts = [
            system_prompt,
            render_skill_texts(
                self.integration_root, skills, skill_loading_for(self.runtime, role)
            ),
            _CC_TOOL_BINDING,
            "Host platform: "
            + sys.platform
            + "\nBlender executable (literal path): "
            + json.dumps(str(self.runtime.blender.executable), ensure_ascii=False),
        ]
        return "\n\n".join(part for part in parts if part)

    def _export_trajectory(
        self,
        *,
        session_id: str,
        claude_home: Path,
        workspace: RunWorkspace,
        role: str,
        critique_round: int | None,
        model: ModelRuntimeConfig,
        pipeline_metadata: dict[str, Any] | None = None,
    ) -> Path:
        matches = sorted(claude_home.rglob(f"{session_id}.jsonl"))
        if not matches:
            raise RuntimeError(
                f"Claude Code transcript not found for session {session_id} under {claude_home}"
            )
        segments = export_segments(
            matches[-1],
            role=role,
            critique_round=critique_round,
            session_id=session_id,
            model_id=model.id,
            provider="cc",
            api_mode=model.api_mode,
            pipeline_metadata=pipeline_metadata,
            media_dir=workspace.trajectory_media_dir,
        )
        trajectory_path = workspace.trajectory_path(role)
        write_segments(trajectory_path, segments, atomic=False)
        return trajectory_path

    def _command_prefix(self) -> list[str]:
        if _IS_WINDOWS:
            native = shutil.which("claude.exe")
            if native:
                return [native]
            shim = shutil.which("claude.cmd") or shutil.which("claude")
            if shim:
                candidate = (
                    Path(shim).parent
                    / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
                )
                if candidate.is_file():
                    return [str(candidate)]
            raise FileNotFoundError(
                "Claude Code native executable (claude.exe) is unavailable on PATH"
            )
        executable = shutil.which("claude")
        if executable is None:
            raise FileNotFoundError("Claude Code CLI is unavailable on PATH")
        return [executable]