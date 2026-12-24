from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any

POLICY_REVISION = "blendkit-search-v1"
TEXT_TRUST = "provider_unverified_untrusted_text"
ALLOWED_FILE_TYPES = {
    "blend",
    "gltf",
    "gltf_godot",
    "resolution_0_5K",
    "resolution_1K",
    "resolution_2K",
    "resolution_4K",
    "resolution_8K",
}
PREVIEW_KINDS = ("small", "full", "photo_full", "wire_full")
CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def bounded_text(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    normalized = " ".join(CONTROL_CHARACTERS.sub(" ", value).split())
    return normalized[:limit]


def bounded_identifier(value: Any, limit: int = 128) -> str:
    if isinstance(value, bool) or not isinstance(value, str | int):
        return ""
    return bounded_text(str(value), limit)


def strict_number(value: Any, *, integer: bool = False, minimum: float = 0) -> int | float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    numeric = float(value)
    if not math.isfinite(numeric) or numeric < minimum:
        return None
    if integer:
        return int(value) if numeric.is_integer() else None
    return value


def strict_bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def timestamp(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) > 64:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.isoformat()


def bounded_list(value: Any, *, count: int = 32, item_limit: int = 128) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value[:count]:
        text = bounded_text(item, item_limit)
        if text.startswith("[") and text.endswith("]"):
            text = text[1:-1].strip()
        if text:
            result.append(text)
    return result


def _vector(parameters: dict[str, Any], keys: tuple[str, str, str]) -> list[int | float] | None:
    values = [strict_number(parameters.get(key), minimum=-1e12) for key in keys]
    return values if all(value is not None for value in values) else None  # type: ignore[return-value]


def preview_sources(record: dict[str, Any]) -> dict[str, tuple[str, str]]:
    sources: dict[str, tuple[str, str]] = {}
    use_webp = strict_number(record.get("webpGeneratedTimestamp")) not in {None, 0}
    choices = {
        "small": (
            "thumbnailSmallUrlWebp" if use_webp else "thumbnailSmallUrl",
            "thumbnailSmallUrl",
        ),
        "full": (
            "thumbnailMiddleUrlWebp" if use_webp else "thumbnailMiddleUrl",
            "thumbnailMiddleUrl",
        ),
    }
    for kind, fields in choices.items():
        for field in fields:
            value = record.get(field)
            if isinstance(value, str) and value:
                sources[kind] = (field, value)
                break
    for item in record.get("files", []):
        if not isinstance(item, dict):
            continue
        kind = {"photo_thumbnail": "photo_full", "wire_thumbnail": "wire_full"}.get(
            item.get("fileType")
        )
        value = item.get("thumbnailMiddleUrl")
        if kind and isinstance(value, str) and value:
            sources[kind] = ("files[].thumbnailMiddleUrl", value)
    return sources


def _file_summaries(record: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    version = bounded_identifier(record.get("id"))
    for item in record.get("files", []):
        if not isinstance(item, dict) or item.get("fileType") not in ALLOWED_FILE_TYPES:
            continue
        size = strict_number(item.get("fileUploadSize"), integer=True, minimum=1)
        if size is None:
            continue
        file_type = str(item["fileType"])
        result.append({
            "file_ref": f"bkfile_{version}_{file_type}",
            "file_type": file_type,
            "declared_bytes": size,
            "created_at": timestamp(item.get("created")),
            "modified_at": timestamp(item.get("modified")),
            "download_supported": file_type == "blend",
        })
        if len(result) == 16:
            break
    return result


def build_selection_snapshot(
    record: dict[str, Any], *, account_scope: str = "anonymous"
) -> dict[str, Any]:
    author = record.get("author") if isinstance(record.get("author"), dict) else {}
    parameters = (
        record.get("dictParameters") if isinstance(record.get("dictParameters"), dict) else {}
    )
    ratings_average = (
        record.get("ratingsAverage") if isinstance(record.get("ratingsAverage"), dict) else {}
    )
    ratings_count = (
        record.get("ratingsCount") if isinstance(record.get("ratingsCount"), dict) else {}
    )
    dimensions = _vector(parameters, ("dimensionX", "dimensionY", "dimensionZ"))
    bounds_min = _vector(parameters, ("boundBoxMinX", "boundBoxMinY", "boundBoxMinZ"))
    bounds_max = _vector(parameters, ("boundBoxMaxX", "boundBoxMaxY", "boundBoxMaxZ"))
    sources = preview_sources(record)
    preferred_preview = sources.get("full")
    tags = bounded_list(record.get("tags"), count=20, item_limit=64)
    return {
        "policy_revision": POLICY_REVISION,
        "identity": {
            "provider": "blendkit",
            "asset_base_id": bounded_identifier(record.get("assetBaseId")),
            "asset_version_id": bounded_identifier(record.get("id")),
            "version_number": strict_number(record.get("versionNumber"), integer=True),
            "asset_type": "model",
        },
        "catalog_text": {
            "name": bounded_text(record.get("displayName") or record.get("name"), 160),
            "description_excerpt": bounded_text(record.get("description"), 240),
            "tags": tags,
            "category": bounded_text(record.get("category"), 80),
            "text_trust": TEXT_TRUST,
        },
        "authorship_license": {
            "author_id": bounded_identifier(author.get("id")),
            "author_display_name": bounded_text(author.get("fullName") or author.get("name"), 120),
            "license": bounded_text(record.get("license"), 40),
            "license_status": "recognized",
        },
        "availability": {
            "account_scope": account_scope,
            "access": bounded_text(record.get("access"), 40),
            "is_free": strict_bool(record.get("isFree")),
            "is_private": strict_bool(record.get("isPrivate")),
            "entitlement": f"{account_scope}_downloadable",
            "download_recheck_required": True,
        },
        "source": {
            "application": bounded_text(record.get("sourceAppName"), 80),
            "application_version": bounded_text(record.get("sourceAppVersion"), 40),
            "created_at": timestamp(record.get("created")),
            "last_core_upload_at": timestamp(record.get("lastBlendUpload")),
        },
        "declared_geometry": {
            "dimensions": {"value": dimensions, "unit_basis": "provider_undeclared"},
            "bounds": {
                "min": bounds_min,
                "max": bounds_max,
                "unit_basis": "provider_undeclared",
            },
            "face_count_authored": strict_number(parameters.get("faceCount"), integer=True),
            "face_count_render_estimate": strict_number(
                parameters.get("faceCountRender"), integer=True
            ),
            "object_count": strict_number(parameters.get("objectCount"), integer=True),
            "mesh_poly_type": bounded_text(parameters.get("meshPolyType"), 40),
            "manifold_claim": strict_bool(parameters.get("manifold")),
            "animated_claim": strict_bool(parameters.get("animated")),
            "rigged_claim": strict_bool(parameters.get("rig")),
            "simulation_claim": strict_bool(parameters.get("simulation")),
        },
        "declared_materials": {
            "uv_claim": strict_bool(parameters.get("uv")),
            "procedural_claim": strict_bool(parameters.get("procedural")),
            "pure_pbr_claim": strict_bool(parameters.get("purePbr")),
            "pbr_type": bounded_text(parameters.get("pbrType"), 40),
            "texture_resolution_min": strict_number(
                parameters.get("textureResolutionMin"), integer=True
            ),
            "texture_resolution_max": strict_number(
                parameters.get("textureResolutionMax"), integer=True
            ),
            "texture_count": strict_number(parameters.get("textureCount"), integer=True),
            "megapixels": strict_number(parameters.get("megapixels")),
            "node_count": strict_number(parameters.get("nodeCount"), integer=True),
            "engines": bounded_list(parameters.get("engines")),
            "materials": bounded_list(parameters.get("materials")),
            "shaders": bounded_list(parameters.get("shaders")),
            "modifiers": bounded_list(parameters.get("modifiers")),
        },
        "provider_signals": {
            "verification_status": bounded_text(record.get("verificationStatus"), 40),
            "score": strict_number(record.get("score")),
            "quality_rating_average": strict_number(ratings_average.get("quality")),
            "quality_rating_count": strict_number(ratings_count.get("quality"), integer=True),
            "signal_trust": "provider_ranking_not_service_qa",
        },
        "files_summary": _file_summaries(record),
        "preview_descriptor": {
            "available_kinds": [kind for kind in PREVIEW_KINDS if kind in sources],
            "sources": {
                kind: {
                    "source_field": source[0],
                }
                for kind, source in sources.items()
                if kind in PREVIEW_KINDS
            },
            "preferred_kind": "full",
            "preferred_source_field": preferred_preview[0] if preferred_preview else None,
            "webp_generated_timestamp": strict_number(record.get("webpGeneratedTimestamp")),
            "last_thumbnail_upload_at": timestamp(record.get("lastThumbnailUpload")),
            "delivery": "call_preview_blendkit_asset",
            "remote_url_exposed": False,
        },
        "text_trust": TEXT_TRUST,
        "warnings": [
            "Catalog metadata is provider-declared",
            "Preview is not derived from downloaded asset bytes",
        ],
    }


def expected_blend_bytes(record: dict[str, Any]) -> int | None:
    for summary in _file_summaries(record):
        if summary["file_type"] == "blend":
            return int(summary["declared_bytes"])
    return None
