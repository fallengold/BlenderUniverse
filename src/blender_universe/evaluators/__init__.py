"""Shared artifact evaluation contracts and execution operations."""

from __future__ import annotations

import traceback
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Protocol

from blender_universe.contracts.files import atomic_write_json

if TYPE_CHECKING:
    from blender_universe.contracts.benchmarks import Benchmark
    from blender_universe.contracts.models import RuntimeConfig
    from blender_universe.contracts.tasks import Task


@dataclass(frozen=True)
class Submission:
    """The declared file, including when the Producer failed to deliver it."""

    blend_path: Path


@dataclass(frozen=True)
class MetricArtifact:
    """Explicit prepared inputs; metrics never discover or substitute references."""

    mesh: Path | None = None
    views: tuple[Path, ...] = ()


@dataclass(frozen=True)
class MetricContext:
    """Prepared comparison data, without workflow state or runtime configuration."""

    reference: MetricArtifact
    generated: MetricArtifact


@dataclass
class MetricResult:
    """Measurements and calculation evidence; acceptance and aggregation stay outside."""

    values: dict[str, float | None]
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    task_id: str
    evaluator: str
    status: Literal["completed", "invalid_submission", "error"]
    metrics: dict[str, float | None] = field(default_factory=dict)
    evidence: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    outcome: Literal["accepted", "rejected"] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EvaluationContext:
    benchmark: Benchmark
    runtime: RuntimeConfig
    integration_root: Path
    config_dir: Path | None = None

    def __post_init__(self) -> None:
        if self.config_dir is None:
            object.__setattr__(self, "config_dir", getattr(self.runtime, "config_dir", None))


class Evaluator(Protocol):
    def evaluate(
        self, task: Task, submission: Submission, output_dir: Path
    ) -> EvaluationResult: ...

    def summarize(
        self, expected_task_ids: list[str], results: list[EvaluationResult]
    ) -> dict[str, Any]: ...


def summarize_coverage(
    expected_task_ids: list[str], results: list[EvaluationResult]
) -> dict[str, Any]:
    """Keep missing results and evaluator errors visible in the fixed task denominator."""
    if len(set(expected_task_ids)) != len(expected_task_ids):
        raise ValueError("Expected Task IDs must be unique")
    ids = [result.task_id for result in results]
    if len(set(ids)) != len(ids) or set(ids) - set(expected_task_ids):
        raise ValueError("Evaluation results contain duplicate or unexpected Task IDs")
    return {
        "expected": len(expected_task_ids),
        "completed": sum(result.status == "completed" for result in results),
        "invalid_submissions": sum(result.status == "invalid_submission" for result in results),
        "errors": sum(result.status == "error" for result in results),
        "missing": [task_id for task_id in expected_task_ids if task_id not in set(ids)],
        "complete": len(ids) == len(expected_task_ids)
        and all(result.status != "error" for result in results),
    }


def evaluate_submission(
    evaluator: Evaluator, task: Task, submission: Submission, output_dir: Path
) -> EvaluationResult:
    output_dir.mkdir(parents=True, exist_ok=False)
    try:
        result = evaluator.evaluate(task, submission, output_dir)
        if result.task_id != task.id:
            raise ValueError("Evaluator returned a different Task ID")
    except Exception as error:
        # Operation boundary: retain the cause and continue the batch with an explicit error,
        # never a fabricated score. The CLI returns nonzero for incomplete evaluations.
        (output_dir / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        result = EvaluationResult(
            task_id=task.id,
            evaluator=f"{type(evaluator).__module__}.{type(evaluator).__name__}",
            status="error",
            error=f"{type(error).__name__}: {error}",
        )
    atomic_write_json(output_dir / "result.json", result.to_dict())
    return result


def evaluate_manifest(
    evaluator: Evaluator, manifest: Path, output_dir: Path, jobs: int = 1
) -> dict:
    """Each JSONL row explicitly names a task and a delivery, relative to the manifest."""
    import json
    from concurrent.futures import ThreadPoolExecutor

    from blender_universe.contracts.tasks import load_task

    if jobs < 1:
        raise ValueError("jobs must be positive")
    rows = [
        json.loads(line)
        for line in manifest.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise ValueError("Evaluation manifest is empty")
    root = manifest.resolve().parent
    inputs = []
    for row in rows:
        if set(row) != {"task", "submission"}:
            raise ValueError("Each evaluation input requires exactly task and submission paths")
        task = load_task(root / row["task"])
        inputs.append((task, Submission((root / row["submission"]).resolve())))
    ids = [task.id for task, _ in inputs]
    if len(set(ids)) != len(ids):
        raise ValueError("Evaluation manifest contains duplicate Task IDs")
    output_dir.mkdir(parents=True, exist_ok=False)
    atomic_write_json(output_dir / "inputs.json", rows)

    def run(item):
        task, submission = item
        return evaluate_submission(evaluator, task, submission, output_dir / task.id)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(run, inputs))
    summary = evaluator.summarize(ids, results)
    atomic_write_json(output_dir / "summary.json", summary)
    return summary


def build_evaluator(
    runtime: RuntimeConfig, benchmark: Benchmark, integration_root: Path
) -> Evaluator | None:
    """Instantiate the configured evaluator via ObjectFactory, or return None."""
    if runtime.evaluation is None or runtime.evaluation.evaluator is None:
        return None
    from blender_universe.utils.object_factory import ObjectFactory

    return ObjectFactory().make_object_from_config({
        **runtime.evaluation.evaluator,
        "context": EvaluationContext(
            benchmark, runtime, integration_root, config_dir=getattr(runtime, "config_dir", None)
        ),
    })


def call_evaluator_hook(evaluator: Any, name: str, *args: Any, default: Any = None) -> Any:
    """Invoke an optional lifecycle hook on an evaluator if defined and callable."""
    if evaluator is None:
        return default
    hook = getattr(evaluator, name, None)
    return hook(*args) if callable(hook) else default
