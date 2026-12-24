from __future__ import annotations

import base64
import copy
import io
import json
from types import SimpleNamespace

import pytest
from PIL import Image
from test_single_task_compression_protocols import (
    FACTS,
    anthropic_wire,
    codex_wire,
    source_history,
)
from test_single_task_compression_protocols import (
    engine_factory as engine_factory,
)

from blender_universe.runners.hermes import single_task_compression as plugin


@pytest.fixture
def image_data():
    images = []
    for color in ("red", "green", "blue", "white"):
        stream = io.BytesIO()
        Image.new("RGB", (2, 2), color).save(stream, format="PNG")
        images.append(base64.b64encode(stream.getvalue()).decode("ascii"))
    return images


def image_part(data, form="image_url"):
    url = f"data:image/png;base64,{data}"
    if form == "input_image":
        return {"type": "input_image", "image_url": url, "detail": "low"}
    if form == "image":
        return {"type": "image", "source": {
            "type": "base64", "media_type": "image/png", "data": data,
        }}
    return {"type": "image_url", "image_url": {"url": url, "detail": "low"}}


def capture_requests(monkeypatch):
    requests = []

    def summarize(**kwargs):
        requests.append(copy.deepcopy(kwargs["messages"]))
        return SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=FACTS, tool_calls=None), finish_reason="stop",
        )])

    monkeypatch.setattr(plugin, "call_llm", summarize)
    return requests


def material(request):
    content = request[-1]["content"]
    return json.loads(content if isinstance(content, str) else content[0]["text"])


def nested_image_refs(value):
    refs = []
    if isinstance(value, list):
        for item in value:
            refs.extend(nested_image_refs(item))
    elif isinstance(value, dict):
        if value.get("type") == "input_image":
            refs.append(value["image_url"])
        elif value.get("type") == "image":
            refs.append(f"data:{value['source']['media_type']};base64,{value['source']['data']}")
        else:
            for item in value.values():
                refs.extend(nested_image_refs(item))
    return refs


def assert_media_readable(tmp_path):
    traces = list((tmp_path / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))
    media = [trace.parent / name for trace in traces
             for segment in json.loads(trace.read_text(encoding="utf-8"))
             for name in segment.get("images", [])]
    assert media
    for path in media:
        with Image.open(path) as image:
            image.verify()
    return media


@pytest.mark.parametrize("source_role", ["user", "tool"])
@pytest.mark.parametrize("form", ["image_url", "input_image", "image"])
@pytest.mark.parametrize("supports_vision", [True, False])
def test_multimodal_sources_preserve_text_identity_and_protected_images(
    engine_factory, image_data, monkeypatch, tmp_path, source_role, form, supports_vision,
):
    requests = capture_requests(monkeypatch)
    messages = source_history()
    messages[0]["content"] = [
        {"type": "text", "text": "Build the scene from this original reference."},
        image_part(image_data[0]),
    ]
    source = {"role": source_role, "content": [
        {"type": "text", "text": "Source text before the recorded view."},
        image_part(image_data[1], form),
        {"type": "text", "text": "Source text after the recorded view."},
    ]}
    if source_role == "user":
        messages.insert(3, source)
    else:
        source["tool_call_id"] = "call_1"
        messages[4] = source
    messages[-2]["content"] = [
        {"type": "text", "text": "The most recent observed tool view."},
        image_part(image_data[2]),
    ]
    original = copy.deepcopy(messages)
    engine = engine_factory()
    engine.config["compression"]["supports_vision"] = supports_vision
    compressed = engine.compress(messages, current_tokens=120000)
    assert requests
    assert messages == original
    assert compressed[0]["content"] == original[0]["content"]
    retained_tool = next(message for message in compressed
                         if message.get("tool_call_id") == "call_23")
    assert retained_tool["content"] == original[-2]["content"]
    source_messages = [message for request in requests for message in material(request)["messages"]]
    selected = next(message for message in source_messages
                    if isinstance(message.get("content"), list) and any(
                        part.get("text") == "Source text before the recorded view."
                        for part in message["content"]
                    ))
    assert selected["role"] == source_role
    if source_role == "tool":
        assert selected["tool_call_id"] == source["tool_call_id"]
        call_positions = [index for index, message in enumerate(source_messages)
                          if any(call["id"] == "call_1" for call in message.get("tool_calls", []))]
        assert call_positions and call_positions[0] < source_messages.index(selected)
    texts = [part["text"] for part in selected["content"] if part["type"] == "text"]
    expected = ["Source text before the recorded view."]
    if supports_vision:
        expected.append("[Image attachment 1]")
    expected.append("Source text after the recorded view.")
    assert texts == expected
    all_summary_refs = []
    for request in requests:
        anth_images = nested_image_refs(anthropic_wire(request))
        responses_images = nested_image_refs(codex_wire(request))
        assert responses_images == anth_images
        all_summary_refs.extend(responses_images)
    assert bool(all_summary_refs) is supports_vision
    if supports_vision:
        assert all_summary_refs == [f"data:image/png;base64,{image_data[1]}"]
    expected_main_images = {
        f"data:image/png;base64,{image_data[0]}",
        f"data:image/png;base64,{image_data[2]}",
    }
    assert expected_main_images <= set(nested_image_refs(anthropic_wire(compressed)))
    assert expected_main_images <= set(nested_image_refs(codex_wire(compressed)))
    saved_input = next((tmp_path / "compression").glob("*/input.json"))
    assert json.loads(saved_input.read_text(encoding="utf-8"))["messages"] == original
    if supports_vision:
        assert_media_readable(tmp_path)
    else:
        assert not list((tmp_path / "compression").glob("*/trajectory-media/*"))


def test_multiple_source_views_have_contiguous_numbers_and_match_image_order(
    engine_factory, image_data, monkeypatch, tmp_path,
):
    requests = capture_requests(monkeypatch)
    messages = source_history()
    messages.insert(3, {"role": "user", "content": [
        {"type": "text", "text": "User recorded view."}, image_part(image_data[0]),
    ]})
    messages[5]["content"] = [
        {"type": "text", "text": "First tool view."}, image_part(image_data[1], "input_image"),
    ]
    messages[7]["content"] = [
        {"type": "text", "text": "Second tool view."}, image_part(image_data[2], "image"),
        image_part(image_data[3]),
    ]
    engine = engine_factory()
    # Keep all four tiny views in one accepted auxiliary chunk so their
    # numbering can be checked against the actual ordered image payload.
    engine.config["auxiliary"]["compression"]["context_length"] = 65536
    engine.compress(messages, current_tokens=120000)
    request = next(request for request in requests
                   if len(nested_image_refs(codex_wire(request))) == 4)
    sources = material(request)["messages"]
    markers = [part["text"] for source in sources for part in (
        source["content"] if isinstance(source.get("content"), list) else []
    ) if part.get("type") == "text" and part["text"].startswith("[Image attachment")]
    assert markers == [f"[Image attachment {number}]" for number in range(1, 5)]
    parts = request[-1]["content"]
    image_positions = [index for index, part in enumerate(parts) if part["type"] == "image_url"]
    assert [parts[index - 1] for index in image_positions] == [
        {"type": "text", "text": marker} for marker in markers
    ]
    refs = nested_image_refs(codex_wire(request))
    assert refs == [f"data:image/png;base64,{data}" for data in image_data]
    assert nested_image_refs(anthropic_wire(request)) == refs
    assert_media_readable(tmp_path)


def test_repeated_compression_sqlite_restore_preserves_image_identity_and_media(
    engine_factory, image_data, monkeypatch, tmp_path,
):
    from agent.model_metadata import estimate_messages_tokens_rough
    from hermes_state import SessionDB

    requests = capture_requests(monkeypatch)
    messages = source_history()
    messages[0]["content"] = [
        {"type": "text", "text": "Original reference task."}, image_part(image_data[0]),
    ]
    messages[4]["content"] = [
        {"type": "text", "text": "Observed image."}, image_part(image_data[1], "image"),
    ]
    first = engine_factory().compress(messages, current_tokens=120000)
    original_identity = first[0]["_single_task_id"]
    db = SessionDB(db_path=tmp_path / "multimodal-state.db")
    try:
        db.create_session("multimodal", "cli")
        db.replace_messages("multimodal", first)
        resumed = db.get_messages_as_conversation("multimodal")
        extra = source_history()[1:]
        for message in extra:
            for call in message.get("tool_calls", []):
                call["id"] += "_next"
            if message.get("tool_call_id"):
                message["tool_call_id"] += "_next"
        extra[3]["content"] = [
            {"type": "text", "text": "A later observed image."},
            image_part(image_data[2], "input_image"),
        ]
        offset = len(requests)
        engine = engine_factory()
        combined = resumed + extra
        target_tokens = 8000
        second = engine.compress(
            combined, current_tokens=engine.threshold_tokens
            + estimate_messages_tokens_rough(combined) - target_tokens,
        )
        assert len(requests) > offset
        assert second[0]["_single_task_id"] == original_identity
        assert second[0]["content"] == messages[0]["content"]
        first_update = material(requests[offset])
        assert first_update["previous_facts"] == FACTS
        expected_image = f"data:image/png;base64,{image_data[2]}"
        assert any(expected_image in nested_image_refs(codex_wire(request))
                   for request in requests[offset:])
        assert_media_readable(tmp_path)
    finally:
        db.close()
