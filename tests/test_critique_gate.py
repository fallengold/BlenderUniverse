from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_validator() -> ModuleType:
    path = ROOT / (
        "src/blender_universe/skills/production/"
        "blender-driver-operation/scripts/validate_critique.py"
    )
    spec = importlib.util.spec_from_file_location("validate_critique", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATOR = _load_validator()
EXPECTED_REQUIREMENTS = {"localized-wear"}


def _validate(ledger: dict[str, Any], audit: list[dict[str, Any]]) -> list[str]:
    return VALIDATOR.validate_ledger(
        ledger,
        audit_rows=audit,
        environment_id="env-test",
        expected_requirement_ids=EXPECTED_REQUIREMENTS,
    )


def _render_audit(operation_id: str, artifact: str, revision: int) -> list[dict[str, Any]]:
    common = {
        "schema": "blender-driver-audit/v1",
        "environment_id": "env-test",
    }
    return [
        {
            **common,
            "event": "tool.started",
            "operation_id": operation_id,
            "tool": "render",
            "camera_id": f"Camera-{operation_id}",
        },
        {
            **common,
            "event": "tool.completed",
            "operation_id": operation_id,
            "tool": "render",
            "scene_revision": revision,
        },
        {
            **common,
            "event": "artifact.created",
            "operation_id": operation_id,
            "artifact_kind": "render",
            "path": artifact,
            "bytes": 123,
        },
    ]


def _candidate() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    observations = [
        ("hero-r1", "op-hero-r1", "trace/artifacts/hero-r1.png", 1, 1),
        ("rear-r1", "op-rear-r1", "trace/artifacts/rear-r1.png", 1, 1),
        ("material-r1", "op-material-r1", "trace/artifacts/material-r1.png", 1, 1),
        ("hero-r2", "op-hero-r2", "trace/artifacts/hero-r2.png", 2, 2),
        ("rear-r2", "op-rear-r2", "trace/artifacts/rear-r2.png", 2, 2),
        ("material-r2", "op-material-r2", "trace/artifacts/material-r2.png", 2, 2),
    ]
    ledger = {
        "schema": "blender-universe-critique/v1",
        "scene_revision": 2,
        "round": 2,
        "first_complete_view_id": "hero-r1",
        "observations": [
            {
                "id": view_id,
                "round": round_number,
                "operation_id": operation_id,
                "artifact": artifact,
                "scene_revision": revision,
                "valid": True,
            }
            for view_id, operation_id, artifact, revision, round_number in observations
        ],
        "exit_view_ids": ["hero-r2", "rear-r2", "material-r2"],
        "requirements": [
            {
                "id": "localized-wear",
                "status": "pass",
                "view_id": "material-r2",
                "observation": "Exposed metal is confined to rim and fastener edges.",
                "localized": True,
                "region": [0.2, 0.2, 0.8, 0.8],
            }
        ],
        "defects": [
            {
                "id": "D1",
                "severity": "major",
                "status": "closed",
                "discovery_view_id": "hero-r1",
                "observation": "The first render reads as one uniform material.",
                "found_round": 1,
                "closed_round": 2,
                "correction_revision": 2,
                "verification_view_id": "material-r2",
            }
        ],
        "exit_decision": "ready",
    }
    audit = [
        row
        for _view_id, operation_id, artifact, revision, _round in observations
        for row in _render_audit(operation_id, artifact, revision)
    ]
    return ledger, audit


def test_valid_ledger_closes_a_revision_bound_correction() -> None:
    ledger, audit = _candidate()
    assert _validate(ledger, audit) == []


def test_stale_exit_views_fail_after_a_later_scene_mutation() -> None:
    ledger, audit = _candidate()
    audit.extend(
        [
            {
                "schema": "blender-driver-audit/v1",
                "environment_id": "env-test",
                "event": "tool.started",
                "operation_id": "op-late-mutation",
                "tool": "execute_blender_code",
            },
            {
                "schema": "blender-driver-audit/v1",
                "environment_id": "env-test",
                "event": "tool.completed",
                "operation_id": "op-late-mutation",
                "tool": "execute_blender_code",
                "scene_revision": 3,
            },
        ]
    )
    errors = _validate(ledger, audit)
    assert "ledger scene_revision is not the latest audited scene revision" in errors


def test_every_review_round_requires_a_complete_distinct_view_set() -> None:
    ledger, audit = _candidate()
    ledger["observations"] = [
        observation
        for observation in ledger["observations"]
        if observation["id"] != "rear-r1"
    ]
    errors = _validate(ledger, audit)
    assert (
        "review round 1 needs at least 3 distinct valid public renders and artifacts" in errors
    )


def test_review_rounds_must_advance_scene_revision() -> None:
    ledger, audit = _candidate()
    ledger["round"] = 3
    ledger["exit_view_ids"] = []
    for source in copy.deepcopy(ledger["observations"][-3:]):
        source["id"] = source["id"].replace("r2", "r3")
        source["round"] = 3
        source["operation_id"] = source["operation_id"].replace("r2", "r3")
        source["artifact"] = source["artifact"].replace("r2", "r3")
        ledger["observations"].append(source)
        ledger["exit_view_ids"].append(source["id"])
        audit.extend(
            _render_audit(source["operation_id"], source["artifact"], source["scene_revision"])
        )
    ledger["requirements"][0]["view_id"] = "material-r3"
    errors = _validate(ledger, audit)
    assert "review round 3 must advance scene_revision" in errors


def test_open_major_defect_and_failed_requirement_block_ready() -> None:
    ledger, audit = _candidate()
    ledger["requirements"][0]["status"] = "fail"
    ledger["defects"][0]["status"] = "open"
    errors = _validate(ledger, audit)
    assert "requirement localized-wear has not passed" in errors
    assert "defect D1 is unresolved at exit" in errors
    assert "at least one corrected and closed defect is required" in errors


def test_execute_code_render_cannot_impersonate_public_render() -> None:
    ledger, audit = _candidate()
    forged = copy.deepcopy(audit)
    forged[0]["tool"] = "execute_blender_code"
    errors = _validate(ledger, forged)
    assert "observation hero-r1 is not a completed public render" in errors


def test_closed_defect_requires_a_later_round_and_revision() -> None:
    ledger, audit = _candidate()
    ledger["defects"][0]["closed_round"] = 1
    ledger["defects"][0]["correction_revision"] = 1
    errors = _validate(ledger, audit)
    assert "closed defect D1 needs a later closure round" in errors
    assert "closed defect D1 has invalid correction_revision" in errors


def test_localized_requirement_requires_a_normalized_region() -> None:
    ledger, audit = _candidate()
    ledger["requirements"][0]["region"] = [0.8, 0.2, 0.2, 0.9]
    errors = _validate(ledger, audit)
    assert "requirement localized-wear needs a normalized region" in errors


def test_malformed_closure_fields_return_errors_instead_of_crashing() -> None:
    ledger, audit = _candidate()
    ledger["defects"][0]["found_round"] = None
    ledger["defects"][0]["closed_round"] = 2
    ledger["defects"][0]["correction_revision"] = "two"
    errors = _validate(ledger, audit)
    assert "closed defect D1 has inconsistent discovery round" in errors
    assert "closed defect D1 needs a later closure round" in errors
    assert "closed defect D1 has invalid correction_revision" in errors


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("first_complete_view_id",), []),
        (("observations", 3, "artifact"), {}),
        (("requirements", 0, "view_id"), []),
        (("defects", 0, "severity"), []),
        (("defects", 0, "status"), {}),
    ],
)
def test_unhashable_json_fields_return_errors(path: tuple[Any, ...], value: Any) -> None:
    ledger, audit = _candidate()
    target: Any = ledger
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    assert _validate(ledger, audit)


def test_exit_views_cannot_alias_one_render_or_artifact() -> None:
    ledger, audit = _candidate()
    source = ledger["observations"][1]
    for observation in ledger["observations"][2:]:
        observation["operation_id"] = source["operation_id"]
        observation["artifact"] = source["artifact"]
    errors = _validate(ledger, audit)
    assert any("aliases another render or artifact" in error for error in errors)


def test_same_camera_object_may_be_repositioned_between_public_renders() -> None:
    ledger, audit = _candidate()
    for row in audit:
        if row["event"] == "tool.started":
            row["camera_id"] = "Camera"
    assert _validate(ledger, audit) == []


def test_owner_requirement_set_prevents_omitting_a_difficult_requirement() -> None:
    ledger, audit = _candidate()
    errors = VALIDATOR.validate_ledger(
        ledger,
        audit_rows=audit,
        environment_id="env-test",
        expected_requirement_ids={"localized-wear", "glass-readable"},
    )
    assert any("missing=['glass-readable']" in error for error in errors)


def test_extreme_region_number_returns_an_error_without_overflow() -> None:
    ledger, audit = _candidate()
    ledger["requirements"][0]["region"] = [0, 0, 10**10000, 1]
    errors = _validate(ledger, audit)
    assert "requirement localized-wear needs a normalized region" in errors


def test_workspace_artifact_size_is_checked_against_audit(tmp_path: Path) -> None:
    artifact = tmp_path / "trace/artifacts/render.png"
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"render-one")
    audit = _render_audit("op-render", "trace/artifacts/render.png", 1)
    audit[-1]["bytes"] = artifact.stat().st_size

    _operations, _revision, errors = VALIDATOR._audit_renders(
        audit, environment_id="env-test", workspace_root=tmp_path
    )
    assert errors == []

    artifact.write_bytes(b"render-two-larger")
    _operations, _revision, errors = VALIDATOR._audit_renders(
        audit, environment_id="env-test", workspace_root=tmp_path
    )
    assert "operation op-render artifact size does not match" in errors

    artifact.unlink()
    _operations, _revision, errors = VALIDATOR._audit_renders(
        audit, environment_id="env-test", workspace_root=tmp_path
    )
    assert "operation op-render artifact is missing" in errors


def test_other_environments_do_not_change_selected_render_identity_or_revision() -> None:
    ledger, audit = _candidate()
    other = _render_audit("op-hero-r2", "trace/artifacts/other.png", 999)
    for row in other:
        row["environment_id"] = "env-evaluator"
    assert _validate(ledger, audit + other) == []


def test_missing_selected_environment_returns_a_clear_error() -> None:
    ledger, audit = _candidate()
    errors = VALIDATOR.validate_ledger(
        ledger,
        audit_rows=audit,
        environment_id="env-absent",
        expected_requirement_ids=EXPECTED_REQUIREMENTS,
    )
    assert "Audit has no records for environment 'env-absent'" in errors
