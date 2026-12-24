from __future__ import annotations

import json
import os
import uuid
from typing import Annotated, Any, Literal

import httpx
from mcp.server.fastmcp import FastMCP, Image
from mcp.server.fastmcp.exceptions import ToolError
from pydantic import Field

CAPABILITIES = frozenset({"blender", "desktop"})


def _service_url() -> str:
    url = os.environ.get("BLENDER_SERVICE_URL", "").strip().rstrip("/")
    if not url:
        raise RuntimeError("BLENDER_SERVICE_URL is required")
    return url


def _capabilities() -> frozenset[str]:
    raw = os.environ.get("BLENDER_MCP_CAPABILITIES", "")
    capabilities = frozenset(value.strip() for value in raw.split(",") if value.strip())
    if not capabilities:
        raise RuntimeError("BLENDER_MCP_CAPABILITIES is required")
    unsupported = capabilities - CAPABILITIES
    if unsupported:
        names = ", ".join(sorted(unsupported))
        raise RuntimeError(f"unsupported BLENDER_MCP_CAPABILITIES: {names}")
    return capabilities


def _restore_default() -> bool:
    return os.environ.get("BLENDER_RESTORE_AFTER_EXECUTION") == "1"


def _request_timeout() -> float:
    return float(os.environ.get("BLENDER_MCP_TIMEOUT_SECONDS", "900"))


async def _request(
    method: str, path: str, *, body: dict[str, Any] | None = None
) -> httpx.Response:
    headers = {"X-Request-ID": f"blender_mcp_{uuid.uuid4().hex}"}
    async with httpx.AsyncClient(
        headers=headers, timeout=_request_timeout(), trust_env=False
    ) as client:
        response = await client.request(method, f"{_service_url()}/{path}", json=body)
    if response.is_error:
        try:
            detail = json.dumps(response.json(), ensure_ascii=True, separators=(",", ":"))
        except ValueError:
            detail = response.text.strip() or "empty response"
        raise ToolError(f"Blender service returned HTTP {response.status_code}: {detail}")
    return response


def _json(response: httpx.Response) -> dict[str, Any]:
    document = response.json()
    if not isinstance(document, dict):
        raise ToolError("Blender service response was not an object")
    return document


def _image(response: httpx.Response, metadata: dict[str, Any]) -> list[Any]:
    return [
        json.dumps(metadata, ensure_ascii=True, separators=(",", ":")),
        Image(
            data=response.content,
            format=response.headers["content-type"].partition(";")[0].removeprefix("image/"),
        ),
    ]


def create_server() -> FastMCP:
    capabilities = _capabilities()
    server = FastMCP("blender", instructions="Blender environment tools.")

    if "blender" in capabilities:

        @server.tool()
        async def execute_blender_code(
            code: str | None = None,
            file_path: str | None = None,
            restore_after_execution: bool | None = None,
            namespace_id: Annotated[
                str,
                Field(
                    min_length=1,
                    max_length=64,
                    pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$",
                ),
            ]
            | None = None,
        ) -> dict[str, Any]:
            """Execute Blender Python from inline code or a Workspace file."""
            return _json(
                await _request(
                    "POST",
                    "execute",
                    body={
                        "code": code,
                        "file_path": file_path,
                        "restore_after_execution": (
                            _restore_default()
                            if restore_after_execution is None
                            else restore_after_execution
                        ),
                        "namespace_id": namespace_id,
                    },
                )
            )

        @server.tool()
        async def get_scene_info() -> dict[str, Any]:
            """Return concise structured information about the current Blender scene."""
            return _json(await _request("GET", "scene"))

        @server.tool(structured_output=False)
        async def render(
            camera_id: str,
            mode: Literal["engine", "viewport"] = "engine",
            destroy_after_preview: bool = False,
            format: Literal["png", "jpeg"] = "png",
        ) -> list[Any]:
            """Render through a named camera and return the resulting image."""
            response = await _request(
                "POST",
                "render",
                body={
                    "camera_id": camera_id,
                    "mode": mode,
                    "destroy_after_preview": destroy_after_preview,
                    "format": format,
                },
            )
            metadata = json.loads(response.headers.get("X-Blender-Metadata", "{}"))
            return _image(response, metadata)

        @server.tool()
        async def render_animation(
            operation: Literal["start", "status", "cancel"],
            camera_id: str | None = None,
            start_frame: int | None = None,
            end_frame: int | None = None,
            mode: Literal["engine", "viewport"] = "engine",
            job_id: str | None = None,
        ) -> dict[str, Any]:
            """Start, inspect, or cancel one background frame-sequence render."""
            return _json(
                await _request(
                    "POST",
                    "render-animation",
                    body={
                        "operation": operation,
                        "camera_id": camera_id,
                        "start_frame": start_frame,
                        "end_frame": end_frame,
                        "mode": mode,
                        "job_id": job_id,
                    },
                )
            )

        @server.tool()
        async def probe(render_id: str, x: float, y: float) -> dict[str, Any]:
            """Ray-cast through normalized top-left coordinates of an earlier render."""
            return _json(
                await _request(
                    "POST", "probe", body={"render_id": render_id, "x": x, "y": y}
                )
            )

        @server.tool(structured_output=False)
        async def capture_screenshot(max_size: int = 1600) -> list[Any]:
            """Capture the complete Blender application window for UI diagnosis."""
            response = await _request("GET", f"application-screenshot?max_size={max_size}")
            metadata = json.loads(response.headers.get("X-Blender-Metadata", "{}"))
            return _image(response, metadata)

    if "desktop" in capabilities:

        @server.tool(structured_output=False)
        async def observe_blender_desktop() -> list[Any]:
            """Return the Blender window and its exact top-left coordinate frame."""
            response = await _request("GET", "desktop/screenshot")
            metadata = {
                "schema": "blender-driver-desktop-observation/v1",
                "width": int(response.headers["X-Frame-Width"]),
                "height": int(response.headers["X-Frame-Height"]),
                "scale": int(response.headers["X-Frame-Scale"]),
                "coordinate_origin": response.headers["X-Coordinate-Origin"],
                "window_id": response.headers["X-Window-Id"],
                "bytes": len(response.content),
            }
            return _image(response, metadata)

        @server.tool()
        async def act_on_blender_desktop(actions: list[dict[str, Any]]) -> dict[str, Any]:
            """Apply one bounded serial action batch to the latest observed frame."""
            return _json(
                await _request("POST", "desktop/action", body={"actions": actions})
            )

        @server.tool()
        async def get_blender_desktop_capabilities() -> dict[str, Any]:
            """Return the authoritative Desktop endpoints and action schema."""
            return _json(await _request("GET", "desktop/capabilities"))

    return server


def main() -> None:
    _service_url()
    create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
