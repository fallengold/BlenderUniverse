"""Private rubric specification owned by AgentRubricEvaluator."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from blender_universe.contracts.tasks import HARBOR_MANIFEST_NAME, IDENTIFIER_PATTERN

if TYPE_CHECKING:
    from blender_universe.contracts.tasks import Task

STRICT = ConfigDict(extra="forbid", strict=True)
IDENTIFIER_RE = re.compile(IDENTIFIER_PATTERN)


def _is_identifier(value: str) -> bool:
    return IDENTIFIER_RE.fullmatch(value) is not None


class TaskCapabilities(BaseModel):
    """Rubric capability dimensions consumed by AgentRubricEvaluator."""

    model_config = STRICT

    primary: list[str] = Field(min_length=1)
    secondary: list[str]

    @model_validator(mode="after")
    def validate_capabilities(self) -> TaskCapabilities:
        all_capabilities = self.primary + self.secondary
        if any(not value or not _is_identifier(value) for value in all_capabilities):
            raise ValueError("capability IDs must be identifiers")
        if len(set(self.primary)) != len(self.primary):
            raise ValueError("primary capabilities must be unique")
        if len(set(self.secondary)) != len(self.secondary):
            raise ValueError("secondary capabilities must be unique")
        if set(self.primary) & set(self.secondary):
            raise ValueError("primary and secondary capabilities must be disjoint")
        return self


class TaskRule(BaseModel):
    """Acceptance rule consumed by AgentRubricEvaluator."""

    model_config = STRICT

    id: str = Field(min_length=1, pattern=IDENTIFIER_PATTERN)
    statement: str = Field(min_length=1)


class RubricTaskSpec(BaseModel):
    """Private rubric specification owned by rubric-based evaluators."""

    model_config = STRICT

    capabilities: TaskCapabilities
    rules: list[TaskRule] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_rule_ids(self) -> RubricTaskSpec:
        rule_ids = [rule.id for rule in self.rules]
        if len(set(rule_ids)) != len(rule_ids):
            raise ValueError("rule IDs must be unique")
        return self


def _rubric_spec_path(task: Task) -> Path:
    if task.source_path.name == HARBOR_MANIFEST_NAME:
        return task.source_path.parent / "tests" / "dataset" / "tasks" / task.id / "task.json"
    return task.source_path


def try_load_rubric_spec(task: Task) -> RubricTaskSpec | None:
    """Load RubricTaskSpec if declared by the task manifest; return None otherwise."""
    spec_path = _rubric_spec_path(task)
    if not spec_path.is_file():
        return None
    raw = json.loads(spec_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return None
    if "capabilities" not in raw and "rules" not in raw:
        return None
    return RubricTaskSpec.model_validate({
        k: raw[k] for k in ("capabilities", "rules") if k in raw
    })


def load_rubric_spec(task: Task) -> RubricTaskSpec:
    """Load required RubricTaskSpec for rubric-based evaluation."""
    spec = try_load_rubric_spec(task)
    if spec is None:
        raise ValueError(f"Task {task.id!r} does not define rubric capabilities and rules")
    return spec


class ArtifactDimension(BaseModel):
    model_config = STRICT

    statement: str = Field(min_length=1)


class ArtifactRubric(BaseModel):
    model_config = STRICT

    dimensions: dict[str, ArtifactDimension] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_dimension_ids(self) -> ArtifactRubric:
        invalid = [key for key in self.dimensions if not _is_identifier(key)]
        if invalid:
            raise ValueError(f"Artifact dimension IDs must be identifiers: {invalid}")
        if "task_fulfillment" not in self.dimensions:
            raise ValueError("Artifact Rubric requires task_fulfillment")
        return self

    def dimension_ids(self, target: Task | RubricTaskSpec) -> tuple[str, ...]:
        spec = target if isinstance(target, RubricTaskSpec) else load_rubric_spec(target)
        capabilities = spec.capabilities.primary + spec.capabilities.secondary
        undefined = sorted(set(capabilities) - set(self.dimensions))
        if undefined:
            raise ValueError(f"Artifact Rubric does not define capabilities: {undefined}")
        return ("task_fulfillment", *capabilities)


def load_artifact_rubric(path: Path) -> ArtifactRubric:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ArtifactRubric.model_validate(document)


class DimensionAssessment(BaseModel):
    model_config = STRICT

    score: float = Field(ge=0, le=10)
    reason: str = Field(min_length=1, pattern=r"\S")
    evidence: list[str]


class RuleAssessment(BaseModel):
    model_config = STRICT

    score: int = Field(ge=0, le=2)
    reason: str = Field(min_length=1, pattern=r"\S")
    evidence: list[str]


class ArtifactAssessment(BaseModel):
    model_config = STRICT

    dimensions: dict[str, DimensionAssessment] = Field(min_length=1)
    rule_results: dict[str, RuleAssessment] = Field(min_length=1)


class ArtifactEvaluationResult(ArtifactAssessment):
    pass


def parse_artifact_assessment(document: object) -> ArtifactAssessment:
    return ArtifactAssessment.model_validate(document)


def build_artifact_result(
    assessment: ArtifactAssessment,
    task: Task | RubricTaskSpec,
    rubric: ArtifactRubric,
) -> ArtifactEvaluationResult:
    spec = task if isinstance(task, RubricTaskSpec) else load_rubric_spec(task)
    expected_dimensions = set(rubric.dimension_ids(spec))
    actual_dimensions = set(assessment.dimensions)
    if actual_dimensions != expected_dimensions:
        raise ValueError(
            _describe_id_mismatch("Artifact dimension", expected_dimensions, actual_dimensions)
        )

    expected_rules = {rule.id for rule in spec.rules}
    actual_rules = set(assessment.rule_results)
    if actual_rules != expected_rules:
        raise ValueError(_describe_id_mismatch("Task Rule", expected_rules, actual_rules))

    return ArtifactEvaluationResult.model_validate(assessment.model_dump())


def _describe_id_mismatch(label: str, expected: set[str], actual: set[str]) -> str:
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    parts: list[str] = []
    if missing:
        parts.append(f"missing {missing}")
    if unexpected:
        parts.append(f"unexpected {unexpected}")
    return f"{label} IDs do not match task/rubric: {'; '.join(parts)}"
