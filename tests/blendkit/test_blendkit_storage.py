from __future__ import annotations

import errno
import gzip
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
import zstandard

from blender_universe.blendkit.models import AssetCandidate, AssetPreview
from blender_universe.blendkit.storage import AssetStorage, DownloadRootLease, StorageError, _rename_no_replace


def candidate(
    *,
    base: str = "base-1",
    version: str = "version-1",
    snapshot: str = "a",
) -> AssetCandidate:
    raw = {
        "assetBaseId": base,
        "id": version,
        "versionNumber": 2,
        "displayName": "Wooden Chair",
        "assetType": "model",
        "license": "royalty_free",
        "isFree": True,
        "author": {"id": "7", "fullName": "Asset Author"},
    }
    return AssetCandidate(
        reference="bkcand_test",
        selection_snapshot={"identity": {"asset_version_id": version}},
        created_at=datetime.now(UTC),
        raw=raw,
    )


def blend_file(path: Path, body: bytes = b"payload") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"BLENDER" + body)
    return path


def compressed_blend_file(path: Path, codec: str) -> Path:
    payload = b"BLENDER-v402" + b"payload" * 64
    if codec == "gzip":
        encoded = gzip.compress(payload)
    else:
        encoded = zstandard.ZstdCompressor().compress(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded)
    return path


def preview_file(storage: AssetStorage, candidate_ref: str = "bkcand_test") -> AssetPreview:
    path = storage.root / ".previews" / "preview.jpg"
    path.parent.mkdir(exist_ok=True)
    data = b"\xff\xd8normalized-preview"
    path.write_bytes(data)
    return AssetPreview(
        candidate_ref=candidate_ref,
        kind="full",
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


@pytest.mark.parametrize("value", ["../escape", "a/b", ".hidden", "with space", "", "a.blend"])
def test_output_name_is_a_safe_stem(tmp_path: Path, value: str) -> None:
    storage = AssetStorage(tmp_path)
    with pytest.raises(StorageError, match="output_name"):
        storage.validate_output_name(value)


def test_storage_removes_abandoned_staging_and_clean_removes_all_caches(tmp_path: Path) -> None:
    root = tmp_path / "assets"
    abandoned = root / ".staging/abandoned"
    abandoned.mkdir(parents=True)
    (abandoned / "partial.blend").write_bytes(b"partial")
    abandoned_publish = root / ".publish-abandoned"
    abandoned_publish.mkdir()
    (abandoned_publish / "partial.blend").write_bytes(b"partial")

    storage = AssetStorage(root)
    storage.clean_abandoned_staging()
    (root / ".search").mkdir()
    (root / ".search/result.json").write_text("{}")
    (root / ".previews").mkdir()
    (root / ".previews/image.jpg").write_bytes(b"image")
    published = root / "published"
    published.mkdir()
    (published / "asset.blend").write_bytes(b"BLENDER")

    assert not abandoned.exists()
    assert not abandoned_publish.exists()
    storage.clean()

    assert list(storage.staging_root.iterdir()) == []
    assert not (root / ".search").exists()
    assert not (root / ".previews").exists()
    assert (published / "asset.blend").is_file()


def test_publish_creates_package_manifest_and_never_silently_overwrites(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    staging = storage.create_staging("first")
    source = blend_file(staging / "remote" / "source.blend")

    preview = preview_file(storage)
    published = storage.publish(
        candidate(), staging, str(source), "hero_chair", source.stat().st_size, preview
    )

    assert published["cache"] == "miss"
    assert published["payload_path"].name == "hero_chair.blend"
    assert published["preview_path"].name == "preview.jpg"
    manifest = json.loads(published["manifest_path"].read_text(encoding="utf-8"))
    assert manifest["payload_path"] == "hero_chair.blend"
    assert manifest["asset_base_id"] == "base-1"
    assert manifest["asset_version_id"] == "version-1"
    assert {
        "client_trust",
        "requested_variant",
        "resolved_variant",
        "download_identity",
        "verification",
    }.isdisjoint(manifest)

    cache_hit = storage.publish(candidate(), staging, "unused", "hero_chair", preview=preview)
    assert cache_hit["cache"] == "hit"

    other_staging = storage.create_staging("other")
    other = blend_file(other_staging / "other.blend", b"different")
    with pytest.raises(StorageError) as exc:
        storage.publish(
            candidate(base="base-2"),
            other_staging,
            str(other),
            "hero_chair",
            preview=preview,
        )
    assert exc.value.code == "name_conflict"
    assert published["payload_path"].read_bytes() == b"BLENDERpayload"


def test_publish_rejects_escape_bad_magic_and_size_mismatch(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    preview = preview_file(storage)
    staging = storage.create_staging("escape")
    escaped = blend_file(tmp_path / "outside.blend")
    with pytest.raises(StorageError) as exc:
        storage.publish(candidate(), staging, str(escaped), "escape", preview=preview)
    assert exc.value.code == "download_escape"

    bad_staging = storage.create_staging("bad")
    bad = bad_staging / "bad.blend"
    bad.write_bytes(b"not-a-blend")
    with pytest.raises(StorageError) as exc:
        storage.publish(candidate(), bad_staging, str(bad), "bad", preview=preview)
    assert exc.value.code == "asset_unreadable"

    size_staging = storage.create_staging("size")
    sized = blend_file(size_staging / "size.blend")
    with pytest.raises(StorageError) as exc:
        storage.publish(
            candidate(),
            size_staging,
            str(sized),
            "size",
            sized.stat().st_size + 1,
            preview,
        )
    assert exc.value.code == "transfer_unverified"


@pytest.mark.parametrize("codec", ["gzip", "zstd"])
def test_publish_accepts_supported_compressed_blend_headers(tmp_path: Path, codec: str) -> None:
    storage = AssetStorage(tmp_path / "assets")
    staging = storage.create_staging(codec)
    source = compressed_blend_file(staging / f"{codec}.blend", codec)
    preview = preview_file(storage)

    published = storage.publish(
        candidate(), staging, str(source), f"compressed-{codec}", source.stat().st_size, preview
    )

    assert published["cache"] == "miss"


def test_publish_rejects_payload_and_preview_symlinks(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    staging = storage.create_staging("symlinks")
    real_payload = blend_file(staging / "real.blend")
    linked_payload = staging / "linked.blend"
    linked_payload.symlink_to(real_payload)
    preview = preview_file(storage)

    with pytest.raises(StorageError) as payload_error:
        storage.publish(candidate(), staging, str(linked_payload), "linked-payload", preview=preview)
    assert payload_error.value.code == "transfer_unverified"

    real_preview = preview.path
    linked_preview = real_preview.with_name("linked-preview.jpg")
    linked_preview.symlink_to(real_preview)
    linked = AssetPreview(**{**preview.__dict__, "path": linked_preview})
    with pytest.raises(StorageError) as preview_error:
        storage.publish(candidate(), staging, str(real_payload), "linked-preview", preview=linked)
    assert preview_error.value.code == "preview_unverified"


def test_mutable_selection_snapshot_does_not_break_stable_download_cache(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    staging = storage.create_staging("stable")
    source = blend_file(staging / "source.blend")
    preview = preview_file(storage)
    storage.publish(candidate(snapshot="a"), staging, str(source), "stable", preview=preview)

    hit = storage.publish(candidate(snapshot="b"), staging, "unused", "stable", preview=preview)

    assert hit["cache"] == "hit"


def test_existing_symlink_package_is_never_followed_or_overwritten(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    preview = preview_file(storage)
    outside = tmp_path / "outside"
    outside.mkdir()
    (storage.root / "linked").symlink_to(outside, target_is_directory=True)
    staging = storage.create_staging("linked")
    source = blend_file(staging / "source.blend")

    with pytest.raises(StorageError) as exc:
        storage.publish(candidate(), staging, str(source), "linked", preview=preview)

    assert exc.value.code == "name_conflict"
    assert list(outside.iterdir()) == []


def test_existing_package_does_not_follow_symlinked_files(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    package = storage.root / "linked"
    package.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    blend_file(outside / "linked.blend")
    (outside / "preview.jpg").write_bytes(b"\xff\xd8preview")
    (outside / "manifest.json").write_text(
        json.dumps(
            {
                "asset_base_id": "base-1",
                "asset_version_id": "version-1",
                "payload_path": "linked.blend",
                "bytes": (outside / "linked.blend").stat().st_size,
            }
        )
    )
    for name in ("linked.blend", "preview.jpg", "manifest.json"):
        (package / name).symlink_to(outside / name)

    assert storage.existing_package(candidate(), "linked") is None


def test_publish_replaces_partial_package_for_same_asset(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    package = storage.root / "stable"
    package.mkdir()
    (package / "manifest.json").write_text(
        json.dumps({"asset_base_id": "base-1", "asset_version_id": "version-1"})
    )
    staging = storage.create_staging("replacement")
    source = blend_file(staging / "source.blend")

    published = storage.publish(
        candidate(), staging, str(source), "stable", preview=preview_file(storage)
    )

    assert published["cache"] == "miss"
    assert published["payload_path"].read_bytes() == b"BLENDERpayload"


def test_storage_quota_counts_published_packages_and_reserved_downloads(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    preview = preview_file(storage)
    staging = storage.create_staging("quota")
    source = blend_file(staging / "source.blend")
    storage.publish(
        candidate(), staging, str(source), "first", source.stat().st_size, preview
    )
    storage.max_total_bytes = storage.published_bytes() + 9

    with pytest.raises(StorageError) as exc:
        storage.require_capacity(0, 10)

    assert exc.value.code == "storage_quota"


def test_internal_search_cache_is_pruned_without_touching_published_packages(tmp_path: Path) -> None:
    storage = AssetStorage(tmp_path / "assets")
    cache = storage.root / ".search"
    cache.mkdir()
    (cache / "old.webp").write_bytes(b"x" * 8)
    package = storage.root / "kept"
    package.mkdir()
    (package / "asset.blend").write_bytes(b"BLENDERpayload")

    storage.prune_internal_cache(cache, max_bytes=0)

    assert not (cache / "old.webp").exists()
    assert (package / "asset.blend").is_file()


def test_download_root_has_one_process_writer_lease(tmp_path: Path) -> None:
    first = DownloadRootLease(tmp_path)
    try:
        with pytest.raises(StorageError) as exc:
            DownloadRootLease(tmp_path)
        assert exc.value.code == "download_root_in_use"
    finally:
        first.release()

    second = DownloadRootLease(tmp_path)
    second.release()


def test_directory_commit_never_replaces_existing_empty_destination(tmp_path: Path) -> None:
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    (source / "payload").write_text("source")

    with pytest.raises(OSError) as exc:
        _rename_no_replace(source, destination)

    assert exc.value.errno in {errno.EEXIST, errno.ENOTEMPTY}
    assert (source / "payload").read_text() == "source"
    assert list(destination.iterdir()) == []
