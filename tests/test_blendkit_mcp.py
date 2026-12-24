from __future__ import annotations

import asyncio

from blender_universe.providers.blendkit_mcp import create_server


def test_blendkit_mcp_owns_the_agent_tool_surface() -> None:
    tools = asyncio.run(create_server().list_tools())

    assert [tool.name for tool in tools] == [
        "search_blendkit_assets",
        "preview_blendkit_asset",
        "install_blendkit_asset",
    ]
