from __future__ import annotations

import asyncio
import io
import json
import os
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from .metadata import preview_sources
from .models import AssetCandidate, AssetPreview

MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 16_777_216
MAX_DIMENSION = 4096
MAX_NORMALIZED_BYTES = 675 * 1024
ALLOWED_HOSTS = {"public.blenderkit.com"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
FORMAT_MIME_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


class PreviewError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def validate_preview_url(value: str) -> None:
    try:
        parsed = urlparse(value)
        rejected = (
            parsed.scheme != "https"
            or parsed.hostname not in ALLOWED_HOSTS
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in {None, 443}
        )
    except ValueError as exc:
        raise PreviewError("preview_rejected_host", "Preview URL is malformed") from exc
    if rejected:
        raise PreviewError("preview_rejected_host", "Preview URL is outside provider policy")


class PreviewFetcher:
    def __init__(
        self,
        cache_root: Path,
        *,
        provider_cache: Path | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        unresolved_cache_root = cache_root.expanduser()
        if unresolved_cache_root.is_symlink():
            raise PreviewError("preview_cache_invalid", "Preview cache cannot be a symlink")
        self.cache_root = unresolved_cache_root.resolve()
        self.cache_root.mkdir(parents=True, exist_ok=True)
        if self.cache_root.is_symlink() or not self.cache_root.is_dir():
            raise PreviewError("preview_cache_invalid", "Preview cache must be a real directory")
        if provider_cache is not None and provider_cache.expanduser().is_symlink():
            raise PreviewError(
                "preview_cache_invalid", "Provider preview cache cannot be a symlink"
            )
        self.provider_cache = (
            provider_cache.expanduser().resolve() if provider_cache is not None else None
        )
        self._http = httpx.AsyncClient(
            timeout=httpx.Timeout(15.0, connect=5.0),
            follow_redirects=False,
            transport=transport,
        )
        self._lock = asyncio.Lock()

    async def close(self) -> None:
        await self._http.aclose()

    @staticmethod
    def _source(candidate: AssetCandidate, kind: str) -> tuple[str, str]:
        source = preview_sources(candidate.raw).get(kind)
        if source is None:
            raise PreviewError("preview_unavailable", f"Preview kind {kind!r} is unavailable")
        return source

    def _provider_cached_path(self, source_url: str) -> Path | None:
        if self.provider_cache is None or not self.provider_cache.is_dir():
            return None
        name = Path(unquote(urlparse(source_url).path)).name
        if not name or name in {".", ".."}:
            return None
        path = self.provider_cache / name
        if path.is_symlink() or not path.is_file():
            return None
        try:
            path.resolve().relative_to(self.provider_cache)
        except ValueError:
            return None
        return path

    async def _source_bytes(self, source_url: str) -> tuple[bytes, str]:
        cached = self._provider_cached_path(source_url)
        if cached is not None:
            if cached.stat().st_size > MAX_SOURCE_BYTES:
                raise PreviewError("preview_rejected_size", "Cached preview exceeds size policy")
            return await asyncio.to_thread(cached.read_bytes), ""
        try:
            async with self._http.stream("GET", source_url) as response:
                if response.status_code != 200:
                    raise PreviewError(
                        "preview_fetch_failed",
                        f"Preview provider returned HTTP {response.status_code}",
                    )
                content_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
                if content_type not in ALLOWED_MIME_TYPES:
                    raise PreviewError(
                        "preview_rejected_format", "Preview MIME type is unsupported"
                    )
                content_length = response.headers.get("content-length")
                if (
                    content_length
                    and content_length.isdigit()
                    and int(content_length) > MAX_SOURCE_BYTES
                ):
                    raise PreviewError("preview_rejected_size", "Preview exceeds size policy")
                chunks: list[bytes] = []
                size = 0
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > MAX_SOURCE_BYTES:
                        raise PreviewError("preview_rejected_size", "Preview exceeds size policy")
                    chunks.append(chunk)
                return b"".join(chunks), content_type
        except httpx.HTTPError as exc:
            raise PreviewError("preview_fetch_failed", "Preview provider is unavailable") from exc

    @staticmethod
    def _normalize(data: bytes, claimed_mime: str) -> tuple[bytes, str, int, int]:
        try:
            with Image.open(io.BytesIO(data)) as opened:
                if getattr(opened, "n_frames", 1) != 1:
                    raise PreviewError(
                        "preview_rejected_format", "Animated previews are unsupported"
                    )
                decoded_mime = FORMAT_MIME_TYPES.get(opened.format or "")
                if decoded_mime is None or (claimed_mime and claimed_mime != decoded_mime):
                    raise PreviewError(
                        "preview_rejected_format", "Preview content does not match MIME"
                    )
                width, height = opened.size
                if (
                    width <= 0
                    or height <= 0
                    or width > MAX_DIMENSION
                    or height > MAX_DIMENSION
                    or width * height > MAX_PIXELS
                ):
                    raise PreviewError("preview_rejected_size", "Preview dimensions exceed policy")
                normalized = ImageOps.exif_transpose(opened).convert("RGB")
                normalized.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
                output = io.BytesIO()
                normalized.save(output, format="JPEG", quality=88, optimize=True)
                encoded = output.getvalue()
                if len(encoded) > MAX_NORMALIZED_BYTES:
                    normalized.thumbnail((512, 512), Image.Resampling.LANCZOS)
                    output = io.BytesIO()
                    normalized.save(output, format="JPEG", quality=75, optimize=True)
                    encoded = output.getvalue()
                if len(encoded) > MAX_NORMALIZED_BYTES:
                    raise PreviewError(
                        "preview_rejected_size", "Normalized preview exceeds result policy"
                    )
                return encoded, decoded_mime, normalized.width, normalized.height
        except PreviewError:
            raise
        except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
            raise PreviewError(
                "preview_decode_failed", "Preview image could not be decoded"
            ) from exc

    def _cached(self, candidate: AssetCandidate, kind: str) -> AssetPreview | None:
        stem = _cache_stem(candidate, kind)
        image_path = self.cache_root / f"{stem}.jpg"
        metadata_path = self.cache_root / f"{stem}.json"
        if (
            image_path.is_symlink()
            or metadata_path.is_symlink()
            or not image_path.is_file()
            or not metadata_path.is_file()
        ):
            return None
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            source_field, source_url = self._source(candidate, kind)
            if (
                metadata.get("source_field") != source_field
                or metadata.get("source_url") != source_url
                or metadata.get("normalized_bytes") != image_path.stat().st_size
            ):
                image_path.unlink(missing_ok=True)
                metadata_path.unlink(missing_ok=True)
                return None
            return AssetPreview(
                candidate_ref=candidate.reference,
                kind=kind,
                path=image_path,
                source_field=metadata["source_field"],
                fetched_at=datetime.fromisoformat(metadata["fetched_at"]),
                original_mime_type=metadata["original_mime_type"],
                original_bytes=metadata["original_bytes"],
                normalized_mime_type="image/jpeg",
                width=metadata["width"],
                height=metadata["height"],
                normalized_bytes=image_path.stat().st_size,
            )
        except (KeyError, OSError, TypeError, ValueError):
            return None

    async def fetch(self, candidate: AssetCandidate, kind: str = "full") -> AssetPreview:
        async with self._lock:
            cached = self._cached(candidate, kind)
            if cached is not None:
                return cached
            source_field, source_url = self._source(candidate, kind)
            validate_preview_url(source_url)
            original, claimed_mime = await self._source_bytes(source_url)
            normalized, decoded_mime, width, height = await asyncio.to_thread(
                self._normalize, original, claimed_mime
            )
            fetched_at = datetime.now(UTC)
            stem = _cache_stem(candidate, kind)
            image_path = self.cache_root / f"{stem}.jpg"
            metadata_path = self.cache_root / f"{stem}.json"
            temporary_image = self.cache_root / f".{uuid.uuid4().hex}.jpg"
            temporary_metadata = self.cache_root / f".{uuid.uuid4().hex}.json"
            metadata = {
                "source_field": source_field,
                "source_url": source_url,
                "fetched_at": fetched_at.isoformat(),
                "original_mime_type": decoded_mime,
                "original_bytes": len(original),
                "width": width,
                "height": height,
                "normalized_bytes": len(normalized),
            }
            temporary_image.write_bytes(normalized)
            temporary_metadata.write_text(
                json.dumps(metadata, sort_keys=True, ensure_ascii=True) + "\n",
                encoding="utf-8",
            )
            os.replace(temporary_image, image_path)
            os.replace(temporary_metadata, metadata_path)
            return AssetPreview(
                candidate_ref=candidate.reference,
                kind=kind,
                path=image_path,
                source_field=source_field,
                fetched_at=fetched_at,
                original_mime_type=decoded_mime,
                original_bytes=len(original),
                normalized_mime_type="image/jpeg",
                width=width,
                height=height,
                normalized_bytes=len(normalized),
            )


def _cache_stem(candidate: AssetCandidate, kind: str) -> str:
    identity = f"{candidate.asset_base_id}-{candidate.asset_version_id}-{kind}"
    return re.sub(r"[^A-Za-z0-9._-]", "_", identity)[:240]
