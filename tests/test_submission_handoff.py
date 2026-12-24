from __future__ import annotations

import json
import shutil
import tarfile
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.runners.hermes import HermesRunner
from blender_universe.workflows.rollout import RolloutController


def configure(path: Path, *, cli_producer: bool = False, cli_evaluator: bool = False) -> None:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    document["workflow"].pop("critique", None)
    if cli_producer:
        document["workflow"]["producer"]["toolsets"] = ["terminal", "file"]
    if cli_evaluator:
        document["evaluation"]["evaluator"]["toolsets"] = ["terminal", "file"]
    path.write_text(yaml.safe_dump(document), encoding="utf-8")


def eval_record(workspace: Path) -> Path:
    records = list((workspace / "evaluation/artifact/workspaces").glob("*/*"))
    assert len(records) == 1
    return records[0]


def lifecycle(workspace: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    roots = [workspace]
    for rec in sorted((workspace / "evaluation/artifact/workspaces").glob("*/*")):
        roots.append(rec / "artifact-evaluation")
    for root in roots:
        path = root / "trace/fake-environments.jsonl"
        if path.exists():
            events.extend(
                json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            )
    return events


def run(config_path: Path, task_path: Path):
    controller = RolloutController(load_runtime_config(config_path), INTEGRATION_ROOT)
    return controller.run_task(task_path, load_task(task_path))


def test_mcp_submission_is_saved_then_loaded_into_a_new_environment(
    runtime_config_path: Path,
    run_spec_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    configure(runtime_config_path)
    result = run(runtime_config_path, run_spec_path)
    assert result.status == "complete", result.error
    assert result.workspace is not None
    events = lifecycle(result.workspace)
    starts = [event for event in events if event["event"] == "start"]
    assert len(starts) == 2
    producer_id, evaluator_id = [event["environment_id"] for event in starts]
    assert producer_id != evaluator_id
    loaded = next(event for event in events if event["event"] == "load")
    assert loaded["environment_id"] == evaluator_id
    producer_file = result.workspace / "output/submission.blend"
    assert str(producer_file) != loaded["document"]
    assert producer_file.read_bytes() == Path(loaded["document"]).read_bytes()
    rec = eval_record(result.workspace)
    submission = json.loads(
        (rec / "artifact-evaluation/trace/evaluation-scene.json").read_text(encoding="utf-8")
    )
    assert submission["loaded_document"] == loaded["document"]


def test_mcp_submission_can_be_evaluated_without_an_mcp_environment(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    configure(runtime_config_path, cli_evaluator=True)
    result = run(runtime_config_path, run_spec_path)
    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.workspace is not None
    events = lifecycle(result.workspace)
    assert len([event for event in events if event["event"] == "start"]) == 1
    assert not any(event["event"] == "load" for event in events)
    assert (result.workspace / "evaluation/artifact/result.json").is_file()


@pytest.mark.parametrize("cli_evaluator", [False, True])
def test_cli_submission_is_the_explicit_evaluation_input(
    runtime_config_path: Path,
    run_spec_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    cli_evaluator: bool,
) -> None:
    configure(runtime_config_path, cli_producer=True, cli_evaluator=cli_evaluator)
    invoke = HermesRunner.invoke
    evaluation_queries: list[str] = []

    def with_delivery(self, **kwargs):
        result = invoke(self, **kwargs)
        if kwargs["role"] == "producer":
            output = kwargs["workspace"].root / "output/submission.blend"
            output.write_text("CLI-created scene", encoding="utf-8")
        elif kwargs["role"] == "artifact_evaluation":
            evaluation_queries.append(kwargs["query"])
        return result

    monkeypatch.setattr(HermesRunner, "invoke", with_delivery)
    result = run(runtime_config_path, run_spec_path)
    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.workspace is not None
    assert (result.workspace / "output/submission.blend").read_text(
        encoding="utf-8"
    ) == "CLI-created scene"
    events = lifecycle(result.workspace)
    starts = [event for event in events if event["event"] == "start"]
    assert len(starts) == (0 if cli_evaluator else 1)
    if cli_evaluator:
        assert "output/submission.blend" in evaluation_queries[0]
    else:
        assert any(event["event"] == "load" for event in events)
        assert not any(event["event"] == "save" for event in events)


def test_cli_missing_delivery_is_marked_invalid_submission(
    runtime_config_path: Path,
    run_spec_path: Path,
) -> None:
    configure(runtime_config_path, cli_producer=True)
    result = run(runtime_config_path, run_spec_path)
    assert result.status == "complete"
    assert result.disposition == "invalid_submission"
    assert result.workspace is not None
    evaluated = json.loads((result.workspace / "evaluation/artifact/result.json").read_text())
    assert evaluated["status"] == "invalid_submission"
    assert not lifecycle(result.workspace)


@pytest.mark.parametrize("saved", [False, True])
def test_crashed_producer_is_stopped_and_only_a_saved_artifact_can_be_scored(
    runtime_config_path: Path,
    run_spec_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    saved: bool,
) -> None:
    configure(runtime_config_path)
    invoke = HermesRunner.invoke
    roles: list[str] = []

    def crash_after_producer(self, **kwargs):
        roles.append(kwargs["role"])
        result = invoke(self, **kwargs)
        if kwargs["role"] == "producer":
            guard = kwargs["execution_guard"]
            assert guard is not None
            environment = guard.__self__
            if saved:
                environment.save_submission(kwargs["workspace"].root / "output/submission.blend")
            environment._process.kill()
            environment._process.wait(timeout=5)
            guard()
            pytest.fail("A dead managed Blender process must interrupt Producer execution")
        return result

    monkeypatch.setattr(HermesRunner, "invoke", crash_after_producer)
    result = run(runtime_config_path, run_spec_path)
    assert result.workspace is not None
    assert (result.workspace / "evaluation/artifact/result.json").exists() is saved
    assert roles == (["producer", "artifact_evaluation"] if saved else ["producer"])
    assert result.status == ("complete" if saved else "failed")
    starts = [event for event in lifecycle(result.workspace) if event["event"] == "start"]
    assert len(starts) == (2 if saved else 1)


def test_private_rules_use_independent_evaluation_root(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    configure(runtime_config_path)
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["runtime"]["archive_root"] = str(runtime_config_path.parent / "archive")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    invoke = HermesRunner.invoke
    inputs = {}

    def inspect_roles(self, **kwargs):
        inputs[kwargs["role"]] = (kwargs["workspace"].root, kwargs["query"])
        return invoke(self, **kwargs)

    monkeypatch.setattr(HermesRunner, "invoke", inspect_roles)
    result = run(runtime_config_path, run_spec_path)
    assert result.status == "complete", result.error
    root, producer_query = inputs["producer"]
    evaluation_root, evaluation_query = inputs["artifact_evaluation"]
    rec = eval_record(root)
    assert evaluation_root == rec / "artifact-evaluation"
    assert "# Task Rules" not in producer_query
    assert "# Task Rules" in evaluation_query
    assert str(evaluation_root) in evaluation_query
    assert not (root / "input/task/task.json").exists()
    assert not (root / "input/benchmark").exists()
    assert (evaluation_root / "output/submission.blend").read_bytes() == (
        root / "output/submission.blend"
    ).read_bytes()
    assert (rec / "trajectories/artifact_evaluation.json").is_file()
    assert (root / "evaluation/artifact/result.json").is_file()
    assert result.archive is not None and result.archive["status"] == "archived"
    with tarfile.open(result.archive["path"]) as archive:
        assert archive.extractfile("control/task.json").read() == run_spec_path.read_bytes()
        assert archive.extractfile("control/benchmark/rubrics/artifact.rubric.yaml")


def test_mcp_enabled_producer_keeps_explicit_cli_delivery(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    configure(runtime_config_path)
    invoke = HermesRunner.invoke

    def with_delivery(self, **kwargs):
        result = invoke(self, **kwargs)
        if kwargs["role"] == "producer":
            (kwargs["workspace"].root / "output/submission.blend").write_text("CLI sentinel scene")
        return result

    monkeypatch.setattr(HermesRunner, "invoke", with_delivery)
    result = run(runtime_config_path, run_spec_path)
    assert result.status == "complete", result.error
    assert result.workspace is not None
    root = result.workspace
    assert (root / "output/submission.blend").read_text() == "CLI sentinel scene"
    assert not any(event["event"] == "save" for event in lifecycle(root))
    evaluation = eval_record(root) / "artifact-evaluation"
    copied = evaluation / "output/submission.blend"
    assert copied.read_text() == "CLI sentinel scene"
    loaded = next(event for event in lifecycle(root) if event["event"] == "load")
    assert loaded["document"] == str(copied)


def test_private_criteria_are_staged_only_for_evaluator(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    configure(runtime_config_path, cli_producer=True, cli_evaluator=True)
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    benchmark = runtime_config_path.parent / "private-benchmark"
    shutil.copytree(Path(document["benchmark"]).parent, benchmark)
    document["benchmark"] = str(benchmark / "benchmark.yaml")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    task_id = load_task(run_spec_path).id
    criteria = {"comparison": "Keep the measured layout", "private_note": "Evaluator-only anchors"}
    sidecar = benchmark / "evaluation" / task_id / "evaluator.json"
    sidecar.parent.mkdir(parents=True)
    sidecar.write_text(json.dumps(criteria))
    invoke = HermesRunner.invoke
    role_inputs = {}

    def inspect_roles(self, **kwargs):
        workspace = kwargs["workspace"]
        role_inputs[kwargs["role"]] = (workspace.root, kwargs["query"])
        if kwargs["role"] == "producer":
            assert not (workspace.root / "input/evaluation/evaluator.json").exists()
        result = invoke(self, **kwargs)
        if kwargs["role"] == "producer":
            (workspace.root / "output/submission.blend").write_text("Completed delivery")
        return result

    monkeypatch.setattr(HermesRunner, "invoke", inspect_roles)
    result = run(runtime_config_path, run_spec_path)

    assert result.status == "complete", result.error
    root, producer_query = role_inputs["producer"]
    evaluation_root, evaluation_query = role_inputs["artifact_evaluation"]
    assert "# Task Rules" not in producer_query
    assert "Evaluator-only anchors" not in producer_query
    assert "Evaluator-only anchors" in evaluation_query
    assert not (root / "input/evaluation/evaluator.json").exists()
    assert json.loads((evaluation_root / "input/evaluation/evaluator.json").read_text()) == criteria
    assert (evaluation_root / "output/submission.blend").read_text() == "Completed delivery"


def test_explicit_evaluator_comes_from_runtime_in_preflight_and_execution(
    runtime_config_path: Path, run_spec_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from blender_universe.evaluators import EvaluationResult
    from blender_universe.utils.object_factory import ObjectFactory

    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"] = {"producer": document["workflow"]["producer"]}
    document["workflow"]["producer"]["toolsets"] = ["terminal", "file"]
    evaluator_config = {"_class_name": "test.RuntimeEvaluator", "threshold": 0.75}
    document["evaluation"] = {"evaluator": evaluator_config}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    controller = RolloutController(load_runtime_config(runtime_config_path), INTEGRATION_ROOT)
    task = load_task(run_spec_path)
    configurations = []

    class Evaluator:
        def evaluate(self, supplied_task, submission, output_dir):
            assert supplied_task == task
            assert submission.blend_path.read_text(encoding="utf-8") == "Saved delivery"
            return EvaluationResult(task.id, "runtime-evaluator", "completed", outcome="accepted")

    def factory(self, config):
        configurations.append(config)
        return Evaluator()

    def producer(workspace, state, environment, environment_id):
        (workspace.root / "output/submission.blend").write_text("Saved delivery")
        return True, False

    monkeypatch.setattr(ObjectFactory, "make_object_from_config", factory)
    monkeypatch.setattr(controller, "_run_producer", producer)
    controller._preflight_task(run_spec_path, task)
    result = controller.run_task(run_spec_path, task)
    assert result.status == "complete", result.error
    assert result.disposition == "accepted"
    assert len(configurations) == 2
    for supplied in configurations:
        options = {key: value for key, value in supplied.items() if key != "context"}
        assert options == evaluator_config
        assert supplied["context"].runtime is controller.runtime
    assert result.workspace is not None
    evaluated = json.loads((result.workspace / "evaluation/artifact/result.json").read_text())
    assert evaluated["outcome"] == "accepted"
