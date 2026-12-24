"""Opt-in actual model tools, user/tool images, compaction and continuation."""
from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageDraw
from test_single_task_compression_live_hermes import _prepare_live_home

from blender_universe.contracts.files import atomic_write_json

pytestmark = pytest.mark.skipif(
    os.environ.get("PIPELINE_LIVE_COMPRESSION_TEST") != "1",
    reason="explicit opt-in required for real model requests",
)


def _picture(root, name, color, shape):
    image = Image.new("RGB", (256, 256), "white")
    draw = ImageDraw.Draw(image)
    if shape == "square":
        draw.rectangle((48, 48, 208, 208), fill=color)
    elif shape == "circle":
        draw.ellipse((48, 48, 208, 208), fill=color)
    elif shape == "triangle":
        draw.polygon(((128, 32), (224, 224), (32, 224)), fill=color)
    elif shape == "star":
        draw.polygon(((128, 24), (153, 95), (229, 95), (169, 143), (191, 222),
                      (128, 175), (65, 222), (87, 143), (27, 95), (103, 95)), fill=color)
    else:
        raise ValueError(shape)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    payload = buffer.getvalue()
    (root / f"{name}.png").write_bytes(payload)
    return {"type": "image_url", "image_url": {
        "url": "data:image/png;base64," + base64.b64encode(payload).decode(),
    }}


def test_live_user_and_tool_images_survive_compression(runtime_config_path, tmp_path, monkeypatch):
    from hermes_state import SessionDB
    from run_agent import AIAgent
    from tools.registry import registry

    root = Path(os.environ.get("PIPELINE_COMPRESSION_TEST_ROOT", str(tmp_path)))
    root.mkdir(parents=True, exist_ok=True)
    model, api_mode, runtime, home = _prepare_live_home(
        runtime_config_path, root, monkeypatch,
        system_prompt="Follow the user's fixture inspection instructions. Use the capture tool.",
        toolsets=["compression-fixture"], compression={
            "protect_first_n": 1, "protect_last_n": 2, "supports_vision": True,
        },
    )
    document = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    document["model"]["supports_vision"] = True
    (home / "config.yaml").write_text(yaml.safe_dump(document), encoding="utf-8")
    pictures = {
        "original_user": _picture(root, "original-user", "red", "square"),
        "middle_user": _picture(root, "middle-user", "green", "circle"),
        "source": _picture(root, "source-tool", "blue", "triangle"),
        "tail": _picture(root, "tail-tool", "yellow", "star"),
    }
    invocations = []

    def capture(args, **kwargs):
        phase = args["phase"]
        assert phase in {"source", "tail"}
        invocations.append(phase)
        result = {"_multimodal": True, "text_summary": "Fixture image returned.", "content": [
            {"type": "text", "text": f"{phase} tool image.\n" + (
                "sample=stable; sensor=fixture; confidence=1; detail=normal; " * 3000
            )}, pictures[phase],
        ]}
        atomic_write_json(root / f"tool-{phase}.json", result)
        return result

    name = "compression_fixture_capture"
    registry.register(
        name=name, toolset="compression-fixture", handler=capture, check_fn=lambda: True,
        schema={"name": name, "description": "Return the requested fixture image and telemetry.",
                "parameters": {"type": "object", "properties": {
                    "phase": {"type": "string", "enum": ["source", "tail"]},
                }, "required": ["phase"], "additionalProperties": False}},
    )
    db = SessionDB(db_path=root / "state.db")
    try:
        agent = AIAgent(
            model=model, provider="custom:runtime", api_mode=api_mode,
            api_key=os.environ["MODEL_API_KEY"], base_url=runtime.model.base_url,
            session_id="multimodal-original", session_db=db, quiet_mode=True,
            enabled_toolsets=["compression-fixture"], max_iterations=3, tool_delay=0,
            skip_context_files=True, skip_memory=True, max_tokens=4096,
        )
        assert {tool["function"]["name"] for tool in agent.tools} == {name}
        first = agent.run_conversation([
            {"type": "text", "text": (
                "This attachment is original_user. Call compression_fixture_capture with "
                "phase=source exactly once, inspect the source tool image, then reply READY. "
                "A later message will supply middle_user and request phase=tail. The final "
                "report must identify color and shape for original_user, middle_user, "
                "source_tool and tail_tool from the corresponding images."
            )}, pictures["original_user"],
        ], task_id="multimodal-context-smoke")
        atomic_write_json(root / "first-result.json", first)
        assert first["completed"], first.get("error")
        assert invocations == ["source"]
        second = agent.run_conversation([
            {"type": "text", "text": (
                "This attachment is middle_user. Now call compression_fixture_capture "
                "with phase=tail exactly once, inspect the returned image, then reply READY. "
                "Do not return the final report yet or repeat a tool call."
            )}, pictures["middle_user"],
        ], conversation_history=first["messages"], task_id="multimodal-context-smoke")
        atomic_write_json(root / "middle-result.json", second)
        assert second["completed"], second.get("error")
        final = agent.run_conversation(
            "Return only a JSON object with keys original_user, middle_user, source_tool, "
            "tail_tool; each value has color and shape. Use lowercase colors and shapes "
            "from the corresponding images. Do not call any tools.",
            conversation_history=second["messages"], task_id="multimodal-context-smoke",
        )
        atomic_write_json(root / "result.json", final)
        assert final["completed"], final.get("error")
        text = final["final_response"].strip()
        if text.startswith("```json\n") and text.endswith("\n```"):
            text = text[len("```json\n"):-len("\n```")]
        answer = json.loads(text)
        expected = {
            "original_user": {"color": "red", "shape": "square"},
            "middle_user": {"color": "green", "shape": "circle"},
            "source_tool": {"color": "blue", "shape": "triangle"},
            "tail_tool": {"color": "yellow", "shape": "star"},
        }
        traces = [json.loads(p.read_text())[0] for p in
                  (home / "compression").glob("*/[0-9][0-9][0-9][0-9].json")]
        restored = db.get_messages_as_conversation(agent.session_id)
        atomic_write_json(
            root / "resumed-context.json", {"messages": restored, "tools": agent.tools},
        )
        checks = {
            "visual_facts": answer == expected,
            "real_tool_calls": invocations == ["source", "tail"],
            "compressed": agent.context_compressor.compression_count >= 1,
            "summary_saw_multiple_images": any(len(t.get("images", [])) >= 2 for t in traces),
            "native_protocol": bool(traces) and all(
                t["metadata"].get("api_mode") == api_mode for t in traces
            ),
            "native_response_saved": bool(traces) and all(
                t["metadata"].get("raw_response") for t in traces
            ),
            "active_context_complete": len(restored) == len(final["messages"]),
            "same_session": agent.session_id == "multimodal-original",
            "original_history_archived": len(db.get_messages(
                agent.session_id, include_inactive=True,
            )) > len(restored),
            "protected_user_image_restored": pictures["original_user"] in restored[0]["content"],
            "tool_image_restored": any(
                message["role"] == "tool" and isinstance(message.get("content"), list)
                and pictures["tail"] in message["content"] for message in restored
            ),
        }
        report = {"model": model, "api_mode": api_mode, "checks": checks, "answer": answer,
                  "expected": expected, "tool_invocations": invocations,
                  "compressions": agent.context_compressor.compression_count,
                  "summary_calls": len(traces), "session_id": agent.session_id,
                  "limitations": ["Deterministic fixture tool; no Blender run"]}
        atomic_write_json(root / "report.json", report)
        print(json.dumps(report))
        assert all(checks.values()), "Inspect multimodal report and complete raw traces"
    finally:
        db.close()
        registry.deregister(name)
