from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pytest
import yaml
from conftest import FAKES, INTEGRATION_ROOT, REPOSITORY_ROOT

from blender_universe.contracts.benchmarks import load_benchmark
from blender_universe.contracts.critique import parse_critique_decision
from blender_universe.contracts.models import (
    load_runtime_config,
    render_system_prompt,
)
from blender_universe.contracts.tasks import load_task
from blender_universe.providers.blender_environment import BlenderEnvironment
from blender_universe.providers.mcp import build_mcp_bindings
from blender_universe.runners.hermes import HermesRunner
from blender_universe.workflows.rollout import RolloutController
from blender_universe.workspace import RunWorkspace, resolve_skill_directories


def test_benchmark_without_evaluation_policy_loads(tmp_path: Path) -> None:
    path = tmp_path / "benchmark.yaml"
    path.write_text("id: test-benchmark\ntasks:\n  root: tasks\n", encoding="utf-8")

    benchmark = load_benchmark(path)

    assert benchmark.id == "test-benchmark"
    assert benchmark.task_root == tmp_path / "tasks"
    assert benchmark.rubrics is None


def test_benchmark_ignores_legacy_runtime_evaluator(tmp_path: Path) -> None:
    path = tmp_path / "benchmark.yaml"
    path.write_text(
        "id: test-benchmark\ntasks:\n  root: tasks\n"
        "evaluator:\n  _class_name: test.FakeEvaluator\n",
        encoding="utf-8",
    )

    with pytest.warns(DeprecationWarning, match="dataset evaluator is ignored"):
        benchmark = load_benchmark(path)
    assert "evaluator" not in benchmark.model_dump()


def test_config_loads_runtime_evaluator(runtime_config_path: Path) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    evaluator = {"_class_name": "test.FakeEvaluator", "threshold": 0.75}
    document["evaluation"] = {"evaluator": evaluator, "timeout_seconds": 42}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    runtime = load_runtime_config(runtime_config_path)

    assert runtime.evaluation.evaluator == evaluator
    assert runtime.evaluation.timeout_seconds == 42


def _freeze_role_system_prompts(runtime, workspace_root: Path) -> None:
    root = workspace_root / "input/system-prompts"
    root.mkdir(parents=True)
    for role in ("producer", "critique"):
        stage = getattr(runtime.workflow, role)
        if stage is not None:
            (root / f"{role}.md").write_text(
                render_system_prompt(stage.system_prompt) + "\n",
                encoding="utf-8",
            )


def _ready_blender_environment(runtime, workspace: Path) -> BlenderEnvironment:
    environment = BlenderEnvironment(
        runtime=runtime,
        workspace=workspace,
        environment_id="env-test",
    )
    environment._connection = {"service_url": "http://127.0.0.1:1"}
    return environment


def test_config_resolves_role_specific_models_and_api_keys(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"]["critique"]["model"] = {
        **document["model"],
        "id": "evaluator-model",
        "api_key_env": "EVALUATOR_MODEL_API_KEY",
        "api_mode": "codex_responses",
    }
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    runtime = load_runtime_config(runtime_config_path)

    assert runtime.model_for("producer") is runtime.model
    assert runtime.model_for("critique").id == "evaluator-model"
    assert runtime.model_for("critique").api_key_env == (
        "EVALUATOR_MODEL_API_KEY"
    )


@pytest.mark.parametrize(
    ("global_value", "role_value", "expected"),
    [
        (None, None, False),
        (False, None, False),
        (True, None, True),
        (False, True, True),
        (True, False, False),
    ],
)
def test_preserve_reasoning_config_reaches_selected_model_home(
    runtime_config_path: Path,
    tmp_path: Path,
    global_value: bool | None,
    role_value: bool | None,
    expected: bool,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    if global_value is not None:
        document["model"]["preserve_reasoning"] = global_value
    if role_value is not None:
        document["workflow"]["producer"]["model"] = {
            **document["model"],
            "preserve_reasoning": role_value,
        }
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    selected_model = runtime.model_for("producer")
    assert selected_model.preserve_reasoning is expected
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    stage = runtime.workflow.producer
    home = tmp_path / "producer-home"
    runner.prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt=render_system_prompt(stage.system_prompt),
        toolsets=stage.toolsets,
        model=selected_model,
        mcp_bindings=build_mcp_bindings(
            toolsets=stage.toolsets,
            runtime=runtime,
            blender_environment=_ready_blender_environment(runtime, tmp_path),
        ),
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert generated["agent"]["preserve_reasoning"] is expected


def test_preserve_reasoning_config_requires_boolean(runtime_config_path: Path) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["model"]["preserve_reasoning"] = "true"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


def test_config_accepts_producer_without_optional_stages(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"] = {"producer": document["workflow"]["producer"]}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    workflow = load_runtime_config(runtime_config_path).workflow

    assert workflow.critique is None


@pytest.mark.parametrize(
    "legacy_field",
    ["worker", "on_limit"],
)
def test_config_rejects_removed_workflow_fields(
    runtime_config_path: Path,
    legacy_field: str,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    if legacy_field == "worker":
        document["workflow"]["worker"] = document["workflow"].pop("producer")
    else:
        document["workflow"]["critique"]["on_limit"] = "submit_latest"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


def test_role_system_prompt_does_not_require_workspace_placeholder(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"]["producer"]["system_prompt"] = {"text": "No workspace here"}
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    assert render_system_prompt(runtime.workflow.producer.system_prompt) == "No workspace here"


def test_preflight_rejects_task_capabilities_missing_from_rubric(
    runtime_config_path: Path, run_spec_path: Path
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    raw = json.loads(run_spec_path.read_text(encoding="utf-8"))
    raw["capabilities"]["primary"] = ["unknown"]
    run_spec_path.write_text(json.dumps(raw), encoding="utf-8")
    task = load_task(run_spec_path)

    with pytest.raises(ValueError, match="does not define capabilities"):
        RolloutController(runtime, INTEGRATION_ROOT).preflight([(run_spec_path, task)])


@pytest.mark.parametrize("compression", [
    None,
    {},
    {"enabled": False},
    {"protect_first_n": 0, "abort_on_summary_failure": False},
])
def test_legacy_config_without_new_fields_keeps_original_engine_after_roundtrip(
    runtime_config_path: Path, tmp_path: Path, compression: dict | None,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"].pop("context_engine", None)
    document["hermes"].pop("compression", None)
    if compression is not None:
        document["hermes"]["compression"] = compression
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.hermes.context_engine == "default"
    assert runtime.hermes.compression.in_place is None
    assert runtime.hermes.compression.supports_vision is None
    # Frozen configs serialize added defaults; they must remain valid input
    # and select the same engine when loaded for a later invocation.
    frozen = tmp_path / "frozen-runtime.yaml"
    frozen.write_text(
        yaml.safe_dump(runtime.model_dump(mode="json", exclude_none=True)), encoding="utf-8",
    )
    reloaded = load_runtime_config(frozen)
    assert reloaded.hermes == runtime.hermes
    for label, candidate in (("original", runtime), ("reloaded", reloaded)):
        home = tmp_path / label
        HermesRunner(candidate, INTEGRATION_ROOT).prepare_home(
            home=home, workspace_root=tmp_path,
            system_prompt="Existing task instructions.", toolsets=[], mcp_bindings=[],
        )
        generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
        expected = {
            "enabled": True, "threshold": 0.50, "target_ratio": 0.20,
            "protect_first_n": 2, "protect_last_n": 20,
            "abort_on_summary_failure": True, "in_place": False,
        }
        expected.update(compression or {})
        assert generated["compression"] == expected
        assert generated["context"] == {"engine": "compressor"}
        assert generated["plugins"]["enabled"] == ["trajectory-export"]
        assert not (home / "plugins/single-task").exists()


@pytest.mark.parametrize(
    ("engine", "in_place", "expected_in_place"),
    [
        (None, None, False),
        ("default", None, False),
        ("customized_3dagent", None, True),
        ("compressor", None, False),
        ("single-task", None, True),
        ("compressor", True, True),
        ("compressor", False, False),
        ("single-task", True, True),
    ],
)
def test_context_engine_selection_installs_only_selected_plugin(
    runtime_config_path: Path,
    tmp_path: Path,
    engine: str | None,
    in_place: bool | None,
    expected_in_place: bool,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    if engine is not None:
        document["hermes"]["context_engine"] = engine
    document["hermes"]["compression"] = {"supports_vision": False}
    if engine is not None:
        document["hermes"]["compression"]["in_place"] = in_place
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.hermes.context_engine == (
        "customized_3dagent" if engine in {"single-task", "customized_3dagent"} else "default"
    )
    home = tmp_path / "producer-home"
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt=render_system_prompt(runtime.workflow.producer.system_prompt),
        toolsets=["terminal"],
        mcp_bindings=[],
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert generated["context"]["engine"] == (
        "single-task" if engine in {"single-task", "customized_3dagent"} else "compressor"
    )
    assert generated["compression"]["in_place"] is expected_in_place
    assert (home / "plugins/trajectory-export/plugin.yaml").is_file()
    if engine in {"single-task", "customized_3dagent"}:
        assert generated["plugins"]["enabled"] == ["trajectory-export", "single-task"]
        assert generated["compression"]["supports_vision"] is False
        assert (home / "plugins/single-task/plugin.yaml").is_file()
        assert (home / "plugins/single-task/__init__.py").is_file()
    else:
        assert generated["plugins"]["enabled"] == ["trajectory-export"]
        assert not (home / "plugins/single-task").exists()


@pytest.mark.parametrize(
    ("engine", "compression", "error"),
    [
        ("unknown", {}, "schema validation failed"),
        ("single-task", {"abort_on_summary_failure": False}, "abort_on_summary_failure"),
        ("single-task", {"protect_first_n": 0}, "protect_first_n"),
        ("single-task", {"in_place": False}, "in_place"),
        ("customized_3dagent", {"in_place": False}, "in_place"),
        ("compressor", {"in_place": "true"}, "schema validation failed"),
    ],
)
def test_context_engine_rejects_invalid_configuration(
    runtime_config_path: Path,
    engine: str,
    compression: dict,
    error: str,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"].update(context_engine=engine, compression=compression)
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        load_runtime_config(runtime_config_path)


def test_compression_config_is_validated_and_written_to_role_home(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["compression"] = {
        "enabled": True,
        "threshold": 1.0,
        "target_ratio": 0.30,
        "protect_first_n": 4,
        "protect_last_n": 40,
        "abort_on_summary_failure": False,
    }
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    _freeze_role_system_prompts(runtime, tmp_path)
    home = tmp_path / "producer-home"
    stage = runtime.workflow.producer
    environment = _ready_blender_environment(runtime, tmp_path)
    bindings = build_mcp_bindings(
        toolsets=stage.toolsets,
        runtime=runtime,
        blender_environment=environment,
    )
    runner.prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt=(tmp_path / "input/system-prompts/producer.md").read_text(),
        toolsets=stage.toolsets,
        mcp_bindings=bindings,
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert generated["compression"] == {
        "abort_on_summary_failure": False,
        "enabled": True,
        "in_place": False,
        "protect_first_n": 4,
        "protect_last_n": 40,
        "target_ratio": 0.30,
        "threshold": 1.0,
    }

    document["hermes"]["compression"]["threshold"] = 1.01
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


def test_hermes_stale_timeout_is_optional_and_positive(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["stale_timeout_seconds"] = 600
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    assert load_runtime_config(runtime_config_path).hermes.stale_timeout_seconds == 600

    document["hermes"]["stale_timeout_seconds"] = 0
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


def test_hermes_request_timeout_is_optional_and_positive(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["request_timeout_seconds"] = 3600
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    assert load_runtime_config(runtime_config_path).hermes.request_timeout_seconds == 3600

    document["hermes"]["request_timeout_seconds"] = 0
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


@pytest.mark.parametrize(
    "environment",
    [{"INVALID=NAME": "600"}, {"TIMEOUT": 600}, {"TIMEOUT": None}],
)
def test_hermes_environment_requires_valid_names_and_string_values(
    runtime_config_path: Path, environment: dict,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["environment"] = environment
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


@pytest.mark.parametrize("role", ["producer", "artifact_evaluation"])
@pytest.mark.parametrize(
    "overrides",
    [
        None,
        {},
        {
            "HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS": "0",
            "HERMES_STREAM_READ_TIMEOUT": "1200",
            "PIPELINE_TEST_FLAG": "configured",
            "HERMES_API_TIMEOUT": "1",
            "HERMES_API_CALL_STALE_TIMEOUT": "1",
            "HOME": "/unused/config-home",
        },
    ],
)
def test_hermes_invocation_applies_environment_defaults_and_overrides(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch, role: str, overrides: dict[str, str] | None,
) -> None:
    timeout_names = (
        "HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS",
        "HERMES_CODEX_TTFB_TIMEOUT_SECONDS",
        "HERMES_STREAM_READ_TIMEOUT",
    )
    for name in timeout_names:
        monkeypatch.setenv(name, "12")
    monkeypatch.setenv("PIPELINE_TEST_FLAG", "inherited")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"].update({
        "request_timeout_seconds": 3600,
        "stale_timeout_seconds": 1800,
    })
    if overrides is not None:
        document["hermes"]["environment"] = overrides
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)

    # Run a real child process to verify the environment reaching Hermes,
    # rather than only inspecting the parsed configuration.
    probe = '''
import json, os, pathlib, runpy, sys
names = ["HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS",
         "HERMES_CODEX_TTFB_TIMEOUT_SECONDS", "HERMES_STREAM_READ_TIMEOUT",
         "PIPELINE_TEST_FLAG", "HERMES_API_TIMEOUT", "HERMES_API_CALL_STALE_TIMEOUT",
         "HOME", "HERMES_HOME", "TEST_MODEL_API_KEY"]
pathlib.Path(os.environ["TERMINAL_CWD"], "environment.json").write_text(
    json.dumps({name: os.environ[name] for name in names}))
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
    monkeypatch.setattr(
        HermesRunner, "_command_prefix",
        lambda self: [sys.executable, "-c", probe, str(FAKES / "fake_hermes.py")],
    )
    task = load_task(run_spec_path)
    input_dir = tmp_path / "input/task"
    input_dir.mkdir(parents=True)
    task_json = input_dir / "task.json"
    task_json.write_bytes(run_spec_path.read_bytes())
    workspace = RunWorkspace(
        root=tmp_path, task=task, task_json=task_json,
        prompt_path=input_dir / "prompt.md", skills_by_role={},
    )
    home = tmp_path / f"{role}-home"
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    runner.prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="Test environment",
        toolsets=[], mcp_bindings=[],
    )
    runner.invoke(
        home=home, workspace=workspace, query="Test environment",
        skills=[], toolsets=[], mcp_bindings=[], max_turns=1,
        log_path=tmp_path / "hermes.log", role=role, environment_id="test-environment",
    )

    observed = json.loads((tmp_path / "environment.json").read_text(encoding="utf-8"))
    expected_timeouts = dict.fromkeys(timeout_names, "600")
    if overrides:
        expected_timeouts.update({key: overrides[key] for key in timeout_names if key in overrides})
    assert {name: observed[name] for name in timeout_names} == expected_timeouts
    assert observed["PIPELINE_TEST_FLAG"] == ("configured" if overrides else "inherited")
    assert observed["HERMES_API_TIMEOUT"] == "3600.0"
    assert observed["HERMES_API_CALL_STALE_TIMEOUT"] == "1800.0"
    assert observed["HOME"] == str(home / "home")
    assert observed["HERMES_HOME"] == str(home)
    assert observed["TEST_MODEL_API_KEY"] == "test-secret"
    assert all(os.environ[name] == "12" for name in timeout_names)
    assert os.environ["PIPELINE_TEST_FLAG"] == "inherited"


def test_session_prompt_cache_policy_is_optional_and_written_once_per_home(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["custom_prompt_cache_policy"] = "session"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    _freeze_role_system_prompts(runtime, tmp_path)

    keys = []
    for name in ("producer-home", "artifact-home"):
        home = tmp_path / name
        runner.prepare_home(
            home=home,
            workspace_root=tmp_path,
            system_prompt="test system prompt",
            toolsets=[],
            mcp_bindings=[],
        )
        generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
        key = generated["custom_providers"][0]["extra_body"]["prompt_cache_key"]
        assert re.fullmatch(r"pck_session_[0-9a-f]{24}", key)
        assert yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))[
            "custom_providers"
        ][0]["extra_body"]["prompt_cache_key"] == key
        from agent.agent_init import _custom_provider_extra_body_for_agent
        from hermes_cli.config import get_compatible_custom_providers

        providers = get_compatible_custom_providers(generated)
        assert _custom_provider_extra_body_for_agent(
            provider="custom:runtime",
            model=runtime.model.id,
            base_url=runtime.model.base_url,
            custom_providers=providers,
        ) == {"prompt_cache_key": key}
        keys.append(key)

    assert keys[0] != keys[1]

    document["hermes"]["custom_prompt_cache_policy"] = "content"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="schema validation failed"):
        load_runtime_config(runtime_config_path)


def test_default_prompt_cache_policy_leaves_provider_body_unset(
    runtime_config_path: Path, tmp_path: Path
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    home = tmp_path / "producer-home"
    runner.prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt="test system prompt",
        toolsets=[],
        mcp_bindings=[],
    )
    generated = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert "extra_body" not in generated["custom_providers"][0]


def test_hermes_invocation_returns_resumable_session_and_final_response(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    operator_home = tmp_path / "operator"
    operator_home.mkdir()
    (operator_home / ".bash_profile").write_text(
        'touch "$HOME/profile-ran"\nsleep 30\n', encoding="utf-8"
    )
    monkeypatch.setenv("HOME", str(operator_home))
    monkeypatch.setenv("HERMES_REAL_HOME", str(operator_home))
    probe = '''
import json, os, pathlib, runpy, sys
from tools.environments.local import LocalEnvironment
LocalEnvironment._snapshot_timeout = 10
shell = LocalEnvironment(cwd=os.environ["TERMINAL_CWD"], timeout=3)
try:
    assert shell._snapshot_ready, "login initialization failed"
    result = shell.execute('printf "%s" "$HOME"')
    assert result["returncode"] == 0
    profile = pathlib.Path(os.environ["HOME"])
    marker = profile / "resume-marker"
    report = {"home": str(profile), "tool_home": result["output"].strip(),
              "reused": marker.exists()}
    marker.touch()
    with pathlib.Path(os.environ["TERMINAL_CWD"], "home-probe.jsonl").open("a") as f:
        f.write(json.dumps(report) + "\\n")
finally:
    shell.cleanup()
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
    monkeypatch.setattr(
        HermesRunner, "_command_prefix",
        lambda self: [sys.executable, "-c", probe, str(FAKES / "fake_hermes.py")],
    )
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    runner = HermesRunner(runtime, INTEGRATION_ROOT)
    _freeze_role_system_prompts(runtime, tmp_path)
    input_dir = tmp_path / "input/task"
    input_dir.mkdir(parents=True, exist_ok=True)
    (input_dir / "task.json").write_text(
        json.dumps(task.model_dump()), encoding="utf-8"
    )
    home = tmp_path / "producer-home"
    environment = _ready_blender_environment(runtime, tmp_path)
    runner.prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt=(tmp_path / "input/system-prompts/producer.md").read_text(),
        toolsets=runtime.workflow.producer.toolsets,
        mcp_bindings=build_mcp_bindings(
            toolsets=runtime.workflow.producer.toolsets,
            runtime=runtime,
            blender_environment=environment,
        ),
    )
    workspace = RunWorkspace(
        root=tmp_path,
        task=task,
        task_json=input_dir / "task.json",
        prompt_path=input_dir / "prompt.md",
        skills_by_role={},
    )

    initial = runner.invoke(
        home=home,
        workspace=workspace,
        query="Start the task",
        skills=[],
        toolsets=runtime.workflow.producer.toolsets,
        mcp_bindings=build_mcp_bindings(
            toolsets=runtime.workflow.producer.toolsets,
            runtime=runtime,
            blender_environment=environment,
        ),
        max_turns=1,
        log_path=tmp_path / "producer.log",
        role="producer",
        environment_id="test-environment",
    )
    resumed = runner.invoke(
        home=home,
        workspace=workspace,
        query="Continue the task",
        skills=[],
        toolsets=runtime.workflow.producer.toolsets,
        mcp_bindings=build_mcp_bindings(
            toolsets=runtime.workflow.producer.toolsets,
            runtime=runtime,
            blender_environment=environment,
        ),
        max_turns=1,
        log_path=tmp_path / "producer.log",
        resume=initial.session_ref,
        role="producer",
        environment_id="test-environment",
    )

    assert initial.final_response == "Producer completed invocation: Start the task"
    assert resumed.final_response == "Producer completed invocation: Continue the task"
    assert resumed.session_ref == initial.session_ref
    assert initial.response_session_id == initial.session_ref
    assert resumed.response_session_id == resumed.session_ref
    reports = [
        json.loads(line) for line in (tmp_path / "home-probe.jsonl").read_text().splitlines()
    ]
    assert reports == [
        {"home": str(home / "home"), "tool_home": str(home / "home"), "reused": False},
        {"home": str(home / "home"), "tool_home": str(home / "home"), "reused": True},
    ]
    assert not (operator_home / "profile-ran").exists()
    assert os.environ["HOME"] == str(operator_home)


def test_runtime_config_resolves_relative_paths_from_config_directory(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["benchmark"] = "benchmark.yaml"
    document["runtime"]["python"] = "runtime/python"
    document["runtime"]["run_root"] = "runs"
    document["blender"]["project_dir"] = "externals/blender-driver"
    document["blender"]["executable"] = "runtime/blender"
    document["blendkit"] = {
        "client_binary": "runtime/blendkit-client",
        "download_root": "runtime/blendkit-downloads",
        "auth_file": "runtime/blendkit-auth.env",
        "state_dir": "runtime/blendkit-state",
    }
    document["workflow"]["producer"]["system_prompt"] = {
        "path": "prompts/producer.md"
    }
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    runtime = load_runtime_config(runtime_config_path)
    root = runtime_config_path.parent.resolve()

    assert runtime.benchmark == root / "benchmark.yaml"
    assert runtime.runtime.python == root / "runtime/python"
    assert runtime.runtime.run_root == root / "runs"
    assert runtime.blender.project_dir == root / "externals/blender-driver"
    assert runtime.blender.executable == root / "runtime/blender"
    assert runtime.blendkit is not None
    assert runtime.blendkit.client_binary == root / "runtime/blendkit-client"
    assert runtime.blendkit.download_root == root / "runtime/blendkit-downloads"
    assert runtime.blendkit.auth_file == root / "runtime/blendkit-auth.env"
    assert runtime.blendkit.state_dir == root / "runtime/blendkit-state"
    assert runtime.workflow.producer.system_prompt.path == root / "prompts/producer.md"


def test_critique_decision_is_boolean_and_requires_negative_feedback() -> None:
    assert parse_critique_decision({"satisfied": True, "feedback": "Looks good"}).satisfied
    with pytest.raises(ValueError):
        parse_critique_decision({"satisfied": "true", "feedback": ""})
    with pytest.raises(ValueError):
        parse_critique_decision({"satisfied": False, "feedback": ""})


def test_skill_paths_are_relative_and_unique(runtime_config_path: Path, tmp_path: Path) -> None:
    runtime = load_runtime_config(runtime_config_path)
    identities = resolve_skill_directories(
        list(runtime.workflow.producer.skills or []), INTEGRATION_ROOT
    )
    assert [identity.name for identity in identities] == ["tool-contract-workspace"]
    assert all(set(identity.as_dict()) == {"name", "path"} for identity in identities)

    with pytest.raises(ValueError, match="must be relative"):
        resolve_skill_directories([tmp_path / "skills"], INTEGRATION_ROOT)


def test_blendkit_config_resolves_paths_and_prepares_selected_provider(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    client = tmp_path / "bk_client"
    client.write_text("binary", encoding="utf-8")
    client.chmod(0o755)
    auth = tmp_path / "auth.env"
    auth.write_text("test-key\n", encoding="utf-8")
    auth.chmod(0o600)
    document["blendkit"] = {
        "client_binary": str(client),
        "download_root": str(tmp_path / "downloads"),
        "auth_file": str(auth),
        "state_dir": str(tmp_path / "state"),
        "proxy_url_env": "TEST_BLENDKIT_PROXY",
    }
    document["workflow"]["producer"]["toolsets"].append("blendkit-assets")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    os.environ["TEST_BLENDKIT_PROXY"] = "http://proxy.example"
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    controller = RolloutController(runtime, INTEGRATION_ROOT)
    controller.preflight([(run_spec_path, task)])
    assert runtime.blendkit is not None
    assert runtime.blendkit.download_root.is_dir()

    document["blendkit"]["download_root"] = "relative"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    reloaded = load_runtime_config(runtime_config_path)
    assert reloaded.blendkit is not None
    assert reloaded.blendkit.download_root == runtime_config_path.parent / "relative"


def test_only_producer_home_registers_blendkit_mcp(
    runtime_config_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    paths = {
        "client_binary": tmp_path / "bk_client",
        "auth_file": tmp_path / "auth.env",
    }
    for path in paths.values():
        path.write_text("fixture", encoding="utf-8")
        path.chmod(0o700 if path.name != "auth.env" else 0o600)
    document["blendkit"] = {
        **{key: str(value) for key, value in paths.items()},
        "download_root": str(tmp_path / "downloads"),
        "state_dir": str(tmp_path / "state"),
        "proxy_url_env": "TEST_BLENDKIT_PROXY",
    }
    document["workflow"]["producer"]["toolsets"].append("blendkit-assets")
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    runner = RolloutController(runtime, INTEGRATION_ROOT).runner
    _freeze_role_system_prompts(runtime, tmp_path)
    environment = _ready_blender_environment(runtime, tmp_path)
    monkeypatch.setenv("TEST_BLENDKIT_PROXY", "http://proxy.example")

    producer_home = tmp_path / "producer-home"
    producer_stage = runtime.workflow.producer
    runner.prepare_home(
        home=producer_home,
        workspace_root=tmp_path,
        system_prompt=(tmp_path / "input/system-prompts/producer.md").read_text(),
        toolsets=producer_stage.toolsets,
        mcp_bindings=build_mcp_bindings(
            toolsets=producer_stage.toolsets,
            runtime=runtime,
            blender_environment=environment,
        ),
    )
    producer_config = yaml.safe_load((producer_home / "config.yaml").read_text())
    producer_config_text = (producer_home / "config.yaml").read_text()
    assert producer_config["agent"]["image_input_mode"] == "native"
    assert producer_config["plugins"]["enabled"] == ["trajectory-export"]
    assert (producer_home / "plugins/trajectory-export/plugin.yaml").is_file()
    assert producer_config["agent"]["reasoning_effort"] == "high"
    assert producer_config["agent"]["reasoning_summary"] == "off"
    assert producer_config["agent"]["system_prompt"] == "You are the fake Producer."
    assert producer_config["agent"]["system_prompt_mode"] == "replace"
    assert producer_config["agent"]["empty_response_recovery"] == "retry"
    assert producer_config["agent"]["truncated_response_recovery"] == "fail"
    assert producer_config["agent"]["mid_turn_steering"] is False
    assert producer_config["agent"]["external_context_injection"] is False
    assert producer_config["agent"]["max_iteration_summary"] is False
    # Hermes' knob is the total attempt budget, not a retry count: ``agent_init``
    # clamps it to >=1 and documents ``1`` as a single attempt, and
    # ``conversation_loop`` runs ``retry_count < max_retries``. ``attempts=3``
    # therefore has to arrive as 3, not 2.
    assert producer_config["agent"]["api_max_retries"] == 3
    assert producer_config["approvals"]["mode"] == "off"
    expected_path = [str(runtime.blender.executable.parent)]
    expected_locale = "C.UTF-8"
    if sys.platform != "win32":
        expected_path.extend(["/opt/agent-env/bin", "/usr/local/bin", "/usr/bin", "/bin"])
        if sys.platform == "darwin":
            expected_path.append("/opt/homebrew/bin")
            expected_locale = "en_US.UTF-8"
    if os.environ.get("PATH"):
        expected_path.append(os.environ["PATH"])
    assert sys.platform == "win32" or producer_config["terminal"] == {
        "auto_source_bashrc": False,
        "clean_environment": True,
        "environment": {
            "HOME": str(producer_home.resolve() / "home"),
            "LANG": expected_locale,
            "LC_ALL": expected_locale,
            "PATH": os.pathsep.join(expected_path),
            "TERMINAL_CWD": str(tmp_path.resolve()),
            "TMPDIR": str(tmp_path.resolve() / "tmp"),
        },
        "home_mode": "profile",
    }
    assert producer_config["skills"]["external_dirs"] == [str(INTEGRATION_ROOT / "skills")]
    assert producer_config["compression"]["enabled"] is True
    assert producer_config["compression"]["in_place"] is False
    assert producer_config["tool_results"] == {
        "behavioral_guidance": False,
        "multimodal_conversion": True,
        "persist_large_results": True,
        "protocol_repair": True,
        "subdirectory_context": False,
        "untrusted_content_wrapping": False,
    }
    assert producer_config["tool_loop_guardrails"] == {
        "hard_stop_enabled": False,
        "warnings_enabled": False,
    }
    assert producer_config["execution"]["terminal_guardrails"] == "off"
    assert "reasoning_effort" not in producer_config["model"]
    assert "blendkit-assets" in producer_config["mcp_servers"]
    assert producer_config["mcp_servers"]["blender"]["timeout"] == 900
    assert producer_config["mcp_servers"]["blendkit-assets"]["timeout"] == 900
    assert "blendkit-assets" in producer_config["tools"]["cli"]["enabled"]
    assert "blender" in producer_config["tools"]["cli"]["enabled"]
    assert "blender_desktop" not in producer_config["tools"]["cli"]["enabled"]
    assert "blender_desktop" not in producer_config["mcp_servers"]
    assert producer_config["mcp_servers"]["blendkit-assets"]["env"]["https_proxy"] == (
        "${PIPELINE_MCP_BLENDKIT_ASSETS_ENV_HTTPS_PROXY}"
    )
    assert "producer-secret" not in producer_config_text
    assert "http://proxy.example" not in producer_config_text
    assert "http://127.0.0.1:1/mcp" not in producer_config_text

    critique_home = tmp_path / "critique-home"
    critique_stage = runtime.workflow.critique
    assert critique_stage is not None
    runner.prepare_home(
        home=critique_home,
        workspace_root=tmp_path,
        system_prompt=(tmp_path / "input/system-prompts/critique.md").read_text(),
        toolsets=critique_stage.toolsets,
        mcp_bindings=build_mcp_bindings(
            toolsets=critique_stage.toolsets,
            runtime=runtime,
            blender_environment=environment,
        ),
    )
    critique_config = yaml.safe_load((critique_home / "config.yaml").read_text())
    assert critique_config["agent"]["system_prompt"] == "You are the fake Critique."
    assert critique_config["agent"]["system_prompt"] != producer_config["agent"]["system_prompt"]
    assert "blendkit-assets" not in critique_config["mcp_servers"]
    assert "blendkit-assets" not in critique_config["tools"]["cli"]["enabled"]


def test_explicit_role_capabilities_fully_replace_defaults(
    runtime_config_path: Path,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"]["producer"]["skills"] = []
    document["workflow"]["producer"]["toolsets"] = []
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")

    runtime = load_runtime_config(runtime_config_path)
    assert runtime.workflow.producer.skills == []
    assert runtime.workflow.producer.toolsets == []


def test_codex_retry_wiring_reaches_the_cli() -> None:
    """Codex retries the transport itself, so the shared budget must reach it.

    Without this wiring the controller's attempt loop only runs after Codex has
    already spent its own defaults, which is exactly what a 503 burst looks like:
    the pipeline's budget is configured but never exercised.
    """
    from types import SimpleNamespace

    from blender_universe.runners.codex import _model_overrides

    config = load_runtime_config(
        REPOSITORY_ROOT / "configs/agent.yaml",
        overlays=[REPOSITORY_ROOT / "configs/runners/codex.yaml"],
    )
    assert config.codex is not None
    assert config.codex.retry.attempts == 10

    model = SimpleNamespace(
        id="m",
        api_mode="codex_responses",
        base_url="https://example.invalid/v1",
        api_key_env="MODEL_API_KEY",
        reasoning_effort="medium",
        context_length=64000,
    )
    overrides = _model_overrides(model, retry=config.codex.retry)
    # The shared config counts attempts, Codex counts retries.
    assert "model_providers.pipeline.request_max_retries=9" in overrides
    assert "model_providers.pipeline.stream_max_retries=9" in overrides

    # A single attempt means no retry, never a negative budget.
    single = SimpleNamespace(attempts=1)
    assert "model_providers.pipeline.request_max_retries=0" in _model_overrides(
        model, retry=single
    )
