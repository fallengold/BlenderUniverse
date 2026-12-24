from __future__ import annotations

import copy
import json
from types import SimpleNamespace
from unittest.mock import Mock

from test_single_task_compression_protocols import FACTS, anthropic_wire, source_history
from test_single_task_compression_protocols import engine_factory as engine_factory

from blender_universe.messages import anthropic_messages as _anthropic_messages
from blender_universe.runners.hermes import single_task_compression as plugin


def test_sqlite_roundtrip_preserves_interleaved_signed_assistant_wire(tmp_path):
    from hermes_state import SessionDB

    blocks = [
        {"type": "thinking", "thinking": "First thought.", "signature": "first-signature"},
        {"type": "text", "text": "First observation."},
        {"type": "tool_use", "id": "call_a", "name": "terminal", "input": {"step": "a"}},
        {"type": "thinking", "thinking": "Second thought.", "signature": "second-signature"},
        {"type": "text", "text": "Second observation."},
        {"type": "tool_use", "id": "call_b", "name": "terminal", "input": {"step": "b"}},
    ]
    messages = [
        {"role": "user", "content": "Continue the recorded work."},
        {"role": "assistant", "content": "First observation.Second observation.",
         "anthropic_content_blocks": blocks,
         "reasoning_details": [copy.deepcopy(blocks[0]), copy.deepcopy(blocks[3])],
         "tool_calls": [
             {"id": f"call_{step}", "type": "function", "function": {
                 "name": "terminal", "arguments": json.dumps({"step": step}),
             }} for step in ("a", "b")
         ]},
        {"role": "tool", "tool_call_id": "call_a", "content": "First result."},
        {"role": "tool", "tool_call_id": "call_b", "content": "Second result."},
    ]
    before = anthropic_wire(copy.deepcopy(messages))
    db = SessionDB(db_path=tmp_path / "signed-roundtrip.db")
    try:
        db.create_session("signed", "cli")
        db.replace_messages("signed", messages)
        restored = db.get_messages_as_conversation("signed")
        after = anthropic_wire(restored)
        # All signed thoughts exist on both sides; ordering is the invariant.
        before_blocks = next(message["content"] for message in before
                             if message["role"] == "assistant")
        after_blocks = next(message["content"] for message in after
                            if message["role"] == "assistant")
        assert before_blocks == blocks
        assert after_blocks == before_blocks
    finally:
        db.close()


def test_oauth_summary_segment_matches_actual_effective_request(
    engine_factory, tmp_path, monkeypatch,
):
    from agent import anthropic_adapter
    from agent.auxiliary_client import _AnthropicCompletionsAdapter
    from anthropic.types import Message

    response = Message.model_validate({
        "id": "msg_oauth", "type": "message", "role": "assistant",
        "model": "claude-sonnet-4-6", "content": [{"type": "text", "text": FACTS}],
        "stop_reason": "end_turn", "stop_sequence": None,
        "usage": {"input_tokens": 100, "output_tokens": 20},
    })
    monkeypatch.setattr(anthropic_adapter, "create_anthropic_message",
                        lambda client, kwargs, **options: response)
    adapter = _AnthropicCompletionsAdapter(SimpleNamespace(), response.model, is_oauth=True)
    monkeypatch.setattr(plugin, "call_llm", lambda **kwargs: adapter.create(
        model=response.model, messages=kwargs["messages"], max_tokens=kwargs["max_tokens"],
    ))
    engine_factory().compress(source_history(), current_tokens=120000)
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    segment = json.loads(trace.read_text(encoding="utf-8"))[0]
    native = segment["metadata"]["raw_request"]
    assert "You are Claude Code" in json.dumps(native["system"])
    actual_messages, _, _ = _anthropic_messages(
        native["messages"], native["system"], media_dir=tmp_path / "actual-media",
        prefix="effective", known_success={},
    )
    assert segment["messages"][:-1] == actual_messages


def test_successful_aux_retry_keeps_earlier_native_attempt_trace(
    engine_factory, tmp_path, monkeypatch,
):
    from agent import auxiliary_client

    first_error = RuntimeError("peer closed connection without sending complete message body")
    first_error.raw_response = {"marker": "earlier-failed-native-response"}
    first_error.raw_request = {"marker": "earlier-failed-native-request"}
    first_error.api_mode = "codex_responses"
    success = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=FACTS, tool_calls=None),
                                 finish_reason="stop")],
        raw_response={"marker": "final-success-native-response"},
        raw_request={"marker": "final-success-native-request"},
        api_mode="codex_responses",
    )

    def complete(**kwargs):
        if create.call_count == 1:
            raise first_error
        return success

    create = Mock(side_effect=complete)
    client = SimpleNamespace(
        base_url="https://offline.invalid/v1",
        chat=SimpleNamespace(completions=SimpleNamespace(create=create)),
    )
    monkeypatch.setattr(auxiliary_client, "_resolve_task_provider_model", lambda *args: (
        "openrouter", "offline-model", None, None, None,
    ))
    monkeypatch.setattr(auxiliary_client, "_get_cached_client", lambda *args, **kwargs: (
        client, "offline-model",
    ))
    monkeypatch.setattr(auxiliary_client, "_get_task_extra_body", lambda task: {})
    monkeypatch.setattr(plugin, "call_llm", auxiliary_client.call_llm)
    compressed = engine_factory().compress(source_history(), current_tokens=120000)
    traces = list((tmp_path / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))
    assert create.call_count == len(traces) + 1
    assert FACTS in json.dumps(compressed)
    archived = "\n".join(path.read_text(encoding="utf-8")
                         for path in (tmp_path / "compression").rglob("*.json"))
    assert "final-success-native-response" in archived
    assert "earlier-failed-native-response" in archived
    assert "earlier-failed-native-request" in archived
    failed = [json.loads(path.read_text(encoding="utf-8"))[0] for path in
              (tmp_path / "compression").glob("*/*-attempt-*.json")]
    first = next(record for record in failed if record["metadata"].get("status") == "error")
    assert first["metadata"]["raw_request"]["messages"]
    assert first["metadata"]["error_raw_request"]["marker"] == "earlier-failed-native-request"


def test_failed_oauth_summary_keeps_actual_effective_context(engine_factory, tmp_path, monkeypatch):
    from agent.auxiliary_client import _AnthropicCompletionsAdapter

    create = Mock(side_effect=RuntimeError("native request failed"))
    adapter = _AnthropicCompletionsAdapter(
        SimpleNamespace(messages=SimpleNamespace(create=create)),
        "claude-sonnet-4-6", is_oauth=True,
    )
    monkeypatch.setattr(plugin, "call_llm", lambda **kwargs: adapter.create(
        messages=kwargs["messages"], max_tokens=kwargs["max_tokens"],
    ))
    engine = engine_factory()
    sources = source_history()
    assert engine.compress(sources, current_tokens=120000) == sources
    logical = json.loads(next((tmp_path / "compression").glob("*/0001.json")).read_text())[0]
    physical = json.loads(next((tmp_path / "compression").glob(
        "*/0001-attempt-0001.json",
    )).read_text())[0]
    assert create.call_count == 1
    assert "You are Claude Code" in json.dumps(create.call_args.kwargs["system"])
    assert logical["messages"] == physical["messages"]
    assert "You are Claude Code" in json.dumps(logical["messages"][0]["content"])
    assert logical["metadata"]["raw_request"] == create.call_args.kwargs
