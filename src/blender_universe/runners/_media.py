"""Inline image handling shared by the harness trajectory exporters.

A canonical segment references model-visible images as run-relative files under
``trajectory-media/`` rather than as inline base64: the delivery packager copies
each referenced file into ``media/sha256/`` keyed by content digest. Harnesses
record the same pixels inline, so every exporter has to decode and persist them
before the segment is written.
"""

from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any

from blender_universe.messages import media_extension

_INLINE_URL = re.compile(r"data:([^;,]+);base64,(.+)", re.DOTALL)

# Magic-byte fallbacks for harnesses that record raw base64 without a media type.
_MAGIC = (
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
)


def _sniff(payload: bytes) -> str | None:
    for magic, mime in _MAGIC:
        if payload.startswith(magic):
            return mime
    if payload[:4] == b"RIFF" and payload[8:12] == b"WEBP":
        return "image/webp"
    return None


def _decode(encoded: str) -> bytes | None:
    # Some stores wrap the payload across lines.
    compact = "".join(encoded.split())
    try:
        return base64.b64decode(compact, validate=True)
    except (ValueError, TypeError):
        return None


def image_payload(encoded: Any, mime: Any = None) -> tuple[bytes, str] | None:
    """Decode a raw base64 image body into ``(bytes, extension)``.

    Returns ``None`` when the body is not decodable image data, so a malformed
    block degrades to "no image" instead of failing the whole export.
    """
    if not isinstance(encoded, str) or not encoded:
        return None
    payload = _decode(encoded)
    if not payload:
        return None
    resolved = mime if isinstance(mime, str) and mime else _sniff(payload)
    if not resolved:
        return None
    return payload, media_extension("image/jpeg" if resolved.lower() == "image/jpg" else resolved)


def image_url_payload(url: Any) -> tuple[bytes, str] | None:
    """Decode one ``data:<mime>;base64,<body>`` image URL."""
    if not isinstance(url, str):
        return None
    match = _INLINE_URL.fullmatch(url.strip())
    if not match:
        return None
    return image_payload(match.group(2), match.group(1))


def persist(
    media_dir: Path | None,
    *,
    media_prefix: str,
    message_ordinal: int,
    image_ordinal: int,
    payload: bytes,
    extension: str,
) -> str | None:
    """Write one image into the run's media directory.

    Returns the run-relative POSIX path that belongs in both the content block
    and the segment's ``images`` list, or ``None`` when no directory was given
    (callers without a workspace still export the text).
    """
    if media_dir is None:
        return None
    filename = (
        f"{media_prefix}-message-{message_ordinal:03d}-image-{image_ordinal:03d}{extension}"
    )
    media_dir.mkdir(parents=True, exist_ok=True)
    (media_dir / filename).write_bytes(payload)
    return f"trajectory-media/{filename}"