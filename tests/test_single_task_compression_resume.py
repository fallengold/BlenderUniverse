"""Real host in-place compaction preserves full context and archived history."""

import copy

import pytest
from test_single_task_compression_integration import _history
from test_single_task_compression_integration import selected_agent as selected_agent


def test_host_compaction_restores_protected_user_and_tool_images(selected_agent):
    from agent.conversation_compression import conversation_history_after_compression

    agent, db, _, calls, _ = selected_agent
    messages = _history()
    image = {"type": "image_url", "image_url": {"url": "data:image/png;base64,YWJj"}}
    original_task = [{"type": "text", "text": messages[0]["content"]}, copy.deepcopy(image)]
    messages[0]["content"] = original_task
    # The recent group must survive intact, including its model-visible pixels.
    messages[-2]["content"] = [{"type": "text", "text": "Rendered frame."}, copy.deepcopy(image)]
    native_reasoning = [{
        "type": "thinking", "thinking": "Checked frame.", "signature": "test-signature",
    }]
    native_encrypted = [{"type": "reasoning", "encrypted_content": "test-opaque", "summary": []}]
    messages[-3]["reasoning_details"] = native_reasoning
    messages[-3]["codex_reasoning_items"] = native_encrypted
    before = copy.deepcopy(messages)
    original_session = agent.session_id
    # Start with loaded durable history, then let the real flush path stamp
    # its already-persisted marker on the shared live message dictionaries.
    db.replace_messages(original_session, messages)
    agent._flush_messages_to_session_db(messages, messages)
    assert len(db.get_messages(original_session)) == len(messages)

    compressed, _ = agent._compress_context(
        messages, "Make the scene.", approx_tokens=50000,
    )
    assert calls
    baseline = conversation_history_after_compression(agent, compressed)
    agent._flush_messages_to_session_db(compressed, baseline)
    # Repeating persistence after the boundary must not duplicate live rows.
    agent._flush_messages_to_session_db(compressed, baseline)
    restored = db.get_messages_as_conversation(agent.session_id)
    assert len(restored) == len(compressed)
    assert restored[0]["content"] == original_task
    assert any(message["role"] == "tool" and message["content"] == before[-2]["content"]
               for message in restored)
    retained_assistant = next(message for message in restored
                              if (message.get("tool_calls") or [{}])[0].get("id") == "c23")
    assert retained_assistant["reasoning_details"] == native_reasoning
    assert retained_assistant["codex_reasoning_items"] == native_encrypted
    assert [message["role"] for message in restored] == [message["role"] for message in compressed]
    # Restoration must recover the embedded layout, not misassign retained IDs.
    working, state = agent.context_compressor._restore(restored)
    assert state["layout"]
    expected = [message["_single_task_id"] for message in compressed
                if message.get("_single_task_kind") != "compression_summary"]
    assert [message["_single_task_id"] for message in working] == expected
    assert agent.session_id == original_session
    preserved = db.get_messages(original_session, include_inactive=True)
    assert len(preserved) == len(before) + len(compressed)
    assert preserved[0]["content"] == original_task

    # A fresh engine restores its layout solely from durable live messages,
    # then compacts new work without losing the protected image-bearing task.
    engine = agent.context_compressor.__class__(agent.context_compressor.config)
    engine.config["compression"]["supports_vision"] = True
    engine.update_model(
        model=agent.model, context_length=131072, base_url=agent.base_url,
        api_key="test-key", provider=agent.provider, api_mode=agent.api_mode,
    )
    engine.bind_session_state(db, agent.session_id)
    engine.on_session_start(agent.session_id)
    agent.context_compressor = engine
    additional = _history()[1:]
    for message in additional:
        if message.get("tool_calls"):
            message["tool_calls"][0]["id"] += "-new"
        if message.get("tool_call_id"):
            message["tool_call_id"] += "-new"
    additional[-2]["content"] = copy.deepcopy(before[-2]["content"])
    combined = restored + additional
    agent._flush_messages_to_session_db(combined, restored)
    second, _ = agent._compress_context(combined, "Make the scene.", approx_tokens=50000)
    agent._flush_messages_to_session_db(
        second, conversation_history_after_compression(agent, second),
    )
    resumed_again = db.get_messages_as_conversation(agent.session_id)
    assert len(resumed_again) == len(second)
    assert resumed_again[0]["content"] == original_task
    assert any(message["role"] == "tool" and message["content"] == before[-2]["content"]
               for message in resumed_again)
    _, second_state = engine._restore(resumed_again)
    assert second_state["next_id"] > state["next_id"]


def test_in_place_archive_failure_propagates_and_retains_committed_history(
    selected_agent, monkeypatch,
):
    agent, db, _, _, _ = selected_agent
    messages = _history()
    session_id = agent.session_id
    db.replace_messages(session_id, messages)
    committed = db.get_messages(session_id, include_inactive=True)

    def fail_archive(target_session_id, compacted):
        assert target_session_id == session_id
        assert len(compacted) < len(messages)
        raise RuntimeError("in-place archive write failed")

    monkeypatch.setattr(db, "archive_and_compact", fail_archive)
    with pytest.raises(RuntimeError, match="in-place archive write failed"):
        agent._compress_context(messages, "Make the scene.", approx_tokens=50000)
    assert agent.session_id == session_id
    assert db.get_messages(session_id, include_inactive=True) == committed
    assert len(db.get_messages(session_id)) == len(messages)
