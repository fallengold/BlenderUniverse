from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from blender_universe.contracts.models import RuntimeConfig
from blender_universe.contracts.tasks import Task
from blender_universe.workflows.rollout import TaskResult

TaskInput = tuple[Path, Task]


class TaskController(Protocol):
    runtime: RuntimeConfig

    def preflight(self, tasks: list[TaskInput]) -> None: ...

    def run_task(self, task_path: Path, task: Task) -> TaskResult: ...

    def cancel(self) -> None: ...


@dataclass(frozen=True)
class LatestRun:
    status: str
    workspace: Path


def read_task_manifest(path: Path) -> list[Path]:
    root = path.resolve().parent
    tasks = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        value = raw_line.strip()
        if not value or value.startswith("#"):
            continue
        task_path = Path(value)
        resolved = task_path.resolve() if task_path.is_absolute() else (root / task_path).resolve()
        if not resolved.exists():
            raise FileNotFoundError(
                f"task manifest entry does not exist at line {line_number}: {value}"
            )
        tasks.append(resolved)
    return tasks


class BatchRunner:
    def __init__(
        self,
        controller: TaskController,
        *,
        jobs: int,
        progress: Callable[[TaskResult], None] | None = None,
    ) -> None:
        if jobs < 1:
            raise ValueError("jobs must be at least 1")
        self.controller = controller
        self.jobs = jobs
        self.progress = progress

    def run(self, tasks: list[TaskInput], *, resume: bool) -> list[TaskResult]:
        _validate_unique_task_ids(tasks)
        scheduled, skipped = self._select_tasks(tasks, resume=resume)
        if scheduled:
            self.controller.preflight(scheduled)

        indexed_results: dict[int, TaskResult] = {}
        indexes = {task.id: index for index, (_path, task) in enumerate(tasks)}
        for result in skipped:
            indexed_results[indexes[result.task_id]] = result
            self._report(result)

        if scheduled:
            executor = ThreadPoolExecutor(max_workers=min(self.jobs, len(scheduled)))
            try:
                futures = {
                    executor.submit(self.controller.run_task, task_path, task): indexes[task.id]
                    for task_path, task in scheduled
                }
                for future in as_completed(futures):
                    result = future.result()
                    indexed_results[futures[future]] = result
                    self._report(result)
            except KeyboardInterrupt:
                self.controller.cancel()
                executor.shutdown(wait=True, cancel_futures=True)
                raise
            finally:
                executor.shutdown(wait=True)

        return [indexed_results[index] for index in range(len(tasks))]

    def _select_tasks(
        self, tasks: list[TaskInput], *, resume: bool
    ) -> tuple[list[TaskInput], list[TaskResult]]:
        if not resume:
            return tasks, []

        scheduled = []
        skipped = []
        run_root = self.controller.runtime.runtime.run_root.resolve()
        for task_path, task in tasks:
            latest = _latest_run_state(run_root, task.id)
            if latest is not None and latest.status in {"complete", "running"}:
                skipped.append(
                    TaskResult(
                        task.id,
                        latest.workspace,
                        "skipped",
                        disposition=f"latest_run_{latest.status}",
                    )
                )
            else:
                scheduled.append((task_path, task))
        return scheduled, skipped

    def _report(self, result: TaskResult) -> None:
        if self.progress is not None:
            self.progress(result)


def _validate_unique_task_ids(tasks: list[TaskInput]) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for _path, task in tasks:
        if task.id in seen:
            duplicates.add(task.id)
        seen.add(task.id)
    if duplicates:
        raise ValueError(f"duplicate Task IDs in batch: {sorted(duplicates)}")


def _latest_run_state(run_root: Path, task_id: str) -> LatestRun | None:
    task_root = run_root / task_id
    if not task_root.is_dir():
        return None
    run_directories = sorted((path for path in task_root.iterdir() if path.is_dir()), reverse=True)
    if not run_directories:
        return None
    workspace = run_directories[0]
    state_path = workspace / "orchestration/run.json"
    if not state_path.is_file():
        return None
    document = json.loads(state_path.read_text(encoding="utf-8"))
    status = document.get("status")
    if not isinstance(status, str) or status not in {
        "running",
        "complete",
        "failed",
        "cancelled",
    }:
        raise ValueError(f"invalid latest Run status for {task_id}: {status!r}")
    return LatestRun(status, workspace)
