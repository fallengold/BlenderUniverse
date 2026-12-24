from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

DownloadStatus = Literal[
    "queued",
    "downloading",
    "verifying",
    "publishing",
    "ready",
    "cancelled",
    "failed",
]


@dataclass(frozen=True)
class AssetCandidate:
    reference: str
    selection_snapshot: dict[str, Any]
    created_at: datetime
    raw: dict[str, Any] = field(repr=False)

    @property
    def asset_base_id(self) -> str:
        return str(self.raw.get("assetBaseId", ""))

    @property
    def asset_version_id(self) -> str:
        return str(self.raw.get("id", ""))

    @property
    def version_number(self) -> int:
        value = self.raw.get("versionNumber", 0)
        return int(value) if isinstance(value, int | float | str) and str(value).isdigit() else 0

    @property
    def name(self) -> str:
        return str(self.raw.get("displayName") or self.raw.get("name") or "asset")


@dataclass(frozen=True)
class AssetPreview:
    candidate_ref: str
    kind: str
    path: Path
    source_field: str
    fetched_at: datetime
    original_mime_type: str
    original_bytes: int
    normalized_mime_type: str
    width: int
    height: int
    normalized_bytes: int
    transform: str = "preview-normalizer/v1"

    def public(self) -> dict[str, Any]:
        return {
            "candidate_ref": self.candidate_ref,
            "preview_ref": f"bkpreview_{self.candidate_ref.removeprefix('bkcand_')}_{self.kind}",
            "kind": self.kind,
            "mime_type": self.normalized_mime_type,
            "width": self.width,
            "height": self.height,
            "bytes": self.normalized_bytes,
            "evidence_class": "provider_catalog_preview",
            "warnings": [
                "Provider catalog preview; not derived from downloaded asset bytes",
            ],
        }


@dataclass
class DownloadTask:
    task_id: str
    candidate_ref: str
    output_name: str | None
    status: DownloadStatus = "queued"
    progress: int = 0
    remote_task_id: str | None = None
    package_path: Path | None = None
    reserved_bytes: int = 0
    error_code: str | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    runner: Any = field(default=None, repr=False)

    def touch(self) -> None:
        self.updated_at = datetime.now(UTC)

    def status_response(self) -> dict[str, Any]:
        result: dict[str, Any] = {"status": self.status}
        if self.status in {"queued", "downloading", "verifying", "publishing"}:
            result["progress"] = self.progress
        if self.status == "ready":
            result["package_path"] = str(self.package_path)
        if self.error_code is not None:
            result["code"] = self.error_code
            result["message"] = self.error
        return result
