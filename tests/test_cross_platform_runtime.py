from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path, PurePosixPath

import pytest
from conftest import INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config
from blender_universe.runners import hermes
from blender_universe.workflows.rollout import RolloutController


def test_plugin_copy_on_windows(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    (source / "plugin.yaml").write_text("name: test", encoding="utf-8")
    (source / "nested").mkdir()
    (source / "nested/code.py").write_text("pass", encoding="utf-8")
    monkeypatch.setattr(hermes, "_IS_WINDOWS", True)
    destination = tmp_path / "installed"
    hermes._install_plugin(source, destination)
    assert not destination.is_symlink()
    assert (destination / "nested/code.py").read_text(encoding="utf-8") == "pass"


def test_plugin_copy_clears_readonly_modes(tmp_path, monkeypatch):
    source = tmp_path / "source"
    nested = source / "nested"
    nested.mkdir(parents=True)
    plugin_yaml = source / "plugin.yaml"
    code_py = nested / "code.py"
    plugin_yaml.write_text("name: test", encoding="utf-8")
    code_py.write_text("pass", encoding="utf-8")
    monkeypatch.setattr(hermes, "_IS_WINDOWS", True)
    for path in (plugin_yaml, code_py):
        path.chmod(0o444)
    for directory in (nested, source):
        directory.chmod(0o555)
    try:
        destination = tmp_path / "installed"
        hermes._install_plugin(source, destination)
        assert destination.stat().st_mode & stat.S_IWUSR
        assert (destination / "nested").stat().st_mode & stat.S_IWUSR
        assert (destination / "plugin.yaml").stat().st_mode & stat.S_IWUSR
        assert (destination / "nested/code.py").stat().st_mode & stat.S_IWUSR
    finally:
        for directory in (source, nested):
            directory.chmod(0o755)
        for path in (plugin_yaml, code_py):
            path.chmod(0o644)


def test_plugin_copy_when_symlink_unavailable(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    (source / "plugin.yaml").write_text("name: test", encoding="utf-8")
    monkeypatch.setattr(hermes, "_IS_WINDOWS", False)

    def denied(*args, **kwargs):
        raise PermissionError("symlink unavailable")

    monkeypatch.setattr(Path, "symlink_to", denied)
    destination = tmp_path / "installed"
    hermes._install_plugin(source, destination)
    assert (destination / "plugin.yaml").is_file()
    assert not destination.is_symlink()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlink optimization")
def test_plugin_posix_symlink(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    monkeypatch.setattr(hermes, "_IS_WINDOWS", False)
    destination = tmp_path / "installed"
    hermes._install_plugin(source, destination)
    assert destination.is_symlink()
    assert destination.resolve() == source


def test_windows_clean_terminal_environment(tmp_path, monkeypatch):
    monkeypatch.setattr(hermes, "_IS_WINDOWS", True)
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    monkeypatch.setenv("COMSPEC", "C:/Windows/System32/cmd.exe")
    monkeypatch.setenv("PATH", "C:/Windows;C:/Tools")
    monkeypatch.setenv("PRIVATE_TEST_TOKEN", "must-not-leak")
    profile, temp = tmp_path / "用户 home", tmp_path / "临时 temp"
    env = hermes._terminal_environment(
        profile, temp, tmp_path, Path("C:/Program Files/Blender/blender.exe")
    )
    assert env["SystemRoot"] == "C:/Windows"
    assert env["COMSPEC"].endswith("cmd.exe")
    assert env["USERPROFILE"] == str(profile)
    assert env["TEMP"] == env["TMP"] == str(temp)
    assert env["PATH"].endswith(";C:/Windows;C:/Tools")
    assert "/opt/" not in env["PATH"]
    assert env["PYTHONUTF8"] == "1"
    assert "PRIVATE_TEST_TOKEN" not in env
    assert Path(env["APPDATA"]).is_dir()


def test_cli_preflight_requires_blender_but_not_harness(runtime_config_path, tmp_path):
    runtime = load_runtime_config(runtime_config_path)
    runtime.runtime.python = Path(sys.executable)
    runtime.runtime.uv = sys.executable
    runtime.blender.project_dir = tmp_path / "absent harness"
    for role in ("producer", "critique"):
        getattr(runtime.workflow, role).toolsets = ["terminal", "file"]
    runtime.evaluation.evaluator["toolsets"] = ["terminal", "file"]
    runtime.blender.executable = tmp_path / "missing blender.exe"
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    with pytest.raises(FileNotFoundError, match="Blender executable"):
        controller.preflight([])
    runtime.blender.executable = Path(sys.executable)
    controller.preflight([])
    assert not controller._workflow_needs_blender()


def test_portable_archive_without_symlinks(tmp_path):
    import tarfile

    from blender_universe.workflows.archive import archive_run

    workspace = tmp_path / "用户 run"
    (workspace / "orchestration").mkdir(parents=True)
    (workspace / "orchestration/run.json").write_text(
        json.dumps({
            "task_id": "portable",
            "run_id": "run001",
            "status": "complete",
            "cleanup_errors": [],
        }),
        encoding="utf-8",
    )
    (workspace / "image.png").write_bytes(b"png fixture")
    receipt = archive_run(workspace, tmp_path / "archives")
    with tarfile.open(receipt["path"]) as archive:
        assert archive.extractfile("image.png").read() == b"png fixture"
    assert archive_run(workspace, tmp_path / "archives")["sha256"] == receipt["sha256"]


def test_terminal_locale_per_platform(monkeypatch):
    monkeypatch.setattr(hermes, "_IS_DARWIN", False)
    assert hermes._terminal_locale() == ("C.UTF-8", "C.UTF-8")
    monkeypatch.setattr(hermes, "_IS_DARWIN", True)
    assert hermes._terminal_locale() == ("en_US.UTF-8", "en_US.UTF-8")


def test_darwin_terminal_locale_and_path(tmp_path, monkeypatch):
    monkeypatch.setattr(hermes, "_IS_WINDOWS", False)
    monkeypatch.setattr(hermes, "_IS_DARWIN", True)
    monkeypatch.setenv("PATH", "/usr/bin")
    profile, temp = tmp_path / "home", tmp_path / "tmp"
    env = hermes._terminal_environment(
        profile, temp, tmp_path, PurePosixPath("/Applications/Blender.app/Contents/MacOS/Blender")
    )
    assert env["LANG"] == "en_US.UTF-8"
    assert env["LC_ALL"] == "en_US.UTF-8"
    parts = env["PATH"].split(os.pathsep)
    assert parts[0] == "/Applications/Blender.app/Contents/MacOS"
    assert "/opt/homebrew/bin" in parts
