from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml
from conftest import FAKES, INTEGRATION_ROOT

from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.runners.hermes import HermesRunner
from blender_universe.workflows.rollout import RolloutController
from blender_universe.workspace import resolve_skill_directories


def test_skill_loading_defaults_and_rejects_unknown_modes(runtime_config_path: Path) -> None:
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.workflow.producer.skill_loading == "preload"
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["workflow"]["producer"]["skill_loading"] = "on_demand"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="on_demand"):
        load_runtime_config(runtime_config_path)


def test_catalog_keeps_frontmatter_dashes_and_omits_skill_body(
    runtime_config_path: Path, tmp_path: Path,
) -> None:
    runtime = load_runtime_config(runtime_config_path)
    runtime.workflow.producer.skill_loading = "catalog"
    skill_dir = tmp_path / "skills/example"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        '---\nname: example\ndescription: "Read foo---bar assets"\n---\nPRIVATE SKILL BODY\n',
        encoding="utf-8",
    )
    skills = resolve_skill_directories([Path("skills/example")], tmp_path)
    home = tmp_path / "producer-home"
    HermesRunner(runtime, tmp_path).prepare_home(
        home=home, workspace_root=tmp_path, system_prompt="Producer instructions",
        toolsets=[], mcp_bindings=[], skills=skills,
    )
    config = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    assert "- example: Read foo---bar assets" in config["agent"]["system_prompt"]
    assert "PRIVATE SKILL BODY" not in config["agent"]["system_prompt"]


@pytest.mark.parametrize("mode", ["preload", "none", "catalog"])
@pytest.mark.parametrize("skills_tools", [False, True])
def test_skill_loading_is_role_specific_and_independent_of_tools(
    runtime_config_path: Path,
    run_spec_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
    skills_tools: bool,
) -> None:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    producer = document["workflow"]["producer"]
    producer["skill_loading"] = mode
    producer["skills"] = ["skills/production/blender-driver-operation"]
    if skills_tools:
        producer["toolsets"].append("skills")
    document["workflow"]["critique"]["skill_loading"] = "none"
    document["evaluation"]["evaluator"]["skill_loading"] = "catalog"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    # Record the exact startup and resume argv delivered to the child process.
    probe = '''
import json, os, pathlib, runpy, sys
p = pathlib.Path(os.environ["TERMINAL_CWD"], "skill-argv.jsonl")
with p.open("a", encoding="utf-8") as f:
    f.write(json.dumps({"home": os.environ["HERMES_HOME"], "argv": sys.argv[2:]}) + "\\n")
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    monkeypatch.setattr(
        HermesRunner, "_command_prefix",
        lambda self: [sys.executable, "-c", probe, str(FAKES / "fake_hermes.py")],
    )
    runtime = load_runtime_config(runtime_config_path)
    task = load_task(run_spec_path)
    result = RolloutController(runtime, INTEGRATION_ROOT).run_task(run_spec_path, task)
    assert result.status == "complete", result.error
    assert result.workspace is not None
    workspace = result.workspace
    home = workspace / "orchestration/producer-home"
    config = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    prompt = config["agent"]["system_prompt"]
    assert config["agent"]["system_prompt_mode"] == "replace"
    assert ("## Available skills" in prompt) is (mode == "catalog")
    assert ("blender-driver-operation:" in prompt) is (mode == "catalog")
    assert "## 1. 判断水域与可见事件" not in prompt
    assert "blender-evaluation:" not in prompt
    rows = [json.loads(line) for line in (workspace / "skill-argv.jsonl").read_text().splitlines()]
    producer_calls = [row for row in rows if Path(row["home"]).name == "producer-home"]
    assert len(producer_calls) == 2  # Initial invocation and critique-driven resume.
    for call in producer_calls:
        args = call["argv"]
        assert ("--skills" in args) is (mode == "preload")
        tools = args[args.index("--toolsets") + 1].split(",")
        assert ("skills" in tools) is skills_tools
    assert "--resume" in producer_calls[1]["argv"]
    eval_records = list((workspace / "evaluation/artifact/workspaces").glob("*/*"))
    assert len(eval_records) == 1
    eval_record = eval_records[0]
    for role, expected, root in [
        ("producer", mode, workspace),
        ("critique", "none", workspace),
        ("artifact_evaluation", "catalog", eval_record),
    ]:
        segments = json.loads((root / "trajectories" / f"{role}.json").read_text())
        assert all(s["metadata"]["skill_loading"] == expected for s in segments)
    evaluator = yaml.safe_load(
        (
            eval_record / "artifact-evaluation/orchestration/artifact-evaluation-home/config.yaml"
        ).read_text()
    )
    assert "blender-evaluation:" in evaluator["agent"]["system_prompt"]
    assert result.metadata_root is not None
    frozen = yaml.safe_load((result.metadata_root / "runtime-config.yaml").read_text())
    assert frozen["workflow"]["producer"]["skill_loading"] == mode


def test_inlined_skill_texts_resolve_reference_links(tmp_path: Path) -> None:
    """Codex/OpenClaw inline SKILL.md, so relative reference links must be absolute.

    Hermes reads skills as files through ``skills.external_dirs``; the other two
    harnesses receive the body inline. A relative ``references/x.md`` finds
    nothing from the Run Workspace, which is how ssv1-095 ran without the
    clearance guidance.
    """

    from blender_universe.runners._skills import load_skill_texts

    skill_dir = tmp_path / "skills/example"
    (skill_dir / "references").mkdir(parents=True)
    (skill_dir / "references/clearance.md").write_text("# Clearance\n", encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(
        "---\nname: example\ndescription: test\n---\n"
        "Read [clearance](references/clearance.md) before delivery.\n"
        "Keep [remote](https://example.com/x.md) and [absolute](/srv/x.md) untouched.\n",
        encoding="utf-8",
    )
    skills = resolve_skill_directories([Path("skills/example")], tmp_path)

    expected = str((skill_dir / "references/clearance.md").resolve())
    text = load_skill_texts(tmp_path, skills)
    assert f"]({expected})" in text
    assert "](references/" not in text
    assert "](https://example.com/x.md)" in text
    assert "](/srv/x.md)" in text


def test_codex_catalog_uses_regular_tool_mode() -> None:
    """``tool_mode`` decides the request ``tools`` surface (ADR 0013).

    ``code_mode_only`` collapses everything into a single ``exec`` JavaScript
    sandbox tool; ``direct`` exposes ``apply_patch``/``exec_command``/
    ``view_image`` as ordinary tools, which is the surface the pipeline's tool
    binding and the canonical data contract assume.
    """

    catalog = INTEGRATION_ROOT / "runners/codex/model-catalog.json"
    document = json.loads(catalog.read_text(encoding="utf-8"))
    modes = {model.get("tool_mode") for model in document["models"]}
    assert modes == {"direct"}


def test_codex_context_window_comes_from_model_config() -> None:
    """The pipeline model config is the single source of truth for the window."""
    from types import SimpleNamespace

    from blender_universe.runners.codex import _model_overrides

    model = SimpleNamespace(
        id="gpt-5.4",
        api_mode="codex_responses",
        base_url="https://model.example/v1",
        api_key_env="MODEL_API_KEY",
        reasoning_effort="medium",
        context_length=917504,
    )
    overrides = _model_overrides(model, compact_threshold=0.85)
    assert "model_context_window=917504" in overrides
    assert "model_auto_compact_token_limit=779878" in overrides

    catalog = INTEGRATION_ROOT / "runners/codex/model-catalog.json"
    document = json.loads(catalog.read_text(encoding="utf-8"))
    entry = document["models"][0]
    assert entry["context_window"] == 917504
    assert entry["max_context_window"] == 1048576


def test_openclaw_compaction_trigger_uses_shared_threshold() -> None:
    from blender_universe.runners.openclaw import _compaction_trigger_bytes

    # 917,504 tokens * 0.85 * 2.4 measured bytes/token, matching the shared
    # compression ratio on JSON-heavy Blender workloads.
    assert _compaction_trigger_bytes(917504, 0.85) == 1871708


def test_codex_catalog_declares_no_extra_tool_surfaces() -> None:
    """Driver-adaptation §3: the request ``tools`` array stays minimal.

    The catalog is the only place a model can opt into Codex's orchestration
    tools: ``experimental_supported_tools`` adds the ``clock`` namespace and
    ``request_user_input_async``, and ``multi_agent_version`` adds the
    ``collaboration`` namespace. None of them belong to a Blender task, and each
    one widens the prefix-matched ``tools`` array away from Hermes' surface.
    """

    catalog = INTEGRATION_ROOT / "runners/codex/model-catalog.json"
    document = json.loads(catalog.read_text(encoding="utf-8"))
    for model in document["models"]:
        assert not model.get("experimental_supported_tools")
        assert not model.get("multi_agent_version")
        assert model.get("tool_mode") == "direct"


def test_openclaw_compaction_config_covers_mid_turn_pressure() -> None:
    """The byte guard alone is not enough: it only runs before a turn opens.

    A 64k-window run failed with "Newest session context cannot fit the
    model-context limit without splitting a tool frame" because one long tool loop
    grew past the window after the preflight check. ``midTurnPrecheck`` applies the
    same budget after each tool result.
    """
    from blender_universe.runners.openclaw import _compaction_settings

    class _Compression:
        enabled = True
        threshold = 0.75
        protect_last_n = 2
        keep_recent_tokens = 8000

    class _Model:
        context_length = 64000

    settings = _compaction_settings(_Compression(), _Model())

    assert settings["midTurnPrecheck"] == {"enabled": True}
    assert settings["maxActiveTranscriptBytes"] == int(64000 * 0.75 * 2.4)
    # The recent-token floor comes from config, not a runner constant: a floor
    # close to the post-reserve budget leaves no room for the next tool result.
    assert settings["keepRecentTokens"] == 8000
    assert settings["recentTurnsPreserve"] == 2

    class _Disabled(_Compression):
        enabled = False

    # Compaction off must stay off on both levers.
    assert _compaction_settings(_Disabled(), _Model())["midTurnPrecheck"] == {"enabled": False}
