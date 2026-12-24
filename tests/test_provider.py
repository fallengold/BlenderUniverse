from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from blender_universe.contracts.models import load_runtime_config
from blender_universe.providers.blender_environment import BlenderEnvironment
from blender_universe.providers.mcp import (
    build_mcp_bindings,
    preflight_mcp_providers,
)


class FakeDriverProcess:
    def __init__(self, *, returncode: int = 0) -> None:
        self.pid = 12345
        self.returncode = returncode

    def poll(self) -> int | None:
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        return self.returncode


def assert_fd_closed(fd: int) -> None:
    with pytest.raises(OSError):
        os.fstat(fd)


def test_provider_command_uses_locked_uv_child_without_docker(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=tmp_path,
        environment_id="env",
    )
    command = environment._command()

    assert command[:2] == [runtime.runtime.uv, "run"]
    assert "--frozen" in command
    assert "--no-sync" in command
    assert "--display" not in command
    assert int(command[command.index("--port") + 1]) > 0
    assert "docker" not in command
    assert command[command.index("--code-error-recovery") + 1] == "document"
    assert command[command.index("--command-timeout-seconds") + 1] == "900"
    assert "--no-desktop-input" not in command


@pytest.mark.parametrize("desktop_role", [None, "producer", "artifact_evaluation"])
def test_provider_selects_desktop_input_for_workflow(
    runtime_config_path: Path,
    tmp_path: Path,
    desktop_role: str | None,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    for stage in document["workflow"].values():
        if stage is not None:
            stage["toolsets"] = [
                toolset for toolset in stage["toolsets"] if toolset != "blender_desktop"
            ]
    if desktop_role == "producer":
        document["workflow"]["producer"]["toolsets"].append("blender_desktop")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=tmp_path,
        environment_id="env",
        desktop_input=True if desktop_role == "artifact_evaluation" else None,
    )

    assert ("--no-desktop-input" in environment._command()) is (desktop_role is None)


def test_provider_passes_owner_pipe_to_harness(
    runtime_config_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=tmp_path,
        environment_id="env",
    )
    process = FakeDriverProcess()
    invocation: dict[str, Any] = {}

    def fake_popen(command: list[str], **kwargs: Any) -> FakeDriverProcess:
        invocation["command"] = command
        invocation.update(kwargs)
        return process

    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    monkeypatch.setattr(environment, "_wait_ready", lambda: {"service_url": "test"})

    environment.start()

    command = invocation["command"]
    owner_read_fd = int(command[command.index("--owner-fd") + 1])
    assert invocation["pass_fds"] == (owner_read_fd,)
    assert_fd_closed(owner_read_fd)
    assert environment._owner_fd is not None
    os.fstat(environment._owner_fd)

    owner_write_fd = environment._owner_fd
    monkeypatch.setattr(environment, "_stop", lambda reason: None)
    environment.finish("complete")
    assert owner_write_fd is not None
    assert_fd_closed(owner_write_fd)
    assert environment._owner_fd is None


def test_provider_cleanup_closes_owner_pipe(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=tmp_path,
        environment_id="env",
    )
    owner_read_fd, owner_write_fd = os.pipe()
    os.close(owner_read_fd)
    environment._owner_fd = owner_write_fd
    environment._process = FakeDriverProcess()  # type: ignore[assignment]

    environment.cleanup()

    assert_fd_closed(owner_write_fd)
    assert environment._owner_fd is None


def test_provider_closes_owner_pipe_when_spawn_fails(
    runtime_config_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=tmp_path,
        environment_id="env",
    )
    passed_fds: tuple[int, ...] = ()

    def fail_popen(command: list[str], **kwargs: Any) -> FakeDriverProcess:
        nonlocal passed_fds
        passed_fds = kwargs["pass_fds"]
        raise OSError("spawn failed")

    monkeypatch.setattr(subprocess, "Popen", fail_popen)

    with pytest.raises(OSError, match="spawn failed"):
        environment.start()

    assert len(passed_fds) == 1
    assert_fd_closed(passed_fds[0])
    assert environment._owner_fd is None


def test_provider_closes_owner_pipe_when_readiness_fails(
    runtime_config_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=tmp_path,
        environment_id="env",
    )
    invocation: dict[str, Any] = {}

    def fake_popen(command: list[str], **kwargs: Any) -> FakeDriverProcess:
        invocation["command"] = command
        invocation.update(kwargs)
        return FakeDriverProcess()

    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    monkeypatch.setattr(
        environment,
        "_wait_ready",
        lambda: (_ for _ in ()).throw(TimeoutError("not ready")),
    )

    with pytest.raises(TimeoutError, match="not ready"):
        environment.start()

    command = invocation["command"]
    owner_read_fd = int(command[command.index("--owner-fd") + 1])
    assert_fd_closed(owner_read_fd)
    assert environment._owner_fd is None


def test_connection_manifest_only_requires_service_url() -> None:
    BlenderEnvironment._validate_connection(
        {
            "schema": "blender-driver-connection/v2",
            "service_url": "http://127.0.0.1:1",
        }
    )


def test_provider_builds_selected_mcp_bindings_from_public_stage_config(
    runtime_config_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    client = tmp_path / "bk_client"
    auth = tmp_path / "auth.env"
    client.write_text("fixture", encoding="utf-8")
    auth.write_text("secret", encoding="utf-8")
    document["blendkit"] = {
        "client_binary": str(client),
        "download_root": str(tmp_path / "downloads"),
        "auth_file": str(auth),
        "state_dir": str(tmp_path / "state"),
        "proxy_url_env": "TEST_BLENDKIT_PROXY",
    }
    document["workflow"]["producer"]["toolsets"].append("blendkit-assets")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    monkeypatch.setenv("TEST_BLENDKIT_PROXY", "http://proxy.example")
    runtime = load_runtime_config(runtime_config_path)
    stage = runtime.workflow.producer
    environment = BlenderEnvironment(runtime=runtime, workspace=tmp_path, environment_id="env")
    environment._connection = {"service_url": "http://127.0.0.1:1"}

    bindings = build_mcp_bindings(
        toolsets=stage.toolsets,
        runtime=runtime,
        blender_environment=environment,
    )

    assert [binding.name for binding in bindings] == [
        "blender",
        "blendkit-assets",
    ]
    assert Path(bindings[0].command).resolve() == Path(sys.executable).resolve()
    assert bindings[0].environment == {
        "BLENDER_SERVICE_URL": "http://127.0.0.1:1",
        "BLENDER_MCP_CAPABILITIES": "blender,desktop",
        "BLENDER_RESTORE_AFTER_EXECUTION": "0",
        "BLENDER_MCP_TIMEOUT_SECONDS": "900",
    }
    assert Path(bindings[1].command).resolve() == Path(sys.executable).resolve()
    assert runtime.blendkit is not None
    assert json.loads(bindings[1].environment["BLENDKIT_STACK_COMMAND"]) == [
        sys.executable,
        "-m",
        "blender_universe.blendkit.stack",
    ]
    assert bindings[1].environment["https_proxy"] == "http://proxy.example"
    assert os.fspath(runtime.blendkit.client_binary) in bindings[1].environment.values()


def test_blender_binding_can_default_code_execution_to_restore(
    runtime_config_path: Path,
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=runtime.runtime.run_root,
        environment_id="env",
    )
    environment._connection = {"service_url": "http://127.0.0.1:1"}
    binding = build_mcp_bindings(
        toolsets=["blender"],
        runtime=runtime,
        blender_environment=environment,
        restore_after_execution=True,
    )[0]

    assert binding.environment["BLENDER_RESTORE_AFTER_EXECUTION"] == "1"


@pytest.mark.parametrize(
    ("toolsets", "capabilities"),
    [
        (["blender"], "blender"),
        (["blender_desktop"], "desktop"),
        (["blender", "blender_desktop"], "blender,desktop"),
    ],
)
def test_blender_capability_toolsets_share_one_server(
    runtime_config_path: Path,
    tmp_path: Path,
    toolsets: list[str],
    capabilities: str,
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    environment = BlenderEnvironment(runtime=runtime, workspace=tmp_path, environment_id="env")
    environment._connection = {"service_url": "http://127.0.0.1:1"}

    bindings = build_mcp_bindings(
        toolsets=toolsets,
        runtime=runtime,
        blender_environment=environment,
    )

    assert [binding.name for binding in bindings] == ["blender"]
    assert bindings[0].environment["BLENDER_MCP_CAPABILITIES"] == capabilities


def test_unselected_blendkit_does_not_run_provider_preflight(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["blendkit"] = {
        "client_binary": str(tmp_path / "missing-client"),
        "download_root": str(tmp_path / "downloads"),
        "auth_file": str(tmp_path / "missing-auth"),
        "state_dir": str(tmp_path / "state"),
    }
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)

    preflight_mcp_providers(set(), runtime)

    assert not (tmp_path / "downloads").exists()
    assert not (tmp_path / "state").exists()
