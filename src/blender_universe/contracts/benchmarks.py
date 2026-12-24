from __future__ import annotations

import warnings
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

import yaml
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator

from blender_universe.contracts.tasks import IDENTIFIER_PATTERN

if TYPE_CHECKING:
    from blender_universe.contracts.tasks import Task

STRICT = ConfigDict(extra="forbid", strict=True)


class RubricReferences(BaseModel):
    model_config = STRICT

    artifact: str = Field(min_length=1)
    # Retained as optional so existing benchmark.yaml files on disk still validate.
    process: str | None = Field(default=None, min_length=1)

    @field_validator("artifact", "process")
    @classmethod
    def validate_local_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Rubric path must stay relative to the Benchmark directory")
        return value


class TaskReferences(BaseModel):
    model_config = STRICT

    root: str = Field(min_length=1)

    @field_validator("root")
    @classmethod
    def validate_local_path(cls, value: str) -> str:
        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Task root must stay relative to the Benchmark directory")
        return value


class Benchmark(BaseModel):
    model_config = STRICT

    id: str = Field(min_length=1, pattern=IDENTIFIER_PATTERN)
    tasks: TaskReferences
    rubrics: RubricReferences | None = None

    _root: Path = PrivateAttr()

    @property
    def root(self) -> Path:
        return self._root

    @property
    def task_root(self) -> Path:
        return self._root / self.tasks.root

    @property
    def artifact_rubric_path(self) -> Path:
        if self.rubrics is None:
            raise ValueError(f"Benchmark {self.id!r} does not define an artifact rubric")
        return self._root / self.rubrics.artifact


def load_benchmark(path: Path) -> Benchmark:
    benchmark_path = path / "benchmark.yaml" if path.is_dir() else path
    benchmark_root = benchmark_path.resolve().parent
    document = yaml.safe_load(benchmark_path.read_text(encoding="utf-8"))
    if isinstance(document, dict) and "evaluator" in document:
        document.pop("evaluator")
        warnings.warn(
            f"{benchmark_path}: dataset evaluator is ignored; configure evaluation.evaluator "
            "in the execution YAML",
            DeprecationWarning,
            stacklevel=2,
        )
    benchmark = Benchmark.model_validate(document)
    benchmark._root = benchmark_root
    return benchmark


def validate_benchmark_tasks(path: Path) -> tuple[Benchmark, list[Task]]:
    from blender_universe.contracts.tasks import load_task

    benchmark = load_benchmark(path)
    if benchmark.rubrics is not None and not benchmark.artifact_rubric_path.is_file():
        raise FileNotFoundError(
            f"Benchmark artifact rubric file is unavailable: {benchmark.artifact_rubric_path}"
        )
    if not benchmark.task_root.is_dir():
        raise ValueError(f"Benchmark Task root is not a directory: {benchmark.task_root}")

    task_directories = sorted(item for item in benchmark.task_root.iterdir() if item.is_dir())
    if not task_directories:
        raise ValueError(f"Benchmark contains no active Tasks: {benchmark.task_root}")
    tasks = [load_task(task_directory) for task_directory in task_directories]
    id_counts = Counter(task.id for task in tasks)
    duplicate_ids = sorted(task_id for task_id, count in id_counts.items() if count > 1)
    if duplicate_ids:
        raise ValueError(f"Benchmark contains duplicate Task IDs: {duplicate_ids}")
    return benchmark, tasks
