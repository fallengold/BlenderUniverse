from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest

from blender_universe.runners.hermes import single_task_compression as plugin

FACTS = "Recorded factual checkpoint from the supplied operations."
IMAGE_DATA = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "/x8AAwMCAO+aN1sAAAAASUVORK5CYII="
)


@pytest.fixture
def engine_factory(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setattr(plugin, "call_llm", lambda **kwargs: SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=FACTS, tool_calls=None),
                                 finish_reason="stop")],
    ))

    def create(protect_first_n=1):
        engine = plugin.SingleTaskCompressor({
            "model": {"max_tokens": 4096},
            "agent": {"system_prompt": "Create the scene."},
            "compression": {
                "threshold": 0.85, "target_ratio": 0.1,
                "protect_first_n": protect_first_n, "protect_last_n": 3,
                "abort_on_summary_failure": True, "supports_vision": True,
            },
            "auxiliary": {"compression": {"context_length": 16000, "max_output_tokens": 6553}},
        })
        engine.update_model("test-model", 131072, api_mode="chat_completions")
        engine.bind_session_state(None, "protocol-test")
        engine.on_session_start("protocol-test", hermes_home=str(tmp_path))
        return engine

    return create


def source_history():
    messages = [{"role": "user", "content": "Build and render the complete scene."}]
    for index in range(24):
        messages.extend([
            {"role": "assistant", "content": f"Operation {index}", "tool_calls": [{
                "id": f"call_{index}", "type": "function",
                "function": {"name": "terminal", "arguments": "{}"},
            }]},
            {"role": "tool", "tool_call_id": f"call_{index}", "content": "result " * 700},
        ])
    messages.append({"role": "assistant", "content": "The latest observed scene state."})
    return messages


def anthropic_wire(messages):
    from agent.anthropic_adapter import build_anthropic_kwargs

    return build_anthropic_kwargs(
        model="claude-sonnet-4-6", messages=messages, tools=None,
        max_tokens=4096, reasoning_config=None,
    )["messages"]


def codex_wire(messages):
    from agent.codex_responses_adapter import _chat_messages_to_responses_input

    return _chat_messages_to_responses_input(messages)


def add_native_assistant_history(messages, protocol):
    for index, message in enumerate(messages):
        if message["role"] != "assistant":
            continue
        if protocol == "anthropic":
            blocks = [{"type": "thinking", "thinking": f"Thinking {index}.",
                       "signature": f"signature-{index}"},
                      {"type": "text", "text": message["content"]}]
            for call in message.get("tool_calls", []):
                blocks.append({"type": "tool_use", "id": call["id"], "name": "terminal",
                               "input": {}})
            message["anthropic_content_blocks"] = blocks
        else:
            message["codex_message_items"] = [{
                "id": f"msg_{index}", "type": "message", "status": "completed",
                "role": "assistant", "phase": "final_answer",
                "content": [{"type": "output_text", "text": message["content"]}],
            }]


@pytest.mark.parametrize("protect_first_n", [1, 2])
def test_summary_reaches_anthropic_wire_without_modifying_signed_blocks(
    engine_factory, protect_first_n,
):
    messages = source_history()
    add_native_assistant_history(messages, "anthropic")
    signed = [
        {"type": "thinking", "thinking": "Signed reasoning before the recorded state.",
         "signature": "untouched-provider-signature"},
        {"type": "text", "text": messages[-1]["content"]},
    ]
    messages[-1]["anthropic_content_blocks"] = copy.deepcopy(signed)
    original = copy.deepcopy(messages)
    compressed = engine_factory(protect_first_n).compress(messages, current_tokens=120000)
    wire = anthropic_wire(compressed)
    assert json.dumps(wire).count(FACTS) == 1
    thinking = [part for message in wire for part in message["content"]
                if isinstance(part, dict) and part.get("type") == "thinking"]
    assert signed[0] in thinking
    preserved = next(message for message in compressed
                     if message.get("anthropic_content_blocks") == signed)
    assert preserved["anthropic_content_blocks"] == signed
    assert messages == original
    calls = {part["id"] for message in wire for part in message["content"]
             if isinstance(part, dict) and part.get("type") == "tool_use"}
    results = {part["tool_use_id"] for message in wire for part in message["content"]
               if isinstance(part, dict) and part.get("type") == "tool_result"}
    assert calls == results


@pytest.mark.parametrize("protect_first_n", [1, 2])
def test_summary_reaches_responses_wire_preserving_native_phase_and_reasoning(
    engine_factory, protect_first_n,
):
    messages = source_history()
    add_native_assistant_history(messages, "responses")
    native = {"id": "msg_native", "type": "message", "status": "completed",
              "role": "assistant", "phase": "final_answer",
              "content": [{"type": "output_text", "text": messages[-3]["content"]}]}
    reasoning = {"id": "rs_native", "type": "reasoning", "summary": [],
                 "encrypted_content": "opaque-issued-reasoning"}
    messages[-3]["codex_message_items"] = [copy.deepcopy(native)]
    messages[-3]["codex_reasoning_items"] = [copy.deepcopy(reasoning)]
    original = copy.deepcopy(messages)
    compressed = engine_factory(protect_first_n).compress(messages, current_tokens=120000)
    wire = codex_wire(compressed)
    assert json.dumps(wire).count(FACTS) == 1
    item = next(item for item in wire if item.get("id") == "msg_native")
    assert item["content"] == native["content"]
    assert item["phase"] == native["phase"]
    assert next(item for item in wire if item.get("type") == "reasoning")[
        "encrypted_content"
    ] == reasoning["encrypted_content"]
    assert messages == original
    calls = {item["call_id"] for item in wire if item.get("type") == "function_call"}
    results = {item["call_id"] for item in wire if item.get("type") == "function_call_output"}
    assert calls == results


@pytest.mark.parametrize("native_field", ["anthropic_content_blocks", "codex_message_items"])
def test_resume_restores_native_assistant_and_one_summary(engine_factory, native_field):
    messages = source_history()
    if native_field == "anthropic_content_blocks":
        native = [{"type": "thinking", "thinking": "Thinking.", "signature": "signature"},
                  {"type": "text", "text": messages[-3]["content"]},
                  {"type": "tool_use", "id": "call_23", "name": "terminal", "input": {}}]
        convert = anthropic_wire
    else:
        native = [{"type": "message", "id": "msg_resume", "status": "completed",
                   "role": "assistant", "phase": "final_answer",
                   "content": [{"type": "output_text", "text": messages[-3]["content"]}]}]
        convert = codex_wire
    messages[-3][native_field] = copy.deepcopy(native)
    first = engine_factory().compress(messages, current_tokens=120000)
    # Content envelope supplies identity after ephemeral fields disappear.
    # JSON session exports preserve provider-native fields without interpreting them.
    resumed = json.loads(json.dumps([
        {key: value for key, value in message.items() if not key.startswith("_")}
        for message in first
    ]))
    second = engine_factory().compress(resumed, current_tokens=120000)
    assert json.dumps(convert(second)).count(FACTS) == 1
    retained = [message for message in second if native_field in message]
    assert retained
    for message in retained:
        assert message[native_field] == native
    saved_sources = source_history()
    assert messages[0]["content"] == saved_sources[0]["content"]


@pytest.mark.parametrize("protocol", ["anthropic", "responses"])
def test_restore_after_real_host_repair_merges_adjacent_summary_user(engine_factory, protocol):
    from agent.agent_runtime_helpers import repair_message_sequence

    messages = source_history()
    add_native_assistant_history(messages, protocol)
    engine = engine_factory()
    compressed = engine.compress(messages, current_tokens=120000)
    repairs = repair_message_sequence(SimpleNamespace(), compressed)
    assert repairs > 0
    assert messages[0]["content"] in compressed[0]["content"]
    restored, state = engine._restore(compressed)
    assert restored[0]["content"] == messages[0]["content"]
    assert restored[0]["_single_task_id"] == 0
    assert state["facts"] == FACTS
    native_field = "anthropic_content_blocks" if protocol == "anthropic" else "codex_message_items"
    for message in restored:
        if native_field in message:
            original = next(source for source in messages
                            if source["content"] == message["content"])
            assert message[native_field] == original[native_field]
    wire = anthropic_wire(compressed) if protocol == "anthropic" else codex_wire(compressed)
    assert json.dumps(wire).count(FACTS) == 1


@pytest.mark.parametrize("finish_reason", ["length", "incomplete", "tool_calls"])
def test_incomplete_or_tool_summary_is_recorded_and_never_replaces_sources(
    engine_factory, tmp_path, monkeypatch, finish_reason,
):
    message = SimpleNamespace(content=FACTS, tool_calls=None)
    if finish_reason == "tool_calls":
        message.tool_calls = [{"id": "bad_call", "type": "function", "function": {
            "name": "terminal", "arguments": "{}",
        }}]
    monkeypatch.setattr(plugin, "call_llm", lambda **kwargs: SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason=finish_reason)],
        raw_response={"native_status": finish_reason, "original_blocks": ["full"]},
        raw_request={"instructions": "factual summary", "input": []},
        api_mode="codex_responses",
    ))
    messages = source_history()
    original = copy.deepcopy(messages)
    engine = engine_factory()
    assert engine.compress(messages, current_tokens=120000) == original
    assert engine._last_compress_aborted
    assert messages == original
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    segment = json.loads(trace.read_text(encoding="utf-8"))[0]
    assert segment["messages"][-1]["content"] == FACTS
    assert segment["metadata"]["raw_response"]["native_status"] == finish_reason
    assert segment["metadata"]["raw_request"]["instructions"] == "factual summary"
    assert segment["metadata"]["api_mode"] == "codex_responses"


def test_invalid_canonical_output_still_preserves_native_response(
    engine_factory, tmp_path, monkeypatch,
):
    raw = {"output": [{"type": "function_call", "arguments": "invalid JSON"}]}
    message = SimpleNamespace(content=None, tool_calls=[{
        "id": "bad", "function": {"name": "terminal", "arguments": "invalid JSON"},
    }])
    monkeypatch.setattr(plugin, "call_llm", lambda **kwargs: SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason="tool_calls")],
        raw_response=raw, api_mode="codex_responses",
    ))
    with pytest.raises(ValueError):
        engine_factory().compress(source_history(), current_tokens=120000)
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    assert json.loads(trace.read_text(encoding="utf-8"))[0]["metadata"]["raw_response"] == raw


def test_native_normalization_failure_preserves_response_audit(
    engine_factory, tmp_path, monkeypatch,
):
    def fail(**kwargs):
        error = RuntimeError("Responses returned failed status")
        error.raw_response = {"status": "failed", "output": [], "error": {"code": "bad"}}
        error.raw_request = {"input": [], "max_output_tokens": kwargs["max_tokens"]}
        error.api_mode = "codex_responses"
        error.output_budget_enforced = True
        raise error

    monkeypatch.setattr(plugin, "call_llm", fail)
    messages = source_history()
    original = copy.deepcopy(messages)
    engine = engine_factory()
    assert engine.compress(messages, current_tokens=120000) == original
    assert engine._last_compress_aborted
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    metadata = json.loads(trace.read_text(encoding="utf-8"))[0]["metadata"]
    assert metadata["raw_response"]["status"] == "failed"
    assert metadata["raw_request"]["max_output_tokens"] == (
        engine.config["auxiliary"]["compression"]["max_output_tokens"]
    )
    assert metadata["api_mode"] == "codex_responses"
    assert metadata["output_budget_enforced"] is True


@pytest.mark.parametrize("source_image", [
    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{IMAGE_DATA}"}},
    {"type": "input_image", "image_url": f"data:image/png;base64,{IMAGE_DATA}"},
    {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                 "data": IMAGE_DATA}},
])
def test_source_image_protocol_forms_normalize_to_actual_image_input(
    engine_factory, tmp_path, monkeypatch, source_image,
):
    requests = []

    def summarize(**kwargs):
        requests.append(copy.deepcopy(kwargs["messages"]))
        return SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=FACTS), finish_reason="stop",
        )])

    monkeypatch.setattr(plugin, "call_llm", summarize)
    messages = source_history()
    messages[3]["content"] = [{"type": "text", "text": "Recorded view."}, source_image]
    original = copy.deepcopy(messages)
    engine_factory().compress(messages, current_tokens=120000)
    image_requests = [request for request in requests if isinstance(request[-1]["content"], list)]
    assert image_requests
    parts = image_requests[0][-1]["content"]
    actual_images = [part for part in parts if part["type"] == "image_url"]
    assert len(actual_images) == 1
    reference = actual_images[0]["image_url"]
    assert (reference["url"] if isinstance(reference, dict) else reference) == (
        f"data:image/png;base64,{IMAGE_DATA}"
    )
    assert IMAGE_DATA not in parts[0]["text"]
    sources = json.loads(parts[0]["text"])["messages"]
    assert isinstance(sources, list)
    assert any(source.get("tool_calls") for source in sources)
    responses_parts = codex_wire(image_requests[0])[-1]["content"]
    assert any(part.get("type") == "input_image" and part["image_url"] == (
        f"data:image/png;base64,{IMAGE_DATA}"
    ) for part in responses_parts)
    native_parts = anthropic_wire(image_requests[0])[-1]["content"]
    assert any(part.get("type") == "image" and part["source"].get("data") == IMAGE_DATA
               for part in native_parts if isinstance(part, dict))
    assert messages == original
    paths = list((tmp_path / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))
    saved_images = [path.parent / image for path in paths
                    for segment in json.loads(path.read_text(encoding="utf-8"))
                    for image in segment.get("images", [])]
    assert saved_images
    assert all(path.is_file() for path in saved_images)
