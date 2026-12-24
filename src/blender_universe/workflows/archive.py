"""Archive a quiescent Run without deleting its local working files.

Symlinks are preserved, not followed: external dependencies remain external.
Unix sockets are transient endpoints and are explicitly reported as omitted.
The caller owns the archive receipt; it is excluded to make retries idempotent.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import tarfile
import tempfile
from pathlib import Path
from typing import Any

from blender_universe.contracts.files import atomic_write_json

ENVIRONMENT_DIRECTORY_NAMES = frozenset({".venv", "venv", ".uv-cache", "uv-cache"})
CACHE_DIRECTORY_SUFFIXES = frozenset({(".cache", "pip"), (".cache", "uv")})


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _is_environment_directory(relative: str) -> bool:
    parts = tuple(Path(relative).parts)
    if not parts:
        return False
    agent_owned = parts[0] != "input"
    return agent_owned and (
        parts[-1] in ENVIRONMENT_DIRECTORY_NAMES
        or len(parts) >= 2 and parts[-2:] in CACHE_DIRECTORY_SUFFIXES
    )


def _pack(
    workspace: Path, target: Path, metadata_root: Path | None = None,
) -> tuple[list[str], list[str]]:
    omitted_sockets: list[str] = []
    omitted_environment_directories: list[str] = []

    with tarfile.open(target, "w", format=tarfile.PAX_FORMAT) as archive:

        def add(path: Path, relative: str) -> None:
            if relative == "orchestration/archive.json":
                return
            before = path.lstat()
            if stat.S_ISSOCK(before.st_mode):
                omitted_sockets.append(relative)
                return
            if stat.S_ISDIR(before.st_mode) and _is_environment_directory(relative):
                omitted_environment_directories.append(relative)
                return
            info = archive.gettarinfo(str(path), arcname=relative)
            if info is None:
                raise ValueError(f"Unsupported archive entry: {relative}")
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = 0
            if info.isfile() or info.islnk():
                info.mode |= 0o444
            elif info.isdir():
                info.mode |= 0o555
            if info.isfile():
                with path.open("rb") as stream:
                    archive.addfile(info, stream)
            else:
                archive.addfile(info)
            if info.isdir():
                names = sorted(child.name for child in path.iterdir())
                for name in names:
                    add(path / name, f"{relative}/{name}" if relative != "." else name)
                if names != sorted(child.name for child in path.iterdir()):
                    raise RuntimeError(f"Run changed while archiving: {relative}")
            after = path.lstat()
            if (before.st_ino, before.st_size, before.st_mtime_ns, before.st_mode) != (
                after.st_ino, after.st_size, after.st_mtime_ns, after.st_mode
            ):
                raise RuntimeError(f"Run changed while archiving: {relative}")

        add(workspace, ".")
        if metadata_root is not None and not metadata_root.is_relative_to(workspace):
            if (workspace / "control").exists():
                raise ValueError("Run control directory conflicts with external metadata")
            add(metadata_root, "control")
    return omitted_sockets, omitted_environment_directories


def archive_run(
    workspace: Path, archive_root: Path, *, metadata_root: Path | None = None,
) -> dict[str, Any]:
    """Verify and atomically publish ``<task_id>/<run_id>.tar``.

    External Controller metadata, when supplied, is stored under control/.
    Only terminal, cleaned-up Runs qualify. Existing identical archives succeed;
    a different archive at the same destination is never overwritten. Temporary
    packing uses the system temporary directory; only the completed tar is copied.
    """
    workspace = workspace.resolve(strict=True)
    archive_root = archive_root.resolve()
    if metadata_root is not None:
        metadata_root = metadata_root.resolve(strict=True)
    if archive_root.is_relative_to(workspace):
        raise ValueError("Archive destination must be outside the Run workspace")
    state_path = workspace / "orchestration/run.json"
    original_state = state_path.read_bytes()
    state = json.loads(original_state)
    if state.get("status") not in {"complete", "failed", "cancelled"}:
        raise ValueError("Only terminal Runs can be archived")
    if state.get("cleanup_errors") != []:
        raise ValueError("Run cleanup must finish successfully before archiving")
    for field in ("task_id", "run_id"):
        value = state.get(field)
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value):
            raise ValueError(f"Invalid {field} in Run state")
    destination = archive_root / state["task_id"] / f"{state['run_id']}.tar"
    with tempfile.TemporaryDirectory(prefix="blender-run-archive-") as temporary:
        tar_path = Path(temporary) / "run.tar"
        omitted_sockets, omitted_environment_directories = _pack(
            workspace, tar_path, metadata_root,
        )
        if state_path.read_bytes() != original_state:
            raise RuntimeError("Run state changed while archiving")
        packed = tar_path
        with tarfile.open(tar_path) as archive:
            for _ in archive:
                pass
        digest = _digest(packed)
        size = packed.stat().st_size
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(prefix=".archive-", dir=destination.parent)
        os.close(descriptor)
        staged = Path(temporary_name)
        try:
            shutil.copyfile(packed, staged)
            if staged.stat().st_size != size or _digest(staged) != digest:
                raise RuntimeError("Archive copy integrity verification failed")
            staged.chmod(0o644)
            with staged.open("rb+") as stream:
                os.fsync(stream.fileno())
            try:
                os.link(staged, destination)
            except FileExistsError:
                if destination.is_symlink() or not destination.is_file():
                    raise FileExistsError(f"Archive destination collision: {destination}") from None
                if destination.stat().st_size != size or _digest(destination) != digest:
                    raise FileExistsError(f"Archive destination collision: {destination}") from None
                destination.chmod(stat.S_IMODE(destination.stat().st_mode) | 0o444)
        finally:
            staged.unlink(missing_ok=True)
    return {
        "status": "archived",
        "path": str(destination),
        "sha256": digest,
        "bytes": size,
        "omitted_sockets": omitted_sockets,
        "omitted_environment_directories": omitted_environment_directories,
    }


def archive_and_record(
    workspace: Path, archive_root: Path, *, metadata_root: Path | None = None,
) -> dict[str, Any]:
    """Record a separately retryable archive outcome without altering Run state."""
    try:
        receipt = archive_run(workspace, archive_root, metadata_root=metadata_root)
    except Exception as error:
        receipt = {
            "status": "failed",
            "error": f"{type(error).__name__}: {error}",
            "archive_root": str(archive_root),
        }
    if (workspace / "orchestration/run.json").is_file():
        try:
            atomic_write_json(workspace / "orchestration/archive.json", receipt)
        except OSError as error:
            # A full/unwritable local disk must not turn an archive-only failure
            # into a failed task or hide the report from the caller.
            receipt = {**receipt, "status": "failed", "receipt_error": str(error)}
    return receipt
