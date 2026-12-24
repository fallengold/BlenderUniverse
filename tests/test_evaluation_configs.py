"""Current runtime examples load independently of prepared datasets."""

from pathlib import Path

import pytest
import yaml

from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.models import load_runtime_config

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"


@pytest.mark.parametrize("path", [
    path for path in sorted(CONFIGS.glob("*.yaml")) if path.name != "assets.yaml"
])
def test_complete_example_loads(path):
    runtime = load_runtime_config(path)
    assert runtime.model.id == "replace-with-your-model"
    assert runtime.blender.project_dir == ROOT / "externals/blender-driver"
    for role in ("producer", "critique"):
        stage = getattr(runtime.workflow, role, None)
        if stage and stage.system_prompt.path:
            assert stage.system_prompt.path.is_file()
    if runtime.evaluation and isinstance(runtime.evaluation.evaluator, dict):
        sp = runtime.evaluation.evaluator.get("system_prompt")
        if isinstance(sp, dict) and sp.get("path"):
            p = Path(sp["path"])
            assert (p if p.is_absolute() else path.parent / p).is_file()


def test_universe_preserves_role_separation_and_long_run_budgets():
    runtime = load_runtime_config(CONFIGS / "blender-universe.yaml")
    assert runtime.evaluation.evaluator["_class_name"] == (
        "blender_universe.evaluators.agent.AgentRubricEvaluator"
    )
    producer = runtime.workflow.producer
    evaluator = runtime.evaluation.evaluator
    assert producer.skill_loading == evaluator["skill_loading"] == "preload"
    assert producer.initial.max_turns == 1000
    assert producer.initial.timeout_seconds == 64800
    assert evaluator["max_turns"] == 100
    assert evaluator["timeout_seconds"] == 28800
    assert evaluator["model"]["max_output_tokens"] == 100000
    assert evaluator["model"]["api_key_env"] == "EVALUATOR_MODEL_API_KEY"
    assert runtime.hermes.retry.attempts == 24
    assert runtime.hermes.compression.max_output_tokens == 65535


def test_agent_is_producer_only():
    runtime = load_runtime_config(CONFIGS / "agent.yaml")
    assert runtime.evaluation is None
    assert runtime.workflow.producer.initial.max_turns == 8


@pytest.mark.parametrize("runner", ["codex", "cc", "openclaw"])
def test_native_runner_overlay_preserves_workflow_and_paths(runner):
    baseline = load_runtime_config(CONFIGS / "agent.yaml")
    overlay = CONFIGS / "runners" / f"{runner}.yaml"
    runtime = load_runtime_config(CONFIGS / "agent.yaml", overlays=[overlay])
    assert runtime.agent_runtime == runner
    assert runtime.workflow == baseline.workflow
    assert runtime.runtime == baseline.runtime
    assert getattr(runtime, runner).retry.attempts == 10
    assert set(yaml.safe_load(overlay.read_text())) == {"agent_runtime", runner}


def test_agent_rubric_evaluator_injects_from_object_factory_with_relative_paths(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    import shutil

    from blender_universe.contracts.benchmarks import load_benchmark
    from blender_universe.evaluators import build_evaluator
    from blender_universe.evaluators.agent import AgentRubricEvaluator

    doc = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir()
    prompt_file = prompt_dir / "custom-eval.md"
    prompt_file.write_text("Evaluate carefully.", encoding="utf-8")
    src_rubric = Path(doc["benchmark"]).parent / "rubrics/artifact.rubric.yaml"
    rubric_file = tmp_path / "custom-rubric.yaml"
    shutil.copy2(src_rubric, rubric_file)
    doc["evaluation"]["evaluator"]["system_prompt"] = {"path": "prompts/custom-eval.md"}
    doc["evaluation"]["evaluator"]["rubric_path"] = "custom-rubric.yaml"
    cfg_path = tmp_path / "injected.yaml"
    cfg_path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    runtime = load_runtime_config(cfg_path)
    assert runtime.config_dir == tmp_path.resolve()
    evaluator = build_evaluator(
        runtime, load_benchmark(runtime.benchmark), ROOT / "src/blender_universe"
    )
    assert isinstance(evaluator, AgentRubricEvaluator)
    evaluator.validate_config()
    assert evaluator.stage.system_prompt.path == prompt_file.resolve()
    assert evaluator.rubric_path == rubric_file.resolve()
    assert "task_fulfillment" in evaluator.rubric.dimensions


def test_agent_rubric_evaluator_preflight_catches_missing_prompt_and_key(
    runtime_config_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from blender_universe.contracts.benchmarks import load_benchmark
    from blender_universe.evaluators import build_evaluator

    doc = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    doc["evaluation"]["evaluator"]["system_prompt"] = {"path": "missing.md"}
    cfg_path = tmp_path / "bad-prompt.yaml"
    cfg_path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    runtime = load_runtime_config(cfg_path)
    evaluator = build_evaluator(
        runtime, load_benchmark(runtime.benchmark), ROOT / "src/blender_universe"
    )
    with pytest.raises(FileNotFoundError, match="artifact_evaluation system prompt"):
        evaluator.validate_config()

    doc["evaluation"]["evaluator"]["system_prompt"] = {"text": "ok"}
    doc["evaluation"]["evaluator"]["model"] = {**doc["model"], "api_key_env": "MISSING_EVAL_KEY"}
    cfg_path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    monkeypatch.delenv("MISSING_EVAL_KEY", raising=False)
    runtime = load_runtime_config(cfg_path)
    evaluator = build_evaluator(
        runtime, load_benchmark(runtime.benchmark), ROOT / "src/blender_universe"
    )
    with pytest.raises(ValueError, match="MISSING_EVAL_KEY"):
        evaluator.preflight()


def test_config_rejects_removed_workflow_evaluation_and_include_task_rules(
    runtime_config_path: Path,
) -> None:
    for mutate in (
        lambda d: d["workflow"].__setitem__("artifact_evaluation", {}),
        lambda d: d["workflow"].__setitem__("process_evaluation", {}),
        lambda d: d["workflow"]["producer"].__setitem__("include_task_rules", False),
    ):
        doc = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
        mutate(doc)
        runtime_config_path.write_text(yaml.safe_dump(doc), encoding="utf-8")
        with pytest.raises(ValueError, match="schema validation failed"):
            load_runtime_config(runtime_config_path)
