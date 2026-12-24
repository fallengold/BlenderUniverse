"""Per-run terminal idle settings survive Hermes' real CLI config bridge."""

import json
import os
import subprocess
import sys

import pytest
import yaml
from conftest import INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config
from blender_universe.runners.hermes import HermesRunner


@pytest.mark.parametrize("lifetime", [None, "10800", "0", "-1"])
def test_terminal_lifetime_survives_cli_initialization(
    runtime_config_path, tmp_path, lifetime,
):
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    if lifetime is not None:
        document["hermes"]["environment"] = {"TERMINAL_LIFETIME_SECONDS": lifetime}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    home = tmp_path / "hermes"
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="Build the scene.",
        toolsets=["terminal"], mcp_bindings=[],
    )
    config = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    if lifetime is None:
        assert "lifetime_seconds" not in config["terminal"]
    else:
        assert config["terminal"]["lifetime_seconds"] == int(lifetime)

    # A fresh process exercises the real classic CLI config loader without
    # importing its module-level caches into the test runner or invoking a model.
    environment = {
        **os.environ,
        "HERMES_HOME": str(home),
        "TERMINAL_LIFETIME_SECONDS": lifetime if lifetime is not None else "9999",
    }
    result = subprocess.run(
        [sys.executable, "-c", """
import json
import os
from cli import load_cli_config

load_cli_config()
print(json.dumps({"lifetime": os.environ["TERMINAL_LIFETIME_SECONDS"]}))
"""],
        cwd=tmp_path, env=environment, capture_output=True, text=True,
        check=True, timeout=60,
    )
    assert json.loads(result.stdout.splitlines()[-1]) == {
        "lifetime": lifetime if lifetime is not None else "300",
    }


@pytest.mark.parametrize("lifetime", ["infinite", "1.5", ""])
def test_invalid_terminal_lifetime_has_config_context(
    runtime_config_path, tmp_path, lifetime,
):
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["environment"] = {"TERMINAL_LIFETIME_SECONDS": lifetime}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runner = HermesRunner(load_runtime_config(runtime_config_path), INTEGRATION_ROOT)
    with pytest.raises(
        ValueError, match=r"hermes.environment.TERMINAL_LIFETIME_SECONDS.*integer seconds",
    ):
        runner.prepare_home(
            home=tmp_path / "hermes", workspace_root=tmp_path,
            system_prompt="Build the scene.", toolsets=["terminal"], mcp_bindings=[],
        )
