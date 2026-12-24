from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from blender_universe.workspace import _sanitize_repository_url, benchmark_source_metadata


def test_benchmark_source_metadata_records_requested_and_resolved_revision(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "benchmark-repository"
    benchmark = repository / "dynamic-scene-v1"
    benchmark.mkdir(parents=True)
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(repository), "config", "user.email", "test@example.com"],
        check=True,
    )
    subprocess.run(["git", "-C", str(repository), "config", "user.name", "Test User"], check=True)
    (benchmark / "benchmark.yaml").write_text("id: test\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repository), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-m", "initial"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "remote",
            "add",
            "origin",
            "https://huggingface.co/datasets/example/tasks",
        ],
        check=True,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "config",
            "pipeline.requestedRevision",
            "dynamic-scene-v1.1.0",
        ],
        check=True,
    )
    commit = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    assert benchmark_source_metadata(benchmark) == {
        "repository": "https://huggingface.co/datasets/example/tasks",
        "commit": commit,
        "revision": "dynamic-scene-v1.1.0",
    }


def test_benchmark_source_metadata_is_optional_for_non_git_fixture(tmp_path: Path) -> None:
    assert benchmark_source_metadata(tmp_path) is None


def test_external_benchmark_repository_requires_requested_revision(tmp_path: Path) -> None:
    repository = tmp_path / "benchmark-repository"
    repository.mkdir()
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "remote",
            "add",
            "origin",
            "https://huggingface.co/datasets/example/tasks",
        ],
        check=True,
    )

    with pytest.raises(ValueError, match="lacks requested revision metadata"):
        benchmark_source_metadata(repository)


def test_benchmark_source_metadata_rejects_managed_dirty_checkout(tmp_path: Path) -> None:
    repository = tmp_path / "benchmark-repository"
    repository.mkdir()
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "remote",
            "add",
            "origin",
            "https://huggingface.co/datasets/example/tasks",
        ],
        check=True,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "config",
            "pipeline.requestedRevision",
            "main",
        ],
        check=True,
    )
    (repository / "untracked-task.json").write_text("{}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="has local changes"):
        benchmark_source_metadata(repository)


def test_benchmark_source_metadata_removes_http_credentials() -> None:
    assert _sanitize_repository_url(
        "https://user:secret@huggingface.co/datasets/example/tasks"
    ) == ("https://huggingface.co/datasets/example/tasks")
    assert _sanitize_repository_url("git@hf.co:datasets/example/tasks") == (
        "git@hf.co:datasets/example/tasks"
    )


def test_role_inputs_separate_private_records(
    runtime_config_path: Path, run_spec_path: Path,
) -> None:
    import yaml
    from conftest import INTEGRATION_ROOT

    from blender_universe.contracts.benchmarks import load_benchmark
    from blender_universe.contracts.models import load_runtime_config
    from blender_universe.contracts.tasks import load_task
    from blender_universe.workflows.prompts import critique_prompt, producer_initial_prompt
    from blender_universe.workspace import allocate_run_workspace

    config = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    runtime_config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    workspace = allocate_run_workspace(
        run_root=runtime.runtime.run_root, task_path=run_spec_path, task=task,
        benchmark=load_benchmark(runtime.benchmark), runtime=runtime,
        integration_root=INTEGRATION_ROOT,
    )
    assert workspace.task_json.read_bytes() == run_spec_path.read_bytes()
    assert (workspace.root / "input/task/reference.txt").read_text() == "reference\n"
    assert not (workspace.root / "input/task/task.json").exists()
    assert not (workspace.root / "input/runtime-config.yaml").exists()
    assert "# Task Rules" not in producer_initial_prompt(workspace)
    assert "# Task Rules" not in critique_prompt(workspace, 1)
    assert workspace.metadata_root is not None
    assert (workspace.metadata_root / "benchmark/rubrics/artifact.rubric.yaml").is_file()


def test_artifact_workspace_copies_delivery_and_private_evaluation(
    tmp_path: Path,
) -> None:
    import json

    from blender_universe.contracts.tasks import load_task
    from blender_universe.evaluators.agent.workspace import prepare_artifact_workspace
    from blender_universe.workspace import RunWorkspace

    task = load_task(Path(__file__).parent / "fixtures/benchmark/tasks/test-task")
    root = tmp_path / "producer"
    for relative in ("input/task/resources", "output/assets", "work"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "input/task/task.md").write_text("User task")
    (root / "input/task/resources/reference.png").write_bytes(b"reference")
    submission = root / "output/submission.blend"
    submission.write_bytes(b"scene")
    (root / "output/assets/texture.png").write_bytes(b"texture")
    (root / "work/mesh.dat").write_bytes(b"mesh")
    source = tmp_path / "benchmark/evaluation" / task.id / "evaluator.json"
    source.parent.mkdir(parents=True)
    hidden_target = source.parent / "resources/targets/held-out.png"
    hidden_target.parent.mkdir(parents=True)
    hidden_target.write_bytes(b"private target")
    other_task = source.parent.parent / "another-task"
    other_task.mkdir()
    (other_task / "evaluator.json").write_text("{}")
    facts = {"ref-01": "Three supports surround the opening; the back is unseen."}
    source.write_text(json.dumps({"reference_facts": facts}))
    workspace = RunWorkspace(
        root, task, tmp_path / "control/task.json", root / "input/task/task.md", {},
    )
    evaluation, copied = prepare_artifact_workspace(workspace, submission, tmp_path / "benchmark")
    assert copied.read_bytes() == b"scene"
    copied.write_bytes(b"inspection")
    assert submission.read_bytes() == b"scene"
    assert (evaluation.root / "output/assets/texture.png").read_bytes() == b"texture"
    assert (evaluation.root / "work/mesh.dat").read_bytes() == b"mesh"
    private = json.loads((evaluation.root / "input/evaluation/evaluator.json").read_text())
    assert (
        evaluation.root / "input/evaluation/resources/targets/held-out.png"
    ).read_bytes() == b"private target"
    assert not (evaluation.root / "input/evaluation/another-task").exists()
    assert not list((root / "input/task").rglob("held-out.png"))
    assert not list((evaluation.root / "input/task").rglob("held-out.png"))
    assert private["reference_facts"] == facts
    assert not (evaluation.root / "input/task/task.json").exists()
    assert evaluation.trajectory_path("artifact_evaluation") == workspace.trajectory_path(
        "artifact_evaluation"
    )
