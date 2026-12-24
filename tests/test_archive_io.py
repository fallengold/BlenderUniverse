from __future__ import annotations

import hashlib
import io
import tarfile

import pytest
import zstandard

from blender_universe.archive_io import (
    archive_paths,
    archive_stem,
    find_archive,
    open_archive,
    tar_digest,
)


def payload(value=b"retained pixels"):
    result = io.BytesIO()
    with tarfile.open(fileobj=result, mode="w") as archive:
        for name, data in [("manifest.json", b"{}"), ("media/image.png", value)]:
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    return result.getvalue()


@pytest.mark.parametrize("suffix", [".tar", ".tar.zst", ".tar.zstd"])
def test_reads_plain_and_historical_archives_without_extraction(tmp_path, suffix):
    raw = payload()
    path = tmp_path / ("run.tar" + suffix)
    path.write_bytes(raw if suffix == ".tar" else zstandard.ZstdCompressor().compress(raw))
    with open_archive(path) as archive:
        restored = {m.name: archive.extractfile(m).read() for m in archive}
    assert restored == {"manifest.json": b"{}", "media/image.png": b"retained pixels"}
    assert archive_stem(path) == "run.tar"
    assert tar_digest(path) == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("suffix", [".tar", ".tar.zst", ".tar.zstd"])
def test_truncation_is_detected_even_for_early_manifest_read(tmp_path, suffix):
    raw = payload(bytes(range(256)) * 4096)
    encoded = raw if suffix == ".tar" else zstandard.ZstdCompressor().compress(raw)
    path = tmp_path / ("run" + suffix)
    path.write_bytes(encoded[:-1])
    with pytest.raises((ValueError, zstandard.ZstdError)):
        with open_archive(path) as archive:
            assert archive.extractfile(next(iter(archive))).read() == b"{}"


def test_legacy_checksum_corruption_is_not_silently_accepted(tmp_path):
    encoded = bytearray(zstandard.ZstdCompressor(write_checksum=True).compress(payload()))
    encoded[-1] ^= 1
    path = tmp_path / "run.tar.zst"
    path.write_bytes(encoded)
    with pytest.raises(zstandard.ZstdError):
        with open_archive(path):
            pass


def test_concatenated_legacy_frames_are_read_and_truncation_rejected(tmp_path):
    raw = payload(bytes(range(256)) * 4096)
    compressor = zstandard.ZstdCompressor()
    encoded = compressor.compress(raw[:1024]) + compressor.compress(raw[1024:])
    path = tmp_path / "run.tar.zst"
    path.write_bytes(encoded)
    with open_archive(path) as archive:
        assert [m.name for m in archive] == ["manifest.json", "media/image.png"]
    path.write_bytes(encoded[:-1])
    with pytest.raises((ValueError, zstandard.ZstdError)):
        with open_archive(path):
            pass


def test_mixed_format_discovery_deduplicates_identical_archives(tmp_path):
    raw = payload()
    plain = tmp_path / "package[1].tar"
    plain.write_bytes(raw)
    for suffix in [".tar.zst", ".tar.zstd"]:
        (tmp_path / ("package[1]" + suffix)).write_bytes(zstandard.ZstdCompressor().compress(raw))
    assert archive_paths(tmp_path) == [plain]
    assert find_archive(tmp_path, "package[1]") == plain
    assert find_archive(tmp_path, "absent") is None


def test_mixed_format_collision_is_explicit(tmp_path):
    (tmp_path / "package.tar").write_bytes(payload())
    (tmp_path / "package.tar.zst").write_bytes(
        zstandard.ZstdCompressor().compress(payload(b"other"))
    )
    with pytest.raises(ValueError, match="identity collision"):
        archive_paths(tmp_path)
