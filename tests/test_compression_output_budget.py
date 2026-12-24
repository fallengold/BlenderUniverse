from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from conftest import INTEGRATION_ROOT
from pydantic import ValidationError
from test_single_task_compression import compression_setup as compression_setup
from test_single_task_compression import history

from blender_universe.contracts.models import CompressionConfig, load_runtime_config
from blender_universe.runners.hermes import HermesRunner


@pytest.mark.parametrize("budget", [None, 24000, 100000])
@pytest.mark.parametrize("engine", ["default", "customized_3dagent"])
def test_output_budget_is_forwarded_only_to_custom_engine(
    runtime_config_path: Path, tmp_path: Path, budget: int | None, engine: str,
):
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["context_engine"] = engine
    document["hermes"]["compression"] = {} if budget is None else {"max_output_tokens": budget}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.hermes.compression.max_output_tokens == (65535 if budget is None else budget)
    home = tmp_path / "budget-home"
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="Build the scene.",
        toolsets=[], mcp_bindings=[],
    )
    config = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert "max_output_tokens" not in config["compression"]
    if engine == "customized_3dagent":
        assert config["auxiliary"]["compression"]["max_output_tokens"] == (
            65535 if budget is None else budget
        )
    else:
        assert "compression" not in config["auxiliary"]


@pytest.mark.parametrize("budget", [0, -1])
def test_output_budget_must_be_positive(budget):
    with pytest.raises(ValidationError):
        CompressionConfig(max_output_tokens=budget)


@pytest.mark.parametrize("budget", [None, 24000, 80000])
def test_plugin_requests_full_budget_and_reserves_input_space(compression_setup, budget):
    from agent.model_metadata import estimate_messages_tokens_rough

    _, make_engine, requests, _ = compression_setup
    engine = make_engine()
    auxiliary = engine.config["auxiliary"]["compression"]
    auxiliary["context_length"] = 131072
    auxiliary.pop("max_output_tokens")
    if budget is not None:
        auxiliary["max_output_tokens"] = budget
    expected = 65535 if budget is None else budget
    result = engine.compress(history(count=40), current_tokens=120000)
    assert requests
    assert len(result) < len(history(count=40))
    for request in requests:
        assert request["max_tokens"] == expected
        assert estimate_messages_tokens_rough(request["messages"]) + expected <= (
            131072 - 131072 // 20
        )


def test_incompatible_output_budget_aborts_without_capping_or_remote_call(compression_setup):
    _, make_engine, requests, root = compression_setup
    engine = make_engine()
    engine.config["auxiliary"]["compression"].pop("max_output_tokens")
    original = history()
    assert engine.compress(original, current_tokens=120000) == original
    assert not requests
    assert engine._last_compress_aborted
    record = json.loads(next((root / "compression").glob("*/result.json")).read_text())
    assert "input budget" in record["metadata"]["reason"]
