"""Shared trajectory primitives preserve each native exporter's semantics."""

import json
import os
import stat

import pytest

from blender_universe.messages import (
    attach_reasoning,
    function_tool,
    function_tools,
    write_segments,
)
from blender_universe.runners.cc.trajectory import _function_tool as cc_tool
from blender_universe.runners.codex.trajectory import _function_tool as codex_tool
from blender_universe.runners.openclaw.trajectory import _canonical_tools as claw_tools


def test_attach_reasoning_consumes_buffers_without_changing_message_fields():
    message = {"role": "assistant", "content": "answer", "loss_mask": True, "success": None}
    texts = ["  first thought", "second thought  "]
    signatures = ["opaque-1", "opaque-2"]
    attach_reasoning(message, texts, signatures)
    assert message == {
        "role": "assistant", "content": "answer", "loss_mask": True, "success": None,
        "reasoning_content": "first thought\n\nsecond thought",
        "reasoning_signature": "opaque-1\nopaque-2",
    }
    assert texts == signatures == []
    attach_reasoning(message, [], [])
    assert message["reasoning_content"] == "first thought\n\nsecond thought"


def test_function_tool_wraps_the_supplied_schema_without_sanitizing():
    schema = {"type": "object", "encrypted": True, "properties": {"encrypted": {"type": "boolean"}}}
    tool = function_tool("inspect", "Inspect", schema)
    assert tool == {"type": "function", "function": {
        "name": "inspect", "description": "Inspect", "parameters": schema,
    }}
    assert tool["function"]["parameters"] is schema
    assert cc_tool(42, 17, schema)["function"] == {
        "name": "42", "description": "17", "parameters": schema,
    }
    assert cc_tool("inspect", None, ["not an object"])["function"]["parameters"] == {
        "type": "object", "properties": {},
    }
    expected = {"type": "object", "properties": {"encrypted": {"type": "boolean"}}}
    assert codex_tool("inspect", None, schema)["function"]["parameters"] == expected
    claw = claw_tools([{"name": "inspect", "parameters": schema, "strict": False}])[0]
    assert claw["function"]["parameters"] == expected
    assert claw["function"]["strict"] is False
    assert schema["encrypted"] is True


@pytest.mark.parametrize("nested", [False, True])
def test_function_tools_retains_strict_and_copies_the_schema(nested):
    function = {"name": "inspect", "parameters": {"type": "object"}, "strict": True}
    source = {"type": "function", "function": function} if nested else {
        "type": "function", **function,
    }
    result = function_tools([source])[0]
    assert result == {"type": "function", "function": function}
    result["function"]["parameters"]["description"] = "changed"
    assert function["parameters"] == {"type": "object"}


@pytest.mark.skipif(os.name != "posix", reason="POSIX file permissions")
def test_direct_segment_writer_matches_native_bytes_and_existing_permissions(tmp_path):
    path = tmp_path / "native.json"
    path.write_text("old")
    path.chmod(0o640)
    inode = path.stat().st_ino
    segments = [{"messages": [{"role": "assistant", "content": "答复", "loss_mask": True}]}]
    write_segments(path, segments, atomic=False)
    assert path.read_text() == json.dumps(segments, ensure_ascii=False, indent=4)
    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    assert path.stat().st_ino == inode


@pytest.mark.skipif(os.name != "posix", reason="POSIX process umask")
def test_direct_segment_writer_uses_process_umask_for_new_files(tmp_path):
    path = tmp_path / "nested" / "native.json"
    previous = os.umask(0o027)
    try:
        write_segments(path, [], atomic=False)
    finally:
        os.umask(previous)
    assert path.read_bytes() == b"[]"
    assert stat.S_IMODE(path.stat().st_mode) == 0o640


def test_default_segment_writer_keeps_atomic_output_and_permissions(tmp_path):
    path = tmp_path / "atomic.json"
    path.write_text("old")
    path.chmod(0o644)
    write_segments(path, [])
    assert path.read_text() == "[]\n"
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("mime, extension", [
    ("image/png", ".png"),
    ("image/jpeg", ".jpg"),
    ("image/jpg", ".jpg"),
    ("IMAGE/JPG", ".jpg"),
    ("image/webp", ".webp"),
    ("image/unknown", ".bin"),
])
def test_native_media_keeps_mime_aliases_when_reusing_extension_mapping(mime, extension):
    from blender_universe.messages import media_extension
    from blender_universe.runners._media import image_payload

    assert image_payload("aW1hZ2U=", mime) == (b"image", extension)
    # Only the native decoder accepts the legacy alias; strict protocol mapping
    # retains its previous unknown-MIME behavior.
    assert media_extension("image/jpg") == ".bin"
