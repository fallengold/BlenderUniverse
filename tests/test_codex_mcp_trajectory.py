"""Deferred native MCP discovery survives canonical conversion with its schemas."""

import json

import pytest

from blender_universe.runners.codex.trajectory import export_segments


@pytest.mark.parametrize("is_error", [False, True])
def test_native_tool_search_keeps_discovery_namespaces_and_execution_result(tmp_path, is_error):
    declaration = {
        "type": "tool_search", "execution": "client", "description": "Discover MCP tools.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
    }
    discovered = {
        "type": "namespace", "name": "mcp__blender", "tools": [
            {"type": "function", "name": "get_scene_info", "parameters": {"type": "object"}},
            {"type": "function", "name": "unused", "parameters": {"type": "object"}},
        ],
    }
    search_output = {
        "type": "tool_search_output", "call_id": "search", "execution": "client",
        "tools": [discovered],
    }
    items = [
        {"type": "message", "role": "user", "content": [{"text": "Inspect Blender."}]},
        {"type": "tool_search_call", "call_id": "search", "status": "completed",
         "execution": "client", "arguments": {"query": "Blender scene"}},
        search_output,
        {"type": "function_call", "call_id": "scene", "namespace": "mcp__blender",
         "name": "get_scene_info", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "scene", "output": "scene result"},
        {"type": "message", "role": "assistant", "content": [{"text": "Done."}]},
    ]
    records = [{"type": "session_meta", "payload": {"base_instructions": {"text": "system"}}}]
    records += [{"type": "response_item", "payload": item} for item in items]
    records += [{"type": "event_msg", "payload": {
        "type": "McpToolCall", "id": "scene", "status": "completed",
        "result": {"isError": is_error},
    }}]
    rollout = tmp_path / "rollout.jsonl"
    rollout.write_text("\n".join(json.dumps(record) for record in records))
    payloads = tmp_path / "trace/payloads"
    payloads.mkdir(parents=True)
    (payloads / "request.json").write_text(json.dumps({
        "tools": [declaration, {"type": "web_search"}],
    }))
    segment = export_segments(
        rollout, role="producer", critique_round=None, session_id="native-mcp",
        model_id="fixture", provider="codex", trace_dir=payloads.parent,
    )[0]
    tools = {tool["function"]["name"]: tool["function"] for tool in segment["tools"]}
    assert set(tools) == {"tool_search", "mcp__blender__get_scene_info", "mcp__blender__unused"}
    assert tools["tool_search"]["parameters"] == declaration["parameters"]
    calls = [call for message in segment["messages"] for call in message.get("tool_calls", [])]
    assert calls[0]["function"] == {"name": "tool_search", "arguments": {"query": "Blender scene"}}
    assert calls[1]["function"]["name"] == "mcp__blender__get_scene_info"
    results = [message for message in segment["messages"] if message["role"] == "tool"]
    assert json.loads(results[0]["content"]) == search_output
    assert results[0]["success"] is True
    assert results[1]["name"] == "mcp__blender__get_scene_info"
    assert results[1]["success"] is not is_error


def test_hosted_search_does_not_become_a_client_tool_call(tmp_path):
    rollout = tmp_path / "hosted.jsonl"
    records = [
        {"type": "session_meta", "payload": {"base_instructions": {"text": "system"}}},
        {"type": "response_item", "payload": {
            "type": "tool_search_call", "call_id": "hosted", "execution": "server",
            "arguments": {"query": "hosted"},
        }},
        {"type": "response_item", "payload": {
            "type": "tool_search_output", "call_id": "hosted", "execution": "server",
            "tools": [{"type": "function", "name": "hosted-only"}],
        }},
        {"type": "response_item", "payload": {
            "type": "message", "role": "assistant", "content": [{"text": "Done."}],
        }},
    ]
    rollout.write_text("\n".join(json.dumps(record) for record in records))
    segment = export_segments(
        rollout, role="producer", critique_round=None, session_id="hosted",
        model_id="fixture", provider="codex",
    )[0]
    assert segment["tools"] == []
    assert all("tool_calls" not in message for message in segment["messages"])
    assert all(message["role"] != "tool" for message in segment["messages"])
