from __future__ import annotations

import json
import os
import socket
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from blender_universe.workflows import archive as run_archive


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "run"
    (root / "orchestration").mkdir(parents=True)
    (root / "orchestration/run.json").write_text(json.dumps({
        "task_id": "task010", "run_id": "run001", "status": "complete", "cleanup_errors": []
    }), encoding="utf-8")
    return root


def test_archive_roundtrip_and_receipt_retry(workspace: Path, tmp_path: Path) -> None:
    home = workspace / "hermes/home"
    home.mkdir(parents=True)
    (home / ".config").mkdir()
    (home / ".config/secret").write_bytes(b"full private runtime config")
    (home / "empty").mkdir()
    (home / "script").write_bytes(b"#!/bin/sh\n")
    (home / "script").chmod(0o751)
    (workspace / "scene.blend").write_bytes(b"blend")
    (workspace / "render.png").write_bytes(b"image")
    (home.parent / "state.db").write_bytes(b"database")
    (home / "relative").symlink_to("script")
    external = tmp_path / "outside"
    external.write_bytes(b"do not archive")
    (home / "external").symlink_to(external)
    if not hasattr(socket, "AF_UNIX"):
        pytest.skip("AF_UNIX sockets are unavailable on this platform")
    endpoint = socket.socket(socket.AF_UNIX)
    try:
        endpoint.bind(str(home / "socket"))
    except OSError as error:  # e.g. macOS sun_path length limits
        endpoint.close()
        pytest.skip(f"AF_UNIX socket unavailable here: {error}")
    try:
        receipt = run_archive.archive_run(workspace, tmp_path / "afs")
    finally:
        endpoint.close()
    assert receipt["omitted_sockets"] == ["hermes/home/socket"]
    assert receipt["omitted_environment_directories"] == []
    tar_path = Path(receipt["path"])
    with tarfile.open(tar_path) as archive:
        assert archive.extractfile("scene.blend").read() == b"blend"
        assert archive.extractfile("render.png").read() == b"image"
        assert archive.extractfile("hermes/state.db").read() == b"database"
        secret = archive.extractfile("hermes/home/.config/secret")
        assert secret.read() == b"full private runtime config"
        assert archive.getmember("hermes/home/empty").isdir()
        assert archive.getmember("hermes/home/script").mode == 0o755
        assert archive.getmember("hermes/home/relative").linkname == "script"
        assert archive.getmember("hermes/home/external").issym()
        assert archive.getmember("hermes/home/external").linkname == str(external)
    (workspace / "orchestration/archive.json").write_text(json.dumps(receipt), encoding="utf-8")
    assert run_archive.archive_run(workspace, tmp_path / "afs") == receipt


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file permissions")
def test_archive_members_are_readable_without_changing_source_modes(workspace, tmp_path):
    private = workspace / "private"
    private.mkdir(mode=0o700)
    payload = private / "trajectory.json"
    payload.write_bytes(b"recorded trajectory")
    payload.chmod(0o600)
    script = private / "script"
    script.write_bytes(b"#!/bin/sh\n")
    script.chmod(0o751)
    os.link(payload, private / "trajectory-link.json")
    workspace.chmod(0o700)
    before = {path: stat.S_IMODE(path.stat().st_mode) for path in (
        workspace, private, payload, script,
    )}

    receipt = run_archive.archive_run(workspace, tmp_path / "afs")
    tar_path = Path(receipt["path"])
    with tarfile.open(tar_path) as archive:
        for member in archive:
            if member.isfile() or member.islnk():
                assert member.mode & 0o444 == 0o444
            elif member.isdir():
                assert member.mode & 0o555 == 0o555
        assert archive.getmember("private/script").mode == 0o755
        archive.extractall(tmp_path / "extracted", filter="tar")
    extracted = tmp_path / "extracted"
    assert (extracted / "private/trajectory.json").read_bytes() == payload.read_bytes()
    assert (extracted / "private/trajectory-link.json").read_bytes() == payload.read_bytes()
    assert stat.S_IMODE((extracted / "private").stat().st_mode) == 0o755
    assert all(stat.S_IMODE(path.stat().st_mode) == mode for path, mode in before.items())


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file permissions")
def test_published_archive_is_readable_with_restrictive_umask(workspace, tmp_path):
    program = (
        "import os, sys; from pathlib import Path; "
        "from blender_universe.workflows.archive import archive_run; "
        "os.umask(0o077); archive_run(Path(sys.argv[1]), Path(sys.argv[2]))"
    )
    subprocess.run(
        [sys.executable, "-c", program, str(workspace), str(tmp_path / "afs")], check=True,
    )
    destination = tmp_path / "afs/task010/run001.tar"
    assert stat.S_IMODE(destination.stat().st_mode) == 0o644


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file permissions")
def test_identical_archive_retry_repairs_read_permissions(workspace, tmp_path):
    receipt = run_archive.archive_run(workspace, tmp_path / "afs")
    destination = Path(receipt["path"])
    original = destination.read_bytes()
    stamp = destination.stat().st_mtime_ns
    destination.chmod(0o600)

    assert run_archive.archive_run(workspace, tmp_path / "afs") == receipt
    assert stat.S_IMODE(destination.stat().st_mode) == 0o644
    assert destination.read_bytes() == original
    assert destination.stat().st_mtime_ns == stamp


def test_archive_omits_task_environments_and_package_caches(
    workspace: Path, tmp_path: Path
) -> None:
    omitted = [
        workspace / "work/venv",
        workspace / "work/.venv",
        workspace / "orchestration/uv-cache",
        workspace / "orchestration/home/.cache/pip",
        workspace / "orchestration/home/.cache/uv",
        workspace / "output/venv",
    ]
    for directory in omitted:
        directory.mkdir(parents=True)
        (directory / "package.py").write_text("cached", encoding="utf-8")
    frozen_venv = workspace / "input/task/venv"
    frozen_venv.mkdir(parents=True)
    (frozen_venv / "resource.txt").write_text("kept", encoding="utf-8")
    (workspace / "work/simulate.py").parent.mkdir(exist_ok=True)
    (workspace / "work/simulate.py").write_text("print('kept')\n", encoding="utf-8")

    receipt = run_archive.archive_run(workspace, tmp_path / "afs")

    assert receipt["omitted_environment_directories"] == [
        "orchestration/home/.cache/pip",
        "orchestration/home/.cache/uv",
        "orchestration/uv-cache",
        "output/venv",
        "work/.venv",
        "work/venv",
    ]
    tar_path = Path(receipt["path"])
    with tarfile.open(tar_path) as archive:
        names = set(archive.getnames())
    assert "work/simulate.py" in names
    assert "input/task/venv/resource.txt" in names
    assert not any(
        name == omitted_path or name.startswith(f"{omitted_path}/")
        for omitted_path in receipt["omitted_environment_directories"]
        for name in names
    )


@pytest.mark.parametrize("changes", [
    {"status": "running"}, {"cleanup_errors": ["still running"]},
    {"task_id": "../outside"}, {"run_id": ".."},
])
def test_rejects_unfinished_or_invalid_run(workspace: Path, tmp_path: Path, changes: dict) -> None:
    path = workspace / "orchestration/run.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state.update(changes)
    path.write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(ValueError):
        run_archive.archive_run(workspace, tmp_path / "afs")


def test_rejects_nested_destination(workspace: Path) -> None:
    with pytest.raises(ValueError, match="outside"):
        run_archive.archive_run(workspace, workspace / "archives")


def test_collision_preserves_existing_and_source(workspace: Path, tmp_path: Path) -> None:
    receipt = run_archive.archive_run(workspace, tmp_path / "afs")
    destination = Path(receipt["path"])
    original = destination.read_bytes()
    mode = stat.S_IMODE(destination.stat().st_mode)
    (workspace / "extra").write_bytes(b"new artifact")
    with pytest.raises(FileExistsError, match="collision"):
        run_archive.archive_run(workspace, tmp_path / "afs")
    assert destination.read_bytes() == original
    assert stat.S_IMODE(destination.stat().st_mode) == mode
    assert (workspace / "extra").read_bytes() == b"new artifact"


def test_corrupt_copy_never_publishes(workspace: Path, tmp_path: Path, monkeypatch) -> None:
    def corrupt(source: Path, destination: Path) -> None:
        destination.write_bytes(b"truncated copy")

    monkeypatch.setattr(run_archive.shutil, "copyfile", corrupt)
    with pytest.raises(RuntimeError, match="integrity"):
        run_archive.archive_run(workspace, tmp_path / "afs")
    assert (workspace / "orchestration/run.json").is_file()
    assert not list((tmp_path / "afs").rglob("*.tar"))
    assert not list((tmp_path / "afs").rglob(".archive-*"))


def test_failed_receipt_can_retry_without_changing_run(workspace: Path, tmp_path: Path) -> None:
    state = (workspace / "orchestration/run.json").read_bytes()
    failed = run_archive.archive_and_record(workspace, workspace / "invalid")
    assert failed["status"] == "failed"
    assert "ValueError" in failed["error"]
    succeeded = run_archive.archive_and_record(workspace, tmp_path / "afs")
    assert succeeded["status"] == "archived"
    assert run_archive.archive_and_record(workspace, tmp_path / "afs") == succeeded
    assert (workspace / "orchestration/run.json").read_bytes() == state
    receipt = workspace / "orchestration/archive.json"
    assert json.loads(receipt.read_text(encoding="utf-8")) == succeeded


def test_receipt_error_is_reported_without_changing_task(workspace, tmp_path, monkeypatch):
    before = (workspace / "orchestration/run.json").read_bytes()

    def disk_full(*args):
        raise OSError("disk full")

    monkeypatch.setattr(run_archive, "atomic_write_json", disk_full)
    report = run_archive.archive_and_record(workspace, tmp_path / "afs")
    assert report["status"] == "failed"
    assert report["receipt_error"] == "disk full"
    assert Path(report["path"]).is_file()
    assert (workspace / "orchestration/run.json").read_bytes() == before


def test_missing_workspace_does_not_create_a_fake_run(tmp_path):
    missing = tmp_path / "absent"
    assert run_archive.archive_and_record(missing, tmp_path / "afs")["status"] == "failed"
    assert not missing.exists()


def test_archive_includes_external_control_without_exposing_it_in_run(
    workspace: Path, tmp_path: Path,
) -> None:
    control = tmp_path / "private-control"
    (control / "benchmark").mkdir(parents=True)
    (control / "task.json").write_bytes(b"private task rules")
    (control / "benchmark/rubric.yaml").write_bytes(b"scoring rubric")
    receipt = run_archive.archive_and_record(
        workspace, tmp_path / "archives", metadata_root=control,
    )
    assert receipt["status"] == "archived"
    assert not (workspace / "control").exists()
    with tarfile.open(receipt["path"]) as archive:
        assert archive.extractfile("control/task.json").read() == b"private task rules"
        assert archive.extractfile("control/benchmark/rubric.yaml").read() == b"scoring rubric"
    assert run_archive.archive_run(
        workspace, tmp_path / "archives", metadata_root=control,
    ) == receipt
