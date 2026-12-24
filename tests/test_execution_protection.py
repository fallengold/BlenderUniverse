from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import httpx
import psutil
import pytest
import yaml

from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.providers import blender_environment as provider
from blender_universe.runners.hermes import HermesRunner
from blender_universe.workflows.rollout import RolloutController

BUSY = (
    "cannot call get_scene_info while animation render job render-1 is active; "
    "use render_animation status or cancel"
)


class AliveProcess:
    def __init__(self, returncode: int | None = None) -> None:
        self.returncode = returncode

    def poll(self) -> int | None:
        return self.returncode


@pytest.fixture
def environment(runtime_config_path: Path, tmp_path: Path) -> provider.BlenderEnvironment:
    runtime = load_runtime_config(runtime_config_path)
    result = provider.BlenderEnvironment(runtime=runtime, workspace=tmp_path, environment_id="env")
    result._process = AliveProcess()  # type: ignore[assignment]
    result._connection = {"service_url": "http://harness.test"}
    return result


def transport(monkeypatch: pytest.MonkeyPatch, handler) -> None:
    client = httpx.Client
    monkeypatch.setattr(
        provider.httpx,
        "Client",
        lambda **kwargs: client(**kwargs, transport=httpx.MockTransport(handler)),
    )


def test_render_finishes_before_submission_is_captured(environment, monkeypatch):
    calls = []
    sleeps = []

    def respond(request):
        calls.append(request)
        assert not (environment._workspace / "trace/submission.json").exists()
        if len(calls) < 3:
            return httpx.Response(409, json={"error": BUSY})
        return httpx.Response(200, json={"scene_revision": 7})

    transport(monkeypatch, respond)
    monkeypatch.setattr(provider.time, "sleep", sleeps.append)
    assert environment.capture_submission() == {"scene_revision": 7}
    assert len(calls) == 3 and sleeps == [1.0, 1.0]
    assert json.loads((environment._workspace / "trace/submission.json").read_text()) == {
        "scene_revision": 7,
    }


def test_submission_observation_allows_five_minutes(environment, monkeypatch):
    client = httpx.Client
    settings = []

    def observation_client(**kwargs):
        settings.append(kwargs)
        return client(
            **kwargs,
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})),
        )

    monkeypatch.setattr(provider.httpx, "Client", observation_client)
    assert environment.capture_submission() == {}
    assert settings == [{"trust_env": False, "timeout": 300}]


@pytest.mark.parametrize("status,error", [(409, "another conflict"), (500, BUSY), (409, None)])
def test_only_the_specific_animation_conflict_is_retried(environment, monkeypatch, status, error):
    calls = []
    transport(
        monkeypatch,
        lambda request: (
            calls.append(request)
            or httpx.Response(
                status,
                json={"error": error},
            )
        ),
    )
    with pytest.raises(httpx.HTTPStatusError):
        environment.capture_submission()
    assert len(calls) == 1


def test_render_wait_has_a_bounded_deadline(environment, monkeypatch):
    stage = environment._runtime.workflow.producer
    stage.initial.timeout_seconds = 2
    stage.repair.timeout_seconds = 3
    clock = [0.0]
    monkeypatch.setattr(provider.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        provider.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds)
    )
    transport(monkeypatch, lambda request: httpx.Response(409, json={"error": BUSY}))
    with pytest.raises(TimeoutError, match="Submission capture timed out"):
        environment.capture_submission()
    assert clock[0] == 3.0
    assert not (environment._workspace / "trace/submission.json").exists()


def test_cancellation_during_render_wait_does_not_capture_submission(environment, monkeypatch):
    event = Event()
    environment._cancellation_event = event
    calls = []

    def respond(request):
        calls.append(request)
        event.set()
        return httpx.Response(409, json={"error": BUSY})

    transport(monkeypatch, respond)
    monkeypatch.setattr(provider.time, "sleep", lambda seconds: None)
    with pytest.raises(KeyboardInterrupt):
        environment.capture_submission()
    assert len(calls) == 1
    assert not (environment._workspace / "trace/submission.json").exists()


@pytest.mark.parametrize("code", [0, -11])
def test_unexpected_harness_exit_is_a_local_environment_failure(environment, code):
    environment._process = AliveProcess(code)  # type: ignore[assignment]
    with pytest.raises(RuntimeError, match=f"exit status {code}") as error:
        environment.check_alive()
    assert type(error.value).__name__ == "BlenderEnvironmentFailed"


def test_audit_reader_waits_for_complete_lines_and_ignores_other_environments(environment):
    audit = environment._workspace / "trace/audit.jsonl"
    audit.parent.mkdir()
    unrelated = {"event": "environment.failed", "environment_id": "other", "error": "ignore me"}
    own = {"event": "environment.failed", "environment_id": "env", "error": "renderer stopped"}
    audit.write_text(json.dumps(unrelated) + "\n" + json.dumps(own))
    environment.check_alive()
    with audit.open("a") as stream:
        stream.write("\n")
    with pytest.raises(RuntimeError, match="renderer stopped"):
        environment.check_alive()


def test_primary_environment_failure_is_retained(environment):
    audit = environment._workspace / "trace/audit.jsonl"
    audit.parent.mkdir()
    events = [
        {"event": "environment.failed", "error": "secondary failure"},
        {"event": "environment.failed", "error": "original crash", "primary_failure": True},
        {"event": "environment.failed", "error": "later secondary failure"},
    ]
    audit.write_text("".join(json.dumps(event) + "\n" for event in events))
    with pytest.raises(RuntimeError, match="original crash") as error:
        environment.check_alive()
    assert "audit.jsonl" in str(error.value)
    assert "driver-console.log" in str(error.value)


def test_original_harness_failure_takes_precedence_over_http_disconnect(environment, monkeypatch):
    def disconnected(request):
        environment._process = AliveProcess(-11)  # type: ignore[assignment]
        raise httpx.ConnectError("secondary disconnect", request=request)

    transport(monkeypatch, disconnected)
    with pytest.raises(RuntimeError, match="exit status -11"):
        environment.capture_submission()


@pytest.mark.parametrize("action", ["save", "load"])
def test_submission_script_failure_is_not_hidden_by_http_success(environment, monkeypatch, action):
    document_path = environment._workspace / "submission.blend"
    document_path.write_bytes(b"saved scene")
    transport(
        monkeypatch,
        lambda request: httpx.Response(
            200, json={"executed": False, "stderr": "Blender operator failed"}
        ),
    )
    with pytest.raises(RuntimeError, match=f"submission {action} failed"):
        getattr(environment, f"{action}_submission")(document_path)
    receipt = json.loads(
        (environment._workspace / f"trace/submission-{action}.json").read_text()
    )
    assert receipt["response"]["executed"] is False


def test_save_requires_a_nonempty_file_even_when_script_reports_success(environment, monkeypatch):
    transport(monkeypatch, lambda request: httpx.Response(200, json={"executed": True}))
    with pytest.raises(RuntimeError, match="did not save a nonempty submission"):
        environment.save_submission(environment._workspace / "submission.blend")


def test_crash_during_harness_shutdown_remains_an_environment_failure(environment):
    class CrashedProcess(AliveProcess):
        def wait(self, timeout):
            self.returncode = -11
            return self.returncode

    environment._process = CrashedProcess()  # type: ignore[assignment]
    with pytest.raises(provider.BlenderEnvironmentFailed, match="exit status -11"):
        environment._wait_stopped()


def test_save_preserves_resource_paths_already_restored_by_harness(environment, monkeypatch):
    workspace = environment._workspace
    asset = workspace / "texture.png"
    asset.write_bytes(b"persistent texture")
    checkpoint = workspace / "checkpoint"
    checkpoint.mkdir()
    (checkpoint / "texture.png").symlink_to(asset)
    # Driver restoration owns checkpoint detachment; the Provider only saves.
    image = SimpleNamespace(filepath=str(asset), library=None)

    def save(filepath, **kwargs):
        Path(filepath).write_text(image.filepath, encoding="utf-8")
        return {"FINISHED"}

    bpy = SimpleNamespace(
        data=SimpleNamespace(images=[image]),
        ops=SimpleNamespace(wm=SimpleNamespace(save_as_mainfile=save)),
    )
    monkeypatch.setitem(sys.modules, "bpy", bpy)

    def execute(request):
        exec(json.loads(request.content)["code"], {})
        return httpx.Response(200, json={"executed": True})

    transport(monkeypatch, execute)
    submission = workspace / "submission.blend"
    environment.save_submission(submission)
    (checkpoint / "texture.png").unlink()
    checkpoint.rmdir()
    retained_path = Path(submission.read_text())
    assert retained_path == asset
    assert retained_path.read_bytes() == b"persistent texture"


def test_environment_failure_stops_owned_processes_without_cancelling_other_tasks(
    runtime_config_path,
    run_spec_path,
    monkeypatch,
):
    document = yaml.safe_load(runtime_config_path.read_text())
    document["workflow"].pop("critique")
    document.pop("evaluation", None)
    runtime_config_path.write_text(yaml.safe_dump(document))
    fake = Path(__file__).parent / "fakes/fake_hermes.py"
    script = f"""
import json, os, pathlib, subprocess, sys, time
root = pathlib.Path(os.environ['HERMES_HOME']).parents[1]
if root.parent.name != 'broken':
    os.execv(sys.executable, [sys.executable, {str(fake)!r}, *sys.argv[1:]])
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                         start_new_session=sys.platform != 'win32')
(root / 'active-pids').write_text(str(os.getpid()) + ',' + str(child.pid))
with (root / 'trace/audit.jsonl').open('a') as stream:
    stream.write(json.dumps({{'event':'environment.failed','error':'test renderer stopped'}})+'\\n')
time.sleep(30)
"""
    monkeypatch.setattr(
        HermesRunner, "_command_prefix", lambda self: [sys.executable, "-c", script]
    )
    runtime = load_runtime_config(runtime_config_path)
    runtime.workflow.producer.initial.timeout_seconds = 3
    controller = RolloutController(
        runtime, Path(__file__).resolve().parents[1] / "src/blender_universe"
    )
    task = load_task(run_spec_path)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            broken = pool.submit(
                controller.run_task, run_spec_path, task.model_copy(update={"id": "broken"})
            )
            healthy = pool.submit(
                controller.run_task, run_spec_path, task.model_copy(update={"id": "healthy"})
            )
            failed, complete = broken.result(), healthy.result()
        assert failed.status == "failed" and "test renderer stopped" in failed.error
        assert complete.status == "complete", complete.error
        assert not controller.cancellation_requested.is_set()
        pids = [int(pid) for pid in (failed.workspace / "active-pids").read_text().split(",")]
        assert not [
            pid
            for pid in pids
            if psutil.pid_exists(pid) and psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
        ]
    finally:
        for path in runtime.runtime.run_root.glob("broken/*/active-pids"):
            for pid in path.read_text().split(","):
                try:
                    psutil.Process(int(pid)).kill()
                except psutil.NoSuchProcess:
                    pass
