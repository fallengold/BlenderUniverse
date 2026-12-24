from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from blender_universe.contracts.benchmarks import (
    validate_benchmark_tasks,
)
from blender_universe.contracts.tasks import load_task
from blender_universe.evaluators import Submission
from blender_universe.evaluators.agent import AgentRubricEvaluator
from blender_universe.evaluators.agent.rubric import (
    load_rubric_spec,
    try_load_rubric_spec,
)

_TASK_MD = "Relight the train station for a rainy night.\n"


def _private_task_payload(
    task_id: str = "edit-D01", *, with_resource: bool = True
) -> dict[str, Any]:
    resources = (
        [
            {
                "path": "resources/scene.blend",
                "kind": "asset",
                "role": "initial_scene",
                "description": "Initial Blender scene",
                "source": "internal",
                "license": "internal",
            }
        ]
        if with_resource
        else []
    )
    return {
        "id": task_id,
        "title": "Rainy Train Station",
        "subject": "train-station",
        "scale": "large_environment",
        "difficulty": 4,
        "capabilities": {"primary": ["lighting", "simulation"], "secondary": ["animation"]},
        "resources": resources,
        "rules": [{"id": "r1", "statement": "Preserve the existing station geometry."}],
    }


def _write_harbor_task(
    root: Path,
    *,
    task_id: str = "edit-D01",
    with_inputs: bool = True,
    with_public_context: bool = True,
    with_private_dataset: bool = True,
    with_resource: bool = True,
    oci_only: bool = False,
) -> Path:
    task_dir = root / task_id
    (task_dir / "environment").mkdir(parents=True)
    (task_dir / "tests").mkdir(parents=True)

    env_img = (
        'docker_image = "registry.example/example-org/bu-task-edit-d01-data@sha256:deadbeef"\n'
        if oci_only
        else ""
    )
    ver_img = (
        'docker_image = "registry.example/example-org/bu-task-edit-d01-verifier@sha256:cafebabe"\n'
        if oci_only
        else ""
    )
    (task_dir / "task.toml").write_text(
        f"""schema_version = "1.4"
artifacts = ["/workspace/output", "/workspace/work"]

[metadata]
source_task_id = "{task_id}"
source_revision = "bc0799c83ef796b8ad645ac5989472c95fe35593"
pipeline_revision = "8e22f652082b4d0f10bcb4bf0accaabfce712a4e"
score_protocol = "bu-artifact-strict-pass-v1"
budget_profile = "engineering-pilot-4h-4h"

[environment]
{env_img}cpus = 8
workdir = "/workspace"

[verifier]
environment_mode = "separate"

[verifier.environment]
{ver_img}cpus = 8
workdir = "/workspace"
""",
        encoding="utf-8",
    )
    payload = _private_task_payload(task_id, with_resource=with_resource)

    if with_inputs and not oci_only:
        inputs = task_dir / "environment/inputs"
        inputs.mkdir()
        (inputs / "task.md").write_text(_TASK_MD, encoding="utf-8")
        if with_resource:
            blend = inputs / "resources/scene.blend"
            blend.parent.mkdir(parents=True)
            blend.write_bytes(b"BLENDER-fixture")
        if with_public_context:
            public = {
                "id": task_id,
                "instructions": _TASK_MD.strip(),
                "resources": payload["resources"],
            }
            (inputs / "public-context.json").write_text(json.dumps(public), encoding="utf-8")

    if with_private_dataset and not oci_only:
        priv_task = task_dir / "tests/dataset/tasks" / task_id
        priv_task.mkdir(parents=True)
        (priv_task / "task.json").write_text(json.dumps(payload), encoding="utf-8")
        (priv_task / "task.md").write_text(_TASK_MD, encoding="utf-8")
        if with_resource:
            blend = priv_task / "resources/scene.blend"
            blend.parent.mkdir(parents=True)
            blend.write_bytes(b"BLENDER-fixture")
        (task_dir / "tests/test.sh").write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")

    return task_dir


def test_load_harbor_full_source_stage_from_dir_and_file(tmp_path: Path) -> None:
    task_dir = _write_harbor_task(tmp_path)
    from_dir = load_task(task_dir)
    from_file = load_task(task_dir / "task.toml")
    assert from_dir.id == from_file.id == "edit-D01"
    assert not hasattr(from_dir, 'capabilities')
    assert not hasattr(from_dir, 'rules')
    spec = load_rubric_spec(from_dir)
    assert len(spec.rules) == 1
    assert from_dir.source_path == (task_dir / "task.toml").resolve()
    assert from_dir.instruction_path == (task_dir / "environment/inputs/task.md").resolve()
    assert from_dir.resource_root == (task_dir / "environment/inputs").resolve()


def test_load_harbor_rejects_missing_public_inputs(tmp_path: Path) -> None:
    task_dir = _write_harbor_task(tmp_path, with_inputs=False)
    with pytest.raises(ValueError, match="missing public environment/inputs"):
        load_task(task_dir)


def test_load_harbor_public_only_returns_minimal_task(tmp_path: Path) -> None:
    task_dir = _write_harbor_task(tmp_path, with_private_dataset=False)
    task = load_task(task_dir)
    assert task.id == "edit-D01"
    assert task.instructions == _TASK_MD.strip()
    assert len(task.resources) == 1
    assert try_load_rubric_spec(task) is None
    assert set(task.model_dump()) == {"id", "resources"}


def test_load_minimal_legacy_task_without_rubric_fields(tmp_path: Path) -> None:
    task_dir = tmp_path / "min-001"
    task_dir.mkdir()
    (task_dir / "task.json").write_text(json.dumps({"id": "min-001"}), encoding="utf-8")
    (task_dir / "task.md").write_text("Build a mug.\n", encoding="utf-8")
    task = load_task(task_dir)
    assert task.id == "min-001"
    assert task.resources == []
    assert try_load_rubric_spec(task) is None
    assert not hasattr(task, 'title')


def test_agent_rubric_evaluator_requires_capabilities_and_rules(tmp_path: Path) -> None:
    rubric_file = tmp_path / "artifact.rubric.yaml"
    rubric_file.write_text(
        "dimensions:\n  task_fulfillment:\n    statement: Complete the task.\n",
        encoding="utf-8",
    )
    context = SimpleNamespace(
        runtime=SimpleNamespace(workflow=SimpleNamespace()),
        benchmark=SimpleNamespace(artifact_rubric_path=rubric_file),
        config_dir=None,
    )
    evaluator = AgentRubricEvaluator(
        context=context,  # type: ignore[arg-type]
        system_prompt={"text": "Evaluate."},
        toolsets=["terminal", "file"],
        max_turns=1,
        timeout_seconds=60,
    )

    no_caps_dir = _write_harbor_task(tmp_path / "a", with_private_dataset=False)
    no_caps = load_task(no_caps_dir)
    with pytest.raises(ValueError, match="does not define rubric capabilities and rules"):
        evaluator.evaluate(no_caps, Submission(tmp_path / "out.blend"), tmp_path / "eval")

    no_rules_dir = tmp_path / "b/no-rules"
    no_rules_dir.mkdir(parents=True)
    (no_rules_dir / "task.json").write_text(
        json.dumps(
            {"id": "no-rules", "capabilities": {"primary": ["task_fulfillment"], "secondary": []}}
        ),
        encoding="utf-8",
    )
    (no_rules_dir / "task.md").write_text("Build a mug.\n", encoding="utf-8")
    no_rules = load_task(no_rules_dir)
    with pytest.raises(ValueError):
        evaluator.evaluate(no_rules, Submission(tmp_path / "out.blend"), tmp_path / "eval")


def test_validate_benchmark_allows_capability_free_tasks_even_with_rubric(tmp_path: Path) -> None:
    bench_dir = tmp_path / "bench"
    (bench_dir / "rubrics").mkdir(parents=True)
    (bench_dir / "rubrics/artifact.yaml").write_text(
        "dimensions:\n  task_fulfillment:\n    statement: Done\n", encoding="utf-8"
    )
    (bench_dir / "rubrics/process.yaml").write_text(
        "dimensions:\n  clean:\n    name: clean\n    statement: Clean\n", encoding="utf-8"
    )
    (bench_dir / "benchmark.yaml").write_text(
        "id: mixed\nrubrics:\n  artifact: rubrics/artifact.yaml\n"
        "  process: rubrics/process.yaml\ntasks:\n  root: tasks\n",
        encoding="utf-8",
    )
    _write_harbor_task(bench_dir / "tasks", with_private_dataset=False)
    _, tasks = validate_benchmark_tasks(bench_dir / "benchmark.yaml")
    assert [t.id for t in tasks] == ["edit-D01"]


def test_load_harbor_oci_only_reports_clear_error(tmp_path: Path) -> None:
    task_dir = _write_harbor_task(tmp_path, oci_only=True)
    with pytest.raises(ValueError, match="OCI-only"):
        load_task(task_dir)


def test_load_harbor_rejects_dual_manifest_for_dir_and_file(tmp_path: Path) -> None:
    task_dir = _write_harbor_task(tmp_path)
    (task_dir / "task.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="both task.toml and task.json"):
        load_task(task_dir)
    with pytest.raises(ValueError, match="both task.toml and task.json"):
        load_task(task_dir / "task.toml")


def test_load_harbor_rejects_wrong_schema_version_and_resource_drift(tmp_path: Path) -> None:
    bad_ver = _write_harbor_task(tmp_path / "ver")
    toml_path = bad_ver / "task.toml"
    toml_path.write_text(
        toml_path.read_text(encoding="utf-8").replace("1.4", "2.0", 1),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Unsupported Harbor schema_version"):
        load_task(bad_ver)

    bad_res = _write_harbor_task(tmp_path / "res")
    pub_path = bad_res / "environment/inputs/public-context.json"
    pub = json.loads(pub_path.read_text(encoding="utf-8"))
    pub["resources"] = []
    pub_path.write_text(json.dumps(pub), encoding="utf-8")
    with pytest.raises(ValueError, match="resources differ from private task.json"):
        load_task(bad_res)


def test_load_harbor_rejects_id_mismatch_and_drift_and_missing(tmp_path: Path) -> None:
    mismatch_dir = _write_harbor_task(tmp_path / "id-mismatch")
    priv = mismatch_dir / "tests/dataset/tasks/edit-D01/task.json"
    data = json.loads(priv.read_text(encoding="utf-8"))
    data["id"] = "other-id"
    priv.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="differs from private task.json"):
        load_task(mismatch_dir)

    drift_dir = _write_harbor_task(tmp_path / "prompt-drift")
    (drift_dir / "environment/inputs/task.md").write_text("Tampered.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="differs from frozen public-context.json"):
        load_task(drift_dir)

    missing_dir = _write_harbor_task(tmp_path / "missing-resource")
    (missing_dir / "environment/inputs/resources/scene.blend").unlink()
    with pytest.raises(ValueError, match="Task resource does not exist"):
        load_task(missing_dir)


def _write_minimal_runtime_config(tmp_path: Path, benchmark_path: Path) -> tuple[Path, Path]:
    prompt = tmp_path / "producer.md"
    prompt.write_text("You are a producer.\n", encoding="utf-8")
    cfg_path = tmp_path / "runtime.yaml"
    cfg_path.write_text(
        f"""schema_version: 2
benchmark: {benchmark_path}
runtime:
  uv: uv
  python: python3
  run_root: {tmp_path / "runs"}
model:
  id: test-model
  base_url: https://model.example/v1
  api_key_env: MODEL_API_KEY
  api_mode: chat_completions
  context_length: 128000
  reasoning_effort: high
  reasoning_summary: "off"
hermes:
  retry:
    attempts: 1
    base_delay_seconds: 1
    max_delay_seconds: 1
blender:
  project_dir: {tmp_path}
  executable: /usr/bin/true
  display_size: [1280, 800]
  render_policy: any
workflow:
  producer:
    system_prompt:
      path: {prompt}
    skills: []
    toolsets: [terminal]
    initial:
      max_turns: 4
      timeout_seconds: 60
    repair:
      max_turns: 2
      timeout_seconds: 60
""",
        encoding="utf-8",
    )
    return cfg_path, prompt


def test_allocate_run_workspace_stages_harbor_without_tests(tmp_path: Path) -> None:
    from blender_universe.contracts.benchmarks import load_benchmark
    from blender_universe.contracts.models import load_runtime_config
    from blender_universe.workspace import allocate_run_workspace

    bench_dir = tmp_path / "benchmark"
    bench_dir.mkdir()
    task_dir = _write_harbor_task(bench_dir / "tasks")
    (bench_dir / "benchmark.yaml").write_text(
        "id: harbor-test\ntasks:\n  root: tasks\n", encoding="utf-8"
    )
    cfg_path, _ = _write_minimal_runtime_config(tmp_path, bench_dir / "benchmark.yaml")

    ws = allocate_run_workspace(
        run_root=tmp_path / "runs",
        task_path=task_dir,
        task=load_task(task_dir),
        benchmark=load_benchmark(bench_dir / "benchmark.yaml"),
        runtime=load_runtime_config(cfg_path),
        integration_root=tmp_path,
    )

    assert (ws.root / "input/task/task.md").read_text(encoding="utf-8") == _TASK_MD
    assert (ws.root / "input/task/resources/scene.blend").read_bytes() == b"BLENDER-fixture"
    assert not (ws.root / "input/task/tests").exists()
    assert not (ws.root / "input/tests").exists()
    staged_meta = json.loads(ws.task_json.read_text(encoding="utf-8"))
    assert staged_meta["id"] == "edit-D01"
    assert ws.task_json != ws.root / "input/task/task.json"
    assert not (ws.root / "input/task/task.json").exists()


def test_load_task_rejects_unknown_extra_keys(tmp_path: Path) -> None:
    task_dir = tmp_path / "extra"
    task_dir.mkdir()
    (task_dir / "task.json").write_text(
        json.dumps({"id": "extra", "unexpected_field": 123}), encoding="utf-8"
    )
    (task_dir / "task.md").write_text("Build a cube.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Extra inputs are not permitted"):
        load_task(task_dir)


def test_readonly_dataset_staging_and_artifact_workspace(tmp_path: Path) -> None:
    import stat

    from blender_universe.contracts.benchmarks import load_benchmark
    from blender_universe.contracts.models import load_runtime_config
    from blender_universe.evaluators import EvaluationContext
    from blender_universe.evaluators.agent.workspace import prepare_artifact_workspace
    from blender_universe.workspace import allocate_run_workspace

    bench_dir = tmp_path / "benchmark"
    bench_dir.mkdir()
    task_dir = _write_harbor_task(bench_dir / "tasks")
    rubric_dir = bench_dir / "rubrics"
    rubric_dir.mkdir()
    rubric_path = rubric_dir / "artifact.rubric.yaml"
    rubric_text = (
        "dimensions:\n"
        "  task_fulfillment:\n"
        "    statement: Judge brief.\n"
        "  lighting:\n"
        "    statement: Judge lighting.\n"
        "  simulation:\n"
        "    statement: Judge sim.\n"
        "  animation:\n"
        "    statement: Judge anim.\n"
    )
    rubric_path.write_text(rubric_text, encoding="utf-8")
    (bench_dir / "benchmark.yaml").write_text(
        "id: harbor-ro\ntasks:\n  root: tasks\n"
        "rubrics:\n  artifact: rubrics/artifact.rubric.yaml\n",
        encoding="utf-8",
    )
    eval_dir = bench_dir / "evaluation" / "edit-D01"
    (eval_dir / "resources").mkdir(parents=True)
    eval_json = eval_dir / "evaluator.json"
    eval_json.write_text(
        json.dumps({
            "reference_facts": {"initial_scene": "Preserve station geometry."},
            "checks": [],
        }),
        encoding="utf-8",
    )
    target_img = eval_dir / "resources" / "target.png"
    target_img.write_bytes(b"PNG-fixture")

    custom_rubric = tmp_path / "custom.rubric.yaml"
    custom_rubric.write_text(
        rubric_text + "  extra_dim:\n    statement: Extra.\n", encoding="utf-8",
    )

    # Mark dataset files (0o444) and directories (0o555) read-only to simulate
    # :ro mounts or CAS hardlink pools (including shutil.copytree dir copystat).
    ro_files = (
        task_dir / "environment/inputs/task.md",
        task_dir / "environment/inputs/resources/scene.blend",
        rubric_path,
        eval_json,
        target_img,
        custom_rubric,
    )
    ro_dirs = (
        task_dir / "environment/inputs/resources",
        eval_dir / "resources",
        eval_dir,
    )
    cfg_path, prompt = _write_minimal_runtime_config(tmp_path, bench_dir / "benchmark.yaml")
    for path in ro_files:
        path.chmod(0o444)
    for directory in ro_dirs:
        directory.chmod(0o555)
    try:
        bm = load_benchmark(bench_dir / "benchmark.yaml")
        rt = load_runtime_config(cfg_path)
        task = load_task(task_dir)
        ws = allocate_run_workspace(
            run_root=tmp_path / "runs",
            task_path=task_dir,
            task=task,
            benchmark=bm,
            runtime=rt,
            integration_root=tmp_path,
        )
        assert ws.prompt_path.stat().st_mode & stat.S_IWUSR
        assert (ws.root / "input/task/resources").stat().st_mode & stat.S_IWUSR
        assert (ws.root / "input/task/resources/scene.blend").stat().st_mode & stat.S_IWUSR
        assert ws.metadata_root is not None
        staged_rubric = ws.metadata_root / "benchmark/rubrics/artifact.rubric.yaml"
        assert staged_rubric.stat().st_mode & stat.S_IWUSR

        sub_blend = tmp_path / "delivery" / "output" / "submission.blend"
        sub_blend.parent.mkdir(parents=True)
        sub_blend.write_bytes(b"BLENDER-sub")
        art_ws, _ = prepare_artifact_workspace(
            ws, sub_blend, bench_dir, delivery_root=tmp_path / "delivery",
        )
        eval_out_path = art_ws.root / "input/evaluation/evaluator.json"
        staged_eval = json.loads(eval_out_path.read_text(encoding="utf-8"))
        assert staged_eval["reference_facts"] == {"initial_scene": "Preserve station geometry."}
        assert (art_ws.root / "input/evaluation").stat().st_mode & stat.S_IWUSR
        assert (art_ws.root / "input/evaluation/resources").stat().st_mode & stat.S_IWUSR
        assert eval_out_path.stat().st_mode & stat.S_IWUSR
        assert (art_ws.root / "input/evaluation/resources/target.png").stat().st_mode & stat.S_IWUSR

        # Verify AgentRubricEvaluator._prepare_workspace can override with a read-only rubric.
        ctx = EvaluationContext(benchmark=bm, runtime=rt, integration_root=tmp_path)
        evaluator = AgentRubricEvaluator(
            context=ctx,
            rubric_path=custom_rubric,
            system_prompt={"path": str(prompt)},
            timeout_seconds=60,
            toolsets=[],
            skills=[],
            max_turns=2,
        )
        ev_ws, _, _, err = evaluator._prepare_workspace(
            rt, evaluator.stage, task, Submission(blend_path=sub_blend), tmp_path / "eval_out",
        )
        assert err is None
        assert ev_ws.metadata_root is not None
        frozen_rubric = ev_ws.metadata_root / "benchmark/rubrics/artifact.rubric.yaml"
        assert frozen_rubric.stat().st_mode & stat.S_IWUSR
        assert "extra_dim" in frozen_rubric.read_text(encoding="utf-8")
    finally:
        for directory in reversed(ro_dirs):
            directory.chmod(0o755)
        for path in ro_files:
            path.chmod(0o644)
