from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from blender_universe.batch import BatchRunner, read_task_manifest
from blender_universe.contracts.tasks import Task, load_task
from blender_universe.workflows.rollout import TaskResult


class FakeController:
    def __init__(self, run_root: Path) -> None:
        self.runtime = SimpleNamespace(runtime=SimpleNamespace(run_root=run_root))
        self.preflight_tasks: list[tuple[Path, Task]] = []
        self.started: list[str] = []
        self._active = 0
        self.max_active = 0
        self._lock = threading.Lock()

    def preflight(self, tasks: list[tuple[Path, Task]]) -> None:
        self.preflight_tasks = tasks

    def run_task(self, task_path: Path, task: Task) -> TaskResult:
        with self._lock:
            self.started.append(task.id)
            self._active += 1
            self.max_active = max(self.max_active, self._active)
        time.sleep(0.03)
        with self._lock:
            self._active -= 1
        return TaskResult(task.id, task_path / "run", "complete", "accepted")


def _tasks(run_spec_path: Path, count: int) -> list[tuple[Path, Task]]:
    source = load_task(run_spec_path)
    return [
        (run_spec_path.parent / f"task-{index}", source.model_copy(update={"id": f"task-{index}"}))
        for index in range(count)
    ]


def _write_run_state(run_root: Path, task_id: str, run_id: str, status: str) -> Path:
    workspace = run_root / task_id / run_id
    state_path = workspace / "orchestration/run.json"
    state_path.parent.mkdir(parents=True)
    state_path.write_text(json.dumps({"status": status}), encoding="utf-8")
    return workspace


def test_batch_runner_limits_parallelism(
    run_spec_path: Path, tmp_path: Path
) -> None:
    controller = FakeController(tmp_path / "runs")
    progress: list[TaskResult] = []

    results = BatchRunner(controller, jobs=2, progress=progress.append).run(
        _tasks(run_spec_path, 5), resume=False
    )

    assert controller.max_active == 2
    assert len(controller.preflight_tasks) == 5
    assert [result.task_id for result in results] == [f"task-{index}" for index in range(5)]
    assert len(progress) == 5


def test_resume_batch_runs_only_missing_failed_and_cancelled(
    run_spec_path: Path, tmp_path: Path
) -> None:
    run_root = tmp_path / "runs"
    tasks = _tasks(run_spec_path, 5)
    complete = _write_run_state(run_root, "task-0", "20260101T000000000000Z", "complete")
    running = _write_run_state(run_root, "task-1", "20260101T000000000000Z", "running")
    _write_run_state(run_root, "task-2", "20260101T000000000000Z", "failed")
    _write_run_state(run_root, "task-3", "20260101T000000000000Z", "cancelled")
    controller = FakeController(run_root)

    results = BatchRunner(controller, jobs=3).run(tasks, resume=True)

    assert set(controller.started) == {"task-2", "task-3", "task-4"}
    assert [task.id for _path, task in controller.preflight_tasks] == [
        "task-2",
        "task-3",
        "task-4",
    ]
    assert results[0] == TaskResult(
        "task-0", complete, "skipped", "latest_run_complete"
    )
    assert results[1] == TaskResult(
        "task-1", running, "skipped", "latest_run_running"
    )
    assert all(result.status == "complete" for result in results[2:])


def test_resume_batch_retries_latest_workspace_without_state(
    run_spec_path: Path, tmp_path: Path
) -> None:
    run_root = tmp_path / "runs"
    _write_run_state(run_root, "task-0", "20260101T000000000000Z", "complete")
    (run_root / "task-0/20260102T000000000000Z").mkdir(parents=True)
    controller = FakeController(run_root)

    results = BatchRunner(controller, jobs=1).run(_tasks(run_spec_path, 1), resume=True)

    assert controller.started == ["task-0"]
    assert results[0].status == "complete"


def test_task_manifest_resolves_relative_paths_and_comments(tmp_path: Path) -> None:
    task_a = tmp_path / "tasks/a"
    task_b = tmp_path / "tasks/b"
    task_a.mkdir(parents=True)
    task_b.mkdir()
    manifest = tmp_path / "batch.tasks"
    manifest.write_text("# first shard\ntasks/a\n\ntasks/b\n", encoding="utf-8")

    assert read_task_manifest(manifest) == [task_a.resolve(), task_b.resolve()]


def test_batch_runner_rejects_duplicate_task_ids(
    run_spec_path: Path, tmp_path: Path
) -> None:
    task = load_task(run_spec_path)
    controller = FakeController(tmp_path / "runs")

    with pytest.raises(ValueError, match="duplicate Task IDs"):
        BatchRunner(controller, jobs=2).run(
            [(run_spec_path, task), (run_spec_path, task)], resume=False
        )

    assert controller.preflight_tasks == []
