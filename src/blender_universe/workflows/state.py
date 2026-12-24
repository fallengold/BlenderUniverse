from __future__ import annotations

from typing import Any

from blender_universe.contracts.files import atomic_write_json
from blender_universe.contracts.models import validate_document
from blender_universe.workspace import RunWorkspace, utc_now


class RunState:
    def __init__(self, workspace: RunWorkspace) -> None:
        now = utc_now()
        self.workspace = workspace
        self.document: dict[str, Any] = {
            "schema": "blender-universe-controller-run/v1",
            "task_id": workspace.task.id,
            "run_id": workspace.root.name,
            "environment_id": None,
            "status": "running",
            "stage": "created",
            "disposition": None,
            "critique_limit_reached": False,
            "started_at": now,
            "updated_at": now,
            "failure": None,
            "cleanup_errors": [],
        }
        self.write()

    def update(self, stage: str, **values: Any) -> None:
        self.document.update(values)
        self.document["stage"] = stage
        self.document["updated_at"] = utc_now()
        self.write()

    def cleanup_error(self, message: str) -> None:
        self.document["cleanup_errors"].append(message)
        self.document["updated_at"] = utc_now()
        self.write()

    def write(self) -> None:
        validate_document(self.document, "run-state")
        atomic_write_json(self.workspace.state_path, self.document)
