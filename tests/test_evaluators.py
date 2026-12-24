from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from blender_universe.cli import main
from blender_universe.contracts.benchmarks import load_benchmark
from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.evaluators import (
    EvaluationContext,
    EvaluationResult,
    Submission,
    evaluate_submission,
    summarize_coverage,
)
from blender_universe.utils.object_factory import ObjectFactory


class Threshold:
    def __init__(self, *, value):
        self.value = value


class ExampleEvaluator:
    def __init__(self, *, context, threshold=None):
        self.context = context
        self.threshold = threshold

    def evaluate(self, task, submission, output_dir):
        return EvaluationResult(task.id, "example", "invalid_submission")

    def summarize(self, expected_task_ids, results):
        return summarize_coverage(expected_task_ids, results)


class BrokenEvaluator(ExampleEvaluator):
    def evaluate(self, task, submission, output_dir):
        raise RuntimeError("encoder unavailable")


def explicit_config(config: Path, tmp_path: Path, evaluator="ExampleEvaluator"):
    benchmark = tmp_path / "benchmark.yaml"
    benchmark.write_text(
        yaml.safe_dump({
            "id": "test-evaluator",
            "tasks": {"root": "tasks"},
        }),
        encoding="utf-8",
    )
    document = yaml.safe_load(config.read_text(encoding="utf-8"))
    document["benchmark"] = str(benchmark)
    document["evaluation"] = {"evaluator": {"_class_name": f"test_evaluators.{evaluator}"}}
    document["workflow"] = {"producer": document["workflow"]["producer"]}
    document["workflow"]["producer"]["toolsets"] = ["terminal", "file"]
    config.write_text(yaml.safe_dump(document), encoding="utf-8")
    return load_runtime_config(config)


def test_factory_constructs_configured_class(runtime_config_path, tmp_path):
    runtime = explicit_config(runtime_config_path, tmp_path)
    benchmark = load_benchmark(runtime.benchmark)
    runtime.evaluation.evaluator["threshold"] = {
        "_class_name": "test_evaluators.Threshold", "value": 0.5,
    }
    context = EvaluationContext(benchmark, runtime, tmp_path)
    evaluator = ObjectFactory().make_object_from_config({
        **runtime.evaluation.evaluator, "context": context,
    })
    assert isinstance(evaluator, ExampleEvaluator)
    assert evaluator.context is context
    assert isinstance(evaluator.threshold, Threshold)
    assert evaluator.threshold.value == 0.5
    assert isinstance(runtime.evaluation.evaluator["threshold"], dict)


def test_offline_evaluation_never_invokes_producer(
    runtime_config_path,
    run_spec_path,
    tmp_path,
    capsys,
):
    explicit_config(runtime_config_path, tmp_path)
    manifest = tmp_path / "inputs.jsonl"
    manifest.write_text(
        json.dumps({
            "task": str(run_spec_path),
            "submission": "missing.blend",
        }),
        encoding="utf-8",
    )
    output = tmp_path / "evaluation"
    with patch("blender_universe.runners.hermes.HermesRunner.invoke") as invoke:
        assert (
            main([
                "evaluate",
                "--config",
                str(runtime_config_path),
                "--inputs",
                str(manifest),
                "--output-dir",
                str(output),
            ])
            == 0
        )
    invoke.assert_not_called()
    result = json.loads((output / "fake-scene/result.json").read_text())
    assert result["status"] == "invalid_submission"
    assert json.loads(capsys.readouterr().out)["invalid_submissions"] == 1


def test_operation_records_evaluator_failure_without_inventing_score(
    runtime_config_path,
    run_spec_path,
    tmp_path,
):
    runtime = explicit_config(runtime_config_path, tmp_path, "BrokenEvaluator")
    context = EvaluationContext(load_benchmark(runtime.benchmark), runtime, tmp_path)
    evaluator = ObjectFactory().make_object_from_config({
        **runtime.evaluation.evaluator, "context": context,
    })
    result = evaluate_submission(
        evaluator,
        load_task(run_spec_path),
        Submission(tmp_path / "x.blend"),
        tmp_path / "error-evaluation",
    )
    assert result.status == "error"
    assert result.metrics == {}
    assert "encoder unavailable" in result.error
    assert (tmp_path / "error-evaluation/error.txt").is_file()
    summary = evaluator.summarize(["fake-scene", "unproduced"], [result])
    assert not summary["complete"]
    assert summary["missing"] == ["unproduced"]


def test_explicit_online_evaluation_keeps_producer_and_records_missing_delivery(
    runtime_config_path,
    run_spec_path,
    tmp_path,
):
    from blender_universe.workflows.rollout import RolloutController

    runtime = explicit_config(runtime_config_path, tmp_path)
    integration = Path(__file__).resolve().parents[1] / "src/blender_universe"
    controller = RolloutController(runtime, integration)
    task = load_task(run_spec_path)
    controller.preflight([(run_spec_path, task)])
    result = controller.run_task(run_spec_path, task)
    assert result.status == "complete", result.error
    assert result.disposition == "invalid_submission"
    assert (result.workspace / "trajectories/producer.json").is_file()
    assert not (result.workspace / "evaluation/artifact.json").exists()
    assert (result.workspace / "evaluation/artifact/result.json").is_file()


@pytest.mark.parametrize("private_criteria", [False, True])
@pytest.mark.parametrize("delivery_kind", ["canonical", "standalone"])
@pytest.mark.parametrize("uses_blender_mcp", [False, True], ids=["cli", "mcp"])
def test_agent_evaluator_reopens_delivery_without_producer_context(
    runtime_config_path, run_spec_path, tmp_path,
    private_criteria, delivery_kind, uses_blender_mcp,
):
    import shutil
    import subprocess

    from blender_universe.evaluators.agent import AgentRubricEvaluator
    from blender_universe.providers.blender_environment import BlenderEnvironment

    if not Path("/opt/blender/blender").is_file():
        pytest.skip("Blender integration requires a local Blender")
    runtime = load_runtime_config(runtime_config_path)
    runtime.evaluation.evaluator["toolsets"] = ["terminal", "file", "vision"]
    if uses_blender_mcp:
        runtime.evaluation.evaluator["toolsets"].append("blender")
    task = load_task(run_spec_path)
    criteria = {
        "inspection": "Evaluator-only reference criteria",
        "reference_facts": {
            "layout": {"observed": "The supplied layout constrains the footprint."},
        },
    }
    expected_criteria = criteria
    if private_criteria:
        benchmark = tmp_path / "private-benchmark"
        shutil.copytree(runtime.benchmark.parent, benchmark)
        runtime.benchmark = benchmark / "benchmark.yaml"
        sidecar = benchmark / "evaluation" / task.id / "evaluator.json"
        sidecar.parent.mkdir(parents=True)
        sidecar.write_text(json.dumps(criteria), encoding="utf-8")
    runtime.blender.executable = Path("/opt/blender/blender")
    context = EvaluationContext(
        load_benchmark(runtime.benchmark), runtime,
        Path(__file__).resolve().parents[1] / "src/blender_universe",
    )
    source_root = tmp_path / "original-run"
    source_root.mkdir()
    if delivery_kind == "canonical":
        delivery = source_root / "output/custom-scene.blend"
        delivery.parent.mkdir()
        attachments = {
            "output/keyframes/start.png": b"saved start frame",
            "output/camera_frames/closeup.png": b"saved detail frame",
            "output/joint-poses.csv": b"frame,shoulder,elbow\n1,0.2,0.4\n",
            "work/asset-dependencies/material.json": b'{"roughness": 0.4}',
        }
        for relative, content in attachments.items():
            destination = source_root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
    else:
        delivery = source_root / "original.blend"
        attachments = {}
    excluded = {
        "trajectories/producer.json": "private Producer reasoning",
        "orchestration/run.json": "original Controller state",
        "control/task.json": "original Controller task",
        "evaluation/artifact.json": "old assessment must not be inherited",
        "input/task/reference.txt": "stale input must not replace current task resource",
    }
    for relative, content in excluded.items():
        destination = source_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
    texture_setup = ""
    if delivery_kind == "canonical":
        texture = source_root / "work/assets/texture.png"
        texture.parent.mkdir(parents=True)
        texture_setup = (
            "image=bpy.data.images.new('ExternalTexture', width=2, height=2)\n"
            f"image.filepath_raw={str(texture)!r}\n"
            "image.file_format='PNG'\nimage.save()\n"
            "image.filepath='//../work/assets/texture.png'\n"
            "material=bpy.data.materials.new('TexturedMaterial')\n"
            "material.use_nodes=True\n"
            "node=material.node_tree.nodes.new('ShaderNodeTexImage')\nnode.image=image\n"
            "shader=material.node_tree.nodes.get('Principled BSDF')\n"
            "material.node_tree.links.new(node.outputs['Color'], shader.inputs['Base Color'])\n"
            "bpy.context.object.data.materials.append(material)\n"
        )
    script = tmp_path / "build.py"
    script.write_text(
        "import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
        "bpy.ops.mesh.primitive_cube_add()\n"
        + texture_setup
        + f"bpy.ops.wm.save_as_mainfile(filepath={str(delivery)!r})\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["/opt/blender/blender", "--background", "--factory-startup",
         "--python-exit-code", "1", "--python", str(script)],
        check=True, capture_output=True,
    )
    original = delivery.read_bytes()
    if delivery_kind == "canonical":
        attachments["work/assets/texture.png"] = texture.read_bytes()
    calls = []
    from blender_universe.runners import session as runner_session
    invoke = runner_session.invoke_new_session

    def inspect_evaluator(**kwargs):
        assert kwargs["role"] == "artifact_evaluation"
        calls.append(kwargs)
        return invoke(**kwargs)

    # Only the standalone path uses real Blender to open/pack the delivery;
    # the fake Driver exercises environment lifecycle and role invocation.
    with (
        patch.object(BlenderEnvironment, "load_submission", return_value=None),
        patch(
            "blender_universe.providers.blender_environment.BlenderEnvironment",
            wraps=BlenderEnvironment,
        ) as environment,
        patch.object(runner_session, "invoke_new_session", inspect_evaluator),
    ):
        output = tmp_path / "independent-agent-evaluation"
        result = evaluate_submission(
            AgentRubricEvaluator(
                context=context,
                **{k: v for k, v in runtime.evaluation.evaluator.items() if k != "_class_name"},
            ), task, Submission(delivery), output,
        )
    assert result.status == "completed", result.error
    assert set(result.details["assessment"]) == {"dimensions", "rule_results"}
    assert result.metrics == {}
    assert result.outcome is None
    assert delivery.read_bytes() == original
    assert environment.call_count == int(uses_blender_mcp)
    evaluation_root = Path(result.evidence[0])
    assert evaluation_root.name == "artifact-evaluation"
    record_root = evaluation_root.parent
    assert not (record_root / "trajectories/producer.json").exists()
    assert (record_root / "trajectories/artifact_evaluation.json").is_file()
    assert len(calls) == 1
    assert (calls[0]["blender_environment"] is not None) is uses_blender_mcp
    assert ("fresh Blender environment" in calls[0]["query"]) is uses_blender_mcp
    assert (evaluation_root / "trace/evaluation-scene.json").exists() is uses_blender_mcp
    for relative, content in attachments.items():
        assert (evaluation_root / relative).read_bytes() == content
        assert (source_root / relative).read_bytes() == content
    if delivery_kind == "canonical":
        assert (evaluation_root / "output/custom-scene.blend").read_bytes() == original
        assert not (evaluation_root / "output/submission.blend").exists()
        assert not (output / "submission-open.log").exists()
        copied_blend = evaluation_root / "output/custom-scene.blend"
        copied_texture = evaluation_root / "work/assets/texture.png"
        inspection = (
            "import bpy; from pathlib import Path; "
            f"bpy.ops.wm.open_mainfile(filepath={str(copied_blend)!r}); "
            "image=bpy.data.images['ExternalTexture']; "
            "assert image.packed_file is None; "
            "assert image.filepath == '//../work/assets/texture.png'; "
            "resolved=Path(bpy.path.abspath(image.filepath)).resolve(); "
            f"assert resolved == Path({str(copied_texture)!r}); "
            "assert tuple(image.size) == (2, 2)"
        )
        subprocess.run(
            ["/opt/blender/blender", "--background", "--factory-startup",
             "--python-exit-code", "1", "--python-expr", inspection],
            check=True, capture_output=True,
        )
    else:
        assert (evaluation_root / "output/submission.blend").is_file()
        assert (output / "submission-open.log").is_file()
    for relative in excluded:
        if relative != "input/task/reference.txt":
            assert not (evaluation_root / relative).exists()
    assert (evaluation_root / "input/task/reference.txt").read_bytes() == (
        run_spec_path.parent / "reference.txt"
    ).read_bytes()
    if private_criteria:
        sidecar = evaluation_root / "input/evaluation/evaluator.json"
        assert json.loads(sidecar.read_text(encoding="utf-8")) == expected_criteria
        embedded = calls[0]["query"].split(
            "# Reference-specific evaluation criteria\n\n```json\n", 1,
        )[1].split("\n```", 1)[0]
        assert json.loads(embedded) == expected_criteria
    else:
        assert not (evaluation_root / "input/evaluation/evaluator.json").exists()
        assert "# Reference-specific evaluation criteria" not in calls[0]["query"]
    assert (evaluation_root / "input/task/task.md").is_file()
    assert not (evaluation_root / "input/task/task.json").exists()
    assert not (record_root / "input/system-prompts/producer.md").exists()


def test_online_evaluator_error_returns_incomplete_without_restarting_producer(
    runtime_config_path,
    run_spec_path,
    tmp_path,
    capsys,
):
    explicit_config(runtime_config_path, tmp_path, "BrokenEvaluator")
    code = main(["run", "--config", str(runtime_config_path), str(run_spec_path)])
    assert code == 1
    report = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert report["status"] == "incomplete"


def test_explicit_evaluator_keeps_saved_delivery_after_producer_environment_failure(
    runtime_config_path, run_spec_path, tmp_path,
):
    from blender_universe.providers.blender_environment import BlenderEnvironmentFailed
    from blender_universe.workflows.rollout import RolloutController

    for saved in (False, True):
        runtime = explicit_config(runtime_config_path, tmp_path)
        runtime.runtime.run_root = tmp_path / f"runs-crashed-{saved}"
        controller = RolloutController(
            runtime, Path(__file__).parents[1] / "src/blender_universe"
        )

        def crashed(workspace, *args):
            if saved:
                (workspace.root / "output/submission.blend").write_bytes(b"saved delivery")
            raise BlenderEnvironmentFailed("producer environment crashed")

        with (
            patch.object(controller, "_stage_needs_blender", return_value=True),
            patch.object(controller, "_run_producer", side_effect=crashed),
            patch("blender_universe.workflows.rollout.BlenderEnvironment") as environment,
            patch.object(ExampleEvaluator, "evaluate", return_value=EvaluationResult(
                "fake-scene", "example", "completed",
            )) as evaluate,
        ):
            result = controller.run_task(run_spec_path, load_task(run_spec_path))
        environment.return_value.capture_submission.assert_not_called()
        environment.return_value.save_submission.assert_not_called()
        if saved:
            assert result.status == "complete", result.error
            evaluate.assert_called_once()
        else:
            assert result.status == "failed"
            assert "producer environment crashed" in result.error
            evaluate.assert_not_called()


@pytest.mark.parametrize("recursive_destination", [False, True])
def test_artifact_workspace_accepts_absent_work_and_rejects_recursive_output(
    run_spec_path, runtime_config_path, tmp_path, recursive_destination,
):
    import shutil

    from blender_universe.evaluators.agent.workspace import prepare_artifact_workspace
    from blender_universe.workspace import RunWorkspace

    delivery_root = tmp_path / "source-delivery"
    delivery = delivery_root / "output/selected.blend"
    delivery.parent.mkdir(parents=True)
    delivery.write_bytes(b"saved scene")
    root = delivery.parent / "new-evaluation" if recursive_destination else tmp_path / "fresh-run"
    (root / "input").mkdir(parents=True)
    (root / "input/task").mkdir()
    shutil.copy2(run_spec_path.parent / "reference.txt", root / "input/task/reference.txt")
    workspace = RunWorkspace(
        root=root, task=load_task(run_spec_path), task_json=run_spec_path,
        prompt_path=root / "input/task/task.md", skills_by_role={},
    )
    benchmark_root = load_runtime_config(runtime_config_path).benchmark.parent
    if recursive_destination:
        with pytest.raises(ValueError, match="outside the source output/ and work/"):
            prepare_artifact_workspace(
                workspace, delivery, benchmark_root, delivery_root=delivery_root,
            )
        assert not (root / "artifact-evaluation").exists()
    else:
        evaluation, staged = prepare_artifact_workspace(
            workspace, delivery, benchmark_root, delivery_root=delivery_root,
        )
        assert staged == evaluation.root / "output/selected.blend"
        assert staged.read_bytes() == delivery.read_bytes()
        assert (evaluation.root / "work").is_dir()
        assert list((evaluation.root / "work").iterdir()) == []
        assert not (delivery_root / "work").exists()


@pytest.mark.parametrize("producer_runtime", ["hermes", "codex", "openclaw", "cc"])
def test_repeated_agent_evaluations_use_distinct_environment_ids(
    runtime_config_path, run_spec_path, tmp_path, producer_runtime,
):
    from blender_universe.evaluators.agent import AgentRubricEvaluator
    from blender_universe.providers.blender_environment import BlenderEnvironment
    from blender_universe.runners.hermes import HermesRunner

    runtime = load_runtime_config(runtime_config_path)
    runtime.agent_runtime = producer_runtime
    original_runtime = runtime.model_dump()
    from blender_universe.runners import session as runner_session
    invoke = runner_session.invoke_new_session

    def inspect_runner(**kwargs):
        assert isinstance(kwargs["runner"], HermesRunner)
        assert kwargs["role"] == "artifact_evaluation"
        return invoke(**kwargs)

    context = EvaluationContext(
        load_benchmark(runtime.benchmark), runtime,
        Path(__file__).resolve().parents[1] / "src/blender_universe",
    )
    delivery = tmp_path / "retained-run/output/submission.blend"
    delivery.parent.mkdir(parents=True)
    delivery.write_bytes(b"fake Driver delivery")
    with (
        patch.object(runner_session, "invoke_new_session", inspect_runner),
        patch.object(BlenderEnvironment, "load_submission", return_value=None),
        patch(
            "blender_universe.providers.blender_environment.BlenderEnvironment",
            wraps=BlenderEnvironment,
        ) as environments,
    ):
        results = [
            evaluate_submission(
                AgentRubricEvaluator(
                context=context,
                **{k: v for k, v in runtime.evaluation.evaluator.items() if k != "_class_name"},
            ), load_task(run_spec_path),
                Submission(delivery), tmp_path / f"evaluation-{attempt}",
            )
            for attempt in range(2)
        ]
    assert all(result.status == "completed" for result in results), results
    assert runtime.model_dump() == original_runtime
    ids = [call.kwargs["environment_id"] for call in environments.call_args_list]
    assert len(ids) == len(set(ids)) == 2
    for result, environment_id in zip(results, ids, strict=True):
        run_id = Path(result.evidence[0]).parent.name
        assert environment_id == f"evaluation-{load_task(run_spec_path).id}-{run_id}"
