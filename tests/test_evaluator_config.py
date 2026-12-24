from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from conftest import BENCHMARK_FIXTURE, INTEGRATION_ROOT
from pydantic import ValidationError

from blender_universe.contracts.benchmarks import (
    Benchmark,
    load_benchmark,
    validate_benchmark_tasks,
)
from blender_universe.contracts.models import EvaluationRuntimeConfig, load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.workspace import allocate_run_workspace


def _program_benchmark(root: Path) -> Path:
    path = root / "benchmark.yaml"
    path.write_text(yaml.safe_dump({
        "id": "test-program", "tasks": {"root": "tasks"},
    }), encoding="utf-8")
    return path


def test_benchmark_rubrics_remain_optional() -> None:
    benchmark, tasks = validate_benchmark_tasks(BENCHMARK_FIXTURE)
    assert benchmark.rubrics is not None
    from blender_universe.evaluators.agent.rubric import load_artifact_rubric
    assert load_artifact_rubric(benchmark.artifact_rubric_path).dimension_ids(tasks[0])
    assert Benchmark.model_validate({"id": "bare", "tasks": {"root": "tasks"}}).rubrics is None


def test_program_benchmark_preserves_task_root(tmp_path: Path) -> None:
    benchmark = load_benchmark(_program_benchmark(tmp_path))
    assert benchmark.root == tmp_path.resolve()
    assert benchmark.task_root == tmp_path / "tasks"
    assert benchmark.rubrics is None
    with pytest.raises(ValueError, match="does not define an artifact rubric"):
        _ = benchmark.artifact_rubric_path


def test_legacy_dataset_evaluator_is_ignored(tmp_path: Path) -> None:
    path = _program_benchmark(tmp_path)
    document = yaml.safe_load(path.read_text())
    document["evaluator"] = {"_class_name": "old.Evaluator", "references": "private-answer"}
    path.write_text(yaml.safe_dump(document))
    with pytest.warns(DeprecationWarning, match="dataset evaluator is ignored"):
        benchmark = load_benchmark(path)
    assert "evaluator" not in benchmark.model_dump()
    assert benchmark.task_root == tmp_path / "tasks"


@pytest.mark.parametrize("evaluator", [[], "package.Factory", 1])
def test_evaluator_configuration_requires_a_dictionary(evaluator) -> None:
    with pytest.raises(ValidationError):
        EvaluationRuntimeConfig.model_validate({"evaluator": evaluator})


def test_program_resources_require_no_agent_stage(runtime_config_path: Path) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["evaluation"] = {}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.evaluation is not None
    assert runtime.evaluation.timeout_seconds == 300
    assert runtime.evaluation.device == "cpu"


@pytest.mark.parametrize("resources", [
    {"timeout_seconds": 0}, {"device": "gpu"}, {"timeot_seconds": 1},
])
def test_evaluation_resources_reject_invalid_values(
    runtime_config_path: Path, resources: dict,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["evaluation"] = resources
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


def test_program_workspace_does_not_copy_scoring_references(
    tmp_path: Path, runtime_config_path: Path, run_spec_path: Path,
) -> None:
    benchmark_root = tmp_path / "program-benchmark"
    benchmark_root.mkdir()
    path = _program_benchmark(benchmark_root)
    document = yaml.safe_load(path.read_text())
    document["evaluator"] = {"_class_name": "old.Evaluator", "references": "private-answer"}
    path.write_text(yaml.safe_dump(document))
    references = benchmark_root / "references"
    references.mkdir()
    (references / "answer.py").write_text("hidden answer", encoding="utf-8")
    with pytest.warns(DeprecationWarning, match="dataset evaluator is ignored"):
        benchmark = load_benchmark(path)
    runtime = load_runtime_config(runtime_config_path)
    runtime.benchmark = path
    runtime.evaluation = EvaluationRuntimeConfig(evaluator={
        "_class_name": "blender_universe.evaluators.agent.AgentRubricEvaluator",
        "references": "references", "metrics": ["chamfer"],
    })
    workspace = allocate_run_workspace(
        run_root=runtime.runtime.run_root, task_path=run_spec_path,
        task=load_task(run_spec_path), benchmark=benchmark,
        runtime=runtime, integration_root=INTEGRATION_ROOT,
    )
    control_root = (
        runtime.runtime.run_root.parent / "control" / runtime.runtime.run_root.name
        / workspace.task.id / workspace.root.name
    )
    frozen_path = control_root / "benchmark/benchmark.yaml"
    frozen = yaml.safe_load(frozen_path.read_text(encoding="utf-8"))
    assert "evaluator" not in frozen
    frozen_runtime = yaml.safe_load((control_root / "source-runtime-config.yaml").read_text())
    assert frozen_runtime["evaluation"]["evaluator"]["references"] == "references"
    assert (control_root / "source-runtime-config.yaml").is_file()
    assert (control_root / "runtime-config.yaml").is_file()
    assert not (workspace.root / "input/benchmark").exists()
    assert not (workspace.root / "input/runtime-config.yaml").exists()
    assert (workspace.root / "input/PUBLIC_VIEW.md").is_file()
    assert not list(workspace.root.rglob("answer.py"))
    assert not (workspace.root / "input/benchmark/references").exists()
    assert (workspace.root / "input/task/reference.txt").is_file()
