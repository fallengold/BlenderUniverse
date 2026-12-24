from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from blender_universe.cli import main
from blender_universe.workflows.rollout import TaskResult


def test_resume_does_not_report_unresolved_running_as_complete(
    runtime_config_path: Path, run_spec_path: Path, capsys
) -> None:
    import yaml

    from blender_universe.contracts.models import load_runtime_config
    from blender_universe.contracts.tasks import load_task

    doc = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    doc.pop("evaluation", None)
    runtime_config_path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    state = runtime.runtime.run_root / task.id / "20260101T000000Z/orchestration/run.json"
    state.parent.mkdir(parents=True)
    state.write_text(json.dumps({"status": "running"}), encoding="utf-8")
    with patch("blender_universe.cli.RolloutController.run_task") as run:
        code = main(["run", "--config", str(runtime_config_path), "--resume-batch",
                     str(run_spec_path)])
    report = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert code == 1
    assert report["status"] == "incomplete"
    assert report["unresolved_running"] == 1
    assert report["skipped_complete"] == 0
    run.assert_not_called()

    state.write_text(json.dumps({"status": "complete"}), encoding="utf-8")
    code = main(["run", "--config", str(runtime_config_path), "--resume-batch",
                 str(run_spec_path)])
    report = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert code == 0
    assert report["status"] == "complete"
    assert report["skipped_complete"] == 1
    assert report["unresolved_running"] == 0


def test_cli_continues_after_task_failure(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path, capsys
) -> None:
    second = tmp_path / "task-2.json"
    second.write_bytes(run_spec_path.read_bytes().replace(b"fake-scene", b"fake-scene-2"))
    results = [
        TaskResult("fake-scene", tmp_path / "run-1", "failed", error="failure"),
        TaskResult("fake-scene-2", tmp_path / "run-2", "complete", "accepted"),
    ]
    with (
        patch("blender_universe.cli.RolloutController.preflight"),
        patch(
            "blender_universe.cli.RolloutController.run_task",
            side_effect=results,
        ) as run_task,
    ):
        exit_code = main(
            [
                "run",
                "--config",
                str(runtime_config_path),
                str(run_spec_path),
                str(second),
            ]
        )

    assert exit_code == 1
    assert run_task.call_count == 2
    captured = capsys.readouterr()
    assert "[batch] tasks=2 jobs=1 resume=false" in captured.err
    assert "[batch 1/2] failed fake-scene" in captured.err
    assert "[batch 2/2] complete fake-scene-2" in captured.err
    assert "[batch] finished=1 failed=1 skipped=0 total=2" in captured.err


def test_cli_reports_batch_preflight_failure(
    runtime_config_path: Path, run_spec_path: Path, capsys
) -> None:
    with patch(
        "blender_universe.cli.RolloutController.preflight",
        side_effect=RuntimeError("preflight broke"),
    ):
        exit_code = main(
            [
                "run",
                "--config",
                str(runtime_config_path),
                str(run_spec_path),
            ]
        )

    assert exit_code == 2
    assert '"status": "preflight_failed"' in capsys.readouterr().err


def test_cli_validates_complete_benchmark(capsys) -> None:
    benchmark = Path(__file__).parent / "fixtures" / "benchmark"

    exit_code = main(["validate-benchmark", str(benchmark)])

    assert exit_code == 0
    assert capsys.readouterr().out == (
        '{"benchmark_id": "test-benchmark", "tasks": 1, "valid": true}\n'
    )


def test_batch_summary_uses_runtime_evaluator(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path,
) -> None:
    import yaml

    from blender_universe.contracts.tasks import load_task
    from blender_universe.evaluators import EvaluationResult

    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    evaluator_config = {"_class_name": "test.RuntimeEvaluator", "threshold": 0.75}
    document["evaluation"] = {"evaluator": evaluator_config}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    task = load_task(run_spec_path)
    workspace = tmp_path / "completed"
    result_path = workspace / "evaluation/artifact/result.json"
    result_path.parent.mkdir(parents=True)
    evaluated = EvaluationResult(task.id, "runtime-evaluator", "completed")
    result_path.write_text(json.dumps(evaluated.to_dict()))
    with (
        patch("blender_universe.cli.RolloutController.preflight"),
        patch("blender_universe.cli.RolloutController.run_task", return_value=TaskResult(
            task.id, workspace, "complete", "evaluated",
        )),
        patch(
            "blender_universe.utils.object_factory.ObjectFactory.make_object_from_config"
        ) as factory,
    ):
        factory.return_value.summarize.return_value = {"complete": True}
        code = main(["run", "--config", str(runtime_config_path), str(run_spec_path)])
    assert code == 0
    supplied = factory.call_args.args[0]
    assert {key: value for key, value in supplied.items() if key != "context"} == evaluator_config
    assert supplied["context"].runtime.evaluation.evaluator == evaluator_config
    factory.return_value.summarize.assert_called_once_with([task.id], [evaluated])
    assert json.loads((tmp_path / "runs/evaluation-summary.json").read_text()) == {"complete": True}
