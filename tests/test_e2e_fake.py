from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from conftest import INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.workflows.rollout import RolloutController


def trajectory_segments(workspace: Path) -> list[dict[str, object]]:
    segments: list[dict[str, object]] = []
    for path in sorted((workspace / "trajectories").glob("*.json")):
        segments.extend(json.loads(path.read_text(encoding="utf-8")))
    return segments


def _eval_record(workspace: Path) -> Path:
    records = list((workspace / "evaluation/artifact/workspaces").glob("*/*"))
    assert len(records) == 1
    return records[0]


def test_full_fake_workflow_exports_canonical_trajectory_and_evaluation(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    controller.preflight([(run_spec_path, task)])

    result = controller.run_task(run_spec_path, task)

    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.workspace is not None
    homes = list((result.workspace / "orchestration").glob("*-home/config.yaml"))
    assert homes
    for path in homes:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert config["context"] == {"engine": "compressor"}
        assert config["compression"]["in_place"] is False
        assert config["plugins"]["enabled"] == ["trajectory-export"]
        assert not (path.parent / "plugins/single-task").exists()
    state = json.loads((result.workspace / "orchestration/run.json").read_text())
    assert state["status"] == "complete"
    assert state["critique_limit_reached"] is False
    assert "native_session_exports" not in state
    trajectory_files = result.workspace / "trajectories"
    assert {path.name for path in trajectory_files.glob("*.json")} == {
        "producer.json",
        "critique.json",
    }
    assert all(
        path.read_text(encoding="utf-8").startswith("[\n    {")
        for path in trajectory_files.glob("*.json")
    )
    segments = trajectory_segments(result.workspace)
    roles = [segment["metadata"]["role"] for segment in segments]
    assert roles.count("producer") == 1
    assert roles.count("critique") == 2
    assert all(segment["messages"][0]["role"] == "system" for segment in segments)
    assert all(isinstance(segment["tools"], list) for segment in segments)
    producer_segments = [s for s in segments if s["metadata"]["role"] == "producer"]
    assert [s["metadata"]["segment_ordinal"] for s in producer_segments] == [1]
    assert all("loss_mask" not in m for m in producer_segments[0]["messages"])

    eval_result = json.loads((result.workspace / "evaluation/artifact/result.json").read_text())
    assert eval_result["status"] == "completed"
    artifact = eval_result["details"]["assessment"]
    assert set(artifact) == {"dimensions", "rule_results"}
    assert artifact["rule_results"]["scene_created"]["score"] == 2
    assert set(artifact["dimensions"]) == {"task_fulfillment", "A", "D", "F"}
    assert set(artifact["rule_results"]) == {"scene_created"}

    eval_record = _eval_record(result.workspace)
    assert (eval_record / "trajectories/artifact_evaluation.json").is_file()
    eval_cfg = yaml.safe_load(
        (
            eval_record / "artifact-evaluation/orchestration/artifact-evaluation-home/config.yaml"
        ).read_text()
    )
    assert eval_cfg["plugins"]["enabled"] == ["trajectory-export", "artifact-assessment"]

    metadata_root = result.metadata_root
    assert metadata_root is not None
    assert not (result.workspace / "input/runtime-config.yaml").exists()
    assert not (result.workspace / "input/task/task.json").exists()
    frozen_config = metadata_root / "runtime-config.yaml"
    assert not (metadata_root / "runtime-config.sha256").exists()
    system_prompts = metadata_root / "system-prompts"
    assert {path.stem for path in system_prompts.glob("*.md")} == {"producer", "critique"}
    assert str(result.workspace) not in (system_prompts / "producer.md").read_text()
    producer_user_messages = [
        m["content"] for m in producer_segments[0]["messages"] if m["role"] == "user"
    ]
    assert all(str(result.workspace) in message for message in producer_user_messages)
    frozen_runtime = yaml.safe_load(frozen_config.read_text(encoding="utf-8"))
    assert frozen_runtime["benchmark"] == "benchmark/benchmark.yaml"
    assert json.loads((metadata_root / "task.json").read_text())["id"] == task.id
    assert (metadata_root / "task.json").read_bytes() == run_spec_path.read_bytes()
    assert (result.workspace / "input/task/task.md").read_bytes() == (
        run_spec_path.parent / "task.md"
    ).read_bytes()
    assert (result.workspace / "input/task/reference.txt").read_text() == "reference\n"
    assert (metadata_root / "benchmark/benchmark.yaml").is_file()
    assert (metadata_root / "benchmark/rubrics/artifact.rubric.yaml").is_file()
    for role in ("producer", "critique"):
        assert frozen_runtime["workflow"][role]["system_prompt"] == {
            "path": f"system-prompts/{role}.md"
        }


def test_disabled_critique_and_evaluation_submit_after_producer(
    runtime_config_path: Path, run_spec_path: Path
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"].pop("critique")
    document.pop("evaluation")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    controller.preflight([(run_spec_path, task)])

    result = controller.run_task(run_spec_path, task)

    assert result.status == "complete", result.error
    assert result.disposition == "submitted"
    assert result.workspace is not None
    assert [s["metadata"]["role"] for s in trajectory_segments(result.workspace)] == ["producer"]
    assert (result.workspace / "trace/submission.json").is_file()
    assert not (result.workspace / "evaluation/artifact").exists()


def test_critique_is_optional_without_disabling_evaluation(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"].pop("critique")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    controller.preflight([(run_spec_path, task)])

    result = controller.run_task(run_spec_path, task)

    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.workspace is not None
    assert [s["metadata"]["role"] for s in trajectory_segments(result.workspace)] == ["producer"]
    assert (result.workspace / "evaluation/artifact/result.json").is_file()
    assert (_eval_record(result.workspace) / "trajectories/artifact_evaluation.json").is_file()
    assert list((result.workspace / "evaluation").glob("critique-round-*.json")) == []


def test_unsatisfied_final_critique_repairs_then_runs_evaluation(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"]["critique"]["max_rounds"] = 1
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    controller.preflight([(run_spec_path, task)])

    result = controller.run_task(run_spec_path, task)

    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.workspace is not None
    state = json.loads((result.workspace / "orchestration/run.json").read_text())
    assert state["critique_limit_reached"] is True
    roles = [s["metadata"]["role"] for s in trajectory_segments(result.workspace)]
    assert roles.count("producer") == 1
    assert roles.count("critique") == 1
    assert (result.workspace / "evaluation/critique-round-001.json").is_file()
    assert not (result.workspace / "evaluation/critique-round-002.json").exists()
    assert (result.workspace / "evaluation/artifact/result.json").is_file()
    assert (result.workspace / "trace/fake-events.txt").read_text().splitlines() == [
        "producer",
        "critique",
        "producer_repair",
        "stop",
    ]
    eval_record = _eval_record(result.workspace)
    assert (
        eval_record / "artifact-evaluation/trace/fake-events.txt"
    ).read_text().splitlines() == [
        "submission",
        "artifact_evaluation",
        "stop",
    ]


def test_all_critique_rounds_unsatisfied_still_run_evaluation(
    runtime_config_path: Path,
    run_spec_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_CRITIQUE_ALWAYS_UNSATISFIED", "1")
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"]["critique"]["max_rounds"] = 3
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    controller.preflight([(run_spec_path, task)])

    result = controller.run_task(run_spec_path, task)

    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.workspace is not None
    state = json.loads((result.workspace / "orchestration/run.json").read_text())
    assert state["critique_limit_reached"] is True
    roles = [s["metadata"]["role"] for s in trajectory_segments(result.workspace)]
    assert roles.count("producer") == 1
    assert roles.count("critique") == 3
    assert (result.workspace / "evaluation/artifact/result.json").is_file()


@pytest.mark.parametrize("rule_score", [0, 1])
def test_rule_score_does_not_turn_completed_evaluation_into_a_workflow_failure(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
    rule_score: int,
) -> None:
    monkeypatch.setenv("FAKE_RULE_SCORE", str(rule_score))
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    runtime = load_runtime_config(runtime_config_path)
    runtime.workflow.critique = None
    result = RolloutController(runtime, INTEGRATION_ROOT).run_task(
        run_spec_path, load_task(run_spec_path),
    )
    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    eval_result = json.loads((result.workspace / "evaluation/artifact/result.json").read_text())
    assessment = eval_result["details"]["assessment"]
    assert set(assessment) == {"dimensions", "rule_results"}
    assert assessment["rule_results"]["scene_created"]["score"] == rule_score
