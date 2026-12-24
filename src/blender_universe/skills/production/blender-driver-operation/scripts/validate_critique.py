#!/usr/bin/env python3
"""Validate a production critique ledger and public-render provenance."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

SCHEMA = "blender-universe-critique/v1"
SEVERITIES = {"critical", "major", "minor"}
DEFECT_STATUSES = {"open", "closed", "deferred"}
AUDIT_SCHEMA = "blender-driver-audit/v1"


def _integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _region_valid(value: Any) -> bool:
    if not isinstance(value, list) or len(value) != 4:
        return False
    numbers = all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in value)
    if not numbers:
        return False
    x1, y1, x2, y2 = value
    return 0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1


def _audit_renders(
    rows: list[dict[str, Any]],
    *,
    environment_id: str,
    workspace_root: Path | None = None,
) -> tuple[dict[str, dict[str, Any]], int, list[str]]:
    operations: dict[str, dict[str, Any]] = {}
    final_revision = 0
    errors: list[str] = []
    selected_rows = [row for row in rows if row.get("environment_id") == environment_id]
    if not selected_rows:
        errors.append(f"Audit has no records for environment {environment_id!r}")
    for index, row in enumerate(selected_rows):
        if row.get("schema") != AUDIT_SCHEMA:
            errors.append(f"Audit row {index} has an invalid schema")
        revision = row.get("scene_revision")
        if _integer(revision):
            final_revision = max(final_revision, revision)
        operation_id = row.get("operation_id")
        if not _text(operation_id):
            continue
        operation = operations.setdefault(operation_id, {})
        if row.get("event") == "tool.started":
            if operation:
                errors.append(f"operation {operation_id} has duplicate or out-of-order events")
            operation["tool"] = row.get("tool")
            operation["camera_id"] = row.get("camera_id")
            operation["state"] = "started"
        elif row.get("event") == "tool.completed":
            if (
                operation.get("state") != "started"
                or row.get("tool") != operation.get("tool")
            ):
                errors.append(f"operation {operation_id} has an inconsistent completion")
            operation["state"] = "completed"
            operation["scene_revision"] = row.get("scene_revision")
        elif row.get("event") == "tool.failed":
            operation["state"] = "failed"
        elif row.get("event") == "artifact.created" and row.get("artifact_kind") == "render":
            if operation.get("state") != "completed" or operation.get("tool") != "render":
                errors.append(f"operation {operation_id} has an orphan render artifact")
            if "artifact" in operation:
                errors.append(f"operation {operation_id} has duplicate render artifacts")
            if not _integer(row.get("bytes")) or row["bytes"] <= 0:
                errors.append(f"operation {operation_id} has an invalid artifact size")
            artifact = row.get("path")
            if not _text(artifact):
                errors.append(f"operation {operation_id} has an invalid artifact path")
            elif workspace_root is not None:
                root = workspace_root.resolve()
                candidate = (root / artifact).resolve()
                if not candidate.is_relative_to(root):
                    errors.append(f"operation {operation_id} artifact escapes the Workspace")
                elif not candidate.is_file():
                    errors.append(f"operation {operation_id} artifact is missing")
                else:
                    actual_size = candidate.stat().st_size
                    if actual_size != row.get("bytes"):
                        errors.append(f"operation {operation_id} artifact size does not match")
            operation["artifact"] = artifact
    return operations, final_revision, errors


def validate_ledger(
    document: Any,
    *,
    audit_rows: list[dict[str, Any]],
    environment_id: str,
    expected_requirement_ids: set[str],
    min_exit_views: int = 3,
    workspace_root: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return ["ledger must be a JSON object"]
    if document.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA!r}")

    revision = document.get("scene_revision")
    if not _integer(revision) or revision < 0:
        errors.append("scene_revision must be a non-negative integer")
        revision = -1
    round_number = document.get("round")
    if not _integer(round_number) or round_number < 2:
        errors.append("round must be an integer of at least 2")
        round_number = 0
    if document.get("exit_decision") != "ready":
        errors.append("exit_decision must be 'ready'")

    audit_renders, audit_revision, audit_errors = _audit_renders(
        audit_rows, environment_id=environment_id, workspace_root=workspace_root
    )
    errors.extend(audit_errors)
    raw_observations = document.get("observations")
    observations: dict[str, dict[str, Any]] = {}
    if not isinstance(raw_observations, list) or not raw_observations:
        errors.append("observations must be a non-empty list")
        raw_observations = []
    for index, observation in enumerate(raw_observations):
        prefix = f"observations[{index}]"
        if not isinstance(observation, dict):
            errors.append(f"{prefix} must be an object")
            continue
        observation_id = observation.get("id")
        if not _text(observation_id):
            errors.append(f"{prefix}.id must be non-empty")
            continue
        if observation_id in observations:
            errors.append(f"duplicate observation id: {observation_id}")
        observations[observation_id] = observation
        observation_round = observation.get("round")
        if not _integer(observation_round) or not 1 <= observation_round <= round_number:
            errors.append(f"observation {observation_id} has an invalid round")
        observation_revision = observation.get("scene_revision")
        if not _integer(observation_revision) or observation_revision < 0:
            errors.append(f"observation {observation_id} has an invalid scene_revision")
        operation_id = observation.get("operation_id")
        artifact = observation.get("artifact")
        if not _text(operation_id) or not _text(artifact):
            errors.append(f"observation {observation_id} needs operation_id and artifact")
            continue
        operation = audit_renders.get(operation_id)
        if (
            not operation
            or operation.get("tool") != "render"
            or operation.get("state") != "completed"
        ):
            errors.append(f"observation {observation_id} is not a completed public render")
        elif operation.get("artifact") != artifact:
            errors.append(f"observation {observation_id} artifact does not match Audit")
        elif operation.get("scene_revision") != observation_revision:
            errors.append(f"observation {observation_id} revision does not match Audit")

    for review_round in range(1, round_number + 1):
        round_operations: set[str] = set()
        round_artifacts: set[str] = set()
        round_revisions: set[int] = set()
        for observation in observations.values():
            if observation.get("round") != review_round or observation.get("valid") is not True:
                continue
            operation_id = observation.get("operation_id")
            artifact = observation.get("artifact")
            if not _text(operation_id) or not _text(artifact):
                continue
            operation = audit_renders.get(operation_id, {})
            camera_id = operation.get("camera_id")
            observation_revision = observation.get("scene_revision")
            if (
                operation.get("tool") == "render"
                and operation.get("state") == "completed"
                and operation.get("artifact") == artifact
                and operation.get("scene_revision") == observation_revision
                and _text(camera_id)
                and _text(operation_id)
                and _text(artifact)
                and _integer(observation_revision)
            ):
                round_operations.add(operation_id)
                round_artifacts.add(artifact)
                round_revisions.add(observation_revision)
        if min(len(round_operations), len(round_artifacts)) < min_exit_views:
            errors.append(
                f"review round {review_round} needs at least {min_exit_views} distinct "
                "valid public renders and artifacts"
            )
        if len(round_revisions) != 1:
            errors.append(f"review round {review_round} must observe one scene revision")

    round_revision_sequence = [
        {
            observation["scene_revision"]
            for observation in observations.values()
            if observation.get("round") == review_round
            and observation.get("valid") is True
            and _integer(observation.get("scene_revision"))
        }
        for review_round in range(1, round_number + 1)
    ]
    previous_revision: int | None = None
    for review_round, revisions in enumerate(round_revision_sequence, 1):
        if len(revisions) != 1:
            continue
        current_revision = next(iter(revisions))
        if previous_revision is not None and current_revision <= previous_revision:
            errors.append(f"review round {review_round} must advance scene_revision")
        previous_revision = current_revision

    first_complete_id = document.get("first_complete_view_id")
    first_complete = observations.get(first_complete_id) if _text(first_complete_id) else None
    if first_complete is None:
        errors.append("first_complete_view_id must reference an observation")
    elif first_complete.get("round") != 1 or first_complete.get("valid") is not True:
        errors.append("first complete observation must be valid and belong to round 1")

    raw_exit_ids = document.get("exit_view_ids")
    exit_ids: set[str] = set()
    exit_operations: set[str] = set()
    exit_artifacts: set[str] = set()
    if not isinstance(raw_exit_ids, list) or len(raw_exit_ids) < min_exit_views:
        errors.append(f"exit_view_ids must contain at least {min_exit_views} entries")
        raw_exit_ids = raw_exit_ids if isinstance(raw_exit_ids, list) else []
    for index, exit_id in enumerate(raw_exit_ids):
        if not _text(exit_id):
            errors.append(f"exit_view_ids[{index}] must be non-empty")
            continue
        if exit_id in exit_ids:
            errors.append(f"duplicate exit view id: {exit_id}")
        exit_ids.add(exit_id)
        observation = observations.get(exit_id)
        if observation is None:
            errors.append(f"exit view {exit_id} references an unknown observation")
        elif (
            observation.get("valid") is not True
            or observation.get("round") != round_number
            or observation.get("scene_revision") != revision
        ):
            errors.append(f"exit view {exit_id} is invalid, stale, or from an earlier round")
        else:
            operation_id = observation.get("operation_id")
            artifact = observation.get("artifact")
            if not _text(operation_id) or not _text(artifact):
                errors.append(f"exit view {exit_id} has invalid render evidence")
                continue
            if operation_id in exit_operations or artifact in exit_artifacts:
                errors.append(f"exit view {exit_id} aliases another render or artifact")
            exit_operations.add(operation_id)
            exit_artifacts.add(artifact)
    if revision != audit_revision:
        errors.append("ledger scene_revision is not the latest audited scene revision")

    raw_requirements = document.get("requirements")
    requirement_ids: set[str] = set()
    if not isinstance(raw_requirements, list) or not raw_requirements:
        errors.append("requirements must be a non-empty list")
        raw_requirements = []
    for index, requirement in enumerate(raw_requirements):
        prefix = f"requirements[{index}]"
        if not isinstance(requirement, dict):
            errors.append(f"{prefix} must be an object")
            continue
        requirement_id = requirement.get("id")
        if not _text(requirement_id):
            errors.append(f"{prefix}.id must be non-empty")
        elif requirement_id in requirement_ids:
            errors.append(f"duplicate requirement id: {requirement_id}")
        else:
            requirement_ids.add(requirement_id)
        if requirement.get("status") != "pass":
            errors.append(f"requirement {requirement_id or index} has not passed")
        view_id = requirement.get("view_id")
        if not _text(view_id) or view_id not in exit_ids:
            errors.append(f"requirement {requirement_id or index} must reference an exit view")
        if not _text(requirement.get("observation")):
            errors.append(f"requirement {requirement_id or index} needs a pixel observation")
        if requirement.get("localized") is True and not _region_valid(requirement.get("region")):
            errors.append(f"requirement {requirement_id or index} needs a normalized region")
    if requirement_ids != expected_requirement_ids:
        missing = sorted(expected_requirement_ids - requirement_ids)
        unexpected = sorted(requirement_ids - expected_requirement_ids)
        errors.append(
            f"requirements differ from Owner set; missing={missing}, unexpected={unexpected}"
        )

    raw_defects = document.get("defects")
    defect_ids: set[str] = set()
    closed_count = 0
    if not isinstance(raw_defects, list) or not raw_defects:
        errors.append("defects must be a non-empty list")
        raw_defects = []
    for index, defect in enumerate(raw_defects):
        prefix = f"defects[{index}]"
        if not isinstance(defect, dict):
            errors.append(f"{prefix} must be an object")
            continue
        defect_id = defect.get("id")
        if not _text(defect_id):
            errors.append(f"{prefix}.id must be non-empty")
            defect_id = str(index)
        elif defect_id in defect_ids:
            errors.append(f"duplicate defect id: {defect_id}")
        else:
            defect_ids.add(defect_id)
        severity = defect.get("severity")
        status = defect.get("status")
        if not _text(severity):
            severity = None
        if not _text(status):
            status = None
        if severity not in SEVERITIES:
            errors.append(f"defect {defect_id} has invalid severity")
        if status not in DEFECT_STATUSES:
            errors.append(f"defect {defect_id} has invalid status")
        discovery_id = defect.get("discovery_view_id")
        discovery = observations.get(discovery_id) if _text(discovery_id) else None
        if discovery is None or not _text(defect.get("observation")):
            errors.append(f"defect {defect_id} needs valid discovery evidence")
        if severity in {"critical", "major"} and status != "closed":
            errors.append(f"defect {defect_id} is unresolved at exit")
        if status == "deferred" and not _text(defect.get("rationale")):
            errors.append(f"deferred defect {defect_id} needs a rationale")
        if status == "closed":
            closed_count += 1
            found_round = defect.get("found_round")
            closed_round = defect.get("closed_round")
            correction_revision = defect.get("correction_revision")
            verification_id = defect.get("verification_view_id")
            verification = observations.get(verification_id) if _text(verification_id) else None
            if (
                not _integer(found_round)
                or discovery is None
                or discovery.get("round") != found_round
            ):
                errors.append(f"closed defect {defect_id} has inconsistent discovery round")
            if not (
                _integer(found_round) and _integer(closed_round) and closed_round > found_round
            ):
                errors.append(f"closed defect {defect_id} needs a later closure round")
            if (
                not _integer(correction_revision)
                or discovery is None
                or not _integer(discovery.get("scene_revision"))
                or correction_revision <= discovery["scene_revision"]
                or correction_revision > revision
            ):
                errors.append(f"closed defect {defect_id} has invalid correction_revision")
            if verification is None:
                errors.append(f"closed defect {defect_id} needs a verification view")
            elif (
                verification.get("valid") is not True
                or verification.get("round") != closed_round
                or not _integer(correction_revision)
                or not _integer(verification.get("scene_revision"))
                or verification["scene_revision"] < correction_revision
            ):
                errors.append(f"closed defect {defect_id} has stale verification evidence")
            if _integer(closed_round) and closed_round > round_number:
                errors.append(f"closed defect {defect_id} exceeds ledger round")
    if closed_count == 0:
        errors.append("at least one corrected and closed defect is required")
    return errors


def _load_audit(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid Audit JSON on line {line_number}: {error}") from error
        if not isinstance(row, dict):
            raise ValueError(f"Audit line {line_number} must be an object")
        rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--environment-id", required=True)
    parser.add_argument("--requirement", action="append", required=True)
    parser.add_argument("--min-exit-views", type=int, default=3)
    args = parser.parse_args()
    if args.min_exit_views < 1:
        parser.error("--min-exit-views must be positive")
    try:
        document = json.loads(args.ledger.read_text(encoding="utf-8"))
        audit_rows = _load_audit(args.audit)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    errors = validate_ledger(
        document,
        audit_rows=audit_rows,
        environment_id=args.environment_id,
        expected_requirement_ids=set(args.requirement),
        min_exit_views=args.min_exit_views,
        workspace_root=args.audit.parent.parent,
    )
    report = {
        "schema": "blender-universe-critique-gate/v1",
        "passed": not errors,
        "errors": errors,
    }
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if not errors else 2)


if __name__ == "__main__":
    main()
