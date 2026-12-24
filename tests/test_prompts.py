from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from blender_universe.contracts.benchmarks import (
    Benchmark,
    load_benchmark,
)
from blender_universe.contracts.tasks import load_task
from blender_universe.evaluators.agent.prompt import artifact_evaluation_prompt
from blender_universe.evaluators.agent.rubric import load_artifact_rubric
from blender_universe.workflows.prompts import (
    critique_prompt,
    producer_feedback_prompt,
    producer_initial_prompt,
)
from blender_universe.workspace import RunWorkspace

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_FIXTURE = Path(__file__).parent / "fixtures" / "benchmark"


@pytest.fixture
def benchmark() -> Benchmark:
    return load_benchmark(BENCHMARK_FIXTURE)


@pytest.fixture
def workspace(tmp_path: Path) -> RunWorkspace:
    task_root = tmp_path / "source-task"
    task_root.mkdir()
    (task_root / "scene.md").write_text("scene", encoding="utf-8")
    (task_root / "task.md").write_text("Build the scene.\n", encoding="utf-8")
    (task_root / "task.json").write_text(
        json.dumps({
            "id": "prompt-test",
            "title": "Prompt test",
            "subject": "test",
            "scale": "single_object",
            "difficulty": 1,
            "capabilities": {"primary": ["A"], "secondary": ["B", "F"]},
            "resources": [
                {
                    "path": "scene.md",
                    "kind": "reference",
                    "role": "binding-scene-contract",
                    "source": "test",
                    "license": "test",
                }
            ],
            "rules": [{"id": "visible", "statement": "The scene is visible."}],
        }),
        encoding="utf-8",
    )
    task_json = tmp_path / "input/task/task.json"
    task_json.parent.mkdir(parents=True)
    task_json.write_text((task_root / "task.json").read_text(), encoding="utf-8")
    return RunWorkspace(
        root=tmp_path,
        task=load_task(task_root),
        task_json=task_json,
        prompt_path=tmp_path / "input/task/task.md",
        skills_by_role={},
    )


def test_role_prompts_render_task_resources_and_rubrics(
    workspace: RunWorkspace,
    benchmark: Benchmark,
) -> None:
    prompts = [
        producer_initial_prompt(workspace),
        critique_prompt(workspace, 1),
        artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    ),
    ]

    for prompt in prompts:
        assert f"# Run Workspace\n\n`{workspace.root.resolve()}`" in prompt
        assert "# Resources" in prompt
        assert "- **binding-scene-contract**: `input/task/scene.md`" in prompt
    feedback = producer_feedback_prompt(
        workspace,
        {"satisfied": False, "feedback": "Repair it."},
    )
    assert f"# Run Workspace\n\n`{workspace.root.resolve()}`" in feedback
    assert "# Task Rules" not in prompts[0]
    assert "# Task Rules" not in prompts[1]
    assert "# Task Rules" in prompts[2]
    assert "# Artifact Rubric" in prompts[2]
    assert "Assess form and semantic fidelity." in prompts[2]


def test_evaluators_keep_offline_observation_without_scoring_it(workspace, benchmark):
    import json
    raw = json.loads(workspace.task.source_path.read_text(encoding="utf-8"))
    raw["rules"].append({"id": "execution.offline", "statement": "Use local resources."})
    workspace.task.source_path.write_text(json.dumps(raw), encoding="utf-8")
    artifact = artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    )
    for prompt in (artifact,):
        assert "execution.offline is informational only, not a grading criterion" in prompt
        assert "lower any dimension score" in prompt
    rules = yaml.safe_load(artifact.split("# Task Rules\n\n```yaml\n")[1].split("\n```")[0])
    assert {rule["id"] for rule in rules} == {"visible", "execution.offline"}
    assert "Use submit_artifact_assessment" in artifact


def test_prompts_do_not_embed_raw_schema_or_agent_derived_outcome(
    workspace: RunWorkspace,
    benchmark: Benchmark,
) -> None:
    prompts = [
        critique_prompt(workspace, 1),
        artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    ),
    ]

    for prompt in prompts:
        assert '"$schema"' not in prompt
        assert "blender-driver-evaluation/v1" not in prompt
        assert '"role"' not in prompt
    assert '"weighted_score"' not in prompts[1]
    assert '"outcome"' not in prompts[1]
    assert '"findings"' not in prompts[1]
    assert '"confidence"' not in prompts[1]


def test_resources_section_handles_an_empty_resource_list(
    workspace: RunWorkspace,
) -> None:
    workspace.task.resources = []

    prompt = producer_initial_prompt(workspace)

    assert "# Resources\n\nNo resource files were provided." in prompt


def test_resource_description_is_rendered_in_role_prompts(workspace, benchmark):
    workspace.task.resources[0].description = "Use for shape; the surface may change."
    prompts = [
        producer_initial_prompt(workspace),
        critique_prompt(workspace, 1),
        artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    ),
    ]
    for prompt in prompts:
        assert (
            "- **binding-scene-contract**: `input/task/scene.md`\n"
            "  Use for shape; the surface may change."
        ) in prompt


@pytest.mark.parametrize("uses_blender_mcp", [False, True])
def test_artifact_prompt_identifies_the_actual_observation_mode(
    workspace, benchmark, uses_blender_mcp
):
    prompt = artifact_evaluation_prompt(
        workspace,
        load_artifact_rubric(benchmark.artifact_rubric_path),
        submission_path=workspace.root / "output/final.blend",
        uses_blender_mcp=uses_blender_mcp,
    )
    assert "Observation mode: retained_artifact" in prompt
    assert "`output/final.blend`" in prompt
    assert "Keep the submission and its resources unchanged" in prompt
    assert "under evaluation/" in prompt
    if uses_blender_mcp:
        assert "trace/evaluation-scene.json" in prompt
        assert "fresh Blender environment" in prompt
        assert "Open this file with command-line Blender" not in prompt
    else:
        assert "Open this file with command-line Blender" in prompt
        assert "Controller has loaded" not in prompt


def test_role_specific_behavior_lives_in_system_prompts() -> None:
    prompt_root = ROOT / "configs/prompts"
    producer = (prompt_root / "producer.md").read_text()
    artifact = (prompt_root / "artifact-evaluator.md").read_text()
    critique = (prompt_root / "critique.md").read_text()
    for prompt in (producer,):
        assert "coherent three-dimensional geometry" in prompt
        assert "Inspect actual results" in prompt
        assert "output/report.md" in prompt
        assert "reference-to-camera/frame/output" in prompt
        assert "external media" in prompt
        assert "locatable evidence" in prompt
        assert "requested paths" in prompt or "output/submission.blend" in prompt
        assert all(word not in prompt.lower() for word in ("grading", "scores", "controller"))
    assert "another bounded repair" in critique
    assert "causal geometry" in critique
    assert "Judge the delivered work independently" in artifact
    assert "without sufficient direct evidence remains unresolved" in artifact
    assert "Producer reports provide navigation" in artifact
    assert "Use submit_artifact_assessment" in artifact
    assert all("{{RUN_WORKSPACE}}" not in prompt for prompt in (
        producer, artifact, critique,
    ))


def test_reference_criteria_are_in_initial_evaluator_query(
    workspace: RunWorkspace,
    benchmark: Benchmark,
) -> None:
    criteria = {
        "reference_facts": {"ref-01": "Three supports surround the opening."},
        "checks": [{
            "rule_id": "visible",
            "reference_ids": ["ref-01"],
            "output_alignment": "Overhead view of the saved scene",
            "pass": "Opening and all three supports match.",
            "partial": "Opening exists with one support misplaced.",
            "fail": "Opening is missing.",
        }],
        "overall_checks": ["Check spatial continuity beyond the named anchors."],
    }
    destination = workspace.root / "input/evaluation/evaluator.json"
    destination.parent.mkdir(parents=True)
    destination.write_text(json.dumps(criteria), encoding="utf-8")

    prompt = artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    )

    embedded = prompt.split("# Reference-specific evaluation criteria\n\n```json\n", 1)[1]
    assert json.loads(embedded.split("\n```", 1)[0]) == criteria
    headings = [
        "# Artifact Rubric", "# Task Rules", "# Reference-specific evaluation criteria",
    ]
    assert [prompt.index(heading) for heading in headings] == sorted(
        prompt.index(heading) for heading in headings
    )
    rules_and_criteria = prompt.split("# Task Rules", 1)[1]
    assert rules_and_criteria.count("\n# ") == 1
    assert "Three supports surround the opening." not in producer_initial_prompt(workspace)
    assert "# Task Rules" not in producer_initial_prompt(workspace)
    assert "The scene is visible." in prompt
    assert "Use submit_artifact_assessment" in prompt
    assert "# Output shape" not in prompt


def test_reference_criteria_accept_private_and_benchmark_specific_information(
    workspace: RunWorkspace, benchmark: Benchmark,
) -> None:
    criteria = {
        "private_reference": "input/evaluation/reference-answer.blend",
        "comparison": {"reference_frame": 24, "required_contact": "both feet"},
    }
    destination = workspace.root / "input/evaluation/evaluator.json"
    destination.parent.mkdir(parents=True)
    destination.write_text(json.dumps(criteria), encoding="utf-8")

    prompt = artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    )

    embedded = prompt.split("# Reference-specific evaluation criteria\n\n```json\n", 1)[1]
    assert json.loads(embedded.split("\n```", 1)[0]) == criteria
    assert "reference-answer.blend" not in producer_initial_prompt(workspace)


def test_artifact_prompt_uses_submission_tool_and_flat_applicable_rubric(
    workspace: RunWorkspace, benchmark: Benchmark,
) -> None:
    prompt = artifact_evaluation_prompt(
        workspace, load_artifact_rubric(benchmark.artifact_rubric_path)
    )
    rendered = prompt.split("# Artifact Rubric\n\n```yaml\n", 1)[1].split("\n```", 1)[0]
    dimensions = yaml.safe_load(rendered)["dimensions"]
    assert set(dimensions) == {"task_fulfillment", "A", "B", "F"}
    assert all(set(value) == {"statement"} for value in dimensions.values())
    assert "Use submit_artifact_assessment" in prompt
    assert "# Output shape" not in prompt
    assert "Return exactly one JSON object" not in prompt
    assert "required" not in dimensions
    assert "reason" in prompt
    assert "evidence" in prompt
    assert "0 = not satisfied, 1 = partially satisfied, 2 = fully satisfied" in prompt
    assert "fail/partial/pass criteria to 0/1/2" in prompt
    assert "Inspect missing evidence before concluding a requirement is absent" in prompt
