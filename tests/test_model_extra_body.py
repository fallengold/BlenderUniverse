from pathlib import Path

import pytest
import yaml
from conftest import INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config
from blender_universe.runners.hermes import HermesRunner


@pytest.mark.parametrize("role", ["producer", "artifact_evaluation"])
@pytest.mark.parametrize("session_cache", [False, True])
def test_model_extra_body_reaches_chat_request_without_changing_other_role(
    runtime_config_path: Path, tmp_path: Path, role: str, session_cache: bool,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["evaluation"]["evaluator"]["model"] = dict(document["model"])
    target = (document["model"] if role == "producer"
              else document["evaluation"]["evaluator"]["model"])
    extras = {"thinking": {"type": "enabled"}, "reasoning_effort": "high"}
    target["extra_body"] = extras
    if session_cache:
        document["hermes"]["custom_prompt_cache_policy"] = "session"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    from blender_universe.contracts.models import ModelRuntimeConfig

    eval_model = ModelRuntimeConfig.model_validate(runtime.evaluation.evaluator["model"])
    model = runtime.model if role == "producer" else eval_model
    other = eval_model if role == "producer" else runtime.model
    assert other.extra_body == {}

    home = tmp_path / "home"
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="test",
        toolsets=[], mcp_bindings=[], model=model, role=role,
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    from agent.agent_init import _custom_provider_extra_body_for_agent
    from agent.transports.chat_completions import ChatCompletionsTransport
    from hermes_cli.config import get_compatible_custom_providers
    from providers import get_provider_profile

    body = _custom_provider_extra_body_for_agent(
        provider="custom:runtime", model=model.id, base_url=model.base_url,
        custom_providers=get_compatible_custom_providers(generated),
    )
    kwargs = ChatCompletionsTransport().build_kwargs(
        model=model.id, messages=[{"role": "user", "content": "test"}],
        provider_profile=get_provider_profile("custom"), extra_body_additions=body,
    )
    assert kwargs["extra_body"]["thinking"] == {"type": "enabled"}
    assert kwargs["extra_body"]["reasoning_effort"] == "high"
    assert ("prompt_cache_key" in kwargs["extra_body"]) == session_cache
    assert model.extra_body == extras  # Session cache settings must not mutate the model.


def test_omitted_model_extra_body_keeps_provider_unchanged(
    runtime_config_path: Path, tmp_path: Path,
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.model.extra_body == {}
    home = tmp_path / "home"
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="test",
        toolsets=[], mcp_bindings=[],
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert "extra_body" not in generated["custom_providers"][0]
