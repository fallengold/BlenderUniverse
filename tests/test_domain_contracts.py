from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError

from blender_universe.contracts import (
    CritiqueDecision,
    load_benchmark,
    load_task,
    parse_critique_decision,
    validate_benchmark_tasks,
)
from blender_universe.evaluators.agent.rubric import (
    ArtifactAssessment,
    ArtifactRubric,
    build_artifact_result,
    load_artifact_rubric,
    parse_artifact_assessment,
)

BENCHMARK_ROOT = Path(__file__).parent / "fixtures" / "benchmark"


def _write_task(
    root: Path,
    *,
    primary: list[str] | None = None,
    secondary: list[str] | None = None,
) -> Path:
    root.mkdir()
    (root / "task.md").write_text("# Build the requested object\n", encoding="utf-8")
    (root / "reference.txt").write_text("reference", encoding="utf-8")
    document = {
        "id": "task-001",
        "title": "Test Task",
        "subject": "object",
        "scale": "single_object",
        "difficulty": 1,
        "capabilities": {
            "primary": primary or ["A"],
            "secondary": secondary if secondary is not None else ["D", "F"],
        },
        "resources": [
            {
                "path": "reference.txt",
                "kind": "reference",
                "role": "shape",
                "source": "test",
                "license": "internal",
            }
        ],
        "rules": [{"id": "complete", "statement": "The object is complete."}],
    }
    task_path = root / "task.json"
    task_path.write_text(json.dumps(document), encoding="utf-8")
    return task_path


def _artifact_document(
    capability_scores: dict[str, float],
    *,
    rule_score: int = 2,
) -> dict[str, object]:
    dimensions = {
        "task_fulfillment": {
            "score": 8,
            "reason": "The requested result is complete.",
            "evidence": ["output.png"],
        }
    }
    dimensions.update({
        capability: {
            "score": score,
            "reason": f"Capability {capability} was inspected.",
            "evidence": ["output.png"],
        }
        for capability, score in capability_scores.items()
    })
    return {
        "dimensions": dimensions,
        "rule_results": {"complete": {
            "score": rule_score, "reason": "The requested object was inspected.",
            "evidence": ["output.png"],
        }},
    }


def test_load_task_reads_adjacent_instructions_and_accepts_file_or_directory(
    tmp_path: Path,
) -> None:
    task_path = _write_task(tmp_path / "task")

    from_file = load_task(task_path)
    from_directory = load_task(task_path.parent)

    assert from_file.instructions == "# Build the requested object"
    assert from_directory == from_file
    assert from_file.resources[0].path == "reference.txt"


def test_task_contract_rejects_duplicate_or_overlapping_capabilities(tmp_path: Path) -> None:
    from blender_universe.evaluators.agent.rubric import load_rubric_spec

    task_path = _write_task(tmp_path / "task", primary=["A"], secondary=["A"])

    with pytest.raises(ValidationError, match="must be disjoint"):
        load_rubric_spec(load_task(task_path))


def test_task_resource_description_is_optional(tmp_path: Path) -> None:
    task_path = _write_task(tmp_path / "task")
    assert load_task(task_path).resources[0].description == ""
    document = json.loads(task_path.read_text(encoding="utf-8"))
    document["resources"][0]["description"] = "Use for shape, not for materials."
    task_path.write_text(json.dumps(document), encoding="utf-8")
    assert load_task(task_path).resources[0].description == "Use for shape, not for materials."


def test_task_resource_must_be_local_to_its_task_package(tmp_path: Path) -> None:
    task_path = _write_task(tmp_path / "task")
    document = json.loads(task_path.read_text(encoding="utf-8"))
    document["resources"][0]["path"] = "../reference.txt"
    task_path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValidationError, match="must stay relative"):
        load_task(task_path)


def test_load_benchmark_resolves_both_rubrics() -> None:
    benchmark = load_benchmark(BENCHMARK_ROOT)
    from_file = load_benchmark(BENCHMARK_ROOT / "benchmark.yaml")

    assert benchmark.id == "test-benchmark"
    assert from_file == benchmark
    assert set(load_artifact_rubric(benchmark.artifact_rubric_path).model_dump()) == {"dimensions"}
    assert set(load_artifact_rubric(benchmark.artifact_rubric_path).dimensions) == (
        {"task_fulfillment", *"ABCDEF"}
    )


def test_benchmark_validation_rejects_empty_active_task_root(tmp_path: Path) -> None:
    benchmark_root = tmp_path / "benchmark"
    shutil.copytree(BENCHMARK_ROOT, benchmark_root)
    shutil.rmtree(benchmark_root / "tasks" / "test-task")

    with pytest.raises(ValueError, match="contains no active Tasks"):
        validate_benchmark_tasks(benchmark_root)


@pytest.mark.parametrize("primary,secondary", [
    (["A"], ["D", "F"]),
    (["A", "B"], ["D"]),
    (["A", "B", "C"], []),
])
def test_artifact_result_preserves_applicable_dimensions_without_aggregation(
    tmp_path: Path, primary: list[str], secondary: list[str],
) -> None:
    task = load_task(_write_task(tmp_path / "task", primary=primary, secondary=secondary))
    rubric = load_artifact_rubric(load_benchmark(BENCHMARK_ROOT).artifact_rubric_path)
    document = _artifact_document({key: 8 for key in primary + secondary})
    assessment = parse_artifact_assessment(document)

    result = build_artifact_result(assessment, task, rubric)

    assert rubric.dimension_ids(task) == ("task_fulfillment", *primary, *secondary)
    assert result.model_dump() == document
    assert set(result.model_dump()) == {"dimensions", "rule_results"}


@pytest.mark.parametrize("score", [0, 1, 2])
def test_rule_scores_are_preserved_without_acceptance_gate(tmp_path: Path, score: int) -> None:
    task_path = _write_task(tmp_path / "task")
    raw = json.loads(task_path.read_text(encoding="utf-8"))
    raw["rules"].append({"id": "execution.offline", "statement": "Use local resources."})
    task_path.write_text(json.dumps(raw), encoding="utf-8")
    task = load_task(task_path)
    document = _artifact_document({"A": 10, "D": 10, "F": 10}, rule_score=score)
    document["rule_results"]["execution.offline"] = {
        "score": score, "reason": "Retained offline observation", "evidence": [],
    }
    result = build_artifact_result(
        parse_artifact_assessment(document),
        task,
        load_artifact_rubric(load_benchmark(BENCHMARK_ROOT).artifact_rubric_path),
    )
    assert result.model_dump() == document


@pytest.mark.parametrize("section,missing,unexpected", [
    ("dimensions", "F", "unknown"),
    ("rule_results", "complete", "unknown"),
])
def test_artifact_result_requires_exact_dimension_and_rule_ids(
    tmp_path: Path, section: str, missing: str, unexpected: str,
) -> None:
    task = load_task(_write_task(tmp_path / "task"))
    rubric = load_artifact_rubric(load_benchmark(BENCHMARK_ROOT).artifact_rubric_path)
    document = _artifact_document({"A": 8, "D": 8, "F": 8})
    document[section][unexpected] = document[section].pop(missing)

    with pytest.raises(ValueError, match="IDs do not match"):
        build_artifact_result(parse_artifact_assessment(document), task, rubric)


def test_artifact_rubric_rejects_undefined_capability(tmp_path: Path) -> None:
    task = load_task(_write_task(tmp_path / "task", primary=["unknown"]))
    with pytest.raises(ValueError, match="does not define capabilities"):
        load_artifact_rubric(load_benchmark(BENCHMARK_ROOT).artifact_rubric_path).dimension_ids(task)


@pytest.mark.parametrize("dimensions,match", [
    ({"geometry": {"statement": "Inspect geometry."}}, "requires task_fulfillment"),
    ({"task_fulfillment": {"statement": "Inspect requirements.", "name": "duplicate"}},
     "Extra inputs are not permitted"),
    ({"task_fulfillment": {"statement": "Inspect requirements."},
      "capabilities": {"geometry": {"statement": "Inspect geometry."}}},
     "Field required"),
    ({"task_fulfillment": {"statement": "Inspect requirements."},
      "invalid key": {"statement": "Inspect geometry."}}, "must be identifiers"),
])
def test_artifact_rubric_requires_flat_statement_only_dimensions(
    dimensions: dict[str, object], match: str,
) -> None:
    with pytest.raises(ValidationError, match=match):
        ArtifactRubric.model_validate({"dimensions": dimensions})


def test_critique_contract_is_not_an_evaluation_union() -> None:
    decision = parse_critique_decision({
        "satisfied": False,
        "feedback": "Repair the unsupported joint.",
    })

    assert decision == CritiqueDecision(
        satisfied=False,
        feedback="Repair the unsupported joint.",
    )
    assert "role" not in CritiqueDecision.model_json_schema()["properties"]
    assert "role" not in ArtifactAssessment.model_json_schema()["properties"]


def test_contracts_reject_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        parse_artifact_assessment({
            "dimensions": {},
            "rule_results": {},
            "role": "artifact",
        })


def test_contracts_do_not_coerce_agent_output_types() -> None:
    with pytest.raises(ValidationError, match="valid boolean"):
        parse_critique_decision({"satisfied": "false", "feedback": "Repair it."})


@pytest.mark.parametrize("score", [True, False, "1", 1.0, -1, 3])
def test_artifact_rule_score_requires_integer_in_range(score: object) -> None:
    document = _artifact_document({"A": 8})
    document["rule_results"]["complete"]["score"] = score
    with pytest.raises(ValidationError):
        parse_artifact_assessment(document)


@pytest.mark.parametrize("score", [True, "8", -0.1, 10.1])
def test_artifact_dimension_score_requires_number_in_range(score: object) -> None:
    document = _artifact_document({"A": 8})
    document["dimensions"]["A"]["score"] = score
    with pytest.raises(ValidationError):
        parse_artifact_assessment(document)


@pytest.mark.parametrize("section,key", [("dimensions", "A"), ("rule_results", "complete")])
@pytest.mark.parametrize("field,value", [
    ("reason", ""), ("reason", "  "), ("reason", None),
    ("evidence", "output.png"), ("evidence", [1]),
])
def test_artifact_judgments_require_reason_and_evidence_list(
    section: str, key: str, field: str, value: object,
) -> None:
    document = _artifact_document({"A": 8})
    document[section][key][field] = value
    with pytest.raises(ValidationError):
        parse_artifact_assessment(document)


@pytest.mark.parametrize("field,value", [
    ("findings", []), ("confidence", 0.9), ("weighted_score", 8), ("outcome", "accepted"),
])
def test_artifact_result_rejects_removed_fields(field: str, value: object) -> None:
    document = _artifact_document({"A": 8})
    document[field] = value
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        parse_artifact_assessment(document)
