from __future__ import annotations

import os
from pathlib import Path

import pytest

from blender_universe.blendkit.stack import StackConfig


def executable(path: Path) -> Path:
    path.write_text("#!/bin/sh\nexit 0\n")
    path.chmod(0o700)
    return path


def test_stack_config_builds_portable_client_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    binary = executable(tmp_path / "bk_client")
    root = tmp_path / "assets"
    state = tmp_path / "state"
    monkeypatch.setenv("BLENDKIT_CLIENT_BIN", str(binary))
    monkeypatch.setenv("BLENDKIT_DOWNLOAD_ROOT", str(root))
    monkeypatch.setenv("BLENDKIT_CLIENT_STATE_DIR", str(state))
    monkeypatch.setenv("BLENDKIT_CLIENT_PORT", "65425")
    monkeypatch.setenv("BLENDKIT_PROXY_WHICH", "NONE")

    config = StackConfig.from_environment()
    command = config.command()

    assert config.client_url == "http://127.0.0.1:65425"
    assert config.state_dir == state
    assert command[0] == str(binary)
    assert command[command.index("-port") + 1] == "65425"
    assert command[command.index("-proxy_which") + 1] == "NONE"
    assert command[command.index("-pid") + 1] == str(os.getpid())


def test_stack_config_requires_absolute_runtime_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BLENDKIT_CLIENT_BIN", "relative-client")
    monkeypatch.setenv("BLENDKIT_DOWNLOAD_ROOT", "relative-assets")

    with pytest.raises(ValueError, match="absolute"):
        StackConfig.from_environment()


def test_stack_defaults_state_under_download_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    binary = executable(tmp_path / "bk_client")
    root = tmp_path / "assets"
    monkeypatch.setenv("BLENDKIT_CLIENT_BIN", str(binary))
    monkeypatch.setenv("BLENDKIT_DOWNLOAD_ROOT", str(root))
    monkeypatch.delenv("BLENDKIT_CLIENT_STATE_DIR", raising=False)

    config = StackConfig.from_environment()

    assert config.state_dir == root / ".client-state"
