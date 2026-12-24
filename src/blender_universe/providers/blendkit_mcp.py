from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from contextlib import asynccontextmanager
from typing import Annotated, Any, AsyncIterator, Literal

import httpx
from mcp.server.fastmcp import FastMCP, Image
from mcp.server.fastmcp.exceptions import ToolError
from pydantic import Field


def _service_url() -> str:
    value = os.environ.get("BLENDKIT_SERVICE_URL", "").strip().rstrip("/")
    if not value:
        raise RuntimeError("BLENDKIT_SERVICE_URL is required")
    return value


async def _request(method: str, path: str, *, body: dict[str, Any]) -> httpx.Response:
    async with httpx.AsyncClient(timeout=900, trust_env=False) as client:
        response = await client.request(method, f"{_service_url()}/{path}", json=body)
    if response.is_error:
        try:
            detail = response.json()
        except ValueError:
            detail = {"message": response.text.strip() or "empty response"}
        raise ToolError(json.dumps(detail, ensure_ascii=True, separators=(",", ":")))
    return response


def _json(response: httpx.Response) -> dict[str, Any]:
    document = response.json()
    if not isinstance(document, dict):
        raise ToolError("Blendkit service response was not an object")
    return document


def create_server() -> FastMCP:
    @asynccontextmanager
    async def lifespan(_: FastMCP) -> AsyncIterator[None]:
        command = json.loads(os.environ["BLENDKIT_STACK_COMMAND"])
        process = subprocess.Popen(command, env=os.environ.copy(), start_new_session=True)
        try:
            _wait_ready(process)
            yield
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=5)

    server = FastMCP(
        "Blendkit Asset Retrieval",
        instructions="Search, preview, and install Blendkit model assets.",
        lifespan=lifespan,
    )

    @server.tool()
    async def search_blendkit_assets(
        query: Annotated[str, Field(min_length=1, max_length=200)],
        limit: Annotated[int, Field(ge=1, le=10)] = 5,
    ) -> dict[str, Any]:
        """Search downloadable Blendkit model assets with an original blend variant."""
        return _json(await _request("POST", "search", body={"query": query, "limit": limit}))

    @server.tool(structured_output=False)
    async def preview_blendkit_asset(
        candidate_ref: str,
        kind: Literal["small", "full", "photo_full", "wire_full"] = "full",
    ) -> list[Any]:
        """Return one Blendkit catalog preview image."""
        response = await _request(
            "POST", "preview", body={"candidate_ref": candidate_ref, "kind": kind}
        )
        return [Image(data=response.content, format="jpeg")]

    @server.tool()
    async def install_blendkit_asset(
        operation: Literal["start", "status", "cancel"],
        candidate_ref: str | None = None,
        output_name: Annotated[
            str | None,
            Field(
                default=None,
                min_length=1,
                max_length=80,
                pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$",
            ),
        ] = None,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        """Start, inspect, or cancel a Blendkit model installation."""
        return _json(
            await _request(
                "POST",
                "install",
                body={
                    "operation": operation,
                    "candidate_ref": candidate_ref,
                    "output_name": output_name,
                    "task_id": task_id,
                },
            )
        )

    return server


def _wait_ready(process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Blendkit service exited with status {process.returncode}")
        try:
            response = httpx.get(f"{_service_url()}/health", timeout=0.5, trust_env=False)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise RuntimeError("Blendkit service did not become ready")


def main() -> None:
    _service_url()
    create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
