from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import psutil
import pytest
import yaml

from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.workflows.rollout import RolloutController

# Exercise the real controller, Runner subprocess wait and Driver HTTP lifecycle.
# The model process has a child in another session, as the MCP SDK does.
CHILD = """
import os, pathlib, subprocess, sys, time
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'],
                         start_new_session=True)
pathlib.Path(os.environ['HERMES_HOME'], 'active-pids').write_text(
    str(os.getpid()) + ',' + str(child.pid))
time.sleep(120)
"""

DRIVER = """
import pathlib, sys
import blender_universe
from blender_universe.batch import BatchRunner
from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.runners.hermes import HermesRunner
from blender_universe.workflows.rollout import RolloutController
runtime_path, task_path, jobs, fake, child = sys.argv[1:]
runtime = load_runtime_config(pathlib.Path(runtime_path))
task_path = pathlib.Path(task_path)
task = load_task(task_path)
root = pathlib.Path(blender_universe.__file__).parent
HermesRunner._command_prefix = lambda self: [sys.executable, fake]
controller = RolloutController(runtime, root)
complete = controller.run_task(task_path, task.model_copy(update={'id': 'completed'}))
assert complete.status == 'complete', complete.error
HermesRunner._command_prefix = lambda self: [sys.executable, '-c', child]
tasks = [(task_path, task.model_copy(update={'id': f'task-{i}'})) for i in range(6)]
BatchRunner(controller, jobs=int(jobs)).run(tasks, resume=False)
"""


def test_cancelled_controller_does_not_allocate_another_workspace(
    runtime_config_path: Path, run_spec_path: Path
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    controller = RolloutController(runtime, Path(__file__).parent)
    controller.cancel()
    with pytest.raises(KeyboardInterrupt, match="batch cancelled"):
        controller.run_task(run_spec_path, load_task(run_spec_path))
    assert not runtime.runtime.run_root.exists()


@pytest.mark.parametrize("jobs", [1, 2])
def test_one_sigint_stops_active_and_queued_tasks(
    runtime_config_path: Path, run_spec_path: Path, jobs: int
) -> None:
    run_root = runtime_config_path.parent / "runs"
    archive_root = runtime_config_path.parent / "archives"
    config = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    config["runtime"]["archive_root"] = str(archive_root)
    runtime_config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    fake = Path(__file__).parent / "fakes/fake_hermes.py"
    process = subprocess.Popen(
        [sys.executable, "-c", DRIVER, str(runtime_config_path), str(run_spec_path),
         str(jobs), str(fake), CHILD],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    descendants: list[psutil.Process] = []
    try:
        deadline = time.monotonic() + 40
        active = []
        while time.monotonic() < deadline:
            active = list(run_root.glob("task-*/**/active-pids"))
            if len(active) == jobs:
                break
            assert process.poll() is None, process.communicate()
            time.sleep(0.1)
        assert len(active) == jobs
        descendants = psutil.Process(process.pid).children(recursive=True)
        os.kill(process.pid, signal.SIGINT)
        stdout, stderr = process.communicate(timeout=15)
        assert process.returncode in {-signal.SIGINT, 130}, (stdout, stderr)
        states = [json.loads(p.read_text()) for p in run_root.glob("*/**/run.json")]
        assert sum(s["status"] == "complete" for s in states) == 1
        assert sum(s["status"] == "cancelled" for s in states) == jobs
        assert len(states) == jobs + 1  # No queued task got a workspace.
        receipts = [
            json.loads(p.read_text(encoding="utf-8"))
            for p in run_root.glob("*/**/archive.json")
        ]
        assert len(receipts) == jobs + 1
        assert all(receipt["status"] == "archived" for receipt in receipts), receipts
        assert len(list(archive_root.glob("*/*.tar"))) == jobs + 1
        _, alive = psutil.wait_procs(descendants, timeout=5)
        assert not [p for p in alive if p.status() != psutil.STATUS_ZOMBIE]
    finally:
        if process.poll() is None:
            descendants = psutil.Process(process.pid).children(recursive=True)
            process.kill()
            process.wait(timeout=5)
        for child in descendants:
            try:
                child.kill()
            except psutil.NoSuchProcess:
                pass
