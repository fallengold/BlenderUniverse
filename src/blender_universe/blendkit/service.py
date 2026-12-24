from __future__ import annotations

import asyncio
import copy
import uuid
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from .client import BlendkitClient, BlendkitClientError
from .metadata import (
    build_selection_snapshot,
    expected_blend_bytes,
    preview_sources,
)
from .models import AssetCandidate, DownloadTask
from .preview import PreviewError, PreviewFetcher, validate_preview_url
from .storage import AssetStorage, DownloadRootLease, StorageError


class BlendkitServiceError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class BlendkitService:
    def __init__(
        self,
        client: BlendkitClient,
        storage: AssetStorage,
        *,
        candidate_ttl: timedelta = timedelta(minutes=30),
        max_candidates: int = 256,
        max_active_downloads: int = 2,
        max_download_tasks: int = 256,
        root_lease: DownloadRootLease | None = None,
        preview_fetcher: PreviewFetcher | None = None,
    ) -> None:
        self.client = client
        self.storage = storage
        self.candidate_ttl = candidate_ttl
        self.max_candidates = max_candidates
        self.max_active_downloads = max_active_downloads
        self.max_download_tasks = max_download_tasks
        self.root_lease = root_lease or DownloadRootLease(storage.root)
        self.storage.clean_abandoned_staging()
        try:
            self.preview_fetcher = preview_fetcher or PreviewFetcher(
                storage.root / ".previews",
                provider_cache=getattr(client, "temp_dir", None),
            )
        except Exception:
            self.root_lease.release()
            raise
        self._candidates: OrderedDict[str, AssetCandidate] = OrderedDict()
        self._downloads: dict[str, DownloadTask] = {}
        self._publish_lock = asyncio.Lock()
        self._task_lock = asyncio.Lock()
        self._search_lock = asyncio.Lock()
        self._reserved_bytes = 0
        self._closing = False
        self._keepalive_task: asyncio.Task | None = None

    async def start(self) -> None:
        if self._keepalive_task is not None:
            return
        await self.client.ensure_subscribed()
        self._keepalive_task = asyncio.create_task(self._keepalive_loop())

    async def _keepalive_loop(self) -> None:
        while not self._closing:
            try:
                await self.client._poll_report()
            except BlendkitClientError:
                pass
            await asyncio.sleep(30)

    def _prune_candidates(self) -> None:
        cutoff = datetime.now(UTC) - self.candidate_ttl
        for reference, candidate in list(self._candidates.items()):
            if candidate.created_at < cutoff:
                self._candidates.pop(reference, None)
        while len(self._candidates) > self.max_candidates:
            self._candidates.popitem(last=False)

    @staticmethod
    def _blend_available(record: dict[str, Any]) -> bool:
        if expected_blend_bytes(record) is None:
            return False
        return any(
            isinstance(item, dict)
            and item.get("fileType") == "blend"
            and isinstance(item.get("downloadUrl"), str)
            and bool(item["downloadUrl"])
            for item in record.get("files", [])
        )

    def _public_candidate(self, candidate: AssetCandidate) -> dict[str, Any]:
        snapshot = candidate.selection_snapshot
        catalog = snapshot["catalog_text"]
        geometry = snapshot["declared_geometry"]
        materials = snapshot["declared_materials"]
        blend = next(item for item in snapshot["files_summary"] if item["file_type"] == "blend")
        result = {
            "ref": candidate.reference,
            "name": catalog["name"],
            "dimensions": geometry["dimensions"]["value"],
            "faces": (
                geometry["face_count_render_estimate"]
                if geometry["face_count_render_estimate"] is not None
                else geometry["face_count_authored"]
            ),
            "objects": geometry["object_count"],
            "textures": materials["texture_count"],
            "download_mb": round(blend["declared_bytes"] / 1_000_000, 1),
        }
        risks = [
            name
            for name, claimed in (
                ("animated", geometry["animated_claim"]),
                ("rigged", geometry["rigged_claim"]),
                ("simulation", geometry["simulation_claim"]),
            )
            if claimed is True
        ]
        if risks:
            result["risks"] = risks
        return result

    async def search(self, query: str, limit: int = 5) -> dict[str, Any]:
        if self._closing:
            raise BlendkitServiceError("service_closing", "Asset service is closing")
        normalized = " ".join(query.split())
        if not normalized or len(normalized) > 200:
            raise BlendkitServiceError("invalid_query", "query must contain 1-200 characters")
        if ":" in normalized:
            raise BlendkitServiceError(
                "invalid_query",
                "query must be plain search text and cannot contain provider field tokens",
            )
        if not 1 <= limit <= 10:
            raise BlendkitServiceError("invalid_limit", "limit must be between 1 and 10")
        self._prune_candidates()
        temp_dir = getattr(self.client, "temp_dir", None)
        if isinstance(temp_dir, Path):
            await asyncio.to_thread(self.storage.prune_internal_cache, temp_dir)
        preview_cache = getattr(self.preview_fetcher, "cache_root", None)
        if isinstance(preview_cache, Path):
            await asyncio.to_thread(self.storage.prune_internal_cache, preview_cache)
        async with self._search_lock:
            records = await self.client.search_models(normalized, limit)
        account_scope = (
            "authenticated" if getattr(self.client, "authenticated", False) else "anonymous"
        )
        results: list[dict[str, Any]] = []
        for record in records:
            if record.get("assetType") != "model":
                continue
            if record.get("canDownload") is not True:
                continue
            if account_scope == "anonymous" and record.get("isFree") is not True:
                continue
            if (
                isinstance(record.get("assetBaseId"), bool)
                or not isinstance(record.get("assetBaseId"), str | int)
                or not str(record.get("assetBaseId")).strip()
                or isinstance(record.get("id"), bool)
                or not isinstance(record.get("id"), str | int)
                or not str(record.get("id")).strip()
            ):
                continue
            if str(record.get("license") or "") not in {
                "cc_zero",
                "cc0",
                "royalty_free",
                "royalty-free",
            }:
                continue
            if not self._blend_available(record):
                continue
            sources = preview_sources(record)
            if "full" not in sources:
                continue
            try:
                validate_preview_url(sources["full"][1])
            except PreviewError:
                continue
            immutable_record = copy.deepcopy(record)
            snapshot = build_selection_snapshot(immutable_record, account_scope=account_scope)
            reference = f"bkcand_{uuid.uuid4().hex}"
            candidate = AssetCandidate(
                reference=reference,
                selection_snapshot=snapshot,
                created_at=datetime.now(UTC),
                raw=immutable_record,
            )
            self._candidates[reference] = candidate
            results.append(self._public_candidate(candidate))
            if len(results) >= limit:
                break
        self._prune_candidates()
        return {"candidates": results}

    def _candidate(self, reference: str) -> AssetCandidate:
        self._prune_candidates()
        candidate = self._candidates.get(reference)
        if candidate is None:
            raise BlendkitServiceError("candidate_expired", "candidate_ref is unknown or expired")
        self._candidates.move_to_end(reference)
        return candidate

    async def preview(self, candidate_ref: str, kind: str = "full") -> tuple[dict[str, Any], bytes]:
        if self._closing:
            raise BlendkitServiceError("service_closing", "Asset service is closing")
        candidate = self._candidate(candidate_ref)
        preview = await self.preview_fetcher.fetch(candidate, kind)
        data = await asyncio.to_thread(preview.path.read_bytes)
        if len(data) != preview.normalized_bytes:
            raise BlendkitServiceError("preview_cache_invalid", "Preview cache changed during read")
        return preview.public(), data

    async def _refresh_download_record(self, candidate: AssetCandidate) -> dict[str, Any]:
        record = await self.client.refresh_model(candidate.asset_base_id)
        if record is None or str(record.get("id")) != candidate.asset_version_id:
            raise BlendkitServiceError(
                "search_stale",
                "Selected asset version is no longer available under the current catalog record",
            )
        account_scope = (
            "authenticated" if getattr(self.client, "authenticated", False) else "anonymous"
        )
        if (
            record.get("assetType") != "model"
            or record.get("canDownload") is not True
            or str(record.get("license") or "")
            not in {"cc_zero", "cc0", "royalty_free", "royalty-free"}
            or not self._blend_available(record)
        ):
            raise BlendkitServiceError(
                "entitlement_changed",
                "Selected asset is no longer downloadable under the current account policy",
            )
        if account_scope == "anonymous" and record.get("isFree") is not True:
            raise BlendkitServiceError(
                "entitlement_changed",
                "Selected asset now requires an authenticated account",
            )
        if expected_blend_bytes(record) != expected_blend_bytes(candidate.raw):
            raise BlendkitServiceError(
                "search_stale",
                "Selected asset file identity changed after search",
            )
        return record

    async def _run_download(self, task: DownloadTask) -> None:
        staging: Path | None = None
        try:
            candidate = self._candidate(task.candidate_ref)
            staging = self.storage.create_staging(task.task_id)
            task.status = "downloading"
            task.touch()
            current_record = await self._refresh_download_record(candidate)
            account_scope = (
                "authenticated" if getattr(self.client, "authenticated", False) else "anonymous"
            )
            current_snapshot = build_selection_snapshot(current_record, account_scope=account_scope)
            preview = await self.preview_fetcher.fetch(candidate, "full")
            task.remote_task_id = await self.client.start_model_download(current_record, staging)
            terminal = await self.client.wait_for_task(task.remote_task_id, timeout=600.0)
            if terminal.get("status") == "cancelled":
                task.status = "cancelled"
                task.touch()
                return
            if terminal.get("status") != "finished":
                raise BlendkitServiceError("download_failed", "Blendkit download failed")
            result = terminal.get("result")
            paths = result.get("file_paths") if isinstance(result, dict) else None
            if not isinstance(paths, list) or len(paths) != 1 or not isinstance(paths[0], str):
                raise BlendkitServiceError(
                    "provider_protocol", "Download returned an invalid file list"
                )
            task.status = "verifying"
            task.progress = 100
            task.touch()
            task.status = "publishing"
            task.touch()
            async with self._publish_lock:
                published = await asyncio.to_thread(
                    self.storage.publish,
                    candidate,
                    staging,
                    paths[0],
                    task.output_name,
                    expected_blend_bytes(current_record),
                    preview,
                    current_snapshot,
                )
            task.package_path = published["package_path"]
            task.status = "ready"
            task.touch()
        except asyncio.CancelledError:
            task.status = "cancelled"
            task.touch()
        except (BlendkitClientError, BlendkitServiceError, PreviewError, StorageError) as exc:
            task.status = "failed"
            task.error_code = exc.code
            task.error = str(exc)
            task.touch()
        except Exception as exc:
            task.status = "failed"
            task.error_code = "internal_error"
            task.error = f"{type(exc).__name__}: {exc}"
            task.touch()
        finally:
            async with self._task_lock:
                self._reserved_bytes = max(0, self._reserved_bytes - task.reserved_bytes)
                task.reserved_bytes = 0
            if staging is not None:
                await asyncio.to_thread(self.storage.remove_staging, staging)

    async def start_download(
        self, candidate_ref: str, output_name: str | None = None
    ) -> dict[str, Any]:
        candidate = self._candidate(candidate_ref)
        output_name = self.storage.validate_output_name(output_name)
        expected_bytes = expected_blend_bytes(candidate.raw)
        if expected_bytes is None:
            raise BlendkitServiceError("variant_unavailable", "Blend file has no declared size")
        async with self._task_lock:
            if self._closing:
                raise BlendkitServiceError("service_closing", "Asset service is closing")
            for existing in self._downloads.values():
                if (
                    existing.candidate_ref == candidate_ref
                    and existing.output_name == output_name
                    and existing.status not in {"ready", "failed", "cancelled"}
                ):
                    return {"task_id": existing.task_id}
            published = self.storage.existing_package(candidate, output_name, expected_bytes)
            if published is not None:
                task_id = f"bkdl_{uuid.uuid4().hex}"
                task = DownloadTask(
                    task_id=task_id,
                    candidate_ref=candidate_ref,
                    output_name=output_name,
                    status="ready",
                    progress=100,
                    package_path=published["package_path"],
                )
                self._downloads[task_id] = task
                self._prune_download_tasks()
                return {"task_id": task_id}
            active = sum(
                task.status not in {"ready", "failed", "cancelled"}
                for task in self._downloads.values()
            )
            if active >= self.max_active_downloads:
                raise BlendkitServiceError("download_capacity", "Too many downloads are active")
            reservation = self.storage.require_capacity(self._reserved_bytes, expected_bytes)
            self._reserved_bytes += reservation
            task_id = f"bkdl_{uuid.uuid4().hex}"
            task = DownloadTask(
                task_id=task_id,
                candidate_ref=candidate_ref,
                output_name=output_name,
                reserved_bytes=reservation,
            )
            self._downloads[task_id] = task
            self._prune_download_tasks()
            task.runner = asyncio.create_task(self._run_download(task))
        return {"task_id": task.task_id}

    def _prune_download_tasks(self) -> None:
        terminal = [
            task
            for task in self._downloads.values()
            if task.status in {"ready", "failed", "cancelled"}
        ]
        terminal.sort(key=lambda task: task.updated_at)
        while len(self._downloads) > self.max_download_tasks and terminal:
            self._downloads.pop(terminal.pop(0).task_id, None)

    def download_status(self, task_id: str) -> dict[str, Any]:
        task = self._downloads.get(task_id)
        if task is None:
            raise BlendkitServiceError("task_not_found", "download task does not exist")
        return task.status_response()

    async def cancel_download(self, task_id: str) -> dict[str, Any]:
        task = self._downloads.get(task_id)
        if task is None:
            raise BlendkitServiceError("task_not_found", "download task does not exist")
        if task.status in {"ready", "failed", "cancelled"}:
            return task.status_response()
        if task.status in {"verifying", "publishing"}:
            raise BlendkitServiceError(
                "cancel_too_late",
                "Download has crossed the publication boundary and cannot be cancelled",
            )
        if task.remote_task_id is not None:
            try:
                await self.client.cancel_download(task.remote_task_id)
            except BlendkitClientError:
                pass
        async with self._task_lock:
            if task.status in {"ready", "failed", "cancelled"}:
                return task.status_response()
            if task.status in {"verifying", "publishing"}:
                raise BlendkitServiceError(
                    "cancel_too_late",
                    "Download crossed the publication boundary while cancellation was requested",
                )
            if task.runner is not None:
                task.runner.cancel()
            task.status = "cancelled"
            task.touch()
            return task.status_response()

    async def close(self) -> None:
        async with self._task_lock:
            if self._closing:
                return
            self._closing = True
            keepalive = self._keepalive_task
            self._keepalive_task = None
            runners = []
            for task in self._downloads.values():
                if task.runner is None or task.runner.done():
                    continue
                runners.append(task.runner)
                if task.status not in {"verifying", "publishing"}:
                    task.runner.cancel()
                    task.status = "cancelled"
                    task.touch()
        if keepalive is not None:
            keepalive.cancel()
            await asyncio.gather(keepalive, return_exceptions=True)
        if runners:
            await asyncio.gather(*runners, return_exceptions=True)
        try:
            await self.client.close()
        finally:
            try:
                await self.preview_fetcher.close()
            finally:
                if self.root_lease is not None:
                    self.root_lease.release()

    async def install(
        self,
        operation: Literal["start", "status", "cancel"],
        *,
        candidate_ref: str | None = None,
        output_name: str | None = None,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        if operation == "start":
            if candidate_ref is None:
                raise BlendkitServiceError(
                    "missing_candidate", "candidate_ref is required for start"
                )
            return await self.start_download(candidate_ref, output_name)
        if task_id is None:
            raise BlendkitServiceError("missing_task", "task_id is required for status or cancel")
        if operation == "status":
            return self.download_status(task_id)
        return await self.cancel_download(task_id)
