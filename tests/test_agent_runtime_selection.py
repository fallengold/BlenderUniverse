"""AgentRunner selection (ADR 0004)."""

from __future__ import annotations

from pathlib import Path

import pytest

import blender_universe.evaluators.agent as _agent_eval_pkg
from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.evaluators.agent.artifact_submission import (
    TOOLSET,
    prepare_submission_tool,
    read_submitted_assessment,
)
from blender_universe.evaluators.agent.rubric import (
    build_artifact_result,
    load_artifact_rubric,
    load_rubric_spec,
    parse_artifact_assessment,
)
from blender_universe.runners import create_runner
from blender_universe.runners.cc import ClaudeRunner
from blender_universe.runners.codex import CodexRunner
from blender_universe.runners.hermes import HermesRunner
from blender_universe.runners.openclaw import OpenClawRunner
from blender_universe.workflows.rollout import RolloutController
from blender_universe.workspace import allocate_run_workspace


class _Runtime:
    agent_runtime = "hermes"


def test_default_runtime_is_hermes(tmp_path):
    assert isinstance(create_runner(_Runtime(), tmp_path), HermesRunner)


def test_codex_runtime_is_selected(tmp_path):
    runtime = _Runtime()
    runtime.agent_runtime = "codex"
    assert isinstance(create_runner(runtime, tmp_path), CodexRunner)


def test_unknown_runtime_is_rejected(tmp_path):
    runtime = _Runtime()
    runtime.agent_runtime = "nope"
    with pytest.raises(ValueError):
        create_runner(runtime, tmp_path)


def test_openclaw_runtime_is_selected(tmp_path):
    runtime = _Runtime()
    runtime.agent_runtime = "openclaw"
    assert isinstance(create_runner(runtime, tmp_path), OpenClawRunner)


def test_codex_runner_exposes_invoke_contract():
    assert callable(CodexRunner.prepare_home) and callable(CodexRunner.invoke)
    assert callable(OpenClawRunner.__init__)


def test_cc_runtime_is_selected(tmp_path):
    runtime = _Runtime()
    runtime.agent_runtime = "cc"
    assert isinstance(create_runner(runtime, tmp_path), ClaudeRunner)


def test_cc_runner_exposes_invoke_contract():
    assert callable(ClaudeRunner.prepare_home) and callable(ClaudeRunner.invoke)


@pytest.mark.parametrize("producer_runtime", ["codex", "openclaw", "cc"])
def test_legacy_artifact_stage_uses_hermes_submission_tool(
    runtime_config_path, run_spec_path, tmp_path, monkeypatch, producer_runtime,
):
    from conftest import INTEGRATION_ROOT

    from blender_universe.contracts.models import load_runtime_config
    from blender_universe.contracts.tasks import load_task
    from blender_universe.evaluators.agent.artifact_submission import (
        read_submitted_assessment,
    )
    from blender_universe.workflows.rollout import RolloutController
    from blender_universe.workspace import allocate_run_workspace

    runtime = load_runtime_config(runtime_config_path)
    runtime.agent_runtime = producer_runtime
    from blender_universe.evaluators.agent import EvaluationStage
    stage = EvaluationStage.model_validate(
        {k: v for k, v in runtime.evaluation.evaluator.items() if k != "_class_name"}
    )
    stage.toolsets = ["terminal", "file", "vision"]
    stage.model = runtime.model.model_copy(update={
        "id": "independent-evaluator", "max_output_tokens": 1000,
    })
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    producer_runner = controller.runner
    task = load_task(run_spec_path)
    workspace = allocate_run_workspace(
        run_root=runtime.runtime.run_root, task_path=run_spec_path, task=task,
        benchmark=controller.benchmark, runtime=runtime, integration_root=INTEGRATION_ROOT,
        extra_stages={"artifact_evaluation": stage},
    )
    invoke = HermesRunner.invoke
    calls = []

    def inspect_invocation(runner, **kwargs):
        calls.append(kwargs)
        assert runner.cancellation_event is controller.cancellation_requested
        assert kwargs["model"] is stage.model
        assert kwargs["max_turns"] == 3
        assert kwargs["timeout_seconds"] == 37
        return invoke(runner, **kwargs)

    monkeypatch.setattr(HermesRunner, "invoke", inspect_invocation)
    home = workspace.root / "orchestration/artifact-evaluation-home"
    controller._invoke_new_session(
        role="artifact_evaluation", stage=stage, home=home, workspace=workspace,
        query="Inspect the saved delivery.", blender_environment=None,
        max_turns=3, timeout_seconds=37,
        log_path=workspace.root / "orchestration/artifact-evaluation-console.log",
        environment_id=None,
        runner_override=HermesRunner(
            runtime, controller.integration_root,
            cancellation_event=controller.cancellation_requested,
        ),
        extra_plugins=(
            (TOOLSET, Path(_agent_eval_pkg.__file__).resolve().parent / "artifact_assessment"),
        ),
        extra_toolsets=(TOOLSET,),
        before_invoke=lambda h: (
            prepare_submission_tool(
                h,
                load_artifact_rubric(controller.benchmark.artifact_rubric_path).dimension_ids(task),
                tuple(r.id for r in load_rubric_spec(task).rules),
            )
        ),
    )
    assessment = parse_artifact_assessment(read_submitted_assessment(home))
    assert set(assessment.rule_results) == {rule.id for rule in load_rubric_spec(task).rules}
    assert len(calls) == 1
    assert controller.runner is producer_runner
    assert runtime.agent_runtime == producer_runtime


@pytest.mark.parametrize("runtime_name,runner_type", [
    ("hermes", HermesRunner),
    ("codex", CodexRunner),
    ("openclaw", OpenClawRunner),
    ("cc", ClaudeRunner),
])
def test_selected_producer_runtime_keeps_hermes_assessment_submission(
    runtime_config_path, run_spec_path, runtime_name, runner_type,
):
    runtime = load_runtime_config(runtime_config_path)
    runtime.agent_runtime = runtime_name
    from blender_universe.evaluators.agent import EvaluationStage
    stage = EvaluationStage.model_validate(
        {k: v for k, v in runtime.evaluation.evaluator.items() if k != "_class_name"}
    )
    stage.toolsets = ["terminal", "file", "vision"]
    integration_root = Path(__file__).resolve().parents[1] / "src/blender_universe"
    controller = RolloutController(runtime, integration_root)
    producer_runner = controller.runner
    assert isinstance(producer_runner, runner_type)
    task = load_task(run_spec_path)
    workspace = allocate_run_workspace(
        run_root=runtime.runtime.run_root,
        task_path=run_spec_path,
        task=task,
        benchmark=controller.benchmark,
        runtime=runtime,
        integration_root=integration_root,
        extra_stages={"artifact_evaluation": stage},
    )
    home = workspace.root / "orchestration/artifact-evaluation-home"

    # Run the real adapter against fake_hermes, including plugin registration,
    # validation and the durable submission sidecar, without external model calls.
    controller._invoke_new_session(
        role="artifact_evaluation", stage=stage, home=home, workspace=workspace,
        query="Inspect the delivery and submit its assessment.",
        blender_environment=None, max_turns=1, timeout_seconds=60,
        log_path=workspace.root / "orchestration/artifact-evaluation-console.log",
        environment_id=None,
        runner_override=HermesRunner(
            runtime, controller.integration_root,
            cancellation_event=controller.cancellation_requested,
        ),
        extra_plugins=(
            (TOOLSET, Path(_agent_eval_pkg.__file__).resolve().parent / "artifact_assessment"),
        ),
        extra_toolsets=(TOOLSET,),
        before_invoke=lambda h: (
            prepare_submission_tool(
                h,
                load_artifact_rubric(controller.benchmark.artifact_rubric_path).dimension_ids(task),
                tuple(r.id for r in load_rubric_spec(task).rules),
            )
        ),
    )
    result = build_artifact_result(
        parse_artifact_assessment(read_submitted_assessment(home)),
        task, load_artifact_rubric(controller.benchmark.artifact_rubric_path),
    )
    assert result.rule_results["scene_created"].score == 2
    assert controller.runner is producer_runner
    assert runtime.agent_runtime == runtime_name


def test_claude_maps_adaptive_effort_and_explicit_output_budget(
    runtime_config_path, tmp_path,
):
    runtime = load_runtime_config(runtime_config_path)
    runtime.model.reasoning_effort = "high"
    runtime.model.max_output_tokens = 100000
    runner = ClaudeRunner(runtime, tmp_path)
    environment = runner._environment(runtime.model, tmp_path / "cc-home", "producer")
    assert environment["CLAUDE_CODE_EFFORT_LEVEL"] == "high"
    assert environment["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "100000"
    assert environment["MAX_THINKING_TOKENS"] == "8192"

    runtime.model.max_output_tokens = None
    runtime.model.reasoning_effort = "none"
    environment = runner._environment(runtime.model, tmp_path / "cc-home", "producer")
    assert "CLAUDE_CODE_MAX_OUTPUT_TOKENS" not in environment
    assert "CLAUDE_CODE_EFFORT_LEVEL" not in environment
    assert environment["MAX_THINKING_TOKENS"] == "0"


def test_codex_catalog_uses_the_actual_route_without_mutating_template(
    runtime_config_path, tmp_path,
):
    import json

    from blender_universe.runners.codex import _model_catalog_override

    runtime = load_runtime_config(runtime_config_path)
    runtime.model.id = "gpt-5.4"
    catalog = Path(__file__).resolve().parents[1] / (
        "src/blender_universe/runners/codex/model-catalog.json"
    )
    original = catalog.read_bytes()
    flags = _model_catalog_override(catalog, model=runtime.model, home=tmp_path)
    rendered = tmp_path / "model-catalog.json"
    assert flags == ["-c", f'model_catalog_json="{rendered}"']
    entry = json.loads(rendered.read_text())["models"][0]
    template = json.loads(original)["models"][0]
    assert entry["slug"] == runtime.model.id
    assert entry["display_name"] == runtime.model.id
    assert entry["model_messages"] == template["model_messages"]
    assert catalog.read_bytes() == original


def test_claude_timeout_retains_native_session_before_result_output(
    runtime_config_path, run_spec_path, tmp_path, monkeypatch,
):
    import sys

    from blender_universe.runners.session_refs import read_session_ref

    runtime = load_runtime_config(runtime_config_path)
    integration = Path(__file__).resolve().parents[1] / "src/blender_universe"
    controller = RolloutController(runtime, integration)
    task = load_task(run_spec_path)
    workspace = allocate_run_workspace(
        run_root=runtime.runtime.run_root, task_path=run_spec_path, task=task,
        benchmark=controller.benchmark, runtime=runtime, integration_root=integration,
    )
    script = tmp_path / "interrupted-claude.py"
    session = "11111111-1111-4111-8111-111111111111"
    script.write_text(
        "import os,time\nfrom pathlib import Path\n"
        "p=Path(os.environ['CLAUDE_CONFIG_DIR'])/'projects'/'test'\n"
        "p.mkdir(parents=True,exist_ok=True)\n"
        f"(p/'{session}.jsonl').write_text('{{}}\\n')\n"
        "time.sleep(30)\n", encoding="utf-8",
    )
    monkeypatch.setattr(ClaudeRunner, "_command_prefix", lambda self: [sys.executable, str(script)])
    home = workspace.root / "orchestration/producer-home"
    log = workspace.root / "orchestration/producer-console.log"
    runner = ClaudeRunner(runtime, integration)
    runner.prepare_home(home=home, workspace_root=workspace.root, system_prompt="",
                        toolsets=["terminal"], mcp_bindings=[])
    with pytest.raises(TimeoutError, match="Claude Code invocation timed out"):
        runner.invoke(home=home, workspace=workspace, query="probe", skills=[],
                      toolsets=["terminal"], mcp_bindings=[], max_turns=1,
                      timeout_seconds=1, log_path=log, role="producer", environment_id=None)
    assert read_session_ref(log, "producer") == session


@pytest.mark.parametrize("context_tokens", [None, 128000])
@pytest.mark.parametrize("image_max_dimension_px", [None, 768])
def test_openclaw_native_context_cap_keeps_provider_window(
    runtime_config_path, tmp_path, context_tokens, image_max_dimension_px,
):
    import json

    import yaml

    document = yaml.safe_load(runtime_config_path.read_text())
    document["model"]["context_length"] = 1000000
    document["openclaw"] = {
        "retry": {"attempts": 1, "base_delay_seconds": 1, "max_delay_seconds": 1},
    }
    if context_tokens is not None:
        document["openclaw"]["context_tokens"] = context_tokens
    if image_max_dimension_px is not None:
        document["openclaw"]["image_max_dimension_px"] = image_max_dimension_px
    runtime_config_path.write_text(yaml.safe_dump(document))
    runtime = load_runtime_config(runtime_config_path)
    home = tmp_path / "openclaw-home"
    runner = OpenClawRunner(runtime, tmp_path)
    runner.prepare_home(
        home=home, workspace_root=tmp_path / "workspace", system_prompt="",
        toolsets=["terminal"], mcp_bindings=[],
    )
    config = json.loads((home / ".openclaw/openclaw.json").read_text())
    model = config["models"]["providers"]["custom"]["models"][0]
    assert model["contextWindow"] == 1000000
    if image_max_dimension_px is None:
        assert "imageMaxDimensionPx" not in config["agents"]["defaults"]
    else:
        assert config["agents"]["defaults"]["imageMaxDimensionPx"] == image_max_dimension_px
    if context_tokens is None:
        assert "contextTokens" not in model
    else:
        assert model["contextTokens"] == context_tokens


@pytest.mark.parametrize("context_tokens", [0, -1])
def test_openclaw_native_context_cap_rejects_nonpositive(context_tokens):
    from blender_universe.contracts.models import OpenClawConfig
    with pytest.raises(ValueError):
        OpenClawConfig.model_validate({
            "retry": {"attempts": 1, "base_delay_seconds": 1, "max_delay_seconds": 1},
            "context_tokens": context_tokens,
        })
