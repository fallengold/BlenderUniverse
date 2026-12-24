from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from .auth import AuthError, AuthStore
from .client import BlendkitClient, BlendkitClientError
from .preview import PreviewError
from .service import BlendkitService, BlendkitServiceError
from .storage import AssetStorage, StorageError


def create_service() -> BlendkitService:
    root = os.environ.get("BLENDKIT_DOWNLOAD_ROOT")
    if not root:
        raise RuntimeError("BLENDKIT_DOWNLOAD_ROOT is required")
    client = BlendkitClient(
        os.environ.get("BLENDKIT_CLIENT_URL", "http://127.0.0.1:62485"),
        target_blender_version=os.environ.get("BLENDKIT_TARGET_BLENDER_VERSION", "5.2.0"),
        temp_dir=Path(root) / ".search",
        auth_store=AuthStore.from_environment(),
    )
    return BlendkitService(client, AssetStorage(Path(root)))


def create_app(service: BlendkitService | None = None) -> Starlette:
    instance = service or create_service()

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        await instance.start()
        try:
            yield
        finally:
            await instance.close()

    async def health(_: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    async def search(request: Request) -> JSONResponse:
        try:
            body = await request.json()
            return JSONResponse(
                await instance.search(str(body.get("query", "")), body.get("limit", 5))
            )
        except Exception as error:
            return _error(error)

    async def preview(request: Request) -> Response:
        try:
            body = await request.json()
            metadata, data = await instance.preview(
                str(body.get("candidate_ref", "")), str(body.get("kind", "full"))
            )
            return Response(data, media_type=metadata["mime_type"])
        except Exception as error:
            return _error(error)

    async def install(request: Request) -> JSONResponse:
        try:
            body = await request.json()
            return JSONResponse(
                await instance.install(
                    str(body.get("operation", "")),
                    candidate_ref=body.get("candidate_ref"),
                    output_name=body.get("output_name"),
                    task_id=body.get("task_id"),
                )
            )
        except Exception as error:
            return _error(error)

    return Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Route("/search", search, methods=["POST"]),
            Route("/preview", preview, methods=["POST"]),
            Route("/install", install, methods=["POST"]),
        ],
        lifespan=lifespan,
    )


def _error(error: Exception) -> JSONResponse:
    if isinstance(
        error,
        (AuthError, BlendkitClientError, BlendkitServiceError, PreviewError, StorageError),
    ):
        return JSONResponse({"code": error.code, "message": str(error)}, status_code=400)
    raise error


def main() -> None:
    host = os.environ.get("BLENDKIT_SERVICE_HOST", "127.0.0.1")
    port = int(os.environ.get("BLENDKIT_SERVICE_PORT", "62486"))
    uvicorn.run(create_app(), host=host, port=port, access_log=False)


if __name__ == "__main__":
    main()
