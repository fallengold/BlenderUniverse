from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def compression_setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from blender_universe.runners.hermes import single_task_compression as module

    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    config = {
        "model": {"max_tokens": 4096},
        "agent": {"system_prompt": "Create the requested scene.", "preserve_reasoning": True},
        "compression": {
            "threshold": 0.85,
            "target_ratio": 0.10,
            "protect_first_n": 2,
            "protect_last_n": 3,
            "abort_on_summary_failure": True,
            "supports_vision": True,
        },
        "auxiliary": {"compression": {"context_length": 16000, "max_output_tokens": 6553}},
    }
    requests = []

    def summarize(**kwargs):
        # Source material must be durable before a remote call can fail.
        assert list((tmp_path / "compression").glob("*/input.json"))
        requests.append(copy.deepcopy(kwargs))
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content=f"Observed operations recorded in checkpoint {len(requests)}.",
                reasoning_content="Checked the observed tool outcomes.",
            ))],
        )

    monkeypatch.setattr(module, "call_llm", summarize)

    def make_engine():
        engine = module.SingleTaskCompressor(config)
        engine.update_model(
            model="test-model", context_length=131072, base_url="http://localhost:9/v1",
            api_key="", provider="custom:test", api_mode="chat_completions",
        )
        engine.bind_session_state(None, "task-session")
        engine.on_session_start("task-session", hermes_home=str(tmp_path))
        return engine

    return module, make_engine, requests, tmp_path


def history(start=0, count=24):
    messages = [{"role": "user", "content": "Build the entire scene and render it."}]
    for index in range(start, start + count):
        messages.extend([
            {
                "role": "assistant", "content": f"Inspect operation {index}.",
                "reasoning_content": f"Reasoning for operation {index} " + "r" * 200,
                "tool_calls": [{
                    "id": f"call-{index}", "type": "function",
                    "function": {"name": "terminal", "arguments": json.dumps({"step": index})},
                }],
            },
            {"role": "tool", "tool_call_id": f"call-{index}",
             "content": f"Operation {index} returned: " + "x" * 5000},
        ])
    messages.append({"role": "assistant", "content": "The latest render still needs inspection."})
    return messages


def payloads(requests):
    return [json.loads(request["messages"][-1]["content"]) for request in requests]


def envelope(messages):
    start = "[Single-task compression]\n"
    end = "\n[/Single-task compression]"
    for message in messages:
        content = message.get("content", "")
        if isinstance(content, str) and start in content:
            return json.loads(content.split(start, 1)[1].split(end, 1)[0])
    raise AssertionError("No durable compression summary found")


def assert_tool_pairs(messages):
    call_ids = {
        call["id"] for message in messages for call in message.get("tool_calls", [])
    }
    result_ids = {
        message["tool_call_id"] for message in messages if message["role"] == "tool"
    }
    assert call_ids == result_ids


def test_preserves_task_tail_and_complete_tool_groups_without_mutating_input(compression_setup):
    _, make_engine, requests, _ = compression_setup
    engine = make_engine()
    messages = history()
    original = copy.deepcopy(messages)
    compressed = engine.compress(messages, current_tokens=120000)

    assert requests
    assert messages == original
    assert compressed[0]["content"] == original[0]["content"]
    assert original[-1]["content"] in compressed[-1]["content"]
    assert_tool_pairs(compressed)
    record = envelope(compressed)
    assert record["facts"]
    assert record["covered_ranges"]
    assert len(compressed) < len(messages)


def test_every_chunk_fits_real_auxiliary_request_plus_output_budget(compression_setup):
    from agent.model_metadata import estimate_messages_tokens_rough

    _, make_engine, requests, _ = compression_setup
    engine = make_engine()
    engine.compress(history(count=40), current_tokens=120000)
    assert requests
    for request in requests:
        input_tokens = estimate_messages_tokens_rough(request["messages"])
        assert input_tokens + request["max_tokens"] < 16000
        assert_tool_pairs(payloads([request])[0]["messages"])


def test_summary_receives_full_content_reasoning_and_tool_arguments(compression_setup):
    _, make_engine, requests, _ = compression_setup
    messages = history()
    make_engine().compress(messages, current_tokens=120000)

    sources = [message for payload in payloads(requests) for message in payload["messages"]]
    assert sources
    for source in sources:
        source_without_metadata = {key: value for key, value in source.items()
                                   if not key.startswith("_")}
        assert source_without_metadata in messages
    assert any(source.get("reasoning_content") for source in sources)
    assert any(source.get("tool_calls") for source in sources)
    assert any(len(source.get("content", "")) > 5000 for source in sources)
    assert all(request["messages"][0]["role"] == "system" for request in requests)


def test_successive_compression_carries_prior_facts_and_records_only_new_sources(compression_setup):
    _, make_engine, requests, _ = compression_setup
    engine = make_engine()
    first = engine.compress(history(), current_tokens=120000)
    first_facts = envelope(first)["facts"]
    first_calls = len(requests)
    added = history(start=100, count=24)[1:]
    second = engine.compress(first + added, current_tokens=120000)

    assert len(requests) > first_calls
    assert payloads(requests[first_calls:])[0]["previous_facts"] == first_facts
    assert second[0]["content"] == first[0]["content"]
    assert_tool_pairs(second)
    assert envelope(second)["next_id"] > envelope(first)["next_id"]


def test_resume_from_session_db_restores_summary_after_metadata_is_lost(compression_setup):
    from hermes_state import SessionDB

    _, make_engine, requests, tmp_path = compression_setup
    first = make_engine().compress(history(), current_tokens=120000)
    old_envelope = envelope(first)
    db = SessionDB(db_path=tmp_path / "state.db")
    try:
        db.create_session("resumed", "cli")
        db.replace_messages("resumed", first)
        restored = db.get_messages_as_conversation("resumed")
        assert all("_single_task_id" not in message for message in restored)
        engine = make_engine()
        engine.bind_session_state(db, "resumed")
        engine.on_session_start("resumed", hermes_home=str(tmp_path))
        request_offset = len(requests)
        second = engine.compress(restored + history(start=100, count=24)[1:],
                                 current_tokens=120000)
        assert payloads(requests[request_offset:])[0]["previous_facts"] == old_envelope["facts"]
        assert second[0]["content"] == first[0]["content"]
        assert envelope(second)["next_id"] > old_envelope["next_id"]
        assert_tool_pairs(second)
        assert second[0]["_single_task_id"] == first[0]["_single_task_id"]
        old_ids = {message["tool_call_id"]: message["_single_task_id"]
                   for message in first if message["role"] == "tool"}
        for message in second:
            key = message.get("tool_call_id")
            if key in old_ids:
                assert message["_single_task_id"] == old_ids[key]
    finally:
        db.close()


def test_compaction_session_rotation_retains_progress_and_reset_clears_it(compression_setup):
    _, make_engine, _, tmp_path = compression_setup
    engine = make_engine()
    compressed = engine.compress(history(), current_tokens=120000)
    count = engine.compression_count
    assert count > 0
    engine.on_session_end("task-session", compressed)
    engine.on_session_start("next-session", hermes_home=str(tmp_path),
                            boundary_reason="compression", parent_session_id="task-session")
    assert engine.compression_count == count
    engine.on_session_reset()
    assert engine.compression_count == 0


def test_small_history_does_not_create_repeated_summary_only_calls(compression_setup):
    _, make_engine, requests, _ = compression_setup
    engine = make_engine()
    messages = [{"role": "user", "content": "Build a cube."},
                {"role": "assistant", "content": "Created the cube."}]
    for _ in range(3):
        messages = engine.compress(messages, current_tokens=120000)
    assert not requests


def test_provider_failure_preserves_messages_and_records_attempt(compression_setup, monkeypatch):
    import httpx

    module, make_engine, _, tmp_path = compression_setup
    messages = history()
    original = copy.deepcopy(messages)

    def fail(**kwargs):
        assert list((tmp_path / "compression").glob("*/input.json"))
        raise httpx.ConnectError("summary service unavailable")

    monkeypatch.setattr(module, "call_llm", fail)
    engine = make_engine()
    result = engine.compress(messages, current_tokens=120000)
    assert result == original
    assert messages == original
    assert engine._last_compress_aborted
    assert engine.compression_count == 0
    assert list((tmp_path / "compression").glob("*/result.json"))


def test_programming_error_propagates_after_attempt_is_recorded(compression_setup, monkeypatch):
    module, make_engine, _, tmp_path = compression_setup

    def fail(**kwargs):
        raise TypeError("broken internal summary implementation")

    monkeypatch.setattr(module, "call_llm", fail)
    with pytest.raises(
        ValueError, match="single-task compression implementation failed",
    ) as failure:
        make_engine().compress(history(), current_tokens=120000)
    assert isinstance(failure.value.__cause__, TypeError)
    assert "broken internal" in str(failure.value.__cause__)
    assert list((tmp_path / "compression").glob("*/input.json"))
    assert list((tmp_path / "compression").glob("*/result.json"))


def test_oversized_atomic_tool_group_aborts_without_truncating_or_calling_model(compression_setup):
    _, make_engine, requests, _ = compression_setup
    messages = history(count=6)
    # The first tool group is protected with the configured head; enlarge
    # the next group, which must be supplied intact to the summarizer.
    messages[4]["content"] = "huge observed output " * 100000
    original = copy.deepcopy(messages)
    engine = make_engine()
    compressed = engine.compress(messages, current_tokens=120000)
    assert not requests
    assert compressed == original
    assert messages == original
    assert engine._last_compress_aborted


def test_oversized_protected_head_aborts_before_remote_summary(compression_setup):
    _, make_engine, requests, _ = compression_setup
    messages = history()
    messages[2]["content"] = "original protected result " * 100000
    original = copy.deepcopy(messages)
    engine = make_engine()
    assert engine.compress(messages, current_tokens=120000) == original
    assert not requests
    assert engine._last_compress_aborted


def test_later_provider_failure_keeps_completed_compression_and_unprocessed_groups(
    compression_setup, monkeypatch,
):
    import httpx

    module, make_engine, requests, _ = compression_setup
    summarize = module.call_llm

    def partial_failure(**kwargs):
        if requests:
            raise httpx.ConnectError("service disconnected after a completed step")
        return summarize(**kwargs)

    monkeypatch.setattr(module, "call_llm", partial_failure)
    messages = history(count=40)
    original = copy.deepcopy(messages)
    compressed = make_engine().compress(messages, current_tokens=120000)
    assert requests
    assert messages == original
    assert envelope(compressed)["facts"] == "Observed operations recorded in checkpoint 1."
    assert_tool_pairs(compressed)
    summarized_calls = {call["id"] for message in payloads(requests)[0]["messages"]
                        for call in message.get("tool_calls", [])}
    surviving_calls = {call["id"] for message in compressed
                       for call in message.get("tool_calls", [])}
    original_calls = {call["id"] for message in original
                      for call in message.get("tool_calls", [])}
    assert summarized_calls.isdisjoint(surviving_calls)
    assert summarized_calls | surviving_calls == original_calls


def test_summary_request_and_response_are_saved_as_openai_segments(compression_setup):
    _, make_engine, requests, tmp_path = compression_setup
    make_engine().compress(history(), current_tokens=120000)
    paths = list((tmp_path / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))
    assert len(paths) == len(requests)
    for path in paths:
        segments = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(segments, list)
        assert len(segments) == 1
        messages = segments[0]["messages"]
        assert messages[0]["role"] == "system"
        assert messages[-1]["role"] == "assistant"
        assert messages[-1]["reasoning_content"] == "Checked the observed tool outcomes."
        assert messages[-1]["content"]
        assert segments[0]["metadata"]["operation"] == "compression"


def test_middle_image_is_sent_as_image_and_saved_as_media(compression_setup):
    _, make_engine, requests, tmp_path = compression_setup
    messages = history()
    image = {
        "type": "image_url",
        "image_url": {"url": "data:image/png;base64,"
                      "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
                      "/x8AAwMCAO+aN1sAAAAASUVORK5CYII="},
    }
    messages[3]["content"] = [
        {"type": "text", "text": "Inspected this rendered view."}, image,
    ]
    original = copy.deepcopy(messages)
    make_engine().compress(messages, current_tokens=120000)
    image_requests = [request for request in requests
                      if isinstance(request["messages"][-1]["content"], list)]
    assert image_requests
    content = image_requests[0]["messages"][-1]["content"]
    assert image in content
    assert "data:image/png;base64" not in content[0]["text"]
    trace_paths = list((tmp_path / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))
    image_paths = [path.parent / relative for path in trace_paths
                   for segment in json.loads(path.read_text(encoding="utf-8"))
                   for relative in segment.get("images", [])]
    assert image_paths
    assert all(path.is_file() for path in image_paths)
    assert messages == original


@pytest.mark.parametrize("image_type", ["image_url", "input_image", "image"])
def test_text_only_summary_pops_images_and_preserves_raw_input(
    compression_setup, image_type,
):
    _, make_engine, requests, tmp_path = compression_setup
    engine = make_engine()
    engine.config["compression"]["supports_vision"] = False
    picture = {
        "type": image_type,
        "image_url": {"url": "data:image/png;base64,PRIVATE_IMAGE_BYTES"},
    }
    messages = history()
    messages[3]["content"] = [{"type": "text", "text": "Tool recorded text."}, picture]
    original = copy.deepcopy(messages)
    engine.compress(messages, current_tokens=120000)
    assert requests
    assert messages == original
    for request in requests:
        assert isinstance(request["messages"][1]["content"], str)
        assert "PRIVATE_IMAGE_BYTES" not in request["messages"][1]["content"]
        assert "Image attachment" not in request["messages"][1]["content"]
    stored = json.loads(next((tmp_path / "compression").glob("*/input.json")).read_text(
        encoding="utf-8",
    ))
    assert picture in stored["messages"][3]["content"]


@pytest.mark.parametrize("capability", [False, None])
def test_summary_capability_lookup_does_not_inherit_main_vision_override(
    compression_setup, monkeypatch, capability,
):
    module, make_engine, _, _ = compression_setup
    engine = make_engine()
    engine.config["compression"].pop("supports_vision")
    engine.config["model"]["supports_vision"] = True
    received = []
    monkeypatch.setattr(module, "get_text_auxiliary_client", lambda *a, **k: (
        SimpleNamespace(), "summary-model",
    ))

    def lookup(provider, model, config):
        received.append((model, config))
        return capability

    monkeypatch.setattr(module, "_lookup_supports_vision", lookup)
    messages = [{"role": "user", "content": [
        {"type": "text", "text": "Recorded text"},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,RAW"}},
    ]}]
    request = engine._request("", messages)
    assert isinstance(request[1]["content"], str)
    assert "RAW" not in request[1]["content"]
    assert received[0][0] == "summary-model"
    assert "supports_vision" not in received[0][1]["model"]


def test_missing_auxiliary_provider_aborts_with_complete_input(compression_setup, monkeypatch):
    _, make_engine, requests, tmp_path = compression_setup
    engine = make_engine()

    def unavailable():
        raise RuntimeError("No auxiliary compression provider available")

    monkeypatch.setattr(engine, "_aux_context", unavailable)
    messages = history()
    assert engine.compress(messages, current_tokens=120000) is messages
    assert engine._last_compress_aborted
    assert not requests
    result = next((tmp_path / "compression").glob("*/result.json"))
    assert "No auxiliary compression provider" in json.loads(
        result.read_text(encoding="utf-8"),
    )["metadata"]["reason"]


def test_auxiliary_same_model_on_other_endpoint_does_not_inherit_main_window(
    compression_setup, monkeypatch,
):
    module, make_engine, _, _ = compression_setup
    engine = make_engine()
    engine.config["auxiliary"]["compression"] = {}
    monkeypatch.setattr(module, "get_text_auxiliary_client", lambda *args, **kwargs: (
        SimpleNamespace(base_url="http://other-summary-server/v1", api_key=""), "test-model",
    ))
    received = []

    def context_length(model, **kwargs):
        received.append(kwargs)
        return 64000

    monkeypatch.setattr(module, "get_model_context_length", context_length)
    assert engine._aux_context() == 64000
    assert received[0]["config_context_length"] is None


@pytest.mark.parametrize(("facts", "expected"), [
    ("FACT_STAGE0_STEP_005: collision_test FAILED with overlap_count=3; no repair verified.",
     True),
    ("At stage 0, observations were recorded.\n\n"
     "Step 005 reported a failed collision test with overlap_count=3, and no verified repair.",
     True),
    ("Stage 0. Step FACT_STAGE0_STEP_005 reported collision_test FAILED with "
     "overlap_count=3; no repair was verified.", True),
    ("At stage 1. Step 005 collision test failed with overlap_count=3; no repair verified.",
     False),
    ("At stage 0. Step 005 collision test failed with overlap_count=4; no repair verified.",
     False),
    ("At stage 0. Step 005 collision test PASSED with overlap_count=3; no repair verified.",
     False),
])
def test_live_fact_check_preserves_attribution_status_and_count(facts, expected):
    from test_single_task_compression_live import _failure_observation_retained

    assert _failure_observation_retained(facts, 0) is expected


def test_summary_that_increases_context_is_audited_without_replacing_messages(
    compression_setup, monkeypatch,
):
    module, make_engine, _, tmp_path = compression_setup

    def ineffective(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
            content="long unhelpful summary " * 100000, reasoning_content="Attempted summary.",
        ))])

    monkeypatch.setattr(module, "call_llm", ineffective)
    messages = history()
    original = copy.deepcopy(messages)
    engine = make_engine()
    assert engine.compress(messages, current_tokens=120000) == original
    assert messages == original
    assert engine.compression_count == 0
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    assert json.loads(trace.read_text(encoding="utf-8"))[0]["messages"][-1]["content"]


def test_reasoning_only_summary_is_saved_but_does_not_drop_source(compression_setup, monkeypatch):
    module, make_engine, _, tmp_path = compression_setup

    def reasoning_only(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
            content="", reasoning_content="Thinking without a completed factual summary.",
        ))])

    monkeypatch.setattr(module, "call_llm", reasoning_only)
    messages = history()
    engine = make_engine()
    assert engine.compress(messages, current_tokens=120000) == messages
    assert engine._last_compress_aborted
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    response = json.loads(trace.read_text(encoding="utf-8"))[0]["messages"][-1]
    assert response["reasoning_content"] == "Thinking without a completed factual summary."


def test_merged_summary_restores_tail_content_and_ids_through_sqlite(compression_setup):
    from hermes_state import SessionDB

    _, make_engine, requests, tmp_path = compression_setup
    engine = make_engine()
    engine.protect_first_n = 1
    original = history()
    first = engine.compress(original, current_tokens=120000)
    merged = next(message for message in first
                  if "[Single-task compression]" in message.get("content", ""))
    assert merged["content"].split("\n\n[Single-task compression]", 1)[0] in [
        message["content"] for message in original
    ]
    db = SessionDB(db_path=tmp_path / "merged-state.db")
    try:
        db.create_session("merged", "cli")
        db.replace_messages("merged", first)
        resumed = db.get_messages_as_conversation("merged")
        second_engine = make_engine()
        second_engine.protect_first_n = 1
        offset = len(requests)
        second = second_engine.compress(resumed + history(start=100, count=24)[1:],
                                        current_tokens=120000)
        assert payloads(requests[offset:])[0]["previous_facts"] == envelope(first)["facts"]
        assert second[0]["content"] == original[0]["content"]
        assert second[0]["_single_task_id"] == first[0]["_single_task_id"]
        assert_tool_pairs(second)
        assert all("[Single-task compression]" not in message["content"]
                   for payload in payloads(requests[offset:]) for message in payload["messages"]
                   if isinstance(message.get("content"), str))
    finally:
        db.close()


def test_sdk_response_preserves_unknown_fields_and_reasoning_signature(
    compression_setup, monkeypatch,
):
    from openai.types.chat import ChatCompletion

    module, make_engine, _, tmp_path = compression_setup
    response = ChatCompletion.model_validate({
        "id": "sdk-response", "object": "chat.completion", "created": 123,
        "model": "actual-summary-model", "vendor_details": {"routing": "auxiliary"},
        "choices": [{
            "index": 0, "finish_reason": "stop", "logprobs": None,
            "message": {
                "role": "assistant", "content": "The tool returned the recorded results.",
                "reasoning_content": "Observed results checked.",
                "signature": "provider-signature", "unknown_output": {"complete": True},
            },
        }],
        "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
    })
    monkeypatch.setattr(module, "call_llm", lambda **kwargs: response)
    make_engine().compress(history(), current_tokens=120000)
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    segment = json.loads(trace.read_text(encoding="utf-8"))[0]
    assert segment["metadata"]["raw_response"] == response.model_dump(mode="json")
    assert segment["metadata"]["model"] == "actual-summary-model"
    assert segment["messages"][-1]["reasoning_content"] == "Observed results checked."
    assert segment["metadata"]["usage"]["total_tokens"] == 120


def test_dict_shaped_response_message_produces_fact_summary(compression_setup, monkeypatch):
    module, make_engine, _, tmp_path = compression_setup
    response = SimpleNamespace(choices=[SimpleNamespace(message={
        "role": "assistant", "content": "Dictionary-shaped response contains facts.",
        "reasoning_content": "Reasoning in dictionary message.",
    })])
    monkeypatch.setattr(module, "call_llm", lambda **kwargs: response)
    compressed = make_engine().compress(history(), current_tokens=120000)
    assert envelope(compressed)["facts"] == "Dictionary-shaped response contains facts."
    trace = next((tmp_path / "compression").glob("*/0001.json"))
    saved = json.loads(trace.read_text(encoding="utf-8"))[0]["messages"][-1]
    assert saved["reasoning_content"] == "Reasoning in dictionary message."


def test_multichunk_source_ids_and_retained_layout_cover_original_without_overlap(
    compression_setup,
):
    from agent.model_metadata import estimate_messages_tokens_rough

    _, make_engine, requests, tmp_path = compression_setup
    engine = make_engine()
    messages = history(count=40)
    original_tokens = estimate_messages_tokens_rough(messages)
    compressed = engine.compress(
        messages, current_tokens=engine.threshold_tokens + original_tokens - 12000,
    )
    assert len(requests) > 1
    attempt = next((tmp_path / "compression").iterdir())
    saved_input = json.loads((attempt / "input.json").read_text(encoding="utf-8"))
    source_layout = saved_input["metadata"]["source_layout"]
    original_ids = {entry["id"] for entry in source_layout}
    assert len(original_ids) == len(messages)
    assert source_layout[0]["kind"] == "original_user_input"
    assert source_layout[1]["kind"] == "assistant"
    assert source_layout[2]["kind"] == "tool_result"
    traced_ids = []
    for path in sorted(attempt.glob("[0-9][0-9][0-9][0-9].json")):
        segment = json.loads(path.read_text(encoding="utf-8"))[0]
        traced_ids.extend(segment["metadata"]["source_ids"])
    assert len(traced_ids) == len(set(traced_ids))
    state = envelope(compressed)
    covered = {identity for start, end in state["covered_ranges"]
               for identity in range(start, end + 1)}
    retained = {entry["id"] for entry in state["layout"]}
    assert covered == set(traced_ids)
    assert covered.isdisjoint(retained)
    assert covered | retained == original_ids
    assert state["summary_id"] not in original_ids
