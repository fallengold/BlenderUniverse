import pytest
import yaml
from conftest import INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config, render_system_prompt
from blender_universe.providers.blender_environment import BlenderEnvironment
from blender_universe.providers.mcp import build_mcp_bindings
from blender_universe.runners.hermes import HermesRunner


def _ready_blender_environment(runtime, workspace):
    environment = BlenderEnvironment(runtime=runtime, workspace=workspace, environment_id="test")
    environment._connection = {"service_url": "http://127.0.0.1:1"}
    return environment


@pytest.mark.parametrize("role_override", [False, True])
def test_max_effort_reaches_hermes_home(runtime_config_path, tmp_path, role_override):
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    if role_override:
        document["workflow"]["producer"]["model"] = {
            **document["model"],
            "reasoning_effort": "max",
        }
    else:
        document["model"]["reasoning_effort"] = "max"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    model = runtime.model_for("producer")
    assert model.reasoning_effort == "max"
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    home = tmp_path / "max-home"
    stage = runtime.workflow.producer
    runner.prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt=render_system_prompt(stage.system_prompt),
        toolsets=stage.toolsets,
        model=model,
        mcp_bindings=build_mcp_bindings(
            toolsets=stage.toolsets,
            runtime=runtime,
            blender_environment=_ready_blender_environment(runtime, tmp_path),
        ),
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert generated["agent"]["reasoning_effort"] == "max"
