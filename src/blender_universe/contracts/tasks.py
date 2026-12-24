"""Core task production contract supporting legacy task.json and Harbor 1.4 layouts."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator

STRICT = ConfigDict(extra="forbid", strict=True)
IDENTIFIER_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]*$"
IDENTIFIER_RE = re.compile(IDENTIFIER_PATTERN)
HARBOR_MANIFEST_NAME = "task.toml"
LEGACY_MANIFEST_NAME = "task.json"
HARBOR_SCHEMA_VERSION = "1.4"
_LEGACY_EVALUATOR_KEYS = frozenset({
    "title",
    "subject",
    "scale",
    "difficulty",
    "capabilities",
    "rules",
})


class TaskResource(BaseModel):
    model_config = STRICT

    path: str = Field(min_length=1)
    kind: Literal["reference", "asset"]
    role: str = Field(min_length=1, pattern=IDENTIFIER_PATTERN)
    description: str = ""
    source: str = Field(min_length=1)
    license: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def validate_local_path(cls, value: str) -> str:
        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Task Resource path must stay relative to the Task directory")
        return value


class _PublicContext(BaseModel):
    """Strict schema for Harbor environment/inputs/public-context.json."""

    model_config = STRICT

    id: str = Field(min_length=1, pattern=IDENTIFIER_PATTERN)
    instructions: str = Field(min_length=1)
    resources: list[TaskResource]


class Task(BaseModel):
    """Pure production contract: id, instructions, and declared resources."""

    model_config = STRICT

    id: str = Field(min_length=1, pattern=IDENTIFIER_PATTERN)
    resources: list[TaskResource] = Field(default_factory=list)

    _instructions: str = PrivateAttr()
    _source_path: Path = PrivateAttr()
    _instruction_path: Path = PrivateAttr()
    _resource_root: Path = PrivateAttr()

    @property
    def source_path(self) -> Path:
        return self._source_path

    @property
    def instruction_path(self) -> Path:
        return self._instruction_path

    @property
    def resource_root(self) -> Path:
        return self._resource_root

    @property
    def instructions(self) -> str:
        return self._instructions


def load_task(path: Path) -> Task:
    manifest = _resolve_manifest(path)
    if manifest.name == HARBOR_MANIFEST_NAME:
        return _load_harbor_task(manifest)
    return _load_legacy_task(manifest)


def _resolve_manifest(path: Path) -> Path:
    task_dir = path if path.is_dir() else path.parent
    harbor_path = task_dir / HARBOR_MANIFEST_NAME
    legacy_path = task_dir / LEGACY_MANIFEST_NAME
    if harbor_path.is_file() and legacy_path.is_file():
        raise ValueError(f"Task directory cannot contain both task.toml and task.json: {task_dir}")
    if path.is_dir():
        return harbor_path if harbor_path.is_file() else legacy_path
    return path


def _parse_task_json(task_path: Path) -> Task:
    raw = json.loads(task_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Task manifest must be a JSON object: {task_path}")
    filtered = {k: v for k, v in raw.items() if k not in _LEGACY_EVALUATOR_KEYS}
    return Task.model_validate(filtered)


def _load_legacy_task(task_path: Path) -> Task:
    task_root = task_path.parent
    task = _parse_task_json(task_path)
    return _finalize_task(
        task,
        source_path=task_path,
        instruction_path=task_root / "task.md",
        resource_root=task_root,
    )


def _load_harbor_task(task_path: Path) -> Task:
    task_root = task_path.parent
    document = tomllib.loads(task_path.read_text(encoding="utf-8"))
    schema_version = document.get("schema_version")
    if schema_version != HARBOR_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported Harbor schema_version {schema_version!r} "
            f"(expected {HARBOR_SCHEMA_VERSION!r}): {task_path}"
        )
    metadata = document.get("metadata")
    if not isinstance(metadata, dict):
        raise ValueError(f"Harbor task.toml must contain a [metadata] table: {task_path}")
    source_task_id = metadata.get("source_task_id")
    if not isinstance(source_task_id, str) or not _is_identifier(source_task_id):
        raise ValueError(f"Harbor task.toml requires a valid metadata.source_task_id: {task_path}")

    inputs_dir = task_root / "environment" / "inputs"
    public_context_path = inputs_dir / "public-context.json"
    private_task_json = task_root / "tests" / "dataset" / "tasks" / source_task_id / "task.json"

    if not inputs_dir.is_dir():
        _raise_if_oci_only(document, task_root)
        raise ValueError(
            f"Harbor task is missing public environment/inputs directory: {task_root}"
        )

    if private_task_json.is_file():
        task = _parse_task_json(private_task_json)
        if task.id != source_task_id:
            raise ValueError(
                f"Harbor task.toml source_task_id {source_task_id!r} differs from "
                f"private task.json id {task.id!r}: {task_root}"
            )
        if public_context_path.is_file():
            public = _verify_public_context(public_context_path, expected_id=source_task_id)
            if public.resources != task.resources:
                raise ValueError(
                    f"Public public-context.json resources differ from private task.json: "
                    f"{task_root}"
                )
    elif public_context_path.is_file():
        public = _verify_public_context(public_context_path, expected_id=source_task_id)
        task = Task.model_validate({"id": public.id, "resources": public.resources})
    else:
        raise ValueError(
            f"Harbor task has neither tests/dataset/tasks/{source_task_id}/task.json "
            f"nor environment/inputs/public-context.json: {task_root}"
        )

    return _finalize_task(
        task,
        source_path=task_path,
        instruction_path=inputs_dir / "task.md",
        resource_root=inputs_dir,
    )


def _raise_if_oci_only(document: dict[str, Any], task_root: Path) -> None:
    env = document.get("environment")
    verifier = document.get("verifier")
    images = [
        ref
        for section in (env, verifier.get("environment") if isinstance(verifier, dict) else None)
        if isinstance(section, dict)
        and isinstance(ref := section.get("docker_image"), str)
        and ref
    ]
    if images:
        raise ValueError(
            f"Harbor task is OCI-only (no local environment/inputs); "
            f"materialize docker_image {', '.join(images)} first: {task_root}"
        )


def _verify_public_context(public_context_path: Path, *, expected_id: str) -> _PublicContext:
    inputs_dir = public_context_path.parent
    public = _PublicContext.model_validate_json(public_context_path.read_text(encoding="utf-8"))
    if public.id != expected_id:
        raise ValueError(
            f"Harbor public-context.json id {public.id!r} differs from expected {expected_id!r}"
        )
    task_md = inputs_dir / "task.md"
    if not task_md.is_file():
        raise ValueError(f"Harbor public inputs missing task.md: {inputs_dir}")
    if task_md.read_text(encoding="utf-8").strip() != public.instructions.strip():
        raise ValueError(f"Public task.md differs from frozen public-context.json: {inputs_dir}")
    return public


def _finalize_task(
    task: Task,
    *,
    source_path: Path,
    instruction_path: Path,
    resource_root: Path,
) -> Task:
    instructions = instruction_path.read_text(encoding="utf-8").strip()
    if not instructions:
        raise ValueError(f"Task instructions are empty: {instruction_path}")
    for resource in task.resources:
        resource_path = resource_root / resource.path
        if not resource_path.is_file():
            raise ValueError(f"Task resource does not exist: {resource_path}")
    task._instructions = instructions
    task._source_path = source_path.resolve()
    task._instruction_path = instruction_path.resolve()
    task._resource_root = resource_root.resolve()
    return task


def _is_identifier(value: str) -> bool:
    return IDENTIFIER_RE.fullmatch(value) is not None
