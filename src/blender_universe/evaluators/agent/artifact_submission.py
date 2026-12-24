"""Per-task assessment tool registration; no user-maintained tool schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from pydantic import ValidationError

from blender_universe.contracts.files import atomic_write_json
from blender_universe.evaluators.agent.rubric import (
    DimensionAssessment,
    RuleAssessment,
    parse_artifact_assessment,
)

TOOL_NAME = "submit_artifact_assessment"
TOOLSET = "artifact-assessment"
RESULT_NAME = "artifact-assessment.json"


def assessment_schema(dimension_ids: tuple[str, ...], rule_ids: tuple[str, ...]) -> dict:
    def scores(ids, model):
        return {
            "type": "object",
            "properties": {key: model.model_json_schema() for key in ids},
            "required": list(ids),
            "additionalProperties": False,
        }

    return {
        "type": "object",
        "properties": {
            "dimensions": scores(dimension_ids, DimensionAssessment),
            "rule_results": scores(rule_ids, RuleAssessment),
        },
        "required": ["dimensions", "rule_results"],
        "additionalProperties": False,
    }


def prepare_submission_tool(
    home: Path, dimension_ids: tuple[str, ...], rule_ids: tuple[str, ...]
) -> None:
    atomic_write_json(home / "assessment-schema.json", assessment_schema(dimension_ids, rule_ids))


def read_submitted_assessment(home: Path) -> dict:
    path = home / RESULT_NAME
    if not path.is_file():
        raise ValueError("Evaluator ended without submitting an assessment")
    return json.loads(path.read_text(encoding="utf-8"))


def register(ctx: Any) -> None:
    # This plugin is installed only in the artifact evaluator's isolated home.
    from hermes_constants import get_hermes_home

    home = get_hermes_home()
    schema = json.loads((home / "assessment-schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)

    def submit(args: dict, **kwargs: Any) -> str:
        errors = sorted(validator.iter_errors(args), key=lambda e: str(list(e.path)))
        if errors:
            return json.dumps({
                "error": [{"path": list(error.path), "message": error.message} for error in errors]
            })
        # JSON Schema treats 2.0 as an integer; retain the domain's strict types too.
        try:
            assessment = parse_artifact_assessment(args)
        except ValidationError as error:
            return json.dumps({"error": str(error)})
        # Commit only a complete validated assessment, before normal tool-driven exit.
        atomic_write_json(home / RESULT_NAME, assessment.model_dump())
        return json.dumps({"submitted": True})

    ctx.register_tool(
        name=TOOL_NAME,
        toolset=TOOLSET,
        schema={
            "name": TOOL_NAME,
            "description": "Submit the complete artifact assessment and finish evaluation. "
            "Correct any returned validation errors before resubmitting.",
            "parameters": schema,
        },
        handler=submit,
        return_direct=True,
    )
