"""Read current tar archives and historical zstd frames without extracting them."""

from __future__ import annotations

import hashlib
import tarfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import zstandard

ARCHIVE_SUFFIXES = (".tar", ".tar.zst", ".tar.zstd")


def archive_stem(path: Path) -> str:
    for suffix in ARCHIVE_SUFFIXES:
        if path.name.endswith(suffix):
            return path.name.removesuffix(suffix)
    raise ValueError(f"Unsupported archive format: {path}")


def _check_tar_end(size: int, tail: bytes) -> None:
    if size < 1024 or size % 512 or tail[-1024:] != bytes(1024):
        raise ValueError("Truncated or invalid tar archive")


def tar_digest(path: Path) -> str:
    """Hash uncompressed bytes, rejecting incomplete frames and missing tar EOF.

    zstandard's stream_reader can silently accept a missing frame trailer. Use
    the explicit frame EOF contract for legacy verification, including frames
    concatenated by older writers. No uncompressed temporary file is needed.
    """
    digest = hashlib.sha256()
    size, tail = 0, b""
    decoder = None
    compressed = not path.name.endswith(".tar")
    saw_frame = False
    with path.open("rb") as source:
        while chunk := source.read(16 * 1024):
            pending = chunk
            while pending:
                if compressed:
                    if decoder is None:
                        decoder = zstandard.ZstdDecompressor().decompressobj()
                    payload = decoder.decompress(pending)
                    pending = decoder.unused_data
                    if decoder.eof:
                        saw_frame = True
                        decoder = None
                else:
                    payload, pending = pending, b""
                digest.update(payload)
                size += len(payload)
                tail = (tail + payload)[-1024:]
    if compressed and (decoder is not None or not saw_frame):
        raise ValueError("Truncated zstd archive")
    _check_tar_end(size, tail)
    return digest.hexdigest()


@contextmanager
def open_archive(path: Path) -> Iterator[tarfile.TarFile]:
    """Yield a streaming tar reader; fully validate even an early manifest read."""
    path = Path(path)
    archive_stem(path)
    if path.name.endswith(".tar"):
        with path.open("rb") as source:
            source.seek(-min(1024, path.stat().st_size), 2)
            _check_tar_end(path.stat().st_size, source.read())
        with tarfile.open(path, mode="r|", bufsize=1024 * 1024) as archive:
            yield archive
        return
    # Only historical archives pay the extra decoding pass. A short/truncated
    # stream must fail even when the requested manifest precedes its trailer.
    tar_digest(path)
    with path.open("rb") as source:
        with zstandard.ZstdDecompressor().stream_reader(source, read_across_frames=True) as reader:
            with tarfile.open(fileobj=reader, mode="r|", bufsize=1024 * 1024) as archive:
                yield archive
                while reader.read(1024 * 1024):
                    pass


def find_archive(directory: Path, identity: str) -> Path | None:
    """Prefer plain tar, accepting duplicate formats only for identical tar bytes."""
    matches = [directory / f"{identity}{suffix}" for suffix in ARCHIVE_SUFFIXES]
    matches = [path for path in matches if path.exists() or path.is_symlink()]
    if len(matches) > 1 and len({tar_digest(path) for path in matches}) != 1:
        raise ValueError(f"Archive format identity collision: {directory / identity}")
    return matches[0] if matches else None


def archive_paths(directory: Path, pattern: str = "*") -> list[Path]:
    """Discover mixed-format archives once per directory and logical identity."""
    identities = {
        path.with_name(archive_stem(path))
        for suffix in ARCHIVE_SUFFIXES
        for path in directory.glob(f"{pattern}{suffix}")
        if path.is_file()
    }
    return [
        path for identity in sorted(identities)
        if (path := find_archive(identity.parent, identity.name)) is not None
    ]
