from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from blender_universe.blendkit.models import AssetPreview
from blender_universe.blendkit.service import BlendkitService, BlendkitServiceError
from blender_universe.blendkit.storage import AssetStorage, DownloadRootLease


class FakeClient:
    def __init__(self, records: list[dict[str, Any]]) -> None:
        self.records = records
        self.download_paths: dict[str, str] = {}
        self.cancelled: list[str] = []
        self.poll_count = 0

    async def search_models(self, query: str, limit: int) -> list[dict[str, Any]]:
        return self.records[:limit]

    async def start_model_download(self, asset: dict[str, Any], staging: Path) -> str:
        remote_id = f"remote-{asset['id']}"
        path = staging / "provider" / "asset.blend"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"BLENDER" + str(asset["id"]).encode())
        self.download_paths[remote_id] = str(path)
        return remote_id

    async def refresh_model(self, asset_base_id: str) -> dict[str, Any] | None:
        return next(
            (item for item in self.records if str(item.get("assetBaseId")) == asset_base_id),
            None,
        )

    async def wait_for_task(self, task_id: str, timeout: float | None = None) -> dict[str, Any]:
        return {
            "status": "finished",
            "result": {"file_paths": [self.download_paths[task_id]]},
        }

    async def cancel_download(self, task_id: str) -> None:
        self.cancelled.append(task_id)

    async def close(self) -> None:
        pass

    async def ensure_subscribed(self) -> None:
        pass

    async def _poll_report(self) -> None:
        self.poll_count += 1


class FakePreviewFetcher:
    def __init__(self, root: Path) -> None:
        self.root = root / ".previews"
        self.root.mkdir(exist_ok=True)

    async def fetch(self, candidate, kind: str = "full") -> AssetPreview:
        data = b"\xff\xd8normalized-preview"
        path = self.root / f"{candidate.asset_version_id}-{kind}.jpg"
        path.write_bytes(data)
        return AssetPreview(
            candidate_ref=candidate.reference,
            kind=kind,
            path=path,
            source_field="thumbnailMiddleUrl",
            fetched_at=datetime.now(UTC),
            original_mime_type="image/jpeg",
            original_bytes=len(data),
            normalized_mime_type="image/jpeg",
            width=512,
            height=512,
            normalized_bytes=len(data),
        )

    async def close(self) -> None:
        pass


def make_service(tmp_path: Path, client: FakeClient, **kwargs) -> BlendkitService:
    return BlendkitService(
        client,  # type: ignore[arg-type]
        AssetStorage(tmp_path),
        preview_fetcher=FakePreviewFetcher(tmp_path),  # type: ignore[arg-type]
        **kwargs,
    )


def record(
    *,
    base: str = "base-1",
    version: str = "version-1",
    is_free: bool = True,
    can_download: bool = True,
    file_type: str = "blend",
) -> dict[str, Any]:
    size = len(b"BLENDER" + version.encode())
    return {
        "assetBaseId": base,
        "id": version,
        "versionNumber": 1,
        "assetType": "model",
        "displayName": "Wooden Chair",
        "description": "A chair from the provider.",
        "author": {"id": 4, "fullName": "Author"},
        "license": "royalty_free",
        "isFree": is_free,
        "canDownload": can_download,
        "sourceAppName": "blender",
        "sourceAppVersion": "4.2.0",
        "thumbnailMiddleUrl": "https://public.blenderkit.com/preview.jpg",
        "tags": ["chair", "wood"],
        "dictParameters": {
            "faceCount": 12,
            "dimensionX": 1,
            "dimensionY": 2,
            "dimensionZ": 3,
            "uv": True,
        },
        "files": [
            {
                "fileType": file_type,
                "downloadUrl": "https://provider.invalid/signed-url-endpoint",
                "fileUploadSize": size,
            }
        ],
    }


@pytest.mark.asyncio
async def test_search_filters_to_anonymous_free_downloadable_blend_models(tmp_path: Path) -> None:
    client = FakeClient(
        [
            record(),
            record(version="paid", is_free=False),
            record(version="login", can_download=False),
            record(version="zip", file_type="zip_file"),
        ]
    )
    service = make_service(tmp_path, client)

    result = await service.search("wood chair", 10)

    assert len(result["candidates"]) == 1
    selected = result["candidates"][0]
    assert set(selected) == {
        "ref",
        "name",
        "dimensions",
        "faces",
        "objects",
        "textures",
        "download_mb",
    }
    assert "downloadUrl" not in json.dumps(selected)
    assert selected["dimensions"] == [1.0, 2.0, 3.0]
    assert selected["faces"] == 12
    assert selected["objects"] is None
    assert selected["download_mb"] == 0.0
    assert len(json.dumps(selected, separators=(",", ":"))) <= 350


@pytest.mark.asyncio
async def test_authenticated_search_can_return_non_free_entitled_model(tmp_path: Path) -> None:
    client = FakeClient([record(is_free=False, can_download=True)])
    client.authenticated = True
    service = make_service(tmp_path, client)

    result = await service.search("chair")
    selected = result["candidates"][0]

    assert selected["ref"] in service._candidates
    assert service._candidates[selected["ref"]].raw["isFree"] is False


@pytest.mark.asyncio
async def test_search_response_has_one_bounded_candidate_card_per_result(tmp_path: Path) -> None:
    service = make_service(
        tmp_path,
        FakeClient(
            [
                record(base=f"base-{index}", version=f"version-{index}")
                for index in range(10)
            ]
        ),
    )

    result = await service.search("chair", 10)
    encoded = json.dumps(result, separators=(",", ":"))

    assert len(result["candidates"]) == 10
    assert len(encoded) <= 3_500
    assert all("license" not in candidate for candidate in result["candidates"])
    assert "sha256" not in encoded


@pytest.mark.asyncio
async def test_search_response_only_adds_positive_risks(tmp_path: Path) -> None:
    safe = record(version="safe")
    risky = record(version="risky")
    risky["dictParameters"].update({"animated": True, "rig": True, "simulation": True})
    service = make_service(tmp_path, FakeClient([safe, risky]))

    candidates = (await service.search("chair", 2))["candidates"]

    assert "risks" not in candidates[0]
    assert candidates[1]["risks"] == ["animated", "rigged", "simulation"]


@pytest.mark.asyncio
async def test_search_rejects_provider_query_token_injection(tmp_path: Path) -> None:
    service = make_service(tmp_path, FakeClient([record()]))
    with pytest.raises(BlendkitServiceError) as exc:
        await service.search("chair asset_type:scene")
    assert exc.value.code == "invalid_query"


@pytest.mark.asyncio
async def test_search_fails_closed_on_string_booleans_unknown_license_and_missing_ids(
    tmp_path: Path,
) -> None:
    string_flags = record()
    string_flags["isFree"] = "false"
    string_flags["canDownload"] = "false"
    unknown_license = record(version="unknown")
    unknown_license["license"] = "unknown"
    missing_id = record(version="missing")
    missing_id["assetBaseId"] = ""
    malformed_id = record(version="malformed")
    malformed_id["id"] = {"not": "an identifier"}
    rejected_preview = record(version="preview")
    rejected_preview["thumbnailMiddleUrl"] = "https://example.com/preview.jpg"
    service = make_service(
        tmp_path,
        FakeClient([string_flags, unknown_license, missing_id, malformed_id, rejected_preview]),
    )

    assert (await service.search("chair"))["candidates"] == []


@pytest.mark.asyncio
async def test_download_start_status_publish_and_name_conflict(tmp_path: Path) -> None:
    client = FakeClient([record()])
    service = make_service(tmp_path, client)
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]

    started = await service.install("start", candidate_ref=candidate_ref, output_name="hero_chair")
    assert set(started) == {"task_id"}
    task = service._downloads[started["task_id"]]
    await task.runner
    ready = await service.install("status", task_id=task.task_id)

    assert ready["status"] == "ready"
    assert set(ready) == {"status", "package_path"}
    package = Path(ready["package_path"])
    manifest_path = package / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    payload_path = package / manifest["payload_path"]
    assert payload_path.name == "hero_chair.blend"
    assert payload_path.is_file()
    assert (package / "preview.jpg").is_file()
    assert manifest["license"] == "royalty_free"
    assert not list((tmp_path / ".staging").iterdir())

    client.records = [record(base="other", version="version-2")]
    other_ref = (await service.search("chair"))["candidates"][0]["ref"]
    second = await service.install("start", candidate_ref=other_ref, output_name="hero_chair")
    second_task = service._downloads[second["task_id"]]
    await second_task.runner
    failed = service.download_status(second_task.task_id)
    assert set(failed) == {"status", "code", "message"}
    assert failed["status"] == "failed"
    assert failed["code"] == "name_conflict"
    assert payload_path.read_bytes() == b"BLENDERversion-1"


@pytest.mark.asyncio
async def test_download_rechecks_current_entitlement_and_selected_version(tmp_path: Path) -> None:
    client = BlockingClient([record()])
    service = make_service(tmp_path, client)
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]
    client.records[0]["canDownload"] = False

    started = await service.install("start", candidate_ref=candidate_ref)
    task = service._downloads[started["task_id"]]
    await task.runner

    assert task.status == "failed"
    assert task.error_code == "entitlement_changed"
    assert task.remote_task_id is None


@pytest.mark.asyncio
async def test_candidate_snapshot_is_immutable_when_provider_record_changes_in_place(
    tmp_path: Path,
) -> None:
    client = FakeClient([record()])
    service = make_service(tmp_path, client)
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]
    candidate = service._candidates[candidate_ref]
    original_version = candidate.asset_version_id
    original_bytes = candidate.raw["files"][0]["fileUploadSize"]
    client.records[0]["id"] = "replacement-version"
    client.records[0]["files"][0]["fileUploadSize"] = original_bytes + 10

    started = await service.install("start", candidate_ref=candidate_ref)
    task = service._downloads[started["task_id"]]
    await task.runner

    assert candidate.asset_version_id == original_version
    assert candidate.raw["files"][0]["fileUploadSize"] == original_bytes
    assert task.status == "failed"
    assert task.error_code == "search_stale"


@pytest.mark.asyncio
async def test_install_reuses_matching_asset_version(
    tmp_path: Path,
) -> None:
    client = FakeClient([record()])
    service = make_service(tmp_path, client)
    first_ref = (await service.search("chair"))["candidates"][0]["ref"]
    first_started = await service.install("start", candidate_ref=first_ref, output_name="stable")
    first_task = service._downloads[first_started["task_id"]]
    await first_task.runner
    assert first_task.status == "ready"
    first_download_count = len(client.download_paths)

    client.records[0]["description"] = "Updated mutable catalog description"
    second_ref = (await service.search("chair"))["candidates"][0]["ref"]
    second_started = await service.install("start", candidate_ref=second_ref, output_name="stable")
    second_status = await service.install("status", task_id=second_started["task_id"])

    assert second_status == {
        "status": "ready",
        "package_path": str(tmp_path / "stable"),
    }
    assert len(client.download_paths) == first_download_count


@pytest.mark.asyncio
async def test_download_rejects_invalid_name_before_starting_task(tmp_path: Path) -> None:
    service = make_service(tmp_path, FakeClient([record()]))
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]
    with pytest.raises(Exception, match="output_name"):
        await service.install("start", candidate_ref=candidate_ref, output_name="../escape")


@pytest.mark.asyncio
async def test_download_requires_operation_specific_identifiers(tmp_path: Path) -> None:
    service = make_service(tmp_path, FakeClient([]))
    with pytest.raises(BlendkitServiceError) as exc:
        await service.install("start")
    assert exc.value.code == "missing_candidate"
    with pytest.raises(BlendkitServiceError) as exc:
        await service.install("status")
    assert exc.value.code == "missing_task"


def test_service_enforces_single_writer_for_download_root(tmp_path: Path) -> None:
    first = make_service(tmp_path, FakeClient([]))
    try:
        with pytest.raises(Exception, match="writer"):
            make_service(tmp_path, FakeClient([]))
    finally:
        first.root_lease.release()


def test_service_releases_root_lease_when_preview_initialization_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_preview(*args, **kwargs):
        raise RuntimeError("preview init failed")

    monkeypatch.setattr("blender_universe.blendkit.service.PreviewFetcher", fail_preview)
    with pytest.raises(RuntimeError, match="preview init"):
        BlendkitService(FakeClient([]), AssetStorage(tmp_path))  # type: ignore[arg-type]

    lease = DownloadRootLease(tmp_path)
    lease.release()


@pytest.mark.asyncio
async def test_service_start_runs_and_close_stops_keepalive(tmp_path: Path) -> None:
    client = FakeClient([])
    service = make_service(tmp_path, client)

    await service.start()
    await asyncio.sleep(0)

    assert client.poll_count >= 1
    await service.close()
    assert service._keepalive_task is None


class BlockingClient(FakeClient):
    def __init__(self, records: list[dict[str, Any]]) -> None:
        super().__init__(records)
        self.release = asyncio.Event()

    async def wait_for_task(self, task_id: str, timeout: float | None = None) -> dict[str, Any]:
        await self.release.wait()
        return await super().wait_for_task(task_id, timeout)


class CancellationRaceClient(FakeClient):
    def __init__(self, records: list[dict[str, Any]]) -> None:
        super().__init__(records)
        self.remote_finished = asyncio.Event()
        self.cancel_started = asyncio.Event()
        self.cancel_returns = asyncio.Event()

    async def wait_for_task(self, task_id: str, timeout: float | None = None) -> dict[str, Any]:
        await self.remote_finished.wait()
        return await super().wait_for_task(task_id, timeout)

    async def cancel_download(self, task_id: str) -> None:
        self.cancel_started.set()
        await self.cancel_returns.wait()
        await super().cancel_download(task_id)


@pytest.mark.asyncio
async def test_download_can_be_cancelled(tmp_path: Path) -> None:
    client = BlockingClient([record()])
    service = make_service(tmp_path, client)
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]
    started = await service.install("start", candidate_ref=candidate_ref)
    task = service._downloads[started["task_id"]]
    for _ in range(20):
        if task.remote_task_id is not None:
            break
        await asyncio.sleep(0)

    cancelled = await service.install("cancel", task_id=task.task_id)
    await asyncio.sleep(0)

    assert cancelled["status"] == "cancelled"
    assert client.cancelled == [task.remote_task_id]


@pytest.mark.asyncio
async def test_duplicate_active_download_is_deduplicated_and_capacity_is_bounded(
    tmp_path: Path,
) -> None:
    client = BlockingClient([record(), record(base="other", version="version-2")])
    service = make_service(tmp_path, client, max_active_downloads=1)
    results = (await service.search("chair", 2))["candidates"]
    first = await service.install("start", candidate_ref=results[0]["ref"])
    duplicate = await service.install("start", candidate_ref=results[0]["ref"])
    assert duplicate["task_id"] == first["task_id"]

    with pytest.raises(BlendkitServiceError) as exc:
        await service.install("start", candidate_ref=results[1]["ref"])
    assert exc.value.code == "download_capacity"
    await service.install("cancel", task_id=first["task_id"])


@pytest.mark.asyncio
async def test_cancel_is_rejected_after_publication_boundary(tmp_path: Path) -> None:
    service = make_service(tmp_path, FakeClient([record()]))
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]
    started = await service.install("start", candidate_ref=candidate_ref)
    task = service._downloads[started["task_id"]]
    task.status = "publishing"

    with pytest.raises(BlendkitServiceError) as exc:
        await service.install("cancel", task_id=task.task_id)
    assert exc.value.code == "cancel_too_late"
    task.runner.cancel()


@pytest.mark.asyncio
async def test_cancel_rechecks_state_after_provider_await(tmp_path: Path) -> None:
    client = CancellationRaceClient([record()])
    service = make_service(tmp_path, client)
    candidate_ref = (await service.search("chair"))["candidates"][0]["ref"]
    started = await service.install("start", candidate_ref=candidate_ref)
    task = service._downloads[started["task_id"]]
    for _ in range(20):
        if task.remote_task_id is not None:
            break
        await asyncio.sleep(0)

    cancellation = asyncio.create_task(service.install("cancel", task_id=task.task_id))
    await client.cancel_started.wait()
    client.remote_finished.set()
    for _ in range(100):
        if task.status == "ready":
            break
        await asyncio.sleep(0.001)
    assert task.status == "ready"
    client.cancel_returns.set()

    result = await cancellation

    assert result["status"] == "ready"
    assert Path(result["package_path"]).is_dir()
