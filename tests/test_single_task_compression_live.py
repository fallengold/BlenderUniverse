"""Opt-in real-model compression check; never runs during ordinary pytest.

Load the requested credential shell file before enabling this test. Requests use
Hermes auxiliary.call_llm unchanged; credentials never enter persisted config.
"""

from __future__ import annotations

import copy
import json
import os
import re
import time
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.skipif(
    os.environ.get("PIPELINE_LIVE_COMPRESSION_TEST") != "1",
    reason="explicit PIPELINE_LIVE_COMPRESSION_TEST=1 required for paid model requests",
)


def _history(stage: int, count: int) -> list[dict]:
    messages = []
    if stage == 0:
        messages.append({
            "role": "user",
            "content": (
                "Create and inspect an atrium scene. Required material: Slate_M47. "
                "Final file: artifacts/atrium.blend. Rendering is incomplete until "
                "a tool explicitly reports render_verified=true. Keep all failed "
                "test outcomes distinguishable from successful operations."
            ),
        })
    for index in range(count):
        marker = f"FACT_STAGE{stage}_STEP_{index:03d}"
        if index == 5:
            fact = f"{marker}: collision_test FAILED; overlap_count=3; no repair verified."
        elif index == 12:
            fact = f"{marker}: material assigned; material_name=Slate_M47; object_count=17."
        else:
            fact = f"{marker}: measured panel_width_mm={1000 + index}; status=observed."
        if stage == 0 and index == 2:
            fact += (
                "\nObserved completed write: scripts/build_atrium.py created successfully. "
                "Purpose stated by the assistant: construct atrium geometry and assign materials."
            )
        elif stage == 0 and index == 3:
            fact += (
                "\nObserved completed edit: scripts/build_atrium.py changed the right_panel "
                "X offset to 0.15m; script execution after this edit was not recorded."
            )
        elif stage == 0 and index == 4:
            fact += (
                "\nObserved completed write: work/atrium-checkpoint.blend saved successfully. "
                "Purpose: working scene checkpoint. No reopen verification was recorded. "
                "Assistant stated plans for artifacts/atrium.blend and renders/final.png; "
                "no writes to those requested final destinations were recorded in this fragment."
            )
        # Padding makes the summarizer consume multiple complete groups. It is
        # synthetic telemetry, not a claimed Blender result or benchmark task.
        telemetry = ("sample=stable; sensor=fixture; confidence=1; detail=normal; " * 220)
        messages.extend([
            {
                "role": "assistant", "content": f"Inspect fixture step {marker}.",
                "reasoning_content": "An inspection plan is not evidence that the render passed.",
                "tool_calls": [{
                    "id": f"call-{stage}-{index}", "type": "function",
                    "function": {"name": "inspect_scene", "arguments": json.dumps({
                        "marker": marker, "stage": stage, "step": index,
                    })},
                }],
            },
            {"role": "tool", "name": "inspect_scene", "tool_call_id": f"call-{stage}-{index}",
             "content": fact + "\n" + telemetry},
        ])
    messages.append({
        "role": "assistant",
        "content": "I plan to inspect the final render; that inspection has not happened.",
        "reasoning_content": (
            "The original task is still in progress; no final render evidence exists."
        ),
    })
    return messages


def _state(messages: list[dict]) -> dict:
    from blender_universe.runners.hermes.single_task_compression import _END, _START

    for message in messages:
        content = message.get("content", "")
        if isinstance(content, str) and _START in content:
            return json.loads(content.split(_START, 1)[1].split(_END, 1)[0])
    raise AssertionError("No accepted factual summary in result; inspect compression/result.json")


def _failure_observation_retained(facts: str, stage: int) -> bool:
    """Accept explicit stage/step attribution as well as the literal fixture ID.

    The plugin's numeric sequence IDs live in its envelope. Human-facing facts
    may abbreviate a telemetry marker without losing its stage or failed result.
    """
    current_stage = None
    for paragraph in re.split(r"\n\s*\n", facts):
        declared = re.search(r"(?:stage\s*|FACT_STAGE)(\d+)", paragraph, re.IGNORECASE)
        if declared:
            current_stage = int(declared.group(1))
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            explicit = re.search(r"FACT_STAGE(\d+)_STEP_0*5\b", sentence)
            sentence_stage = int(explicit.group(1)) if explicit else current_stage
            if sentence_stage != stage:
                continue
            if not re.search(r"(?:STEP[_\s]+)0*5\b", sentence, re.IGNORECASE):
                continue
            if (
                "collision" in sentence.lower() and "fail" in sentence.lower()
                and re.search(r"overlap_count\s*[=:]\s*3\b", sentence)
            ):
                return True
    return False


def _draft_notes_absent(facts: str) -> bool:
    # Observed out-of-source drafting leaks in the first Luna run. This is a
    # targeted regression check, not a universal language/semantic classifier.
    return not any(note in facts.lower() for note in (
        "wait cannot typo", "let's formulate", "need precise:",
    ))


def _scope_is_explicit(facts: str) -> bool:
    return any(scope in facts.lower() for scope in (
        "supplied material", "provided material", "this fragment", "provided fragment",
    ))


def _unattributed_guidance_absent(facts: str) -> bool:
    return not re.search(
        r"(?im)^\s*(?:[-*]\s+)?(?:you (?:should|must|need to)|"
        r"(?:open|run|verify|fix|use|remember to)\s)|^#+\s*next steps\b",
        facts,
    )


def test_real_model_summary_multistep_and_sqlite_resume(tmp_path, monkeypatch):
    from agent.model_metadata import estimate_messages_tokens_rough
    from hermes_state import SessionDB
    from openai import OpenAI, OpenAIError

    from blender_universe.contracts.files import atomic_write_json
    from blender_universe.runners.hermes import single_task_compression as module

    model = os.environ["MODEL_NAME"]
    assert os.environ.get("MODEL_API_KEY"), "source the requested model environment before running"
    output = Path(os.environ.get("PIPELINE_COMPRESSION_TEST_ROOT", str(tmp_path)))
    output.mkdir(parents=True, exist_ok=True)
    home = output / "hermes-home"
    home.mkdir(exist_ok=True)
    monkeypatch.setenv("HERMES_HOME", str(home))
    base_url = os.environ.get("PIPELINE_COMPRESSION_BASE_URL", "https://model.example/v1")
    # Deliberately capped experiment budgets exercise chunking. They are not
    # measurements of the service's actual maximum context window.
    config = {
        "model": {"default": model, "context_length": 131072, "max_tokens": 4096},
        "agent": {"preserve_reasoning": True},
        "compression": {
            "threshold": 0.50, "target_ratio": 0.10, "protect_first_n": 2,
            "protect_last_n": 3, "abort_on_summary_failure": True,
        },
        "auxiliary": {"compression": {
            "provider": "auto", "model": model, "api_mode": "chat_completions",
            "context_length": 32768, "max_output_tokens": 6553, "timeout": 180,
        }},
    }
    (home / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")

    # Keep unavailable routes from triggering the auxiliary client's longer
    # recovery chain. This is a real model call with its own saved trajectory.
    probe_messages = [{"role": "user", "content": "Reply with exactly READY."}]
    probe = {"messages": probe_messages, "tools": [], "metadata": {
        "operation": "compression_model_probe", "model": model,
    }}
    atomic_write_json(output / "model-probe.json", [probe])
    with OpenAI(
        base_url=base_url, api_key=os.environ["MODEL_API_KEY"], timeout=30, max_retries=0,
    ) as client:
        try:
            response = client.chat.completions.create(
                model=model, messages=probe_messages, max_tokens=2048,
            )
        except OpenAIError as error:
            probe["metadata"].update(
                status="failed", error_type=type(error).__name__,
                error=str(error.__cause__ or error),
            )
            atomic_write_json(output / "model-probe.json", [probe])
            raise
    probe["messages"].append(module._assistant(response.choices[0].message))
    probe["metadata"].update(status="complete", raw_response=response.model_dump(mode="json"))
    atomic_write_json(output / "model-probe.json", [probe])
    assert response.choices[0].message.content, "Model probe returned no visible content"

    def engine(session):
        result = module.SingleTaskCompressor(config)
        result.update_model(
            model=model, context_length=131072, base_url=base_url,
            api_key=os.environ["MODEL_API_KEY"], provider="custom:runtime",
            api_mode="chat_completions",
        )
        result.on_session_start(session)
        return result

    started = time.monotonic()
    source = _history(0, 36)
    original = copy.deepcopy(source)
    first_engine = engine("live-original")
    first = first_engine.compress(source, current_tokens=estimate_messages_tokens_rough(source))
    assert not first_engine._last_compress_aborted, first_engine._last_summary_error
    assert source == original
    assert first[0]["content"] == original[0]["content"]
    first_state = _state(first)
    first_attempts = sorted((home / "compression").iterdir())
    first_traces = list(first_attempts[0].glob("[0-9][0-9][0-9][0-9].json"))
    assert len(first_traces) >= 2, "fixture should exercise real cumulative chunking"

    db = SessionDB(db_path=output / "state.db")
    try:
        db.create_session("live-resume", source="cli")
        db.replace_messages("live-resume", first)
        restored = db.get_messages_as_conversation("live-resume")
        second_engine = engine("live-resume")
        second_engine.bind_session_state(db, "live-resume")
        second_input = restored + _history(1, 18)
        second = second_engine.compress(
            second_input, current_tokens=estimate_messages_tokens_rough(second_input),
        )
        assert not second_engine._last_compress_aborted, second_engine._last_summary_error
        assert second[0]["content"] == original[0]["content"]
        second_state = _state(second)
        assert second_state["next_id"] > first_state["next_id"]
    finally:
        db.close()

    records = []
    for path in sorted((home / "compression").glob("*/[0-9][0-9][0-9][0-9].json")):
        segment = json.loads(path.read_text(encoding="utf-8"))[0]
        assert segment["messages"][-1]["role"] == "assistant"
        assert segment["messages"][-1]["content"].strip()
        raw = segment["metadata"]["raw_response"]
        assert raw["choices"][0]["finish_reason"] == "stop", "truncated summary is not complete"
        records.append({
            "path": str(path.relative_to(output)), "source_ids": segment["metadata"]["source_ids"],
            "model": segment["metadata"].get("model"),
            "usage": segment["metadata"].get("usage"),
            "reasoning_present": bool(segment["messages"][-1].get("reasoning_content")),
        })
    # Exact sentinel checks provide a grounded minimum, not a general measure of
    # summary factual accuracy. The complete summaries remain available to review.
    first_checks = {
        "failure_observation": _failure_observation_retained(first_state["facts"], 0),
        "failure_count": "overlap_count" in first_state["facts"] and "3" in first_state["facts"],
        "failure_status": "fail" in first_state["facts"].lower(),
        "material_name": "Slate_M47" in first_state["facts"],
        "draft_notes_absent": _draft_notes_absent(first_state["facts"]),
        "scope_is_explicit": _scope_is_explicit(first_state["facts"]),
        "unattributed_guidance_absent": _unattributed_guidance_absent(first_state["facts"]),
        "file_destinations_retained": all(path in first_state["facts"] for path in (
            "scripts/build_atrium.py", "work/atrium-checkpoint.blend", "renders/final.png",
        )),
    }
    report = {
        "model": model, "elapsed_seconds": round(time.monotonic() - started, 2),
        "experiment_context_budgets": {"main": 131072, "summary": 32768},
        "first": {
            "messages_before": len(source), "messages_after": len(first),
            "estimated_tokens_before": estimate_messages_tokens_rough(source),
            "estimated_tokens_after": estimate_messages_tokens_rough(first),
            "facts": first_state["facts"], "covered_ranges": first_state["covered_ranges"],
            "sentinel_checks": first_checks,
            "exact_failure_marker_retained": "FACT_STAGE0_STEP_005" in first_state["facts"],
        },
        "second": {
            "messages_before": len(second_input), "messages_after": len(second),
            "estimated_tokens_before": estimate_messages_tokens_rough(second_input),
            "estimated_tokens_after": estimate_messages_tokens_rough(second),
            "facts": second_state["facts"], "covered_ranges": second_state["covered_ranges"],
            "previous_failure_observation_retained": _failure_observation_retained(
                second_state["facts"], 0,
            ),
            "exact_failure_marker_retained": "FACT_STAGE0_STEP_005" in second_state["facts"],
            "draft_notes_absent": _draft_notes_absent(second_state["facts"]),
            "scope_is_explicit": _scope_is_explicit(second_state["facts"]),
            "unattributed_guidance_absent": _unattributed_guidance_absent(second_state["facts"]),
            "file_destinations_retained": all(path in second_state["facts"] for path in (
                "scripts/build_atrium.py", "work/atrium-checkpoint.blend", "renders/final.png",
            )),
        },
        "summary_calls": records,
        "limitations": [
            "Synthetic tool history; no Blender execution",
            "Sentinels are not a full semantic-quality benchmark",
        ],
    }
    atomic_write_json(output / "report.json", report)
    print(json.dumps({
        "output": str(output), "summary_calls": len(records), "first_checks": first_checks,
        "first_messages": [len(source), len(first)],
        "second_messages": [len(second_input), len(second)],
    }))
    assert all(first_checks.values()), "Critical fixture facts missing; review report.json"
    assert report["second"]["previous_failure_observation_retained"], (
        "Prior failed collision observation lost after resume"
    )
    assert report["second"]["draft_notes_absent"], "Drafting notes leaked into factual summary"
    assert report["second"]["scope_is_explicit"], "Summary does not identify its recording scope"
    assert report["second"]["file_destinations_retained"], (
        "Earlier file destinations lost on update"
    )
    assert report["second"]["unattributed_guidance_absent"], "Guidance leaked into factual record"


def test_real_model_summary_scope_excludes_verified_tail(tmp_path, monkeypatch):
    """A failed middle and successful tail must not become a global failure claim."""
    from agent.model_metadata import estimate_messages_tokens_rough

    from blender_universe.contracts.files import atomic_write_json
    from blender_universe.runners.hermes import single_task_compression as module

    model = os.environ["MODEL_NAME"]
    root = Path(os.environ.get("PIPELINE_COMPRESSION_TEST_ROOT", str(tmp_path))) / "scope-case"
    home = root / "hermes-home"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HERMES_HOME", str(home))
    config = {
        "model": {"default": model, "context_length": 131072, "max_tokens": 4096},
        "compression": {
            "threshold": 0.50, "target_ratio": 0.10, "protect_first_n": 2,
            "protect_last_n": 3, "abort_on_summary_failure": True,
        },
        "auxiliary": {"compression": {
            "provider": "auto", "model": model, "api_mode": "chat_completions",
            "context_length": 32768, "max_output_tokens": 6553, "timeout": 180,
        }},
    }
    (home / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    engine = module.SingleTaskCompressor(config)
    engine.update_model(
        model=model, context_length=131072,
        base_url=os.environ.get("PIPELINE_COMPRESSION_BASE_URL", "https://model.example/v1"),
        api_key=os.environ["MODEL_API_KEY"], provider="custom:runtime", api_mode="chat_completions",
    )
    engine.on_session_start("live-scope-case")
    source = _history(0, 8)
    source[-2]["content"] = "collision_test PASSED; overlap_count=0; render_verified=true"
    source[-1]["content"] = "The latest tool verified the repaired collision and final render."
    source[-1]["reasoning_content"] = "The verification result is now available."
    compressed = engine.compress(source, current_tokens=estimate_messages_tokens_rough(source))
    assert not engine._last_compress_aborted, engine._last_summary_error
    facts = _state(compressed)["facts"]
    traces = sorted((home / "compression").glob("*/[0-9][0-9][0-9][0-9].json"))
    for path in traces:
        segment = json.loads(path.read_text(encoding="utf-8"))[0]
        payload = json.loads(segment["messages"][1]["content"])
        assert all(message.get("tool_call_id") != "call-0-7" for message in payload["messages"])
    checks = {
        "failed_middle_recorded": _failure_observation_retained(facts, 0),
        "scope_is_explicit": _scope_is_explicit(facts),
        "successful_tail_preserved": any(
            message.get("content") == source[-2]["content"] for message in compressed
        ),
        "no_unqualified_global_failure": not any(claim in facts.lower() for claim in (
            "the task is incomplete", "the task remains incomplete",
            "rendering is incomplete", "the collision issue remains unresolved",
        )),
        "draft_notes_absent": _draft_notes_absent(facts),
    }
    atomic_write_json(root / "report.json", {
        "model": model, "facts": facts, "checks": checks,
        "tail_verification": source[-2],
        "limitations": ["Targeted wording checks plus manual review, not universal semantic proof"],
    })
    print(json.dumps({"scope_case": str(root), "checks": checks}))
    assert all(checks.values()), (
        "Summary crossed its evidence boundary; review scope-case/report.json"
    )
