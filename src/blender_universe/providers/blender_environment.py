from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from threading import Event
from typing import TYPE_CHECKING, Any, cast

import httpx

from blender_universe.contracts.files import atomic_write_json
from blender_universe.contracts.models import RuntimeConfig

if TYPE_CHECKING:
    from blender_universe.providers.mcp import McpBinding

STARTUP_TIMEOUT_SECONDS = 120
SHUTDOWN_TIMEOUT_SECONDS = 30


def allocate_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


REQUIRED_CONNECTION_FIELDS = ("service_url",)


class BlenderEnvironmentFailed(RuntimeError):
    """The local execution environment failed; continuing model calls cannot repair it."""


class BlenderEnvironment:
    def __init__(
        self,
        *,
        runtime: RuntimeConfig,
        workspace: Path,
        environment_id: str,
        cancellation_event: Event | None = None,
        desktop_input: bool | None = None,
    ) -> None:
        self._runtime = runtime
        self._workspace = workspace
        self._environment_id = environment_id
        self._cancellation_event = cancellation_event
        self._desktop_input = desktop_input
        self._port = allocate_loopback_port()
        self._process: subprocess.Popen[bytes] | None = None
        self._log_handle = None
        self._connection: dict[str, Any] | None = None
        self._owner_fd: int | None = None
        self._audit_offset = 0
        self._runtime_failure: dict[str, Any] | None = None

    def _command(self, *, owner_fd: int | None = None) -> list[str]:
        runtime = self._runtime.runtime
        blender = self._runtime.blender
        width, height = blender.display_size
        command = [
            runtime.uv,
            "run",
            "--project",
            str(blender.project_dir.resolve()),
            "--python",
            str(runtime.python.resolve()),
            "--frozen",
            "--no-sync",
            "blender-driver",
            "run",
            "--workspace",
            str(self._workspace.resolve()),
            "--blender",
            str(blender.executable.resolve()),
            "--width",
            str(width),
            "--height",
            str(height),
            "--host",
            "127.0.0.1",
            "--port",
            str(self._port),
            "--environment-id",
            self._environment_id,
            "--state-dir",
            str((self._workspace / "orchestration/driver-state").resolve()),
            "--render-policy",
            blender.render_policy,
            "--code-error-recovery",
            blender.code_error_recovery,
            "--command-timeout-seconds",
            str(blender.command_timeout_seconds),
        ]
        if owner_fd is not None:
            command.extend(("--owner-fd", str(owner_fd)))
        if self._desktop_input is None:
            workflow = self._runtime.workflow
            stages = (workflow.producer, workflow.critique)
            needs_desktop = any(
                stage is not None and "blender_desktop" in stage.toolsets for stage in stages
            )
        else:
            needs_desktop = self._desktop_input
        if not needs_desktop:
            command.append("--no-desktop-input")
        return command

    def start(self) -> None:
        self._check_cancelled()
        if self._process is not None:
            raise RuntimeError("Driver process already started")
        log_path = self._workspace / "orchestration/driver-console.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        (self._workspace / "orchestration/driver-state").mkdir(parents=True, exist_ok=True)
        self._log_handle = log_path.open("ab")
        environment = os.environ.copy()
        environment["UV_PYTHON_DOWNLOADS"] = "never"
        owner_read_fd, owner_write_fd = os.pipe()
        try:
            self._process = subprocess.Popen(
                self._command(owner_fd=owner_read_fd),
                cwd=self._runtime.blender.project_dir,
                env=environment,
                stdout=self._log_handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                pass_fds=(owner_read_fd,),
            )
        except BaseException:
            os.close(owner_write_fd)
            self._close_log()
            raise
        finally:
            os.close(owner_read_fd)
        self._owner_fd = owner_write_fd
        try:
            self._connection = self._wait_ready()
        except BaseException:
            self._close_owner_fd()
            raise

    def binding(
        self,
        *,
        toolsets: list[str],
        restore_after_execution: bool,
    ) -> McpBinding | None:
        from blender_universe.providers.mcp import McpBinding

        capabilities = {
            "desktop" if name == "blender_desktop" else "blender"
            for name in toolsets
            if name in {"blender", "blender_desktop"}
        }
        if not capabilities:
            return None
        if self._connection is None:
            raise RuntimeError("Blender Environment is not ready")
        return McpBinding(
            name="blender",
            command=sys.executable,
            capability_toolsets=tuple(
                name
                for name in ("blender", "blender_desktop")
                if name in toolsets
            ),
            arguments=("-m", "blender_universe.providers.blender_mcp"),
            environment={
                "BLENDER_SERVICE_URL": str(self._connection["service_url"]),
                "BLENDER_MCP_CAPABILITIES": ",".join(sorted(capabilities)),
                "BLENDER_RESTORE_AFTER_EXECUTION": (
                    "1" if restore_after_execution else "0"
                ),
                "BLENDER_MCP_TIMEOUT_SECONDS": str(
                    self._runtime.blender.command_timeout_seconds
                ),
            },
            timeout_seconds=self._runtime.blender.command_timeout_seconds,
            connect_timeout_seconds=60,
        )

    def check_alive(self) -> None:
        """Check local process/audit state without an HTTP request or shared cancellation."""
        if self._process is None:
            raise BlenderEnvironmentFailed("Blender Driver process is not started")
        audit_path = self._workspace / "trace/audit.jsonl"
        try:
            with audit_path.open("rb") as stream:
                stream.seek(self._audit_offset)
                while True:
                    line = stream.readline()
                    if not line or not line.endswith(b"\n"):
                        # A writer may be in the middle of the next record. Re-read it next time.
                        break
                    record = json.loads(line)
                    self._audit_offset = stream.tell()
                    if record.get("environment_id") not in {None, self._environment_id}:
                        continue
                    if record.get("event") == "environment.failed" and (
                        self._runtime_failure is None or record.get("primary_failure") is True
                    ):
                        self._runtime_failure = record
        except FileNotFoundError:
            pass  # Process exit is still detectable before an audit file exists.
        code = self._process.poll()
        if self._runtime_failure is not None or code is not None:
            reason = (
                str(self._runtime_failure.get("error") or "Blender Environment failed")
                if self._runtime_failure is not None
                else "Blender Driver exited unexpectedly"
            )
            status = f"exit status {code}" if code is not None else "still running"
            raise BlenderEnvironmentFailed(
                f"{reason}; Driver {status}; evidence: {audit_path}, "
                f"{self._workspace / 'orchestration/driver-console.log'}, "
                f"{self._workspace / 'trace/process'}"
            )

    def capture_submission(self, *, trace_name: str = "submission.json") -> dict[str, Any]:
        self.check_alive()
        if self._connection is None:
            raise RuntimeError("Driver connection is unavailable")
        producer = self._runtime.workflow.producer
        # A sequence can take longer than one Blender command. Use the existing
        # Producer invocation bound for this asynchronous handoff as well.
        deadline = time.monotonic() + max(
            producer.initial.timeout_seconds, producer.repair.timeout_seconds
        )
        try:
            # Loaded scenes can take time to evaluate before inspection responds.
            with httpx.Client(trust_env=False, timeout=300) as client:
                while True:
                    self._check_cancelled()
                    self.check_alive()
                    response = client.get(f"{self._connection['service_url']}/scene")
                    # Producer tools may return while an animation job is still
                    # rendering. This one explicit conflict is a handoff barrier,
                    # not a failed submission or permission to cancel the render.
                    if response.status_code == 409:
                        try:
                            conflict = response.json()
                        except ValueError:
                            conflict = None
                        reason = conflict.get("error") if isinstance(conflict, dict) else None
                        if isinstance(reason, str) and reason.startswith(
                            "cannot call get_scene_info while animation render job "
                        ) and reason.endswith(" is active; use render_animation status or cancel"):
                            remaining = deadline - time.monotonic()
                            if remaining <= 0:
                                raise TimeoutError(
                                    "Submission capture timed out waiting for animation render"
                                )
                            time.sleep(min(1.0, remaining))
                            continue
                    response.raise_for_status()
                    break
        except httpx.HTTPError:
            self.check_alive()  # Prefer a concurrent local crash over secondary connection failure.
            raise
        document = response.json()
        if not isinstance(document, dict):
            raise ValueError("Blender service scene response must be an object")
        atomic_write_json(self._workspace / "trace" / trace_name, document)
        return document

    def save_submission(self, document_path: Path) -> None:
        """Save the live Producer scene before its environment is stopped."""
        self._execute_submission_script("save", document_path)
        if not document_path.is_file() or document_path.stat().st_size == 0:
            raise RuntimeError(f"Blender did not save a nonempty submission: {document_path}")

    def load_submission(self, document_path: Path) -> None:
        """Open the selected submission in a fresh evaluation environment."""
        document_path = document_path.resolve(strict=True)
        self._execute_submission_script("load", document_path)

    def _execute_submission_script(self, action: str, document_path: Path) -> None:
        self._check_cancelled()
        self.check_alive()
        if self._connection is None:
            raise RuntimeError("Driver connection is unavailable")
        document_path = document_path.resolve()
        relative_path = document_path.relative_to(self._workspace.resolve())
        if action == "save":
            operation = (
                "bpy.ops.wm.save_as_mainfile("
                f"filepath={str(document_path)!r}, check_existing=False, "
                "relative_remap=True, copy=True)"
            )
        elif action == "load":
            # Evaluate scene data without restoring the author's editor layout or
            # viewport previews, which can block subsequent Driver requests.
            operation = (
                "bpy.ops.wm.open_mainfile("
                f"filepath={str(document_path)!r}, load_ui=False, use_scripts=False)"
            )
        else:
            raise ValueError(f"unsupported submission action: {action}")
        # Driver restoration preserves resource targets independently of checkpoints;
        # ordinary Blender save/remap is sufficient here, without a filepath sweep.
        script = "import bpy\n"
        script += (
            f"result = {operation}\n"
            "if 'FINISHED' not in result:\n"
            "    raise RuntimeError(f'Submission operation did not finish: {result}')\n"
        )
        if action == "load":
            # The saved document can contain valid ../ resource paths. Resolve them
            # in this new document before Driver establishes its recovery mirrors.
            script += "bpy.ops.file.make_paths_absolute()\n"
        try:
            with httpx.Client(
                trust_env=False, timeout=self._runtime.blender.command_timeout_seconds
            ) as client:
                response = client.post(
                    f"{self._connection['service_url']}/execute", json={"code": script}
                )
            response.raise_for_status()
        except httpx.HTTPError:
            self.check_alive()
            raise
        document = response.json()
        atomic_write_json(
            self._workspace / f"trace/submission-{action}.json",
            {"source": str(relative_path), "response": document},
        )
        if not isinstance(document, dict) or document.get("executed") is not True:
            raise RuntimeError(f"Blender submission {action} failed: {document}")

    def _stop(self, reason: str) -> dict[str, Any] | None:
        if self._connection is None:
            return None
        try:
            with httpx.Client(trust_env=False, timeout=30) as client:
                response = client.post(
                    f"{self._connection['service_url']}/stop", json={"reason": reason}
                )
            response.raise_for_status()
        except httpx.HTTPError:
            self.check_alive()
            raise
        document = response.json()
        return document if isinstance(document, dict) else None

    def finish(self, reason: str) -> None:
        try:
            self._stop(reason)
            self._wait_stopped()
        finally:
            self._close_owner_fd()

    def _wait_stopped(self) -> None:
        if self._process is None:
            return
        try:
            code = self._process.wait(timeout=SHUTDOWN_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired as error:
            raise TimeoutError("Blender Driver did not exit after lifecycle completion") from error
        finally:
            self._close_log()
        if code != 0:
            self.check_alive()

    def cleanup(self, reason: str = "controller_failed") -> None:
        try:
            self._cleanup_process(reason)
        finally:
            self._close_owner_fd()
            self._close_log()

    def _cleanup_process(self, reason: str) -> None:
        process = self._process
        if process is None:
            return
        if process.poll() is None:
            try:
                self._stop(reason)
            except Exception as error:
                print(f"Blender Driver stop request failed: {error}", file=sys.stderr)
            try:
                process.wait(timeout=SHUTDOWN_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                    process.wait(timeout=5)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait(timeout=5)

    def _wait_ready(self) -> dict[str, Any]:
        assert self._process is not None
        manifest_path = self._workspace / "trace/connection.json"
        deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
        last_error = "connection manifest unavailable"
        while time.monotonic() < deadline:
            self._check_cancelled()
            code = self._process.poll()
            if code is not None:
                self._close_log()
                raise RuntimeError(f"Blender Driver exited before readiness with status {code}")
            try:
                document = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                last_error = str(error)
                time.sleep(0.1)
                continue
            self._validate_connection(document)
            try:
                with httpx.Client(trust_env=False, timeout=2) as client:
                    response = client.get(f"{str(document['service_url']).rstrip('/')}/health")
                response.raise_for_status()
                health = response.json()
                if health.get("environment_id") != self._environment_id:
                    raise ValueError("health Environment identity mismatch")
                if health.get("state") != "running":
                    raise ValueError(f"health state is {health.get('state')!r}, expected running")
                return document
            except (ValueError, httpx.HTTPError) as error:
                last_error = str(error)
                time.sleep(0.1)
        raise TimeoutError(
            f"Blender Driver readiness timed out after "
            f"{STARTUP_TIMEOUT_SECONDS}s: {last_error}"
        )

    def _check_cancelled(self) -> None:
        if self._cancellation_event is not None and self._cancellation_event.is_set():
            raise KeyboardInterrupt("batch cancelled")

    @staticmethod
    def _validate_connection(document: object) -> None:
        if not isinstance(document, dict):
            raise ValueError("connection manifest must be an object")
        connection = cast(dict[str, Any], document)
        if connection.get("schema") != "blender-driver-connection/v2":
            raise ValueError("connection manifest has unsupported schema")
        missing = [key for key in REQUIRED_CONNECTION_FIELDS if not connection.get(key)]
        if missing:
            raise ValueError(f"connection manifest lacks required fields: {', '.join(missing)}")

    def _close_log(self) -> None:
        if self._log_handle is not None:
            self._log_handle.close()
            self._log_handle = None

    def _close_owner_fd(self) -> None:
        if self._owner_fd is not None:
            os.close(self._owner_fd)
            self._owner_fd = None
