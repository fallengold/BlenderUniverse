"""Check exported training context against real compression and protocol boundaries."""
from __future__ import annotations

import base64
import copy
from types import SimpleNamespace

import pytest
from test_single_task_compression_integration import _history
from test_single_task_compression_integration import selected_agent as selected_agent
from test_single_task_compression_protocols import anthropic_wire, codex_wire
from test_trajectory_export import configure_export, response, segments

from blender_universe.runners.hermes import trajectory_export as export


def record(path, request_id, messages, *, session="session", mode="chat_completions",
           instructions=None, system=None, output="Observed result."):
    export._on_pre_api_request(
        api_request_id=request_id, request_messages=messages, request_tools=[],
        request_instructions=instructions, request_system=system, api_mode=mode,
        model="model", provider="provider", session_id=session,
    )
    export._on_post_api_request(
        api_request_id=request_id, assistant_message=response(output), finish_reason="stop",
    )
    return segments(path)[-1]


@pytest.mark.parametrize("mode", ["chat_completions", "codex_responses", "anthropic_messages"])
def test_first_export_masks_all_inherited_assistants(monkeypatch, tmp_path, mode):
    """Resume/preflight compression can occur before any main-model output export."""
    path = configure_export(monkeypatch, tmp_path)
    context = [
        {"role": "system", "content": "System"},
        {"role": "user", "content": "Original request"},
        {"role": "assistant", "content": "An inherited answer"},
        {"role": "user", "content": "Continue"},
    ]
    if mode == "codex_responses":
        wire, instructions, system = codex_wire(context), "System", None
    elif mode == "anthropic_messages":
        wire, instructions, system = anthropic_wire(context), None, "System"
    else:
        wire, instructions, system = context, None, None
    segment = record(path, "resumed", wire, mode=mode, instructions=instructions, system=system)
    assert segment["messages"][2].get("loss_mask") is True
    assert "loss_mask" not in segment["messages"][-1]


@pytest.mark.parametrize("content", ["", "I will inspect before deciding."])
def test_responses_tool_only_reasoning_turn_exports_without_losing_reasoning(
    monkeypatch, tmp_path, content,
):
    """The real converter inserts an empty assistant to anchor native reasoning."""
    path = configure_export(monkeypatch, tmp_path)
    reasoning = {
        "type": "reasoning", "id": "rs_1", "summary": [
            {"type": "summary_text", "text": "Inspect image before concluding."},
        ], "encrypted_content": "opaque-reasoning",
    }
    history = [
        {"role": "user", "content": "Inspect"},
        {"role": "assistant", "content": content, "codex_reasoning_items": [reasoning],
         "tool_calls": [{"id": "call_1", "type": "function", "function": {
             "name": "inspect", "arguments": '{"detail":true}',
         }}]},
        {"role": "tool", "name": "inspect", "tool_call_id": "call_1", "content": "Found cube"},
    ]
    wire = codex_wire(history)
    assert wire[1]["type"] == "reasoning"
    assert wire[2] == {"role": "assistant", "content": content}
    assert wire[3]["type"] == "function_call"
    assert wire[4]["type"] == "function_call_output"
    segment = record(path, "tool-only", wire, mode="codex_responses", instructions="System")
    assistant = segment["messages"][2]
    assert assistant["reasoning_content"] == "Inspect image before concluding."
    assert assistant["reasoning_signature"] == "opaque-reasoning"
    assert assistant["tool_calls"][0]["id"] == "call_1"
    assert segment["messages"][3]["tool_call_id"] == "call_1"


@pytest.mark.parametrize("status_source", ["memory", "persisted"])
def test_latest_tool_status_wins_when_ids_repeat_across_sessions(
    monkeypatch, tmp_path, status_source,
):
    """Call IDs are provider values and can repeat after compression/session rotation."""
    path = configure_export(monkeypatch, tmp_path)
    messages = [
        {"role": "system", "content": "System"},
        {"role": "user", "content": "Inspect"},
        {"role": "assistant", "content": "", "tool_calls": [{
            "id": "call_1", "type": "function", "function": {"name": "inspect", "arguments": "{}"},
        }]},
        {"role": "tool", "name": "inspect", "tool_call_id": "call_1", "content": "Worked"},
    ]
    export._on_post_tool_call(tool_call_id="call_1", status="ok")
    old = record(path, "old", messages, session="parent")
    assert old["messages"][3]["success"] is True
    export._on_post_tool_call(tool_call_id="call_1", status="error")
    if status_source == "persisted":
        export._tool_success.clear()
    new_context = copy.deepcopy(messages)
    new_context[3]["content"] = "Failed"
    new = record(path, "new", new_context, session="child")
    assert new["messages"][3]["success"] is False
    assert segments(path)[0]["messages"][3]["success"] is True


@pytest.mark.parametrize("mode", ["chat_completions", "codex_responses", "anthropic_messages"])
def test_actual_host_in_place_compaction_exports_current_context_and_resolvable_images(
    selected_agent, monkeypatch, tmp_path, mode,
):
    """A changed request creates a new export segment under the same durable session."""
    agent, db, _, _, _ = selected_agent
    path = configure_export(monkeypatch, tmp_path)
    png = b"\x89PNG\r\n\x1a\nfixture"
    image = {"type": "image_url", "image_url": {
        "url": "data:image/png;base64," + base64.b64encode(png).decode("ascii"),
    }}
    history = _history()
    history[0]["content"] = [{"type": "text", "text": history[0]["content"]}, image]
    history[-2]["content"] = [{"type": "text", "text": "Rendered image"}, image]
    for message in history:
        if message["role"] == "tool":
            message["name"] = "terminal"
    original = copy.deepcopy(history)
    current = history
    for number in range(2):
        if number:
            extra = _history()[1:]
            for message in extra:
                if message.get("tool_calls"):
                    message["tool_calls"][0]["id"] += "-next"
                if message.get("tool_call_id"):
                    message["tool_call_id"] += "-next"
                    message["name"] = "terminal"
            current += extra
        current, system = agent._compress_context(current, "System", approx_tokens=50000)
        restored = db.get_messages_as_conversation(agent.session_id)
        assert restored[0]["content"] == original[0]["content"]
        if mode == "codex_responses":
            wire, instructions, native_system = codex_wire(current), system, None
        elif mode == "anthropic_messages":
            wire, instructions, native_system = anthropic_wire(current), None, system
        else:
            wire = [{"role": "system", "content": system}, *current]
            instructions, native_system = None, None
        segment = record(
            path, f"compressed-{number}", wire, session=agent.session_id, mode=mode,
            instructions=instructions, system=native_system,
        )
        assert segment["metadata"]["session_id"] == agent.session_id
        assert segment["messages"][0]["content"] == system
        assert segment["messages"][1]["content"][0]["text"] == original[0]["content"][0]["text"]
        calls = {call["id"] for message in segment["messages"]
                 for call in message.get("tool_calls", [])}
        results = {message["tool_call_id"] for message in segment["messages"]
                   if message["role"] == "tool"}
        assert calls == results
        assert len(segment.get("images", [])) == 2
        for name in segment["images"]:
            assert (tmp_path / name).read_bytes() == png
        # Facts and their envelope are present once, not historical summaries accumulated.
        assert str(segment["messages"]).count("[Single-task compression]") == 1
    stored = segments(path)
    assert len(stored) == 2
    assert stored[0]["metadata"]["session_id"] == stored[1]["metadata"]["session_id"]
    assert stored[0]["metadata"]["segment_ordinal"] != stored[1]["metadata"]["segment_ordinal"]
    assert all(message.get("loss_mask") is True for message in stored[1]["messages"][:-1]
               if message["role"] == "assistant")


@pytest.mark.parametrize("preserve", [True, False])
def test_exported_replay_reasoning_matches_actual_configured_request(
    monkeypatch, tmp_path, preserve,
):
    from agent.agent_runtime_helpers import reapply_reasoning_echo_for_provider

    path = configure_export(monkeypatch, tmp_path)
    request = [
        {"role": "system", "content": "System"},
        {"role": "user", "content": "Inspect"},
        {"role": "assistant", "content": "Answer", "reasoning_content": "Observed reasoning"},
        {"role": "user", "content": "Continue"},
    ]
    agent = SimpleNamespace(
        _preserve_reasoning=preserve, _needs_thinking_reasoning_pad=lambda: False,
    )
    reapply_reasoning_echo_for_provider(agent, request)
    segment = record(path, "reasoning", request)
    assert segment["messages"][2].get("reasoning_content") == (
        "Observed reasoning" if preserve else None
    )
