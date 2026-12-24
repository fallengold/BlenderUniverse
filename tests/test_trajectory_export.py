from __future__ import annotations

import base64
import gzip
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from blender_universe.messages import assistant_message
from blender_universe.runners.codex import trajectory as codex_trajectory
from blender_universe.runners.hermes import trajectory_export as runtime_plugin
from blender_universe.runners.openclaw import trajectory as openclaw_trajectory


def configure_export(monkeypatch, tmp_path: Path, *, role: str = "producer") -> Path:
    runtime_plugin._pending.clear()
    runtime_plugin._tool_success.clear()
    trajectory = tmp_path / "trajectories" / f"{role}.json"
    monkeypatch.setenv("PIPELINE_TRAJECTORY_PATH", str(trajectory))
    monkeypatch.setenv("PIPELINE_TRAJECTORY_MEDIA_DIR", str(tmp_path / "trajectory-media"))
    monkeypatch.setenv("PIPELINE_TRAJECTORY_ERROR_PATH", str(tmp_path / "export.error"))
    monkeypatch.setenv(
        "PIPELINE_TRAJECTORY_METADATA",
        json.dumps(
            {
                "task_id": "task",
                "environment_id": "environment",
                "role": role,
                "critique_round": None,
                "skills": [],
            }
        ),
    )
    return trajectory


def segments(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def tool_call(call_id: str = "call-1") -> SimpleNamespace:
    return SimpleNamespace(
        id=call_id,
        call_id=None,
        function=SimpleNamespace(name="inspect", arguments='{"detail":true}'),
    )


def response(
    content: str, *, calls=None, reasoning=None, signature=None, provider_data=None
) -> SimpleNamespace:
    return SimpleNamespace(
        content=content,
        tool_calls=calls,
        reasoning_content=reasoning,
        reasoning=None,
        reasoning_signature=signature,
        provider_data=provider_data or {},
    )


def test_chat_export_preserves_tools_tool_status_reasoning_and_media(
    monkeypatch, tmp_path: Path
) -> None:
    path = configure_export(monkeypatch, tmp_path)
    tools = [
        {
            "type": "function",
            "function": {
                "name": "inspect",
                "description": "Inspect the render",
                "parameters": {"type": "object", "properties": {}},
            },
        }
    ]
    first_messages = [
        {"role": "system", "content": "System"},
        {"role": "user", "content": "Inspect it"},
    ]
    runtime_plugin._on_pre_api_request(
        api_request_id="request-1",
        request_messages=first_messages,
        request_tools=tools,
        request_instructions=None,
        request_system=None,
        api_mode="chat_completions",
        model="model",
        provider="provider",
        session_id="session",
    )
    runtime_plugin._on_post_api_request(
        api_request_id="request-1",
        assistant_message=response(
            "",
            calls=[tool_call()],
            reasoning="Inspect before answering.",
            signature="opaque-signature",
        ),
    )
    runtime_plugin._on_post_tool_call(tool_call_id="call-1", status="ok")
    runtime_plugin._tool_success.clear()

    image = b"\x89PNG\r\n\x1a\nfixture"
    image_url = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
    second_messages = [
        *first_messages,
        {
            "role": "assistant",
            "content": "",
            "reasoning_content": "Inspect before answering.",
            "reasoning_signature": "opaque-signature",
            "tool_calls": [
                {
                    "id": "call-1",
                    "type": "function",
                    "function": {"name": "inspect", "arguments": '{"detail":true}'},
                }
            ],
        },
        {
            "role": "tool",
            "name": "inspect",
            "tool_call_id": "call-1",
            "content": [
                {"type": "text", "text": "Rendered image"},
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": "End"},
            ],
        },
    ]
    runtime_plugin._on_pre_api_request(
        api_request_id="request-2",
        request_messages=second_messages,
        request_tools=tools,
        request_instructions=None,
        request_system=None,
        api_mode="chat_completions",
        model="model",
        provider="provider",
        session_id="session",
    )
    runtime_plugin._on_post_api_request(
        api_request_id="request-2", assistant_message=response("Looks correct")
    )

    exported = segments(path)
    assert len(exported) == 1
    segment = exported[0]
    assert all("loss_mask" not in message for message in segment["messages"])
    assert segment["tools"] == tools
    assert segment["messages"][2]["tool_calls"][0]["function"]["arguments"] == {
        "detail": True
    }
    assert segment["messages"][2]["reasoning_signature"] == "opaque-signature"
    tool_result = segment["messages"][3]
    assert tool_result["name"] == "inspect"
    assert tool_result["success"] is True
    assert [block["type"] for block in tool_result["content"]] == [
        "text",
        "image_url",
        "text",
    ]
    assert segment["images"] == [tool_result["content"][1]["image_url"]["url"]]
    assert (tmp_path / segment["images"][0]).read_bytes() == image


def test_context_replacement_starts_a_masked_segment(monkeypatch, tmp_path: Path) -> None:
    path = configure_export(monkeypatch, tmp_path)
    common = {
        "request_tools": [],
        "request_instructions": None,
        "request_system": None,
        "api_mode": "chat_completions",
        "model": "model",
        "provider": "provider",
        "session_id": "session",
    }
    runtime_plugin._on_pre_api_request(
        api_request_id="one",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Original"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="one", assistant_message=response("First answer")
    )
    runtime_plugin._on_pre_api_request(
        api_request_id="two",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Compressed context"},
        ],
        **{**common, "session_id": "compressed-session"},
    )
    runtime_plugin._on_post_api_request(
        api_request_id="two", assistant_message=response("Continued answer")
    )
    runtime_plugin._on_pre_api_request(
        api_request_id="three",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Compressed context"},
            {"role": "assistant", "content": "Continued answer"},
            {"role": "user", "content": "Continue after compression"},
        ],
        **{**common, "session_id": "compressed-session"},
    )
    runtime_plugin._on_post_api_request(
        api_request_id="three", assistant_message=response("Final answer")
    )

    exported = segments(path)
    assert len(exported) == 2
    assert exported[1]["metadata"]["segment_ordinal"] == 2
    assert all("loss_mask" not in message for message in exported[1]["messages"])


def test_same_session_context_reencoding_stays_in_one_segment(
    monkeypatch, tmp_path: Path
) -> None:
    path = configure_export(monkeypatch, tmp_path)
    common = {
        "request_tools": [],
        "request_instructions": "System",
        "request_system": None,
        "api_mode": "codex_responses",
        "model": "model",
        "provider": "provider",
        "session_id": "session",
    }
    runtime_plugin._on_pre_api_request(
        api_request_id="one",
        request_messages=[{"role": "user", "content": "Task"}],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="one", assistant_message=response("First answer")
    )
    runtime_plugin._on_pre_api_request(
        api_request_id="two",
        request_messages=[
            {"role": "user", "content": "Task"},
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "First answer"}],
            },
            {"role": "user", "content": "Continue"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="two", assistant_message=response("Second answer")
    )

    exported = segments(path)
    assert len(exported) == 1
    assert [message["role"] for message in exported[0]["messages"]] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert all("loss_mask" not in message for message in exported[0]["messages"])


def test_incomplete_response_does_not_create_a_canonical_segment(
    monkeypatch, tmp_path: Path
) -> None:
    path = configure_export(monkeypatch, tmp_path)
    request = {
        "request_messages": [
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
        ],
        "request_tools": [],
        "request_instructions": None,
        "request_system": None,
        "api_mode": "chat_completions",
        "model": "model",
        "provider": "provider",
        "session_id": "session",
    }
    runtime_plugin._on_pre_api_request(api_request_id="partial", **request)
    runtime_plugin._on_post_api_request(
        api_request_id="partial",
        finish_reason="length",
        assistant_message=response("Partial"),
    )
    assert not path.exists()

    runtime_plugin._on_pre_api_request(api_request_id="complete", **request)
    runtime_plugin._on_post_api_request(
        api_request_id="complete",
        finish_reason="stop",
        assistant_message=response("Complete"),
    )
    assert segments(path)[0]["messages"][-1]["content"] == "Complete"


def test_responses_request_is_projected_to_data_agent_format(monkeypatch, tmp_path: Path) -> None:
    path = configure_export(monkeypatch, tmp_path, role="process_evaluation")
    runtime_plugin._on_pre_api_request(
        api_request_id="responses",
        request_messages=[
            {
                "role": "user",
                "content": [{"type": "input_text", "text": "Evaluate"}],
            }
        ],
        request_tools=[
            {
                "type": "function",
                "name": "read_file",
                "description": "Read a file",
                "parameters": {"type": "object", "properties": {}},
                "strict": False,
            }
        ],
        request_instructions="Effective system",
        request_system=None,
        api_mode="codex_responses",
        model="gpt",
        provider="openai",
        session_id="responses-session",
    )
    runtime_plugin._on_post_api_request(
        api_request_id="responses", assistant_message=response("Accepted")
    )

    segment = segments(path)[0]
    assert segment["messages"] == [
        {"role": "system", "content": "Effective system"},
        {"role": "user", "content": [{"type": "text", "text": "Evaluate"}]},
        {"role": "assistant", "content": "Accepted"},
    ]
    assert segment["tools"][0]["function"]["name"] == "read_file"


def test_responses_sfa_native_multimodal_tool_output_is_exported(
    monkeypatch, tmp_path: Path
) -> None:
    path = configure_export(monkeypatch, tmp_path)
    image = b"\x89PNG\r\n\x1a\nSFA fixture"
    image_url = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
    runtime_plugin._on_post_tool_call(tool_call_id="call-image", status="ok")
    runtime_plugin._on_pre_api_request(
        api_request_id="sfa-image",
        request_messages=[
            {"role": "user", "content": "Inspect the tool image"},
            {
                "type": "function_call",
                "call_id": "call-image",
                "name": "render",
                "arguments": "{}",
            },
            {
                "type": "function_call_output",
                "call_id": "call-image",
                "output": [
                    {"type": "input_text", "text": "Rendered image"},
                    {"type": "input_image", "image_url": image_url},
                ],
            },
        ],
        request_tools=[],
        request_instructions="Effective system",
        request_system=None,
        api_mode="codex_responses",
        model="gpt-5.4",
        provider="custom",
        session_id="sfa-session",
    )
    runtime_plugin._on_post_api_request(
        api_request_id="sfa-image",
        assistant_message=response("The render contains a teal cube."),
    )

    segment = segments(path)[0]
    assert [message["role"] for message in segment["messages"]] == [
        "system",
        "user",
        "assistant",
        "tool",
        "assistant",
    ]
    tool_result = segment["messages"][3]
    assert tool_result["role"] == "tool"
    assert tool_result["name"] == "render"
    assert tool_result["tool_call_id"] == "call-image"
    assert tool_result["success"] is True
    assert tool_result["content"][0] == {"type": "text", "text": "Rendered image"}
    image_block = tool_result["content"][1]
    assert image_block["type"] == "image_url"
    assert segment["images"] == [image_block["image_url"]["url"]]
    assert (tmp_path / segment["images"][0]).read_bytes() == image


def test_responses_context_replacement_preserves_inherited_signature(
    monkeypatch, tmp_path: Path
) -> None:
    path = configure_export(monkeypatch, tmp_path)
    common = {
        "request_tools": [],
        "request_instructions": "Effective system",
        "request_system": None,
        "api_mode": "codex_responses",
        "model": "gpt",
        "provider": "openai",
        "session_id": "responses-session",
    }
    runtime_plugin._on_pre_api_request(
        api_request_id="initial",
        request_messages=[{"role": "user", "content": "Original task"}],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="initial",
        assistant_message=response(
            "Original answer",
            reasoning="Original summary",
            provider_data={
                "codex_reasoning_items": [
                    {"type": "reasoning", "encrypted_content": "encrypted-original"}
                ]
            },
        ),
    )

    runtime_plugin._on_pre_api_request(
        api_request_id="compressed",
        request_messages=[
            {
                "type": "reasoning",
                "encrypted_content": "encrypted-original",
                "summary": [{"type": "summary_text", "text": "Original summary"}],
            },
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "Original answer"}],
            },
            {"role": "user", "content": "Compressed continuation"},
        ],
        **{**common, "session_id": "responses-compression-child"},
    )
    runtime_plugin._on_post_api_request(
        api_request_id="compressed", assistant_message=response("Continued answer")
    )

    exported = segments(path)
    assert len(exported) == 2
    inherited = exported[1]["messages"][1]
    assert inherited["role"] == "assistant"
    assert inherited["reasoning_content"] == "Original summary"
    assert inherited["reasoning_signature"] == "encrypted-original"
    assert inherited["loss_mask"] is True
    assert all(
        "loss_mask" not in message
        for message in exported[1]["messages"]
        if message["role"] != "assistant"
    )


def test_provider_reasoning_signature_is_preserved() -> None:
    message = assistant_message(
        response(
            "Answer",
            reasoning="Reasoning",
            provider_data={
                "reasoning_details": [
                    {"type": "thinking", "thinking": "Reasoning", "signature": "signed"}
                ]
            },
        )
    )

    assert message["reasoning_signature"] == "signed"

    multiple = assistant_message(
        response(
            "Answer",
            provider_data={
                "reasoning_details": [
                    {"type": "thinking", "signature": "signed-one"},
                    {"type": "redacted_thinking", "data": "signed-two"},
                ]
            },
        )
    )
    assert multiple["reasoning_signature"] == "signed-one\nsigned-two"


def test_codex_encrypted_reasoning_is_encoded_as_reasoning_signature() -> None:
    single = assistant_message(
        response(
            "Answer",
            provider_data={
                "codex_reasoning_items": [
                    {"type": "reasoning", "encrypted_content": "encrypted-one"}
                ]
            },
        )
    )
    message = assistant_message(
        response(
            "Answer",
            reasoning="Reasoning",
            provider_data={
                "codex_reasoning_items": [
                    {
                        "type": "reasoning",
                        "id": "rs-1",
                        "encrypted_content": "encrypted-one",
                        "summary": [],
                    },
                    {
                        "type": "reasoning",
                        "id": "rs-2",
                        "encrypted_content": "encrypted-two",
                        "summary": [],
                    },
                ]
            },
        )
    )

    assert single["reasoning_signature"] == "encrypted-one"
    assert message["reasoning_signature"] == "encrypted-one\nencrypted-two"


def test_anthropic_request_is_projected_without_a_second_schema(
    monkeypatch, tmp_path: Path
) -> None:
    path = configure_export(monkeypatch, tmp_path)
    runtime_plugin._on_pre_api_request(
        api_request_id="anthropic",
        request_messages=[
            {"role": "user", "content": "Inspect"},
            {
                "role": "assistant",
                "content": [
                    {"type": "thinking", "thinking": "Need evidence", "signature": "sig"},
                    {"type": "text", "text": ""},
                    {"type": "tool_use", "id": "tool-1", "name": "inspect", "input": {}},
                ],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "tool-1",
                        "content": "Scene is valid",
                        "is_error": False,
                    },
                    {"type": "text", "text": "Continue after the result"},
                ],
            },
        ],
        request_tools=[
            {
                "name": "inspect",
                "description": "Inspect the scene",
                "input_schema": {"type": "object", "properties": {}},
            }
        ],
        request_instructions=None,
        request_system=[{"type": "text", "text": "Effective system"}],
        api_mode="anthropic_messages",
        model="claude",
        provider="anthropic",
        session_id="anthropic-session",
    )
    runtime_plugin._on_post_api_request(
        api_request_id="anthropic",
        finish_reason="end_turn",
        assistant_message=response("Done"),
    )

    segment = segments(path)[0]
    assert segment["messages"][0] == {
        "role": "system",
        "content": [{"type": "text", "text": "Effective system"}],
    }
    assert segment["messages"][2]["reasoning_content"] == "Need evidence"
    assert segment["messages"][2]["reasoning_signature"] == "sig"
    assert segment["messages"][3] == {
        "role": "tool",
        "name": "inspect",
        "tool_call_id": "tool-1",
        "content": "Scene is valid",
        "success": True,
    }
    assert segment["messages"][4] == {
        "role": "user",
        "content": [{"type": "text", "text": "Continue after the result"}],
    }
    assert segment["tools"][0]["function"]["parameters"] == {
        "type": "object",
        "properties": {},
    }


def test_role_export_preserves_media_referenced_by_another_role(
    monkeypatch, tmp_path: Path
) -> None:
    producer_path = tmp_path / "trajectories/producer.json"
    producer_path.parent.mkdir(parents=True)
    producer_path.write_text(
        json.dumps(
            [
                {
                    "messages": [{"role": "system", "content": "System"}],
                    "tools": [],
                    "images": ["trajectory-media/producer-image.png"],
                    "metadata": {"role": "producer", "critique_round": None},
                }
            ],
            indent=4,
        )
        + "\n",
        encoding="utf-8",
    )
    media = tmp_path / "trajectory-media/producer-image.png"
    media.parent.mkdir()
    media.write_bytes(b"producer image")
    configure_export(monkeypatch, tmp_path, role="critique")

    runtime_plugin._on_pre_api_request(
        api_request_id="critique",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Critique"},
        ],
        request_tools=[],
        request_instructions=None,
        request_system=None,
        api_mode="chat_completions",
        model="model",
        provider="provider",
        session_id="critique-session",
    )
    runtime_plugin._on_post_api_request(
        api_request_id="critique", assistant_message=response("Done")
    )

    assert media.read_bytes() == b"producer image"


def _chat_common() -> dict:
    return {
        "request_tools": [],
        "request_instructions": None,
        "request_system": None,
        "api_mode": "chat_completions",
        "model": "model",
        "provider": "provider",
        "session_id": "session",
    }


def test_chat_replayed_assistant_whitespace_stays_in_one_segment(
    monkeypatch, tmp_path: Path
) -> None:
    """Hermes strips assistant content at its storage boundary, so a replayed turn
    is the stripped form of the response. That normalization is not a context
    change and must not start a new Segment."""
    path = configure_export(monkeypatch, tmp_path)
    common = _chat_common()
    runtime_plugin._on_pre_api_request(
        api_request_id="one",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="one", assistant_message=response("\n\nFirst answer")
    )
    runtime_plugin._on_pre_api_request(
        api_request_id="two",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
            {"role": "assistant", "content": "First answer"},
            {"role": "user", "content": "Continue"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="two", assistant_message=response("Second answer")
    )

    exported = segments(path)
    assert len(exported) == 1
    assert [message["role"] for message in exported[0]["messages"]] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert exported[0]["messages"][2]["content"] == "First answer"


def test_chat_replayed_assistant_think_block_stays_in_one_segment(
    monkeypatch, tmp_path: Path
) -> None:
    """Hermes removes inline reasoning before persisting assistant content."""
    path = configure_export(monkeypatch, tmp_path)
    common = _chat_common()
    runtime_plugin._on_pre_api_request(
        api_request_id="one",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="one",
        assistant_message=response("<think>private reasoning</think>\nFirst answer"),
    )
    runtime_plugin._on_pre_api_request(
        api_request_id="two",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
            {"role": "assistant", "content": "First answer"},
            {"role": "user", "content": "Continue"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="two", assistant_message=response("Second answer")
    )

    exported = segments(path)
    assert len(exported) == 1
    assert exported[0]["messages"][2]["content"] == "First answer"


def test_unresolved_tool_call_exports_as_unknown(
    monkeypatch, tmp_path: Path
) -> None:
    """A tool call the harness never dispatched has no recorded status, so the
    export records it as unknown rather than claiming a failure it never observed.
    The export still succeeds instead of aborting the whole trajectory."""
    path = configure_export(monkeypatch, tmp_path)
    common = _chat_common()
    runtime_plugin._on_pre_api_request(
        api_request_id="one",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="one",
        assistant_message=response("", calls=[tool_call("call-1")]),
    )
    runtime_plugin._on_pre_api_request(
        api_request_id="two",
        request_messages=[
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Task"},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {"name": "inspect", "arguments": {"detail": True}},
                    }
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "call-1",
                "name": "inspect",
                "content": "invalid tool name",
            },
        ],
        **common,
    )
    runtime_plugin._on_post_api_request(
        api_request_id="two", assistant_message=response("Recovered")
    )

    exported = segments(path)
    assert len(exported) == 1
    tool_messages = [m for m in exported[0]["messages"] if m["role"] == "tool"]
    assert tool_messages
    assert all(message["success"] is None for message in tool_messages)


# ---------------------------------------------------------------------------
# OpenClaw exporter: reasoning signature + tools/ids match the canonical format.
# ---------------------------------------------------------------------------

def test_responses_envelope_is_reduced_to_encrypted_content() -> None:
    values = openclaw_trajectory._reasoning_signature_values(
        '{"id":"rs_1","type":"reasoning","summary":[{"text":"x"}],"encrypted_content":"gAAAAblob"}'
    )
    assert values == ["gAAAAblob"]


def test_multiple_reasoning_items_keep_each_encrypted_content() -> None:
    values = openclaw_trajectory._reasoning_signature_values(
        '[{"id":"a","encrypted_content":"B1"},{"id":"b","encrypted_content":"B2"}]'
    )
    assert values == ["B1", "B2"]


def test_provider_signature_passes_through_verbatim() -> None:
    # Anthropic-style signature: not a Responses envelope, so keep it as-is.
    assert openclaw_trajectory._reasoning_signature_values("sig-abc-123") == ["sig-abc-123"]


def test_envelope_without_encrypted_content_is_preserved() -> None:
    raw = '{"id":"x","type":"reasoning"}'
    assert openclaw_trajectory._reasoning_signature_values(raw) == [raw]


def test_empty_signature_is_dropped() -> None:
    assert openclaw_trajectory._reasoning_signature_values("") == []
    assert openclaw_trajectory._reasoning_signature_values(None) == []


def test_export_joins_encrypted_content_across_thinking_blocks(monkeypatch) -> None:
    records = [
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "type": "thinking",
                        "thinking": "",
                        "thinkingSignature": '{"id":"a","encrypted_content":"B1"}',
                    },
                    {
                        "type": "thinking",
                        "thinking": "",
                        "thinkingSignature": '{"id":"b","encrypted_content":"B2"}',
                    },
                    {"type": "text", "text": "done"},
                ],
            },
        }
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)

    segment = openclaw_trajectory.export_trajectory(
        db_path=Path("openclaw-agent.sqlite"),
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
    )

    message = segment["messages"][-1]
    assert message["role"] == "assistant"
    assert message["reasoning_signature"] == "B1\nB2"
    # The item envelope must not leak into the canonical field.
    assert "encrypted_content" not in message["reasoning_signature"]
    assert message["content"] == "done"


def _capture_db(tmp_path, request_body, response_stream):
    """Build a minimal debug-proxy capture DB (FR-1 shape)."""
    path = tmp_path / "capture.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        "create table capture_events (id integer primary key, direction text, kind text, "
        "data_text text, data_blob_id text);"
        "create table capture_blobs (blob_id text primary key, encoding text, data blob);"
    )
    if request_body is not None:
        conn.execute(
            "insert into capture_events values (1,'outbound','request',?,null)",
            (json.dumps(request_body),),
        )
    if response_stream is not None:
        conn.execute("insert into capture_blobs values ('b1','gzip',?)",
                     (gzip.compress(response_stream.encode()),))
        conn.execute("insert into capture_events values (2,'local','response',null,'b1')")
    conn.commit()
    conn.close()
    return path


_FLAT_TOOLS = [
    {"type": "function", "name": "exec", "description": "Run shell",
     "parameters": {"type": "object", "properties": {
         "env": {"type": "object", "patternProperties": {"^.*$": {"type": "string"}}},
         "host": {"enum": ["auto", "gateway", "node"]}}}},
    {"type": "function", "name": "ls", "description": "List",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}},
]


def test_tools_read_from_captured_request_body(tmp_path) -> None:
    db = _capture_db(tmp_path, {"tools": _FLAT_TOOLS}, None)
    tools = openclaw_trajectory._tools_from_capture(db)
    assert [t["name"] for t in tools] == ["exec", "ls"]


def test_tools_fall_back_to_echoed_response_stream(tmp_path) -> None:
    stream = "event: response.created\ndata: " + json.dumps(
        {"type": "response.created", "response": {"tools": _FLAT_TOOLS}}
    ) + "\n\n"
    db = _capture_db(tmp_path, None, stream)
    tools = openclaw_trajectory._tools_from_capture(db)
    assert [t["name"] for t in tools] == ["exec", "ls"]


def test_captured_request_body_wins_over_the_echo(tmp_path) -> None:
    """When both records exist the outbound request decides, not the echo."""
    echo_only = [{"type": "function", "name": "echo_only", "description": "Echo"}]
    stream = "event: response.created\ndata: " + json.dumps(
        {"type": "response.created", "response": {"tools": echo_only}}
    ) + "\n\n"
    db = _capture_db(tmp_path, {"tools": _FLAT_TOOLS}, stream)
    tools = openclaw_trajectory._tools_from_capture(db)
    assert [t["name"] for t in tools] == ["exec", "ls"]


def test_captured_tools_keep_deep_schema_intact(tmp_path) -> None:
    db = _capture_db(tmp_path, {"tools": _FLAT_TOOLS}, None)
    tools = openclaw_trajectory._tools_from_capture(db)
    canonical = openclaw_trajectory._canonical_tools(tools)
    exec_tool = canonical[0]["function"]
    # The wire shape is flattened to the canonical nested form, schema untouched.
    assert canonical[0]["type"] == "function"
    assert exec_tool["parameters"]["properties"]["env"]["patternProperties"] == {
        "^.*$": {"type": "string"}
    }
    assert exec_tool["parameters"]["properties"]["host"]["enum"] == ["auto", "gateway", "node"]


def test_tool_result_id_comes_from_message_level(monkeypatch) -> None:
    # OpenClaw records the originating call id on the message itself; the
    # exporter must not look only inside content blocks (that yields null).
    records = [
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "toolCall", "id": "call_1|fc_1", "name": "ls", "arguments": {}}
                ],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "toolResult",
                "toolCallId": "call_1|fc_1",
                "toolName": "ls",
                "content": [{"type": "text", "text": "ok"}],
            },
        },
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)

    segment = openclaw_trajectory.export_trajectory(
        db_path=Path("openclaw-agent.sqlite"),
        role="producer", critique_round=None, session_id="s", model_id="m",
        provider="openclaw",
    )

    tool_message = segment["messages"][-1]
    assert tool_message["role"] == "tool"
    assert tool_message["tool_call_id"] == "call_1|fc_1"
    assert tool_message["name"] == "ls"


def test_dangling_tool_call_is_dropped(monkeypatch) -> None:
    # A provider-aborted turn leaves an assistant tool call with no result; the
    # canonical conversation must not carry an unanswered call.
    records = [
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [{"type": "toolCall", "id": "call_aborted", "name": "view_image", "arguments": {}}],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "text", "text": "done"},
                    {"type": "toolCall", "id": "call_ok", "name": "ls", "arguments": {}},
                ],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "toolResult", "toolCallId": "call_ok", "toolName": "ls",
                "content": [{"type": "text", "text": "ok"}],
            },
        },
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)

    segment = openclaw_trajectory.export_trajectory(
        db_path=Path("openclaw-agent.sqlite"),
        role="producer", critique_round=None, session_id="s", model_id="m",
        provider="openclaw",
    )

    assistants = [m for m in segment["messages"] if m.get("role") == "assistant"]
    calls = [c["id"] for m in assistants for c in (m.get("tool_calls") or [])]
    assert calls == ["call_ok"]
    assert all(m.get("role") != "tool" or m.get("tool_call_id") for m in segment["messages"])


def test_missing_capture_falls_back_to_trace(monkeypatch) -> None:
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: [])
    monkeypatch.setattr(
        openclaw_trajectory, "_load_trace",
        lambda *a, **k: {"tools": [{"name": "ls", "description": "List",
                                     "parameters": {"type": "object", "properties": {}}}],
                          "system_prompt": "", "usage": {}, "prompt_cache": {}},
    )
    segment = openclaw_trajectory.export_trajectory(
        db_path=Path("openclaw-agent.sqlite"),
        role="producer", critique_round=None, session_id="s", model_id="m",
        provider="openclaw", capture_db_path=None,
    )
    assert segment["tools"][0]["function"]["name"] == "ls"


# A 1x1 PNG, enough for the exporters to sniff the media type from magic bytes.
_TINY_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQ"
    "AAAABJRU5ErkJggg=="
)


def test_openclaw_tool_result_images_are_persisted(monkeypatch, tmp_path: Path) -> None:
    records = [
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [{"type": "toolCall", "id": "call-1", "name": "view_image", "arguments": {}}],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "toolResult",
                "toolCallId": "call-1",
                "toolName": "view_image",
                "content": [
                    {"type": "text", "text": "Loaded 1 image"},
                    {"type": "image", "data": _TINY_PNG, "mimeType": "image/png"},
                ],
            },
        },
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)
    media_dir = tmp_path / "trajectory-media"

    segment = openclaw_trajectory.export_trajectory(
        db_path=Path("openclaw-agent.sqlite"),
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
        media_dir=media_dir,
    )

    assert len(segment["images"]) == 1
    relative = segment["images"][0]
    assert relative.startswith("trajectory-media/") and relative.endswith(".png")
    assert (tmp_path / relative).read_bytes().startswith(b"\x89PNG")
    tool = [m for m in segment["messages"] if m["role"] == "tool"][-1]
    assert tool["content"][0] == {"type": "text", "text": "Loaded 1 image"}
    assert tool["content"][1] == {"type": "image_url", "image_url": {"url": relative}}


def test_codex_tool_output_images_are_persisted(tmp_path: Path) -> None:
    rollout = tmp_path / "rollout.jsonl"
    events = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "sys"}}},
        {
            "type": "response_item",
            "payload": {"type": "custom_tool_call", "call_id": "c1", "name": "exec", "input": ""},
        },
        {
            "type": "response_item",
            "payload": {
                "type": "custom_tool_call_output",
                "call_id": "c1",
                "output": [
                    {"type": "input_text", "text": "Script completed"},
                    {"type": "input_image", "image_url": f"data:image/png;base64,{_TINY_PNG}"},
                ],
            },
        },
    ]
    rollout.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    media_dir = tmp_path / "trajectory-media"

    segment = codex_trajectory.export_trajectory(
        rollout,
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="codex",
        media_dir=media_dir,
    )

    assert len(segment["images"]) == 1
    relative = segment["images"][0]
    assert (tmp_path / relative).read_bytes().startswith(b"\x89PNG")
    tool = [m for m in segment["messages"] if m["role"] == "tool"][-1]
    assert tool["content"][1]["image_url"]["url"] == relative


def test_codex_regular_function_calls_are_exported(tmp_path: Path) -> None:
    rollout = tmp_path / "rollout.jsonl"
    events = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "sys"}}},
        {
            "type": "response_item",
            "payload": {
                "type": "function_call",
                "call_id": "c1",
                "name": "exec_command",
                "arguments": '{"cmd": "pwd"}',
            },
        },
        {
            "type": "response_item",
            "payload": {"type": "function_call_output", "call_id": "c1", "output": "/workspace"},
        },
        {
            "type": "response_item",
            "payload": {
                "type": "function_call",
                "call_id": "c2",
                "name": "view_image",
                "arguments": '{"path": "hero.png"}',
            },
        },
        {
            "type": "response_item",
            "payload": {
                "type": "function_call_output",
                "call_id": "c2",
                "output": [
                    {"type": "input_text", "text": "Loaded 1 image"},
                    {"type": "input_image", "image_url": f"data:image/png;base64,{_TINY_PNG}"},
                ],
            },
        },
    ]
    rollout.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    media_dir = tmp_path / "trajectory-media"

    segment = codex_trajectory.export_trajectory(
        rollout,
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="codex",
        media_dir=media_dir,
    )

    calls = [call for message in segment["messages"] for call in (message.get("tool_calls") or [])]
    assert [call["function"]["name"] for call in calls] == ["exec_command", "view_image"]
    assert calls[0]["function"]["arguments"] == {"cmd": "pwd"}
    assert calls[1]["function"]["arguments"] == {"path": "hero.png"}
    assert len(segment["images"]) == 1
    assert (tmp_path / segment["images"][0]).read_bytes().startswith(b"\x89PNG")


def test_export_without_media_dir_keeps_text_only(monkeypatch) -> None:
    records = [
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [{"type": "toolCall", "id": "call-1", "name": "view_image", "arguments": {}}],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "toolResult",
                "toolCallId": "call-1",
                "toolName": "view_image",
                "content": [
                    {"type": "text", "text": "Loaded 1 image"},
                    {"type": "image", "data": _TINY_PNG, "mimeType": "image/png"},
                ],
            },
        },
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)

    segment = openclaw_trajectory.export_trajectory(
        db_path=Path("openclaw-agent.sqlite"),
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
    )

    assert segment["images"] == []
    tool = [m for m in segment["messages"] if m["role"] == "tool"][-1]
    assert tool["content"] == "Loaded 1 image"


def _codex_rollout(tmp_path: Path, *, compacted: bool, broken_tail: bool = False) -> Path:
    """A rollout shaped like a real one, optionally carrying a ``compacted`` record."""
    events: list[dict[str, object]] = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "sys"}}},
        {
            "type": "response_item",
            "payload": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "first ask"}],
            },
        },
        {
            "type": "response_item",
            "payload": {"type": "custom_tool_call", "call_id": "c1", "name": "exec", "input": "run"},
        },
        {
            "type": "response_item",
            "payload": {
                "type": "custom_tool_call_output",
                "call_id": "c1",
                "output": [{"type": "input_text", "text": "PRE-COMPACTION TOOL OUTPUT"}],
            },
        },
    ]
    if compacted:
        events.append(
            {
                "type": "compacted",
                "payload": {
                    "message": "## Goal\nbuild it",
                    "replacement_history": [
                        {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": "first ask"}],
                        }
                    ],
                    "window_number": 1,
                    "window_id": "w2",
                    "first_window_id": "w1",
                    "previous_window_id": "w1",
                },
            }
        )
    events.extend(
        [
            {
                "type": "response_item",
                "payload": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": "second ask"}],
                },
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": "done"}],
                },
            },
        ]
    )
    lines = [json.dumps(event) for event in events]
    if broken_tail:
        lines.append('{"type": "response_item"')  # truncated write
    rollout = tmp_path / "rollout-2026-01-01T00-00-00-abc.jsonl"
    rollout.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return rollout


def test_codex_compaction_splits_into_context_windows(tmp_path: Path) -> None:
    rollout = _codex_rollout(tmp_path, compacted=True)

    segments = codex_trajectory.export_segments(
        rollout, role="producer", critique_round=None, session_id="s", model_id="m", provider="codex"
    )

    assert [s["metadata"]["segment_ordinal"] for s in segments] == [1, 2]
    pre, post = segments
    assert "PRE-COMPACTION TOOL OUTPUT" in json.dumps(pre["messages"])
    # The post-compaction window is exactly what the model still held: the
    # replacement history plus everything after it — not the compacted turns.
    assert "PRE-COMPACTION TOOL OUTPUT" not in json.dumps(post["messages"])
    assert [m["role"] for m in post["messages"]] == ["system", "user", "user", "assistant"]
    assert post["metadata"]["compaction"]["window_number"] == 1
    assert post["metadata"]["compaction"]["previous_window_id"] == "w1"


def test_codex_export_trajectory_returns_final_window(tmp_path: Path) -> None:
    rollout = _codex_rollout(tmp_path, compacted=True)

    segment = codex_trajectory.export_trajectory(
        rollout, role="producer", critique_round=None, session_id="s", model_id="m", provider="codex"
    )

    assert segment["metadata"]["segment_ordinal"] == 2
    assert "PRE-COMPACTION TOOL OUTPUT" not in json.dumps(segment["messages"])


def test_codex_skipped_records_are_counted(tmp_path: Path) -> None:
    rollout = _codex_rollout(tmp_path, compacted=False, broken_tail=True)

    segments = codex_trajectory.export_segments(
        rollout, role="producer", critique_round=None, session_id="s", model_id="m", provider="codex"
    )

    assert segments[-1]["metadata"]["skipped_records"] == 1


def test_openclaw_compaction_splits_into_context_windows(monkeypatch, tmp_path: Path) -> None:
    records = [
        {
            "type": "message",
            "message": {"role": "user", "content": "first ask"},
        },
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "text", "text": "running"},
                    {"type": "toolCall", "id": "c1", "name": "exec", "arguments": {}},
                ],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "toolResult",
                "toolCallId": "c1",
                "toolName": "exec",
                "content": [{"type": "text", "text": "PRE-COMPACTION TOOL OUTPUT"}],
            },
        },
        {
            "type": "compaction",
            "id": "cmp-1",
            "summary": "## Goal\nbuild it",
            "firstKeptEntryId": "kept-1",
            "tokensBefore": 41000,
        },
        {"type": "message", "message": {"role": "user", "content": "second ask"}},
        {"type": "message", "message": {"role": "assistant", "content": [{"type": "text", "text": "done"}]}},
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)
    monkeypatch.setattr(openclaw_trajectory, "_load_trace", lambda *a, **k: openclaw_trajectory._load_trace.__wrapped__(tmp_path / "missing.sqlite") if hasattr(openclaw_trajectory._load_trace, "__wrapped__") else {"tools": [], "system_prompt": "sys", "usage": {}, "prompt_cache": {}})

    segments = openclaw_trajectory.export_segments(
        db_path=tmp_path / "openclaw-agent.sqlite",
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
    )

    assert [s["metadata"]["segment_ordinal"] for s in segments] == [1, 2]
    pre, post = segments
    assert "PRE-COMPACTION TOOL OUTPUT" in json.dumps(pre["messages"])
    assert "PRE-COMPACTION TOOL OUTPUT" not in json.dumps(post["messages"])
    assert post["messages"][0]["role"] == "system"
    # The summary the harness substituted for the dropped turns heads the window.
    assert post["messages"][1]["role"] == "user"
    assert "REFERENCE ONLY" in post["messages"][1]["content"]
    assert "build it" in post["messages"][1]["content"]
    assert post["metadata"]["compaction"]["tokens_before"] == 41000
    assert post["metadata"]["compaction"]["first_kept_entry_id"] == "kept-1"


def test_openclaw_compacted_window_head_carries_everything_the_model_saw(
    monkeypatch, tmp_path: Path
) -> None:
    """A split point alone is not training data.

    The window that follows a compaction must open with the system prompt, the
    tool specs, the summary of what left the context, and the task statement —
    otherwise the record describes a run whose purpose and tools are missing.
    """
    records = [
        {"type": "message", "message": {"role": "user", "content": "first ask"}},
        {"type": "message", "message": {"role": "assistant", "content": []}},
        {
            "type": "compaction",
            "id": "cmp-1",
            "summary": "## Goal\nbuild it",
            "firstKeptEntryId": "kept-1",
            "tokensBefore": 41000,
        },
        {"type": "message", "message": {"role": "assistant", "content": []}},
        {"type": "message", "message": {"role": "user", "content": "second ask"}},
    ]
    tools = [{"name": "exec", "description": "run", "parameters": {"type": "object"}}]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)
    monkeypatch.setattr(
        openclaw_trajectory,
        "_load_trace",
        lambda *a, **k: {
            "tools": tools,
            "system_prompt": "[Oversized diagnostic JSON redacted]",
            "usage": {},
            "prompt_cache": {},
        },
    )

    segments = openclaw_trajectory.export_segments(
        db_path=tmp_path / "openclaw-agent.sqlite",
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
        system_prompt="REAL SYSTEM PROMPT",
        user_query="REAL TASK PROMPT",
    )

    post = segments[1]
    head = post["messages"][:3]
    assert [m["role"] for m in head] == ["system", "user", "user"]
    # The trace redacted the prompt; the caller's exact text must win.
    assert head[0]["content"] == "REAL SYSTEM PROMPT"
    assert "REFERENCE ONLY" in head[1]["content"] and "build it" in head[1]["content"]
    # The summary says what was done, not what the run is for.
    assert head[2]["content"] == "REAL TASK PROMPT"
    assert [t["function"]["name"] for t in post["tools"]] == ["exec"]
    # Empty assistant frames around a compaction carry nothing the model saw.
    assert all(m.get("content") or m.get("tool_calls") for m in post["messages"])


def test_openclaw_skipped_records_are_counted(monkeypatch, tmp_path: Path) -> None:
    records = [{"type": "message", "message": {"role": "assistant", "content": [{"type": "text", "text": "ok"}]}}]

    def fake_read(db_path, stats=None):
        if stats is not None:
            stats["skipped"] = 2
        return records

    monkeypatch.setattr(openclaw_trajectory, "_read_records", fake_read)
    monkeypatch.setattr(
        openclaw_trajectory,
        "_load_trace",
        lambda *a, **k: {"tools": [], "system_prompt": "", "usage": {}, "prompt_cache": {}},
    )

    segments = openclaw_trajectory.export_segments(
        db_path=tmp_path / "openclaw-agent.sqlite",
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
    )

    assert segments[-1]["metadata"]["skipped_records"] == 2


def test_pipeline_metadata_cannot_relabel_the_context_window(tmp_path: Path) -> None:
    """`PIPELINE_TRAJECTORY_METADATA` is written once per invocation with
    `segment_ordinal: 1`. Merging it over the exporter's own metadata made every
    window of a compacted run report ordinal 1 (observed on real runs, 2026-10-26)."""
    rollout = _codex_rollout(tmp_path, compacted=True)
    pinned = {"task_id": "ssv1-011", "role": "producer", "segment_ordinal": 1}

    segments = codex_trajectory.export_segments(
        rollout,
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="codex",
        pipeline_metadata=dict(pinned),
    )

    assert [s["metadata"]["segment_ordinal"] for s in segments] == [1, 2]
    # Non-identity keys from the caller still land in the metadata.
    assert segments[1]["metadata"]["task_id"] == "ssv1-011"


_ONE_PIXEL_PNG = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQ"
    "DwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _block_urls(segment: dict) -> list[str]:
    urls: list[str] = []
    for message in segment["messages"]:
        content = message.get("content")
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "image_url":
                    urls.append(block["image_url"]["url"])
    return urls


def test_codex_segment_images_exclude_earlier_windows(tmp_path: Path) -> None:
    """Each segment publishes only the media its own messages reference.

    The exporter keeps one image accumulator so run-wide media names stay unique.
    Publishing that accumulator verbatim made every segment claim the earlier
    segments' media -- measured 2026-10-29 on a three-window producer run, segment
    3 listed 10 images while its own messages carried 2 -- which breaks any
    consumer that pairs ``images`` with ``image_url`` blocks by index.

    Inheritance stays intact: a segment that keeps the previous window's tail
    protection block re-emits its image block while replaying, so that image is
    still published in the new segment.
    """
    events: list[dict] = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "sys"}}},
        {
            "type": "response_item",
            "payload": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "first ask"}],
            },
        },
        {
            "type": "response_item",
            "payload": {"type": "custom_tool_call", "call_id": "c1", "name": "exec", "input": "run"},
        },
        {
            "type": "response_item",
            "payload": {
                "type": "custom_tool_call_output",
                "call_id": "c1",
                "output": [
                    {"type": "input_text", "text": "first render"},
                    {"type": "input_image", "image_url": _ONE_PIXEL_PNG},
                ],
            },
        },
        {
            "type": "compacted",
            "payload": {
                "message": "## Goal\nbuild it",
                "replacement_history": [
                    {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": "first ask"}],
                    }
                ],
                "window_number": 1,
                "window_id": "w2",
                "first_window_id": "w1",
                "previous_window_id": "w1",
            },
        },
        {
            "type": "response_item",
            "payload": {"type": "custom_tool_call", "call_id": "c2", "name": "exec", "input": "run"},
        },
        {
            "type": "response_item",
            "payload": {
                "type": "custom_tool_call_output",
                "call_id": "c2",
                "output": [
                    {"type": "input_text", "text": "second render"},
                    {"type": "input_image", "image_url": _ONE_PIXEL_PNG},
                ],
            },
        },
    ]
    rollout = tmp_path / "rollout-2026-01-01T00-00-00-img.jsonl"
    rollout.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    segments = codex_trajectory.export_segments(
        rollout,
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="codex",
        media_dir=tmp_path / "media",
    )

    assert len(segments) == 2
    for segment in segments:
        assert segment["images"] == _block_urls(segment)

    pre, post = segments
    assert len(pre["images"]) == 1
    assert len(post["images"]) == 1
    # The compacted window must not republish the first window's render.
    assert not set(pre["images"]) & set(post["images"])
    assert "producer-segment-002" in post["images"][0]


def test_codex_tool_success_comes_from_the_execution_record(tmp_path: Path) -> None:
    """``success`` is joined from the runtime's execution record, never inferred.

    Codex puts the outcome on ``CommandExecution`` / ``FileChange``, whose ids are
    the tool ``call_id`` themselves; ``function_call_output`` carries no status at
    all. Tools with no execution record keep ``None`` — unknown — instead of a
    guessed ``False``.
    """

    def call(call_id: str, name: str) -> list[dict]:
        return [
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "call_id": call_id,
                    "name": name,
                    "arguments": "{}",
                },
            },
            {
                "type": "response_item",
                "payload": {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": "done",
                },
            },
        ]

    events: list[dict] = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "sys"}}},
        {
            "type": "response_item",
            "payload": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "go"}],
            },
        },
        *call("c-ok", "exec_command"),
        *call("c-fail", "exec_command"),
        *call("c-view", "view_image"),
        # Only two of the three calls have an execution record; the failed one
        # proves the join carries a real negative outcome.
        {
            "type": "response_item",
            "payload": {
                "type": "CommandExecution",
                "id": "c-ok",
                "status": "completed",
                "exit_code": 0,
            },
        },
        {
            "type": "response_item",
            "payload": {
                "type": "CommandExecution",
                "id": "c-fail",
                "status": "failed",
                "exit_code": 1,
            },
        },
    ]
    rollout = tmp_path / "rollout-2026-01-01T00-00-00-status.jsonl"
    rollout.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    segment = codex_trajectory.export_trajectory(
        rollout, role="producer", critique_round=None, session_id="s", model_id="m", provider="codex"
    )

    outcomes = {
        message["tool_call_id"]: message["success"]
        for message in segment["messages"]
        if message["role"] == "tool"
    }
    assert outcomes == {"c-ok": True, "c-fail": False, "c-view": None}


def test_openclaw_tool_success_is_unknown_not_false(monkeypatch, tmp_path: Path) -> None:
    """OpenClaw records no per-tool outcome, so the field stays ``None``.

    ``capture_events.status`` is the provider HTTP status and
    ``worker_session_tool_operations`` is empty, so claiming ``False`` would report
    a failure the runtime never recorded.
    """
    records = [
        {"type": "message", "message": {"role": "user", "content": "go"}},
        {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "text", "text": "running"},
                    {"type": "toolCall", "id": "c1", "name": "exec", "arguments": {}},
                ],
            },
        },
        {
            "type": "message",
            "message": {
                "role": "toolResult",
                "toolCallId": "c1",
                "toolName": "exec",
                "content": [{"type": "text", "text": "done"}],
            },
        },
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)
    monkeypatch.setattr(
        openclaw_trajectory,
        "_load_trace",
        lambda *a, **k: {
            "tools": [],
            "system_prompt": "sys",
            "usage": {},
            "prompt_cache": {},
        },
    )

    segments = openclaw_trajectory.export_segments(
        db_path=tmp_path / "openclaw-agent.sqlite",
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="m",
        provider="openclaw",
    )

    tool_messages = [
        message
        for segment in segments
        for message in segment["messages"]
        if message.get("role") == "tool"
    ]
    assert tool_messages
    assert all(message["success"] is None for message in tool_messages)


def test_codex_inherited_assistant_is_masked_in_compacted_window(tmp_path: Path) -> None:
    """The protected block Codex carries across compaction is prefill, not output.

    ``replacement_history`` is what the following request carried. Its assistant
    turns were generated in the earlier window, so supervising them again would
    train the model on its own prior answer as if it were new. Only items after
    the replacement list are this window's own output.
    """
    events = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "sys"}}},
        {"type": "response_item", "payload": {
            "type": "message", "role": "user",
            "content": [{"type": "input_text", "text": "first ask"}]}},
        {"type": "response_item", "payload": {
            "type": "message", "role": "assistant",
            "content": [{"type": "output_text", "text": "first answer"}]}},
        {"type": "compacted", "payload": {
            "message": "## Goal\nbuild it",
            "replacement_history": [
                {"type": "message", "role": "user",
                 "content": [{"type": "input_text", "text": "first ask"}]},
                {"type": "message", "role": "assistant",
                 "content": [{"type": "output_text", "text": "first answer"}]},
            ],
            "window_number": 1, "window_id": "w2",
            "first_window_id": "w1", "previous_window_id": "w1"}},
        {"type": "response_item", "payload": {
            "type": "message", "role": "user",
            "content": [{"type": "input_text", "text": "second ask"}]}},
        {"type": "response_item", "payload": {
            "type": "message", "role": "assistant",
            "content": [{"type": "output_text", "text": "done"}]}},
    ]
    rollout = tmp_path / "rollout.jsonl"
    rollout.write_text("\n".join(json.dumps(event) for event in events), encoding="utf-8")

    segments = codex_trajectory.export_segments(
        rollout, role="producer", critique_round=None,
        session_id="s", model_id="m", provider="codex",
    )

    assert [segment["metadata"]["segment_ordinal"] for segment in segments] == [1, 2]
    first, second = segments
    assert all("loss_mask" not in message for message in first["messages"])
    inherited = [
        message for message in second["messages"]
        if message["role"] == "assistant" and "first answer" in json.dumps(message["content"])
    ]
    assert inherited, "the replaced turn must still be replayed in the new window"
    assert inherited[0]["loss_mask"] is True
    # The window's own answer stays trainable.
    assert "loss_mask" not in second["messages"][-1]


def test_openclaw_kept_tail_is_replayed_and_masked(monkeypatch, tmp_path: Path) -> None:
    """``firstKeptEntryId`` names context the model still had after compaction.

    Replaying only the summary dropped those turns from the export, and any that
    did come through arrived as ordinary assistant output. They are prefill for
    the new window: present, but out of its training loss.
    """
    records = [
        {"type": "message", "id": "u1",
         "message": {"role": "user", "content": "first ask"}},
        {"type": "message", "id": "kept-1",
         "message": {"role": "assistant",
                     "content": [{"type": "text", "text": "KEPT TAIL ANSWER"}]}},
        {"type": "compaction", "id": "cmp-1", "summary": "## Goal\nbuild it",
         "firstKeptEntryId": "kept-1", "tokensBefore": 41000},
        {"type": "message", "id": "u2",
         "message": {"role": "user", "content": "second ask"}},
        {"type": "message", "id": "a2",
         "message": {"role": "assistant",
                     "content": [{"type": "text", "text": "done"}]}},
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)
    monkeypatch.setattr(
        openclaw_trajectory, "_load_trace",
        lambda *a, **k: {"tools": [], "system_prompt": "sys", "usage": {}, "prompt_cache": {}},
    )

    segments = openclaw_trajectory.export_segments(
        db_path=tmp_path / "openclaw-agent.sqlite",
        role="producer", critique_round=None,
        session_id="s", model_id="m", provider="openclaw",
    )

    assert [segment["metadata"]["segment_ordinal"] for segment in segments] == [1, 2]
    pre, post = segments
    assert all("loss_mask" not in message for message in pre["messages"])
    inherited = [
        message for message in post["messages"]
        if message["role"] == "assistant" and "KEPT TAIL ANSWER" in json.dumps(message["content"])
    ]
    assert inherited, "the kept tail has to head the window the model ran with"
    assert inherited[0]["loss_mask"] is True
    assert "loss_mask" not in post["messages"][-1]


def test_codex_export_preserves_every_context_window(
    tmp_path: Path,
) -> None:
    """Preserve every real window without a downstream training-selection policy."""
    rollout = _codex_rollout(tmp_path, compacted=True)

    segments = codex_trajectory.export_segments(
        rollout, role="producer", critique_round=None,
        session_id="s", model_id="m", provider="codex",
    )

    assert len(segments) == 2
    assert all("delivery" not in segment["metadata"] for segment in segments)


def test_openclaw_export_preserves_every_context_window(
    monkeypatch, tmp_path: Path
) -> None:
    records = [
        {"type": "message", "id": "u1",
         "message": {"role": "user", "content": "first ask"}},
        {"type": "message", "id": "a1",
         "message": {"role": "assistant",
                     "content": [{"type": "text", "text": "first answer"}]}},
        {"type": "compaction", "id": "cmp-1", "summary": "## Goal\nbuild it",
         "firstKeptEntryId": "a1", "tokensBefore": 41000},
        {"type": "message", "id": "u2",
         "message": {"role": "user", "content": "second ask"}},
        {"type": "message", "id": "a2",
         "message": {"role": "assistant",
                     "content": [{"type": "text", "text": "done"}]}},
    ]
    monkeypatch.setattr(openclaw_trajectory, "_read_records", lambda *a, **k: records)
    monkeypatch.setattr(
        openclaw_trajectory, "_load_trace",
        lambda *a, **k: {"tools": [], "system_prompt": "sys", "usage": {}, "prompt_cache": {}},
    )

    segments = openclaw_trajectory.export_segments(
        db_path=tmp_path / "openclaw-agent.sqlite",
        role="producer", critique_round=None,
        session_id="s", model_id="m", provider="openclaw",
    )

    assert len(segments) == 2
    assert all("delivery" not in segment["metadata"] for segment in segments)


def test_single_window_export_has_no_delivery_policy(tmp_path: Path) -> None:
    rollout = _codex_rollout(tmp_path, compacted=False)

    segments = codex_trajectory.export_segments(
        rollout, role="producer", critique_round=None,
        session_id="s", model_id="m", provider="codex",
    )

    assert len(segments) == 1
    assert "delivery" not in segments[0]["metadata"]


@pytest.mark.parametrize("content", [
    "  Answer  ",
    "<think>Hidden</think>\nAnswer",
    "<Thinking>Hidden</Thinking>Answer",
    "<reasoning>Hidden</reasoning>Answer",
    "<REASONING_SCRATCHPAD>Hidden</REASONING_SCRATCHPAD>Answer",
    "<thought>Hidden</thought>Answer",
    "Answer\n<think>unfinished",
    "Use <think> as a literal in prose",
    "</think>Answer",
    '<tool_call>{"name":"inspect"}</tool_call>Answer',
    '<tool_calls>Hidden</tool_calls>Answer',
    '<tool_result>Hidden</tool_result>Answer',
    '<function_call>Hidden</function_call>Answer',
    '<function_calls>Hidden</function_calls>Answer',
    '<function name="inspect">Hidden</function>Answer',
    'Use <function> in JavaScript',
    '</function>Answer',
])
def test_shared_content_normalization_matches_existing_hermes_storage(content):
    from agent.agent_runtime_helpers import strip_think_blocks

    from blender_universe.messages import normalize_assistant_content

    assert normalize_assistant_content(content) == strip_think_blocks(None, content).strip()
