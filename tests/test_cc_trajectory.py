"""Claude Code transcript -> canonical segment export."""

from __future__ import annotations

import json

import pytest

from blender_universe.runners.cc.trajectory import export_segments

_SHAPE = {
    "system": [
        {"type": "text", "text": "built-in agent prompt"},
        {"type": "text", "text": "pipeline producer prompt"},
    ],
    "tools": [
        {
            "name": "Bash",
            "description": "Run a shell command.",
            "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}},
        },
        {
            "name": "Read",
            "description": "Read a file.",
            "input_schema": {"type": "object", "properties": {"file_path": {"type": "string"}}},
        },
    ],
}


def _transcript(tmp_path):
    records = [
        {"type": "api-request-shape", "shape": _SHAPE},
        {"type": "user", "message": {"role": "user", "content": "make a file"}},
        # cc records one entry per content block; they must replay as one message.
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [{"type": "thinking", "thinking": "plan", "signature": ""}],
            },
        },
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "type": "tool_use",
                        "id": "call_1",
                        "name": "Bash",
                        "input": {"command": "printf hi > a.txt"},
                    }
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "call_1", "content": "done\n"}
                ],
            },
        },
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [{"type": "text", "text": "ok"}]},
        },
        {
            "type": "system",
            "subtype": "compact_boundary",
            "compactMetadata": {"trigger": "auto", "preTokens": 900, "postTokens": 200},
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": "This session is being continued from a previous conversation.",
            },
        },
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "type": "thinking",
                        "thinking": "recall",
                        "signature": "sig-abc",
                    },
                    {"type": "text", "text": "final"},
                ],
            },
        },
    ]
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    return path


def _export(tmp_path):
    return export_segments(
        _transcript(tmp_path),
        role="producer",
        critique_round=None,
        session_id="s1",
        model_id="model-x",
    )


def test_compaction_splits_into_segments(tmp_path):
    segments = _export(tmp_path)
    assert len(segments) == 2
    assert segments[0]["metadata"]["segment_ordinal"] == 1
    assert "compaction" not in segments[0]["metadata"]
    assert segments[1]["metadata"]["compaction"]["trigger"] == "auto"
    # The continuation summary that replaced the dropped turns leads the window.
    assert segments[1]["messages"][1]["role"] == "user"
    assert segments[1]["messages"][1]["content"].startswith("This session is being continued")


def test_system_and_tools_come_from_the_recorded_request(tmp_path):
    segment = _export(tmp_path)[0]
    assert segment["messages"][0] == {
        "role": "system",
        "content": "built-in agent prompt\n\npipeline producer prompt",
    }
    assert [tool["function"]["name"] for tool in segment["tools"]] == ["Bash", "Read"]
    assert segment["tools"][0]["function"]["parameters"]["properties"]["command"]


def test_consecutive_assistant_blocks_form_one_message(tmp_path):
    messages = _export(tmp_path)[0]["messages"]
    assistant = messages[2]
    assert assistant["role"] == "assistant"
    assert assistant["reasoning_content"] == "plan"
    assert len(assistant["tool_calls"]) == 1
    assert assistant["tool_calls"][0]["id"] == "call_1"
    # A compatible endpoint returns no signature: the field is omitted, not faked.
    assert "reasoning_signature" not in assistant


def test_tool_result_replays_as_tool_message(tmp_path):
    tool_message = _export(tmp_path)[0]["messages"][3]
    assert tool_message["role"] == "tool"
    assert tool_message["tool_call_id"] == "call_1"
    assert tool_message["name"] == "Bash"
    assert tool_message["success"] is True
    assert tool_message["content"] == "done\n"


def test_signature_is_collected_when_the_model_returns_one(tmp_path):
    segment = _export(tmp_path)[1]
    assistant = segment["messages"][-1]
    assert assistant["reasoning_content"] == "recall"
    assert assistant["reasoning_signature"] == "sig-abc"


@pytest.mark.parametrize("repeat_retained", [False, True])
def test_compaction_restores_explicit_retained_tail_and_masks_it(tmp_path, repeat_retained):
    # Claude Code 2.1.311 records the kept tail before the boundary, while its
    # next request contains summary -> kept assistant/result -> new continuation.
    records = [json.loads(line) for line in _transcript(tmp_path).read_text().splitlines()]
    retained = records[2:5]
    for index, record in enumerate(retained):
        record["uuid"] = f"kept-{index}"
    records[1]["uuid"] = "original-user"
    boundary = records[6]
    boundary["compactMetadata"].update({
        "preservedSegment": {
            "headUuid": "kept-0", "anchorUuid": "summary", "tailUuid": "kept-2",
        },
        "preservedMessages": {
            "anchorUuid": "summary",
            "uuids": [record["uuid"] for record in retained],
            "allUuids": [record["uuid"] for record in retained],
        },
    })
    if not repeat_retained:
        boundary["compactMetadata"]["preservedMessages"].pop("allUuids")
    records[7].update({"uuid": "summary", "isCompactSummary": True})
    # A fresh shape after compression is normal in the actual transcript.
    records.insert(8, {"type": "api-request-shape", "shape": _SHAPE})
    if repeat_retained:
        records[8:8] = retained
    path = tmp_path / "retained.jsonl"
    path.write_text("\n".join(json.dumps(record) for record in records))
    first, second = export_segments(
        path, role="producer", critique_round=None, session_id="s", model_id="model",
    )
    assert not any(message.get("loss_mask") for message in first["messages"])
    assert [message["role"] for message in second["messages"]] == [
        "system", "user", "assistant", "tool", "assistant",
    ]
    assistant = second["messages"][2]
    assert assistant["loss_mask"] is True
    assert assistant["reasoning_content"] == "plan"
    assert assistant["tool_calls"][0]["id"] == "call_1"
    assert second["messages"][3]["tool_call_id"] == "call_1"
    assert second["messages"][3]["content"] == "done\n"
    assert second["messages"][-1]["content"] == "final"
    assert "loss_mask" not in second["messages"][-1]


def test_recorded_assistant_mask_is_preserved(tmp_path):
    path = _transcript(tmp_path)
    records = [json.loads(line) for line in path.read_text().splitlines()]
    for record in records[2:4]:
        record["message"]["loss_mask"] = True
    path.write_text("\n".join(json.dumps(record) for record in records))
    first = export_segments(
        path, role="producer", critique_round=None, session_id="s", model_id="model",
    )[0]
    assert first["messages"][2]["loss_mask"] is True
    assert "loss_mask" not in first["messages"][-1]


@pytest.mark.parametrize("synthetic", [True, False])
def test_api_diagnostics_are_not_model_output(tmp_path, synthetic):
    path = _transcript(tmp_path)
    records = [json.loads(line) for line in path.read_text().splitlines()]
    text = "API Error: Connection lost mid-response."
    records.insert(5, {
        "type": "assistant", "isApiErrorMessage": synthetic,
        "message": {
            "role": "assistant", "model": "<synthetic>" if synthetic else "model-x",
            "content": [{"type": "text", "text": text}],
        },
    })
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    messages = export_segments(
        path, role="producer", critique_round=None, session_id="s1", model_id="model-x",
    )[0]["messages"]
    assert (text in messages[-1]["content"]) is not synthetic
    assert messages[-1]["content"].endswith("ok")
    assert messages[2]["reasoning_content"] == "plan"
    assert messages[2]["tool_calls"][0]["id"] == "call_1"
    assert messages[3]["tool_call_id"] == "call_1"
