from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import yaml
from agent.redact import redact_sensitive_text
from hermes_state import SessionDB

from blender_universe.contracts.models import ModelRuntimeConfig, RuntimeConfig
from blender_universe.providers.mcp import McpBinding
from blender_universe.runners import InvocationRecord
from blender_universe.runners._process import terminate_invocation as _terminate_invocation
from blender_universe.runners._skills import skill_loading_for
from blender_universe.runners.session_refs import save_session_ref
from blender_universe.workspace import RunWorkspace, SkillIdentity, copytree_writable

_IS_WINDOWS = sys.platform == "win32"
_IS_DARWIN = sys.platform == "darwin"

# macOS does not provide C.UTF-8; every install ships a UTF-8 locale under a
# language name, so use en_US.UTF-8 there and keep C.UTF-8 elsewhere.
_LOCALE_UTF8 = ("C.UTF-8", "C.UTF-8")
_LOCALE_DARWIN = ("en_US.UTF-8", "en_US.UTF-8")


def _terminal_locale() -> tuple[str, str]:
    """Return the (LANG, LC_ALL) pair for an isolated agent terminal."""
    return _LOCALE_DARWIN if _IS_DARWIN else _LOCALE_UTF8


def _terminal_path(blender_executable: Path) -> str:
    parts = [str(blender_executable.parent)]
    if not _IS_WINDOWS:
        parts.extend(["/opt/agent-env/bin", "/usr/local/bin", "/usr/bin", "/bin"])
        if _IS_DARWIN:
            parts.append("/opt/homebrew/bin")
    existing = os.environ.get("PATH", "")
    if existing:
        parts.append(existing)
    return (";" if _IS_WINDOWS else os.pathsep).join(part for part in parts if part)


def _install_plugin(source: Path, destination: Path) -> None:
    # Copy is the portable contract; symlinks only optimize POSIX installations.
    if not _IS_WINDOWS:
        try:
            destination.symlink_to(source, target_is_directory=True)
            return
        except OSError:
            pass
    copytree_writable(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def _terminal_environment(
    profile_home: Path, run_tmp: Path, workspace_root: Path, blender_executable: Path,
    **customized_terminal_tool_environment: str,
) -> dict[str, str]:
    lang, lc_all = _terminal_locale()
    environment = {
        "HOME": str(profile_home),
        "PATH": _terminal_path(blender_executable),
        "LANG": lang,
        "LC_ALL": lc_all,
        "TMPDIR": str(run_tmp),
        "TERMINAL_CWD": str(workspace_root.resolve()),
    }
    if _IS_WINDOWS:
        # Keep clean_environment=True: pass OS requirements, not host credentials.
        for name in ("SystemRoot", "SystemDrive", "WINDIR", "COMSPEC", "PATHEXT"):
            value = os.environ.get(name)
            if value is not None:
                environment[name] = value
        environment.update({
            "USERPROFILE": str(profile_home), "TEMP": str(run_tmp), "TMP": str(run_tmp),
            "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
        })
        for name, relative in (("APPDATA", "Roaming"), ("LOCALAPPDATA", "Local")):
            directory = profile_home / "AppData" / relative
            directory.mkdir(parents=True, exist_ok=True)
            environment[name] = str(directory)
    # Explicit operator settings override defaults. Hermes' force prefix also
    # permits intentionally supplied provider keys in its clean terminal.
    environment.update({
        f"_HERMES_FORCE_{name}": value
        for name, value in customized_terminal_tool_environment.items()
    })
    return environment


def redact_trace_text(value: object) -> str:
    return redact_sensitive_text(str(value), force=True)


def root_session_id(home: Path) -> str:
    db = SessionDB(db_path=home / "state.db")
    try:
        sessions = db.search_sessions(limit=100_000)
    finally:
        db.close()
    roots = [session for session in sessions if not session.get("parent_session_id")]
    if len(roots) != 1:
        raise ValueError(f"expected exactly one root Hermes session, found {len(roots)}")
    return str(roots[0]["id"])


def last_assistant_response(home: Path) -> tuple[str, str]:
    db = SessionDB(db_path=home / "state.db")
    try:
        sessions = db.search_sessions(limit=100_000)
        if not sessions:
            raise ValueError("Hermes home contains no sessions")
        for session in sessions:
            messages = db.get_messages(str(session["id"]), include_inactive=False)
            for message in reversed(messages):
                content = message.get("content")
                if message.get("role") == "assistant" and isinstance(content, str):
                    return str(session["id"]), content
    finally:
        db.close()
    raise ValueError("Hermes sessions contain no assistant response")


def session_snapshots(home: Path) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    database = home / "state.db"
    if not database.is_file():
        return []
    db = SessionDB(db_path=database, read_only=True)
    try:
        sessions = sorted(
            db.search_sessions(limit=10_000),
            key=lambda item: (float(item.get("started_at") or 0), str(item["id"])),
        )
        return [(session, db.get_messages(str(session["id"]))) for session in sessions]
    finally:
        db.close()


class HermesRunner:
    def __init__(
        self, runtime: RuntimeConfig, integration_root: Path,
        *, cancellation_event: threading.Event | None = None,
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
        extra_plugins: Sequence[tuple[str, Path]] = (),
    ) -> None:
        if home.exists() and any(home.iterdir()):
            raise FileExistsError(f"isolated HERMES_HOME is not empty: {home}")
        home.mkdir(parents=True, exist_ok=True)
        profile_home = home.resolve() / "home"
        profile_home.mkdir()
        run_tmp = workspace_root.resolve() / "tmp"
        run_tmp.mkdir(exist_ok=True)
        plugins_dir = home / "plugins"
        plugins_dir.mkdir()
        plugin_source = Path(__file__).resolve().parent / "trajectory_export"
        _install_plugin(plugin_source, plugins_dir / "trajectory-export")
        enabled_plugins = ["trajectory-export"]
        for plugin_name, plugin_dir in extra_plugins:
            _install_plugin(plugin_dir, plugins_dir / plugin_name)
            enabled_plugins.append(plugin_name)
        context_engine = {
            "default": "compressor", "customized_3dagent": "single-task",
        }[self.runtime.hermes.context_engine]
        if context_engine == "single-task":
            _install_plugin(
                Path(__file__).resolve().parent / "single_task_compression",
                plugins_dir / "single-task",
            )
            enabled_plugins.append("single-task")
        model = model or self.runtime.model
        compression = self.runtime.hermes.compression
        mcp_servers, _mcp_environment = self._mcp_settings(mcp_bindings)
        effective_skill_loading = skill_loading or skill_loading_for(self.runtime, role)
        if effective_skill_loading == "catalog" and skills:
            entries = []
            for skill in skills:
                skill_md = self.integration_root / skill.path / "SKILL.md"
                frontmatter = yaml.safe_load(
                    skill_md.read_text(encoding="utf-8").split("---\n", 2)[1]
                )
                description = " ".join(str(frontmatter.get("description", "")).split())
                entries.append(f"- {skill.name}: {description}")
            catalog = "\n".join([
                "## Available skills",
                *entries,
                "Skill instructions are not preloaded. When relevant, use skill_view to read "
                "the skill and its supporting files if that tool is available.",
            ])
            system_prompt = f"{system_prompt.strip()}\n\n{catalog}"
        config: dict[str, Any] = {
            "model": {
                "default": model.id,
                "provider": "custom:runtime",
                "context_length": model.context_length,
                "supports_vision": True,
            },
            "agent": {
                "system_prompt": system_prompt.strip(),
                "system_prompt_mode": "replace",
                "api_max_retries": self.runtime.hermes.retry.attempts,
                "api_retry_base_delay_seconds": self.runtime.hermes.retry.base_delay_seconds,
                "api_retry_max_delay_seconds": self.runtime.hermes.retry.max_delay_seconds,
                "image_input_mode": "native",
                "reasoning_effort": model.reasoning_effort,
                "reasoning_summary": model.reasoning_summary,
                "preserve_reasoning": model.preserve_reasoning,
                "tool_use_enforcement": False,
                "intent_ack_continuation": False,
                "empty_response_recovery": "retry",
                "truncated_response_recovery": "fail",
                "mid_turn_steering": False,
                "external_context_injection": False,
                "max_iteration_summary": False,
                "task_completion_guidance": False,
                "parallel_tool_call_guidance": False,
                "environment_probe": False,
                "coding_context": "off",
                "verify_on_stop": False,
            },
            "approvals": {"mode": "off"},
            "terminal": {
                "home_mode": "profile",
                "auto_source_bashrc": False,
                "clean_environment": True,
                "environment": _terminal_environment(
                    profile_home, run_tmp, workspace_root, self.runtime.blender.executable,
                    **self.runtime.hermes.customized_terminal_tool_environment,
                ),
            },
            "prefill_messages_file": "",
            "memory": {
                "memory_enabled": False,
                "user_profile_enabled": False,
                "provider": "",
            },
            "skills": {
                "external_dirs": [str(self.integration_root / "skills")],
                "creation_nudge_interval": 0,
            },
            "curator": {"enabled": False},
            "plugins": {"enabled": enabled_plugins},
            "display": {
                "file_mutation_verifier": False,
                "turn_completion_explainer": False,
            },
            "context": {"engine": context_engine},
            "compression": {
                "enabled": compression.enabled,
                "in_place": (
                    compression.in_place if compression.in_place is not None
                    else context_engine == "single-task"
                ),
                "threshold": compression.threshold,
                "target_ratio": compression.target_ratio,
                "protect_first_n": compression.protect_first_n,
                "protect_last_n": compression.protect_last_n,
                "abort_on_summary_failure": compression.abort_on_summary_failure,
            },
            "checkpoints": {"enabled": False},
            "tool_loop_guardrails": {
                "warnings_enabled": False,
                "hard_stop_enabled": False,
            },
            "tool_results": {
                "persist_large_results": True,
                "multimodal_conversion": True,
                "protocol_repair": True,
                "untrusted_content_wrapping": False,
                "subdirectory_context": False,
                "behavioral_guidance": False,
            },
            "execution": {"terminal_guardrails": "off"},
            "tools": {
                "cli": {
                    "enabled": self._runtime_toolsets(toolsets, mcp_bindings),
                    "disabled": [],
                }
            },
        }
        if model.max_output_tokens is not None:
            config["model"]["max_tokens"] = model.max_output_tokens
        provider: dict[str, Any] = {
            "name": "runtime",
            "base_url": model.base_url.rstrip("/"),
            "key_env": model.api_key_env,
            "api_mode": model.api_mode,
            "model": model.id,
        }
        if model.extra_body:
            provider["extra_body"] = dict(model.extra_body)
        if self.runtime.hermes.custom_prompt_cache_policy == "session":
            # Keep the cache key scoped to this home without replacing model extras.
            provider.setdefault("extra_body", {})["prompt_cache_key"] = (
                f"pck_session_{uuid.uuid4().hex[:24]}"
            )
        sampling = {
            name: getattr(model, name)
            for name in ("temperature", "top_p", "top_k", "repetition_penalty")
            if getattr(model, name) is not None
        }
        if sampling:
            provider.setdefault("extra_body", {}).update(sampling)
        config["custom_providers"] = [provider]
        config["auxiliary"] = {
            "vision": {
                "provider": "custom",
                "model": model.id,
                "base_url": model.base_url.rstrip("/"),
                "api_key": f"${{{model.api_key_env}}}",
                "api_mode": model.api_mode,
            }
        }
        if context_engine == "single-task":
            config["auxiliary"]["compression"] = {
                "max_output_tokens": compression.max_output_tokens,
            }
        if mcp_servers:
            config["mcp_servers"] = mcp_servers
        if context_engine == "single-task" and compression.supports_vision is not None:
            config["compression"]["supports_vision"] = compression.supports_vision
        lifetime = self.runtime.hermes.environment.get("TERMINAL_LIFETIME_SECONDS")
        if lifetime is not None:
            try:
                config["terminal"]["lifetime_seconds"] = int(lifetime)
            except ValueError as exc:
                raise ValueError(
                    "hermes.environment.TERMINAL_LIFETIME_SECONDS must be integer seconds"
                ) from exc
        (home / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=True), encoding="utf-8")
        os.chmod(home / "config.yaml", 0o600)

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
        environment_id: str | None,
        resume: str | None = None,
        timeout_seconds: int = 7200,
        critique_round: int | None = None,
        model: ModelRuntimeConfig | None = None,
        execution_guard: Callable[[], None] | None = None,
        skill_loading: str | None = None,
        extra_toolsets: Sequence[str] = (),
    ) -> InvocationRecord:
        if self.cancellation_event is not None and self.cancellation_event.is_set():
            raise KeyboardInterrupt
        model = model or self.runtime.model
        if execution_guard is not None:
            execution_guard()
        command = [
            *self._command_prefix(),
            "chat",
            "-Q",
            "--ignore-rules",
            "--yolo",
            "--provider",
            "custom:runtime",
            "--model",
            model.id,
            "--max-turns",
            str(max_turns),
            "--toolsets",
            ",".join(self._runtime_toolsets(toolsets, mcp_bindings)),
        ]
        for extra in extra_toolsets:
            command[command.index("--toolsets") + 1] += "," + extra
        skill_loading = skill_loading or skill_loading_for(self.runtime, role)
        if skill_loading == "preload":
            for skill in skills:
                command.extend(["--skills", skill.name])
        if resume:
            command.extend(["--resume", resume])
        command.extend(["--query", query])
        environment = os.environ.copy()
        environment.update(self.runtime.hermes.environment)
        environment["HERMES_HOME"] = str(home.resolve())
        profile_home = home.resolve() / "home"
        profile_home.mkdir(exist_ok=True)
        environment["HOME"] = str(profile_home)
        environment["TERMINAL_HOME_MODE"] = "profile"
        if _IS_WINDOWS:
            environment["USERPROFILE"] = str(profile_home)
            environment["TEMP"] = environment["TMP"] = str(workspace.root / "tmp")
            environment["PYTHONUTF8"] = "1"
            environment["PYTHONIOENCODING"] = "utf-8"
        environment["TERMINAL_CWD"] = str(workspace.root.resolve())
        environment["UV_CACHE_DIR"] = str(
            (workspace.root / "orchestration/uv-cache").resolve()
        )
        environment["UV_PYTHON_DOWNLOADS"] = "never"
        request_timeout = self.runtime.hermes.request_timeout_seconds
        if request_timeout is not None:
            environment["HERMES_API_TIMEOUT"] = str(request_timeout)
        stale_timeout = self.runtime.hermes.stale_timeout_seconds
        if stale_timeout is not None:
            environment["HERMES_API_CALL_STALE_TIMEOUT"] = str(stale_timeout)
        trajectory_error = home / "trajectory-export.error"
        trajectory_error.unlink(missing_ok=True)
        trajectory_path = workspace.trajectory_path(role)
        environment["PIPELINE_TRAJECTORY_PATH"] = str(trajectory_path.resolve())
        environment["PIPELINE_TRAJECTORY_MEDIA_DIR"] = str(
            workspace.trajectory_media_dir.resolve()
        )
        environment["PIPELINE_TRAJECTORY_ERROR_PATH"] = str(trajectory_error.resolve())
        environment["PIPELINE_TRAJECTORY_METADATA"] = json.dumps(
            {
                "task_id": workspace.task.id,
                "environment_id": environment_id,
                "role": role,
                "critique_round": critique_round,
                "skills": [skill.as_dict() for skill in skills],
                "skill_loading": skill_loading,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
        trajectory_before = None
        if trajectory_path.is_file():
            before_stat = trajectory_path.stat()
            trajectory_before = (
                before_stat.st_ino,
                before_stat.st_mtime_ns,
                before_stat.st_size,
            )
        _mcp_servers, mcp_environment = self._mcp_settings(mcp_bindings)
        environment.update(mcp_environment)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("ab") as log:
            process = subprocess.Popen(
                command,
                cwd=workspace.root,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=not _IS_WINDOWS,
            )
            try:
                deadline = time.monotonic() + timeout_seconds
                while True:
                    if self.cancellation_event is not None and self.cancellation_event.is_set():
                        raise KeyboardInterrupt
                    if execution_guard is not None:
                        execution_guard()
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(command, timeout_seconds)
                    try:
                        code = process.wait(timeout=min(0.2, remaining))
                        if execution_guard is not None:
                            execution_guard()
                        break
                    except subprocess.TimeoutExpired:
                        continue
            except subprocess.TimeoutExpired as error:
                _terminate_invocation(process)
                raise TimeoutError("Hermes invocation timed out") from error
            except BaseException:
                _terminate_invocation(process)
                raise
        if trajectory_error.is_file():
            raise RuntimeError(
                "canonical trajectory export failed: "
                + trajectory_error.read_text(encoding="utf-8").strip()
            )
        if code != 0:
            # Hermes already created (or reused) its session before the model
            # call failed; record it so the caller can resume this task.
            try:
                save_session_ref(
                    log_path, role, harness="hermes", session_ref=root_session_id(home)
                )
            except (OSError, ValueError):
                pass
            raise RuntimeError(f"Hermes invocation exited with status {code}")
        if not trajectory_path.is_file():
            raise RuntimeError("Hermes invocation produced no canonical trajectory")
        trajectory_after_stat = trajectory_path.stat()
        trajectory_after = (
            trajectory_after_stat.st_ino,
            trajectory_after_stat.st_mtime_ns,
            trajectory_after_stat.st_size,
        )
        if trajectory_after == trajectory_before:
            raise RuntimeError("Hermes invocation did not update the canonical trajectory")
        response_session_id, final_response = last_assistant_response(home)
        session_ref = root_session_id(home)
        save_session_ref(log_path, role, harness="hermes", session_ref=session_ref)
        return InvocationRecord(
            session_ref=session_ref,
            response_session_id=response_session_id,
            final_response=final_response,
        )

    def _command_prefix(self) -> list[str]:
        return [sys.executable, "-m", "hermes_cli.main"]

    @staticmethod
    def _runtime_toolsets(
        toolsets: list[str], bindings: list[McpBinding]
    ) -> list[str]:
        bound_capabilities = {
            capability
            for binding in bindings
            for capability in binding.capability_toolsets
        }
        enabled = [toolset for toolset in toolsets if toolset not in bound_capabilities]
        for binding in bindings:
            if binding.name not in enabled:
                enabled.append(binding.name)
        return enabled

    @staticmethod
    def _mcp_settings(
        bindings: list[McpBinding],
    ) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
        servers: dict[str, dict[str, Any]] = {}
        process_environment: dict[str, str] = {}
        for binding in bindings:
            prefix = "PIPELINE_MCP_" + re.sub(r"[^A-Za-z0-9]", "_", binding.name).upper()
            common: dict[str, Any] = {
                "enabled": True,
                "timeout": binding.timeout_seconds,
                "connect_timeout": binding.connect_timeout_seconds,
                "supports_parallel_tool_calls": False,
                "tools": {"resources": False, "prompts": False},
            }
            child_environment: dict[str, str] = {}
            for name, value in binding.environment.items():
                env_name = f"{prefix}_ENV_" + re.sub(
                    r"[^A-Za-z0-9]", "_", name
                ).upper()
                process_environment[env_name] = value
                child_environment[name] = f"${{{env_name}}}"
            servers[binding.name] = {
                **common,
                "command": binding.command,
                "args": list(binding.arguments),
                "env": child_environment,
            }
        return servers, process_environment
