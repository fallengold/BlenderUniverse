"""Rubric-based artifact evaluation prompt owned by AgentRubricEvaluator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from blender_universe.evaluators.agent.rubric import load_rubric_spec
from blender_universe.workflows.prompts import (
    json_block,
    resources_section,
    workspace_section,
    yaml_block,
)

if TYPE_CHECKING:
    from blender_universe.evaluators.agent.rubric import ArtifactRubric
    from blender_universe.workspace import RunWorkspace


_OFFLINE_SCORING_NOTE = (
    "\n\nexecution.offline is informational only, not a grading criterion. Do not require "
    "historical offline proof, lower any dimension score, or reject the artifact because "
    "of it. Keep the observation as unverified when evidence is absent; do not infer compliance."
)


def _reference_criteria(workspace: RunWorkspace) -> list[str]:
    path = workspace.root / "input/evaluation/evaluator.json"
    if not path.is_file():
        return []
    criteria = json.loads(path.read_text(encoding="utf-8"))
    return ["# Reference-specific evaluation criteria\n\n" + json_block(criteria)]


def artifact_evaluation_prompt(
    workspace: RunWorkspace,
    rubric: ArtifactRubric,
    *,
    submission_path: Path | None = None,
    uses_blender_mcp: bool = False,
) -> str:
    spec = load_rubric_spec(workspace.task)
    dimensions = {
        key: rubric.dimensions[key].model_dump()
        for key in rubric.dimension_ids(spec)
    }
    rules = [rule.model_dump() for rule in spec.rules]
    rules_section = "# Task Rules\n\n" + yaml_block(rules)
    return "\n\n".join([
        workspace_section(workspace),
        "# Artifact Evaluation",
        (
            "# Submission\n\nObservation mode: retained_artifact.\n\n"
            f"`{submission_path.relative_to(workspace.root)}`\n\n"
            + (
                "The Controller has loaded this file in a fresh Blender environment. "
                "Use trace/evaluation-scene.json as its initial observation and bind subsequent "
                "evidence to this environment's ID and scene revision. "
                if uses_blender_mcp
                else "Open this file with command-line Blender. Bind observations to the input "
                "file and the inspection process that produced them. "
            )
            + "Keep the submission and its resources unchanged. Write inspection scripts, "
            "facts and CLI renders under evaluation/; retain Driver observations at their "
            "returned paths."
            if submission_path is not None
            else "Inspect the retained submission evidence."
        ),
        "# User task\n\n" + workspace.task.instructions,
        resources_section(workspace),
        "# Artifact Rubric\n\n" + yaml_block({"dimensions": dimensions}),
        rules_section,
        *_reference_criteria(workspace),
        (
            "Use submit_artifact_assessment to submit the completed assessment. "
            "Score each Rule with an integer: 0 = not satisfied, 1 = partially satisfied, "
            "2 = fully satisfied. Where supplied, map fail/partial/pass criteria to 0/1/2 "
            "respectively. Explain satisfied and unmet anchors in reason and cite the "
            "reference, output view/frame, or scene observation in evidence. "
            "Record localized quality defects under their relevant dimension; a Rule score "
            "of 2 does not mean flawless visual quality. Inspect missing evidence before "
            "concluding a requirement is absent, and state any remaining uncertainty in reason. "
            "Do not add a total score, acceptance decision, findings, or confidence."
        ) + (
            _OFFLINE_SCORING_NOTE
            if any(rule.id == "execution.offline" for rule in spec.rules)
            else ""
        ),
    ])
