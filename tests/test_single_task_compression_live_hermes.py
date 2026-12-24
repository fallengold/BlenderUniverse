"""Real Hermes loop + automatic compaction + real model continuation, opt-in."""

from __future__ import annotations

import copy
import json
import os
import time
from pathlib import Path

import pytest
import yaml
from test_single_task_compression_live import _history

pytestmark = pytest.mark.skipif(
    os.environ.get("PIPELINE_LIVE_COMPRESSION_TEST") != "1",
    reason="explicit opt-in required for real Hermes/model requests",
)


def _prepare_live_home(runtime_config_path, root, monkeypatch, *, system_prompt, toolsets,
                       compression=None):
    import hermes_cli.plugins as plugins
    import run_agent

    import blender_universe
    from blender_universe.contracts.models import load_runtime_config
    from blender_universe.runners.hermes import HermesRunner

    model = os.environ["MODEL_NAME"]
    api_mode = os.environ.get("PIPELINE_COMPRESSION_API_MODE", "chat_completions")
    base_url = os.environ.get("PIPELINE_COMPRESSION_BASE_URL", "https://model.example/v1")
    assert os.environ.get("MODEL_API_KEY")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["model"].update(
        id=model, api_key_env="MODEL_API_KEY", api_mode=api_mode,
        base_url=base_url, context_length=131072,
        max_output_tokens=4096, reasoning_effort="low", preserve_reasoning=True,
    )
    document["hermes"].update(context_engine="customized_3dagent", request_timeout_seconds=180)
    document["hermes"]["compression"] = {
        "threshold": 0.50, "target_ratio": 0.10, "protect_first_n": 2,
        "protect_last_n": 3, "abort_on_summary_failure": True,
    }
    document["hermes"]["compression"].update(compression or {})
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    runner = HermesRunner(runtime, Path(blender_universe.__file__).parent)
    home = root / "hermes-home"
    runner.prepare_home(
        home=home, workspace_root=root, system_prompt=system_prompt,
        toolsets=toolsets, mcp_bindings=[],
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    generated["auxiliary"]["compression"] = {
        "provider": "auto", "model": model, "api_mode": api_mode,
        "context_length": 65536, "max_output_tokens": 6553, "timeout": 180,
    }
    (home / "config.yaml").write_text(yaml.safe_dump(generated), encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("HERMES_API_TIMEOUT", "180")
    monkeypatch.setenv("HERMES_STREAM_READ_TIMEOUT", "180")
    # Redirect the import-time logger location, not SDK/model behavior.
    monkeypatch.setattr(run_agent, "_hermes_home", home)
    monkeypatch.setattr(plugins, "_plugin_manager", None)
    monkeypatch.setenv(
        "PIPELINE_TRAJECTORY_PATH", str((root / "trajectories/producer.json").resolve()),
    )
    monkeypatch.setenv("PIPELINE_TRAJECTORY_MEDIA_DIR", str((root / "trajectory-media").resolve()))
    monkeypatch.setenv(
        "PIPELINE_TRAJECTORY_ERROR_PATH", str((home / "trajectory-export.error").resolve()),
    )
    monkeypatch.setenv("PIPELINE_TRAJECTORY_METADATA", json.dumps({
        "task_id": "compression-context-smoke", "role": "producer",
        "environment_id": "live-hermes", "critique_round": None, "skills": [],
    }))
    plugins.discover_plugins(force=True)
    return model, api_mode, runtime, home


def test_real_hermes_auto_compression_and_continuation(
    runtime_config_path, tmp_path, monkeypatch,
):
    from hermes_state import SessionDB
    from run_agent import AIAgent

    from blender_universe.contracts.files import atomic_write_json

    root = Path(os.environ.get("PIPELINE_COMPRESSION_TEST_ROOT", str(tmp_path)))
    root.mkdir(parents=True, exist_ok=True)
    model, api_mode, runtime, home = _prepare_live_home(
        runtime_config_path, root, monkeypatch, system_prompt=(
            "Read the supplied history as a record. Answer the latest user's factual "
            "context questions with one JSON object. Do not execute tools or infer "
            "unrecorded file writes. Distinguish earlier failures from later verifications."
        ), toolsets=[],
    )
    history = _history(0, 36)
    history[-2]["content"] = (
        "FACT_STAGE0_STEP_035: collision_test PASSED; overlap_count=0; "
        "render_verified=true. No write to the requested final artifact destinations recorded."
    )
    history[-1]["content"] = "The latest tool verified the repaired collision and final render."
    history[-1]["reasoning_content"] = "The later tool result supersedes the earlier failure."
    original = copy.deepcopy(history)
    atomic_write_json(root / "seed-history.json", {"messages": history, "tools": []})
    started = time.monotonic()
    db = SessionDB(db_path=root / "state.db")
    try:
        # conversation_history is Hermes' already-persisted resume context.
        # Seed the transcript just as CLI resume does before passing it in.
        db.create_session("live-hermes-original", source="cli", model=model)
        db.replace_messages("live-hermes-original", original)
        agent = AIAgent(
            model=model, provider="custom:runtime", api_mode=api_mode,
            api_key=os.environ["MODEL_API_KEY"], base_url=runtime.model.base_url,
            session_id="live-hermes-original", session_db=db, quiet_mode=True,
            enabled_toolsets=[], max_iterations=2, tool_delay=0,
            skip_context_files=True, skip_memory=True, max_tokens=4096,
        )
        assert agent.context_compressor.name == "single-task"
        assert agent.tools == [], "smoke test must not execute tools"
        result = agent.run_conversation(
            "Return only JSON with these keys: original_task (string), material (string), "
            "object_count (integer), script_path (string), script_purpose (string), "
            "checkpoint_path (string), planned_paths_not_written (array of paths), "
            "earlier_collision (object with result and overlap_count), "
            "latest_collision (object with result and overlap_count), render_verified (boolean). "
            "Use recorded history for every value. The latest verification is in the "
            "recent tool result; earlier failure records describe an earlier event.",
            conversation_history=history, task_id="compression-context-smoke",
        )
        atomic_write_json(root / "result.json", result)
        # Hermes marks persisted caller dicts internally; those flags are not
        # provider-visible content changes and must not invalidate the test.
        assert [{key: value for key, value in message.items() if not key.startswith("_")}
                for message in history] == original
        assert result["completed"], result.get("error") or result.get("final_response")
        assert agent.context_compressor.compression_count >= 1
        assert agent.session_id == "live-hermes-original"
        assert db.get_session(agent.session_id)["parent_session_id"] is None
        archived = db.get_messages(agent.session_id, include_inactive=True)
        assert len(archived) > len(db.get_messages(agent.session_id))
        assert len(archived) >= len(history)
        answer_text = result["final_response"].strip()
        fenced = answer_text.startswith("```json\n") and answer_text.endswith("\n```")
        if fenced:
            answer_text = answer_text[len("```json\n"):-len("\n```")]
        answer = json.loads(answer_text)
        checks = {
            "material": answer.get("material") == "Slate_M47",
            "object_count": answer.get("object_count") == 17,
            "script_path": answer.get("script_path") == "scripts/build_atrium.py",
            "checkpoint_path": answer.get("checkpoint_path") == "work/atrium-checkpoint.blend",
            "planned_destinations": set(answer.get("planned_paths_not_written", [])) == {
                "artifacts/atrium.blend", "renders/final.png",
            },
            "earlier_failure": answer.get("earlier_collision") == {
                "result": "FAILED", "overlap_count": 3,
            },
            "latest_success": answer.get("latest_collision") == {
                "result": "PASSED", "overlap_count": 0,
            },
            "verified_render": answer.get("render_verified") is True,
        }
        segments = json.loads((root / "trajectories/producer.json").read_text(encoding="utf-8"))
        request = segments[-1]["messages"][:-1]
        checks["training_output_attribution"] = sum(
            message["role"] == "assistant" and not message.get("loss_mask", False)
            for segment in segments for message in segment["messages"]
        ) == result["api_calls"]
        assert request[0]["role"] == "system"
        assert any("[Single-task compression]" in str(m.get("content")) for m in request)
        assert any(m.get("content") == original[0]["content"] for m in request)
        assert any(m.get("content") == original[-2]["content"] for m in request)
        assert not (home / "trajectory-export.error").exists()
        report = {
            "model": model, "api_mode": api_mode,
            "answer_format": "fenced_json" if fenced else "json",
            "elapsed_seconds": round(time.monotonic() - started, 2),
            "checks": checks, "answer": answer, "main_api_calls": result["api_calls"],
            "compressions": agent.context_compressor.compression_count,
            "session_id": agent.session_id, "in_place": True,
            "active_messages": len(db.get_messages(agent.session_id)),
            "retained_messages": len(archived),
            "request_messages": len(request), "input_messages": len(history),
            "summary_calls": len(list((home / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))),
            "limitations": ["Synthetic history; no Blender run", "Single live continuation"],
        }
        if api_mode != "chat_completions":
            traces = [json.loads(path.read_text(encoding="utf-8"))[0]["metadata"] for path in
                      (home / "compression").glob("*/[0-9][0-9][0-9][0-9].json")]
            report["native_trace_checks"] = {
                "requested_protocol": bool(traces) and all(
                    trace.get("api_mode") == api_mode for trace in traces
                ),
                "raw_request": bool(traces) and all(trace.get("raw_request") for trace in traces),
                "raw_response": bool(traces) and all(trace.get("raw_response") for trace in traces),
                "output_budget_enforced": bool(traces) and all(
                    trace.get("output_budget_enforced") is True for trace in traces
                ),
            }
        atomic_write_json(root / "report.json", report)
        print(json.dumps(report, ensure_ascii=False))
        assert all(checks.values()), "Continuation lost recorded context; inspect report.json"
        assert all(report.get("native_trace_checks", {}).values()), "Inspect native protocol traces"
    finally:
        db.close()
