"""Selected stdio bindings must be connected and allowed by native OpenClaw."""

import json
from pathlib import Path

import pytest

from blender_universe.contracts.models import load_runtime_config
from blender_universe.providers.mcp import McpBinding
from blender_universe.runners.openclaw import OpenClawRunner


@pytest.mark.parametrize("with_binding", [False, True])
def test_openclaw_mcp_config_preserves_transport_and_tool_access(
    runtime_config_path, tmp_path, with_binding,
):
    runtime = load_runtime_config(runtime_config_path)
    runner = OpenClawRunner(runtime, Path(__file__).resolve().parents[1] / "src")
    binding = McpBinding(
        name="blender", command="/python with spaces/python",
        arguments=("-m", "blender_universe.providers.blender_mcp"),
        environment={"BLENDER_SERVICE_URL": "http://127.0.0.1:12345"},
        timeout_seconds=300, connect_timeout_seconds=60,
    )
    home = tmp_path / "home"
    runner.prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="Inspect Blender.",
        toolsets=["blender"], mcp_bindings=[binding] if with_binding else [],
    )
    config = json.loads((home / ".openclaw/openclaw.json").read_text())
    if not with_binding:
        assert "mcp" not in config
        assert config["tools"]["allow"] == ["group:fs", "group:runtime", "view_image", "ls"]
        return
    server = config["mcp"]["servers"]["blender"]
    assert server == {
        "transport": "stdio", "command": binding.command,
        "args": list(binding.arguments), "env": binding.environment,
        "connectionTimeoutMs": 60000, "requestTimeoutMs": 300000,
    }
    assert "blender__*" in config["tools"]["allow"]
    assert config["tools"]["toolSearch"] is False
