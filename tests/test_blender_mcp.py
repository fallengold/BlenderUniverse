from __future__ import annotations

import asyncio
import base64
import io
import json

import httpx
import pytest
from mcp.server.fastmcp.exceptions import ToolError
from PIL import Image

from blender_universe.providers import blender_mcp
from blender_universe.providers.blender_mcp import (
    _capabilities,
    _restore_default,
    create_server,
)

BLENDER_TOOLS = [
    "execute_blender_code",
    "get_scene_info",
    "render",
    "render_animation",
    "probe",
    "capture_screenshot",
]
DESKTOP_TOOLS = [
    "observe_blender_desktop",
    "act_on_blender_desktop",
    "get_blender_desktop_capabilities",
]


def _tool_names() -> list[str]:
    return [tool.name for tool in asyncio.run(create_server().list_tools())]


def test_blender_capability_registers_blender_tools(monkeypatch) -> None:
    monkeypatch.setenv("BLENDER_MCP_CAPABILITIES", "blender")
    server = create_server()

    assert server.name == "blender"
    assert [tool.name for tool in asyncio.run(server.list_tools())] == BLENDER_TOOLS


def test_desktop_capability_registers_desktop_tools(monkeypatch) -> None:
    monkeypatch.setenv("BLENDER_MCP_CAPABILITIES", "desktop")
    assert _tool_names() == DESKTOP_TOOLS


def test_combined_capabilities_register_one_tool_surface(monkeypatch) -> None:
    monkeypatch.setenv("BLENDER_MCP_CAPABILITIES", "blender, desktop")
    tools = asyncio.run(create_server().list_tools())

    assert [tool.name for tool in tools] == BLENDER_TOOLS + DESKTOP_TOOLS
    execute_schema = tools[0].inputSchema["properties"]
    assert "restore_after_execution" in execute_schema
    assert "mutates_scene" not in execute_schema


def test_capabilities_reject_missing_or_unsupported_values(monkeypatch) -> None:
    monkeypatch.delenv("BLENDER_MCP_CAPABILITIES", raising=False)
    with pytest.raises(RuntimeError, match="BLENDER_MCP_CAPABILITIES is required"):
        _capabilities()

    monkeypatch.setenv("BLENDER_MCP_CAPABILITIES", "desktop,unknown")
    with pytest.raises(RuntimeError, match="unsupported BLENDER_MCP_CAPABILITIES: unknown"):
        _capabilities()


def test_execution_restore_default_comes_from_provider_binding(monkeypatch) -> None:
    monkeypatch.setenv("BLENDER_RESTORE_AFTER_EXECUTION", "1")
    assert _restore_default() is True
    monkeypatch.setenv("BLENDER_RESTORE_AFTER_EXECUTION", "0")
    assert _restore_default() is False


@pytest.mark.parametrize("format", [None, "jpeg"])
def test_render_format_reaches_service_and_mcp_image(monkeypatch, format) -> None:
    monkeypatch.setenv("BLENDER_MCP_CAPABILITIES", "blender")
    monkeypatch.setenv("BLENDER_SERVICE_URL", "http://harness.test")
    expected_format = format or "png"
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        image = io.BytesIO()
        Image.new("RGB", (16, 16), "blue").save(image, format=expected_format.upper())
        return httpx.Response(
            200,
            content=image.getvalue(),
            headers={
                "content-type": f"image/{expected_format}",
                "X-Blender-Metadata": '{"artifact_path":"trace/render-image"}',
            },
        )

    client = httpx.AsyncClient
    monkeypatch.setattr(
        blender_mcp.httpx,
        "AsyncClient",
        lambda **kwargs: client(**kwargs, transport=httpx.MockTransport(respond)),
    )
    arguments = {"camera_id": "Camera"}
    if format is not None:
        arguments["format"] = format
    result = asyncio.run(create_server().call_tool("render", arguments))

    assert requests == [{
        "camera_id": "Camera", "mode": "engine", "destroy_after_preview": False,
        "format": expected_format,
    }]
    image = next(block for block in result if block.type == "image")
    assert image.mimeType == f"image/{expected_format}"
    with Image.open(io.BytesIO(base64.b64decode(image.data))) as decoded:
        assert decoded.format == expected_format.upper()
        assert decoded.size == (16, 16)


def test_render_rejects_unsupported_format(monkeypatch) -> None:
    monkeypatch.setenv("BLENDER_MCP_CAPABILITIES", "blender")
    with pytest.raises(ToolError, match="png.*jpeg"):
        asyncio.run(create_server().call_tool("render", {"camera_id": "Camera", "format": "gif"}))
