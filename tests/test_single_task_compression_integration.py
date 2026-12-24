from __future__ import annotations

import copy
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import yaml

from blender_universe.runners.hermes import _install_plugin


@pytest.fixture
def selected_agent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import hermes_cli.plugins as plugins
    import run_agent
    from hermes_state import SessionDB
    from run_agent import AIAgent

    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(run_agent, "_hermes_home", tmp_path)
    monkeypatch.setattr(plugins, "_plugin_manager", None)
    plugin_source = (
        Path(__file__).resolve().parents[1]
        / "src/blender_universe/runners/hermes/single_task_compression"
    )
    (tmp_path / "plugins").mkdir()
    _install_plugin(plugin_source, tmp_path / "plugins/single-task")
    config = {
        "model": {"context_length": 131072, "max_tokens": 4096},
        "context": {"engine": "single-task"},
        "plugins": {"enabled": ["single-task"]},
        "agent": {"system_prompt_mode": "replace", "system_prompt": "Make the scene."},
        "compression": {
            "threshold": 0.85, "target_ratio": 0.10,
            "protect_first_n": 1, "protect_last_n": 2,
            "abort_on_summary_failure": True, "in_place": True,
        },
        "auxiliary": {"compression": {"context_length": 16000, "max_output_tokens": 6553}},
    }
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    plugins.discover_plugins(force=True)
    db = SessionDB(db_path=tmp_path / "state.db")
    with (
        patch("run_agent.get_tool_definitions", return_value=[]),
        patch("run_agent.check_toolset_requirements", return_value={}),
        patch("run_agent.OpenAI"),
        patch("agent.model_metadata.get_model_context_length", return_value=131072),
    ):
        agent = AIAgent(
            model="local-model", api_key="test-key", base_url="http://localhost:9/v1",
            session_id="original-task", session_db=db, quiet_mode=True,
            skip_context_files=True, skip_memory=True,
        )
    agent._compression_feasibility_checked = True
    agent._cached_system_prompt = "Make the scene."
    agent._ensure_db_session()
    module = importlib.import_module(agent.context_compressor.__class__.__module__)
    calls = []

    def summarize(**kwargs):
        calls.append(copy.deepcopy(kwargs))
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
            content="Observed tool operations completed.", reasoning_content="Checked results.",
        ))])

    monkeypatch.setattr(module, "call_llm", summarize)
    try:
        yield agent, db, module, calls, tmp_path
    finally:
        db.close()


def _history():
    messages = [{"role": "user", "content": "Build and render the whole scene."}]
    for index in range(24):
        messages.extend([
            {"role": "assistant", "content": "Inspect scene.", "tool_calls": [{
                "id": f"c{index}", "type": "function",
                "function": {"name": "terminal", "arguments": "{}"},
            }]},
            {"role": "tool", "tool_call_id": f"c{index}", "content": "x" * 5000},
        ])
    messages.append({"role": "assistant", "content": "Render awaits inspection."})
    return messages


def test_discovery_selects_per_agent_engine_with_configured_budget(selected_agent):
    from hermes_cli.plugins import get_plugin_context_engine

    agent, _, _, _, _ = selected_agent
    engine = agent.context_compressor
    registered = get_plugin_context_engine()
    assert engine.name == "single-task"
    assert engine is not registered
    assert engine.config == registered.config
    assert engine.context_length == 131072
    assert engine.max_tokens == 4096
    engine.config["compression"]["threshold"] = 0.5
    assert registered.config["compression"]["threshold"] == 0.85


def test_host_compression_archives_in_place_and_sets_usage_sentinel(selected_agent):
    agent, db, _, calls, _ = selected_agent
    messages = _history()
    db.replace_messages(agent.session_id, messages)
    compressed, system = agent._compress_context(
        messages, "Make the scene.", approx_tokens=50000,
    )
    assert calls
    assert len(compressed) < len(messages)
    assert compressed[0]["content"] == messages[0]["content"]
    assert agent.session_id == "original-task"
    assert db.get_session(agent.session_id)["parent_session_id"] is None
    assert agent._last_compaction_in_place is True
    preserved = db.get_messages("original-task", include_inactive=True)
    assert len(preserved) == len(messages) + len(compressed)
    assert preserved[:len(messages)][-1]["content"] == messages[-1]["content"]
    assert len(db.get_messages("original-task")) == len(compressed)
    assert system == "Make the scene."
    assert agent.context_compressor.compression_count == 1
    assert agent.context_compressor.last_prompt_tokens == -1
    assert agent.context_compressor.awaiting_real_usage_after_compression is True


def test_host_noop_preserves_session_without_calling_summary(selected_agent):
    agent, db, _, calls, _ = selected_agent
    messages = [{"role": "user", "content": "Make a cube."}]
    compressed, _ = agent._compress_context(messages, "Make the scene.", approx_tokens=1)
    assert compressed is messages
    assert not calls
    assert agent.session_id == "original-task"
    assert db.get_session("original-task")["ended_at"] is None
    assert agent.context_compressor._last_compress_aborted is True
    assert agent.context_compressor.compression_count == 0


def test_registered_main_request_observer_preserves_actual_prefix(selected_agent):
    from hermes_cli.plugins import invoke_hook

    agent, _, _, calls, home = selected_agent
    system = {"role": "system", "content": "Actual system prefix including loaded skills."}
    tools = [{"type": "function", "function": {"name": "terminal", "parameters": {}}}]
    invoke_hook(
        "pre_api_request", session_id=agent.session_id,
        request_messages=[system, {"role": "user", "content": "Task."}],
        request_tools=tools, api_mode="chat_completions",
    )
    system["content"] = "Changed caller data"
    tools.clear()
    agent.context_compressor.compress(_history(), current_tokens=50000)
    assert calls
    saved = json.loads(next((home / "compression").glob("*/input.json")).read_text(
        encoding="utf-8",
    ))
    prefix = saved["metadata"]["observed_request_prefix"]
    assert prefix["system_messages"][0]["content"].startswith("Actual system prefix")
    assert prefix["tools"][0]["function"]["name"] == "terminal"
    assert prefix["api_mode"] == "chat_completions"
