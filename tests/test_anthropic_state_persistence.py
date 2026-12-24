"""SQLite resume preserves signed Anthropic block order on the actual wire."""

import copy
import sqlite3

import pytest
from test_single_task_compression_integration import selected_agent as selected_agent


def _history():
    blocks = [
        {"type": "thinking", "thinking": "First thought.", "signature": "signature-a"},
        {"type": "text", "text": "First observation."},
        {"type": "tool_use", "id": "call_a", "name": "terminal", "input": {"step": "a"}},
        {"type": "thinking", "thinking": "Second thought.", "signature": "signature-b"},
        {"type": "text", "text": "Second observation."},
        {"type": "tool_use", "id": "call_b", "name": "terminal", "input": {"step": "b"}},
    ]
    return [
        {"role": "user", "content": "Inspect the scene."},
        {
            "role": "assistant", "content": "First observation.Second observation.",
            "anthropic_content_blocks": blocks,
            "reasoning_details": [blocks[0], blocks[3]],
            "tool_calls": [
                {"id": "call_a", "type": "function", "function": {
                    "name": "terminal", "arguments": '{"step": "a"}',
                }},
                {"id": "call_b", "type": "function", "function": {
                    "name": "terminal", "arguments": '{"step": "b"}',
                }},
            ],
        },
        {"role": "tool", "tool_call_id": "call_a", "content": "Observed a."},
        {"role": "tool", "tool_call_id": "call_b", "content": "Observed b."},
    ]


def _wire(messages):
    from agent.anthropic_adapter import convert_messages_to_anthropic

    return convert_messages_to_anthropic(messages, model="claude-sonnet-4-6")


def _append(db, session_id, messages):
    for message in messages:
        db.append_message(session_id=session_id, **message)


@pytest.mark.parametrize("operation", ["append", "replace", "archive"])
def test_interleaved_signed_blocks_survive_all_state_write_paths(tmp_path, operation):
    from hermes_state import SessionDB

    messages = _history()
    before_wire = _wire(messages)
    db = SessionDB(db_path=tmp_path / "state.db")
    try:
        db.create_session("task", "cli")
        if operation == "append":
            _append(db, "task", messages)
        elif operation == "replace":
            db.replace_messages("task", messages)
        else:
            _append(db, "task", messages)
            db.archive_and_compact("task", messages)
            assert len(db.get_messages("task", include_inactive=True)) == 2 * len(messages)
        restored = db.get_messages_as_conversation("task")
        assert restored[1]["anthropic_content_blocks"] == messages[1]["anthropic_content_blocks"]
        assert _wire(restored) == before_wire
    finally:
        db.close()


def test_existing_schema_reconciles_new_native_block_column_without_data_loss(tmp_path):
    from hermes_state import SessionDB

    path = tmp_path / "existing.db"
    db = SessionDB(db_path=path)
    db.create_session("old-task", "cli")
    db.append_message("old-task", "user", "Durable original task.")
    db.close()
    # Reproduce the exact preceding messages schema without the new column.
    with sqlite3.connect(path) as conn:
        conn.execute("ALTER TABLE messages DROP COLUMN anthropic_content_blocks")
    for _ in range(2):
        db = SessionDB(db_path=path)
        try:
            original = db.get_messages_as_conversation("old-task")[0]
            assert original["content"] == "Durable original task."
            columns = {row[1] for row in db._conn.execute("PRAGMA table_info(messages)")}
            assert "anthropic_content_blocks" in columns
        finally:
            db.close()
    db = SessionDB(db_path=path)
    try:
        db.create_session("new-task", "cli")
        _append(db, "new-task", _history())
        assert _wire(db.get_messages_as_conversation("new-task")) == _wire(_history())
    finally:
        db.close()


def test_regular_host_flush_keeps_native_block_order(selected_agent):
    agent, db, _, _, _ = selected_agent
    messages = copy.deepcopy(_history())
    before_wire = _wire(messages)
    agent._flush_messages_to_session_db(messages)
    agent._flush_messages_to_session_db(messages)
    restored = db.get_messages_as_conversation(agent.session_id)
    assert len(restored) == len(messages)
    assert _wire(restored) == before_wire
