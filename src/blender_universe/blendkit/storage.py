from __future__ import annotations

import atexit
import ctypes
import errno
import gzip
import json
import os
import re
import shutil
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import zstandard

from .models import AssetCandidate, AssetPreview

OUTPUT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
PACKAGE_OVERHEAD_RESERVATION = 1_048_576
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"
GZIP_MAGIC = b"\x1f\x8b"


class StorageError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _rename_no_replace(source: Path, destination: Path) -> None:
    if os.name == "nt":
        os.rename(source, destination)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    source_bytes = os.fsencode(source)
    destination_bytes = os.fsencode(destination)
    if sys.platform == "darwin":
        rename = libc.renamex_np
        rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(source_bytes, destination_bytes, 0x00000004)  # RENAME_EXCL
    elif sys.platform.startswith("linux"):
        try:
            rename = libc.renameat2
        except AttributeError as exc:
            raise OSError(errno.ENOTSUP, "renameat2 is unavailable") from exc
        rename.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint,
        ]
        rename.restype = ctypes.c_int
        result = rename(-100, source_bytes, -100, destination_bytes, 0x00000001)
    else:
        raise OSError(errno.ENOTSUP, "atomic no-replace directory rename is unsupported")
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), destination)


class DownloadRootLease:
    """Process-level single-writer lease for one Download Root."""

    def __init__(self, root: Path) -> None:
        self.root = root.expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / ".blendkit-service.lock"
        self.token = uuid.uuid4().hex
        self._descriptor = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            self._lock()
        except OSError as exc:
            os.close(self._descriptor)
            raise StorageError(
                "download_root_in_use", "Download Root already has a writer"
            ) from exc
        record = (json.dumps({"pid": os.getpid(), "token": self.token}) + "\n").encode()
        os.ftruncate(self._descriptor, 0)
        os.lseek(self._descriptor, 0, os.SEEK_SET)
        os.write(self._descriptor, record)
        os.fsync(self._descriptor)
        self._released = False
        atexit.register(self.release)

    def _lock(self) -> None:
        if os.name == "nt":
            import msvcrt

            if os.fstat(self._descriptor).st_size == 0:
                os.write(self._descriptor, b" ")
            os.lseek(self._descriptor, 0, os.SEEK_SET)
            msvcrt.locking(self._descriptor, msvcrt.LK_NBLCK, 1)
            return
        import fcntl

        fcntl.flock(self._descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(self) -> None:
        if os.name == "nt":
            import msvcrt

            os.lseek(self._descriptor, 0, os.SEEK_SET)
            msvcrt.locking(self._descriptor, msvcrt.LK_UNLCK, 1)
            return
        import fcntl

        fcntl.flock(self._descriptor, fcntl.LOCK_UN)

    def release(self) -> None:
        if self._released:
            return
        try:
            self._unlock()
        finally:
            os.close(self._descriptor)
        self._released = True


class AssetStorage:
    def __init__(
        self,
        root: Path,
        *,
        max_asset_bytes: int = 1_073_741_824,
        max_total_bytes: int = 10_737_418_240,
    ) -> None:
        self.root = root.expanduser().resolve()
        self.max_asset_bytes = max_asset_bytes
        self.max_total_bytes = max_total_bytes
        self.root.mkdir(parents=True, exist_ok=True)
        self.staging_root = self.root / ".staging"
        self.staging_root.mkdir(exist_ok=True)
        if self.staging_root.is_symlink() or not self.staging_root.is_dir():
            raise StorageError("storage_invalid", "staging root must be a real directory")

    def clean_abandoned_staging(self) -> None:
        for abandoned in self.staging_root.iterdir():
            if abandoned.is_dir() and not abandoned.is_symlink():
                shutil.rmtree(abandoned)
            else:
                abandoned.unlink(missing_ok=True)
        for abandoned in self.root.glob(".publish-*"):
            if abandoned.is_dir() and not abandoned.is_symlink():
                shutil.rmtree(abandoned)
            else:
                abandoned.unlink(missing_ok=True)

    def clean(self) -> None:
        for name in (".search", ".previews", ".staging"):
            path = self.root / name
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
        self.staging_root.mkdir(exist_ok=True)
        self.clean_abandoned_staging()

    def validate_output_name(self, value: str | None) -> str | None:
        if value is None:
            return None
        if not OUTPUT_NAME.fullmatch(value) or value in {".", ".."}:
            raise StorageError(
                "invalid_output_name",
                "output_name must be a 1-80 character ASCII basename using letters, digits, _ or -",
            )
        return value

    def default_output_name(self, candidate: AssetCandidate) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", candidate.name.lower()).strip("-") or "asset"
        slug = slug[:40].rstrip("-") or "asset"
        base = re.sub(r"[^A-Za-z0-9]", "", candidate.asset_base_id)[:8] or "base"
        version = re.sub(r"[^A-Za-z0-9]", "", candidate.asset_version_id)[:8] or "version"
        return f"{slug}-{base}-{version}"

    def create_staging(self, task_id: str) -> Path:
        path = self.staging_root / task_id
        path.mkdir(mode=0o700, exist_ok=False)
        return path

    def remove_staging(self, path: Path) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def published_bytes(self) -> int:
        total = 0
        for package in self.root.iterdir():
            if package.name.startswith(".") or package.is_symlink() or not package.is_dir():
                continue
            for child in package.iterdir():
                if child.is_file() and not child.is_symlink():
                    total += child.stat().st_size
        return total

    def require_capacity(self, reserved_bytes: int, requested_bytes: int) -> int:
        if requested_bytes <= 0 or requested_bytes > self.max_asset_bytes:
            raise StorageError("asset_size_invalid", "Provider asset size is outside policy")
        reservation = requested_bytes + PACKAGE_OVERHEAD_RESERVATION
        if self.published_bytes() + reserved_bytes + reservation > self.max_total_bytes:
            raise StorageError("storage_quota", "Download Root quota would be exceeded")
        return reservation

    def prune_internal_cache(self, path: Path, max_bytes: int = 104_857_600) -> None:
        path = path.resolve()
        if path.is_symlink() or not path.is_dir():
            return
        try:
            path.relative_to(self.root)
        except ValueError:
            return
        files = [item for item in path.rglob("*") if item.is_file() and not item.is_symlink()]
        total = sum(item.stat().st_size for item in files)
        for item in sorted(files, key=lambda candidate: candidate.stat().st_mtime):
            if total <= max_bytes:
                break
            size = item.stat().st_size
            try:
                item.unlink()
            except OSError:
                continue
            total -= size

    @staticmethod
    def _has_blender_header(path: Path) -> bool:
        try:
            with path.open("rb") as source:
                magic = source.read(7)
                if magic == b"BLENDER":
                    return True
                source.seek(0)
                if magic.startswith(GZIP_MAGIC):
                    with gzip.GzipFile(fileobj=source) as decompressed:
                        return decompressed.read(7) == b"BLENDER"
                if magic.startswith(ZSTD_MAGIC):
                    decompressor = zstandard.ZstdDecompressor(max_window_size=131_072)
                    with decompressor.stream_reader(
                        source, read_across_frames=False
                    ) as decompressed:
                        return decompressed.read(7) == b"BLENDER"
        except (OSError, EOFError, zstandard.ZstdError):
            return False
        return False

    def _verify_download(
        self,
        staging: Path,
        reported_path: str,
        expected_bytes: int | None,
    ) -> tuple[Path, int]:
        reported = Path(reported_path)
        if reported.is_symlink():
            raise StorageError("transfer_unverified", "Downloaded payload cannot be a symlink")
        try:
            candidate = reported.resolve(strict=True)
        except OSError as exc:
            raise StorageError("transfer_unverified", "Downloaded file does not exist") from exc
        try:
            candidate.relative_to(staging.resolve())
        except ValueError as exc:
            raise StorageError(
                "download_escape", "Downloaded file escaped its staging directory"
            ) from exc
        if candidate.is_symlink() or not candidate.is_file():
            raise StorageError("transfer_unverified", "Downloaded payload is not a regular file")
        if candidate.suffix.lower() != ".blend":
            raise StorageError(
                "unsupported_format", "Only original .blend model files are supported"
            )
        size = candidate.stat().st_size
        if size <= 0 or size > self.max_asset_bytes:
            raise StorageError("asset_size_invalid", "Downloaded payload size is outside policy")
        if expected_bytes is not None and expected_bytes > 0 and size != expected_bytes:
            raise StorageError(
                "transfer_unverified", "Downloaded payload size differs from provider metadata"
            )
        if not self._has_blender_header(candidate):
            raise StorageError("asset_unreadable", "Downloaded payload is not a Blender file")
        return candidate, size

    def _existing_package(
        self,
        package: Path,
        candidate: AssetCandidate,
        payload_name: str,
        expected_bytes: int | None,
    ) -> dict[str, Any] | None:
        manifest_path = package / "manifest.json"
        payload_path = package / payload_name
        preview_path = package / "preview.jpg"
        if (
            package.is_symlink()
            or not package.is_dir()
            or any(
                path.is_symlink() or not path.is_file()
                for path in (manifest_path, payload_path, preview_path)
            )
        ):
            return None
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        payload_size = payload_path.stat().st_size
        if (
            manifest.get("asset_base_id") != candidate.asset_base_id
            or manifest.get("asset_version_id") != candidate.asset_version_id
            or manifest.get("payload_path") != payload_name
            or manifest.get("bytes") != payload_size
            or (expected_bytes is not None and payload_size != expected_bytes)
            or not self._has_blender_header(payload_path)
        ):
            return None
        with preview_path.open("rb") as source:
            if source.read(2) != b"\xff\xd8":
                return None
        return {
            "package_path": package,
            "payload_path": payload_path,
            "manifest_path": manifest_path,
            "preview_path": preview_path,
            "bytes": payload_size,
            "cache": "hit",
        }

    def existing_package(
        self,
        candidate: AssetCandidate,
        output_name: str | None,
        expected_bytes: int | None = None,
    ) -> dict[str, Any] | None:
        name = self.validate_output_name(output_name) or self.default_output_name(candidate)
        return self._existing_package(
            self.root / name,
            candidate,
            f"{name}.blend",
            expected_bytes,
        )

    @staticmethod
    def _package_identity(package: Path) -> tuple[str, str] | None:
        manifest_path = package / "manifest.json"
        if package.is_symlink() or not package.is_dir() or manifest_path.is_symlink():
            return None
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        base_id = manifest.get("asset_base_id")
        version_id = manifest.get("asset_version_id")
        if not isinstance(base_id, str) or not isinstance(version_id, str):
            return None
        return base_id, version_id

    def _verify_preview(self, preview: AssetPreview) -> tuple[Path, int]:
        if preview.path.is_symlink():
            raise StorageError("preview_unverified", "Preview cannot be a symlink")
        try:
            path = preview.path.resolve(strict=True)
            path.relative_to(self.root)
        except (OSError, ValueError) as exc:
            raise StorageError("preview_unverified", "Preview escaped managed storage") from exc
        if not path.is_file():
            raise StorageError("preview_unverified", "Preview is not a regular file")
        size = path.stat().st_size
        if (
            size <= 0
            or size != preview.normalized_bytes
            or preview.normalized_mime_type != "image/jpeg"
        ):
            raise StorageError("preview_unverified", "Preview state is invalid")
        with path.open("rb") as source:
            if source.read(2) != b"\xff\xd8":
                raise StorageError("preview_unverified", "Preview is not a JPEG image")
        return path, size

    def publish(
        self,
        candidate: AssetCandidate,
        staging: Path,
        reported_path: str,
        output_name: str | None,
        expected_bytes: int | None = None,
        preview: AssetPreview | None = None,
        current_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if preview is None:
            raise StorageError("preview_required", "A verified catalog preview is required")
        name = self.validate_output_name(output_name) or self.default_output_name(candidate)
        payload_name = f"{name}.blend"
        package = self.root / name
        if package.exists():
            existing = self._existing_package(package, candidate, payload_name, expected_bytes)
            if existing is not None:
                return existing
            identity = self._package_identity(package)
            if identity != (candidate.asset_base_id, candidate.asset_version_id):
                raise StorageError(
                    "name_conflict", "output_name already exists with different content"
                )
            shutil.rmtree(package)

        downloaded, size = self._verify_download(staging, reported_path, expected_bytes)
        preview_source, preview_size = self._verify_preview(preview)
        provenance = current_snapshot or candidate.selection_snapshot
        identity = provenance.get("identity", {})
        catalog = provenance.get("catalog_text", {})
        authorship = provenance.get("authorship_license", {})
        availability = provenance.get("availability", {})
        manifest = {
            "provider": "blendkit",
            "asset_base_id": identity.get("asset_base_id", candidate.asset_base_id),
            "asset_version_id": identity.get("asset_version_id", candidate.asset_version_id),
            "version_number": candidate.version_number,
            "asset_type": "model",
            "name": catalog.get("name", candidate.name),
            "author_id": authorship.get("author_id", ""),
            "author_name": authorship.get("author_display_name", ""),
            "license": authorship.get("license", "unknown"),
            "access": availability.get("access", ""),
            "is_free": availability.get("is_free") is True,
            "account_scope": availability.get("account_scope", "anonymous"),
            "entitlement_rechecked": True,
            "payload_path": payload_name,
            "downloaded_at": datetime.now(UTC).isoformat(),
            "bytes": size,
            "preview": {
                "status": "ready",
                "role": "provider_catalog_preview",
                "kind": preview.kind,
                "source_field": preview.source_field,
                "source_asset_base_id": candidate.asset_base_id,
                "source_asset_version_id": candidate.asset_version_id,
                "fetched_at": preview.fetched_at.isoformat(),
                "original_mime_type": preview.original_mime_type,
                "original_bytes": preview.original_bytes,
                "normalized_path": "preview.jpg",
                "normalized_mime_type": preview.normalized_mime_type,
                "width": preview.width,
                "height": preview.height,
                "normalized_bytes": preview_size,
                "transform": preview.transform,
                "distribution": "internal_selection_and_evidence_only",
                "limitations": [
                    "not derived from downloaded asset bytes",
                    "does not establish geometry or material parity",
                ],
            },
            "terms_url": "https://www.blendkit.com/terms-and-conditions-2026/",
            "license_url": "https://www.blendkit.com/docs/licenses/",
        }
        manifest_bytes = (
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
        ).encode("utf-8")
        if (
            self.published_bytes() + size + preview_size + len(manifest_bytes)
            > self.max_total_bytes
        ):
            raise StorageError("storage_quota", "Download Root quota was exceeded before commit")
        temporary = self.root / f".publish-{uuid.uuid4().hex}"
        temporary.mkdir(mode=0o700)
        try:
            payload_path = temporary / payload_name
            os.replace(downloaded, payload_path)
            package_preview_path = temporary / "preview.jpg"
            shutil.copyfile(preview_source, package_preview_path)
            manifest_path = temporary / "manifest.json"
            manifest_path.write_bytes(manifest_bytes)
            try:
                _rename_no_replace(temporary, package)
            except OSError as exc:
                if exc.errno not in {errno.EEXIST, errno.ENOTEMPTY}:
                    raise StorageError(
                        "storage_commit_failed", "Asset package commit failed"
                    ) from exc
                existing = self._existing_package(package, candidate, payload_name, expected_bytes)
                if existing is not None:
                    shutil.rmtree(temporary, ignore_errors=True)
                    return existing
                raise StorageError(
                    "name_conflict", "output_name was committed concurrently"
                ) from exc
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise
        return {
            "package_path": package,
            "payload_path": package / payload_name,
            "manifest_path": package / "manifest.json",
            "preview_path": package / "preview.jpg",
            "bytes": size,
            "cache": "miss",
        }
