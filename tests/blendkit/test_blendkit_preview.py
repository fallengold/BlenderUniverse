from __future__ import annotations

import io
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from PIL import Image

from blender_universe.blendkit.metadata import build_selection_snapshot
from blender_universe.blendkit.models import AssetCandidate
from blender_universe.blendkit.preview import PreviewError, PreviewFetcher


def image_bytes(format_name: str = "WEBP", size: tuple[int, int] = (640, 480)) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size, (24, 96, 160)).save(output, format=format_name)
    return output.getvalue()


def candidate(url: str = "https://public.blenderkit.com/preview.webp") -> AssetCandidate:
    raw = {
        "assetBaseId": "base",
        "id": "version",
        "versionNumber": 1,
        "assetType": "model",
        "displayName": "Chair",
        "license": "cc_zero",
        "isFree": True,
        "canDownload": True,
        "webpGeneratedTimestamp": 1,
        "thumbnailSmallUrlWebp": url.replace("preview", "small-preview"),
        "thumbnailMiddleUrlWebp": url,
        "files": [
            {
                "fileType": "blend",
                "downloadUrl": "https://www.blendkit.com/api/v1/downloads/1/",
                "fileUploadSize": 10,
            }
        ],
    }
    snapshot = build_selection_snapshot(raw)
    return AssetCandidate(
        reference="bkcand_preview",
        selection_snapshot=snapshot,
        created_at=datetime.now(UTC),
        raw=raw,
    )


@pytest.mark.asyncio
async def test_preview_fetches_decodes_normalizes_and_caches(tmp_path: Path) -> None:
    requests = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        return httpx.Response(
            200,
            content=image_bytes(),
            headers={"content-type": "image/webp"},
        )

    fetcher = PreviewFetcher(
        tmp_path / ".previews",
        transport=httpx.MockTransport(handler),
    )
    try:
        first = await fetcher.fetch(candidate())
        second = await fetcher.fetch(candidate())
    finally:
        await fetcher.close()

    assert requests == 1
    assert first.normalized_mime_type == "image/jpeg"
    assert first.path.read_bytes().startswith(b"\xff\xd8")
    assert first.path == second.path
    assert first.normalized_bytes == second.normalized_bytes
    assert first.width == 640
    assert first.height == 480
    assert "preview.webp" not in first.public().values()


@pytest.mark.asyncio
async def test_preview_rejects_non_provider_host_before_request(tmp_path: Path) -> None:
    requests = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        return httpx.Response(200, content=image_bytes(), headers={"content-type": "image/webp"})

    fetcher = PreviewFetcher(
        tmp_path / ".previews",
        transport=httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(PreviewError) as exc:
            await fetcher.fetch(candidate("https://example.com/preview.webp"))
    finally:
        await fetcher.close()

    assert exc.value.code == "preview_rejected_host"
    assert requests == 0


@pytest.mark.asyncio
async def test_preview_rejects_mime_mismatch_and_malformed_image(tmp_path: Path) -> None:
    responses = [
        httpx.Response(200, content=image_bytes("PNG"), headers={"content-type": "image/jpeg"}),
        httpx.Response(200, content=b"not-image", headers={"content-type": "image/webp"}),
    ]

    async def handler(request: httpx.Request) -> httpx.Response:
        return responses.pop(0)

    fetcher = PreviewFetcher(
        tmp_path / ".previews",
        transport=httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(PreviewError) as mismatch:
            await fetcher.fetch(candidate())
        with pytest.raises(PreviewError) as malformed:
            await fetcher.fetch(candidate())
    finally:
        await fetcher.close()

    assert mismatch.value.code == "preview_rejected_format"
    assert malformed.value.code == "preview_decode_failed"


@pytest.mark.asyncio
async def test_non_full_preview_cache_rechecks_current_source_url(tmp_path: Path) -> None:
    requests = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        return httpx.Response(200, content=image_bytes(), headers={"content-type": "image/webp"})

    selected = candidate()
    fetcher = PreviewFetcher(
        tmp_path / ".previews",
        transport=httpx.MockTransport(handler),
    )
    try:
        await fetcher.fetch(selected, "small")
        selected.raw["thumbnailSmallUrlWebp"] = (
            "https://public.blenderkit.com/updated-small-preview.webp"
        )
        await fetcher.fetch(selected, "small")
    finally:
        await fetcher.close()

    assert requests == 2


def test_preview_cache_roots_reject_symlink_entries(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(outside, target_is_directory=True)

    with pytest.raises(PreviewError) as cache_error:
        PreviewFetcher(linked)
    with pytest.raises(PreviewError) as provider_error:
        PreviewFetcher(tmp_path / "previews", provider_cache=linked)

    assert cache_error.value.code == "preview_cache_invalid"
    assert provider_error.value.code == "preview_cache_invalid"
