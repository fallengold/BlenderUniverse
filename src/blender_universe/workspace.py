from __future__ import annotations

import json
import shutil
import stat
import subprocess
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import yaml

from blender_universe.contracts.benchmarks import Benchmark
from blender_universe.contracts.models import (
    RoleStage,
    RuntimeConfig,
    render_system_prompt,
)
from blender_universe.contracts.tasks import HARBOR_MANIFEST_NAME, Task


def copytree_writable(
    source: Path,
    destination: Path,
    *,
    ignore: Callable[[str, list[str]], Iterable[str]] | None = None,
) -> None:
    """Copy a directory tree without inheriting read-only file or directory modes."""
    shutil.copytree(source, destination, copy_function=shutil.copyfile, ignore=ignore)
    for path in (destination, *destination.rglob("*")):
        if path.is_dir() and not path.is_symlink():
            path.chmod(path.stat().st_mode | stat.S_IWUSR)


@dataclass(frozen=True)
class SkillIdentity:
    name: str
    path: str

    def as_dict(self) -> dict[str, str]:
        return {"name": self.name, "path": self.path}


@dataclass(frozen=True)
class RunWorkspace:
    root: Path
    task: Task
    task_json: Path
    prompt_path: Path
    skills_by_role: dict[str, list[SkillIdentity]]
    metadata_root: Path | None = None
    record_root: Path | None = None

    @property
    def state_path(self) -> Path:
        return self.root / "orchestration/run.json"

    @property
    def trajectory_dir(self) -> Path:
        return (self.record_root or self.root) / "trajectories"

    def trajectory_path(self, role: str) -> Path:
        return self.trajectory_dir / f"{role}.json"

    @property
    def trajectory_media_dir(self) -> Path:
        return (self.record_root or self.root) / "trajectory-media"

    def system_prompt_path(self, role: str) -> Path:
        return (self.metadata_root or self.root / "input") / "system-prompts" / f"{role}.md"


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def allocate_run_workspace(
    *,
    run_root: Path,
    task_path: Path,
    task: Task,
    benchmark: Benchmark,
    runtime: RuntimeConfig,
    integration_root: Path,
    extra_stages: Mapping[str, RoleStage] | None = None,
    include_workflow_stages: bool = True,
) -> RunWorkspace:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    root = run_root.resolve() / task.id / timestamp
    root.mkdir(parents=True, exist_ok=False)
    # Explicit artifact protocols may carry answer locations. Retain the full
    # control record outside the Producer workspace rather than publishing it
    # as an input or pretending a redacted file is executable configuration.
    explicit_evaluator = runtime.evaluation is not None and runtime.evaluation.evaluator is not None
    metadata_root = run_root.resolve().parent / "control" / run_root.name / task.id / timestamp
    metadata_root.mkdir(parents=True, exist_ok=False)
    (root / "input").mkdir()
    if explicit_evaluator:
        (root / "input/PUBLIC_VIEW.md").write_text(
            "# Producer input view\n\n"
            "Only input/task contains task inputs and declared resources. "
            "Runtime and benchmark scoring configuration are Controller records, "
            "not task inputs. This view is not a runtime configuration.\n",
            encoding="utf-8",
        )
    (metadata_root / "source-runtime-config.yaml").write_text(
        yaml.safe_dump(runtime.model_dump(mode="json", exclude_none=True), sort_keys=False),
        encoding="utf-8",
    )
    for relative in (
        "input/task",
        "work",
        "output",
        "trace",
        "trajectories",
        "trajectory-media",
        "evaluation",
        "orchestration/critique-homes",
        "orchestration/driver-state",
    ):
        (root / relative).mkdir(parents=True, exist_ok=True)

    task_source = task.source_path
    prompt_path = root / "input/task/task.md"
    shutil.copyfile(task.instruction_path, prompt_path)

    frozen_runtime = runtime.model_dump(mode="json", exclude_none=True)
    frozen_runtime["benchmark"] = "benchmark/benchmark.yaml"
    stages_by_role: dict[str, RoleStage] = (
        {
            role: stage
            for role in ("producer", "critique")
            if (stage := getattr(runtime.workflow, role)) is not None
        }
        if include_workflow_stages
        else {}
    )
    if extra_stages:
        stages_by_role.update(extra_stages)
    for role, stage in stages_by_role.items():
        destination = metadata_root / "system-prompts" / f"{role}.md"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            render_system_prompt(stage.system_prompt).rstrip() + "\n",
            encoding="utf-8",
        )
        frozen_ref = {"path": f"system-prompts/{role}.md"}
        if role in frozen_runtime.get("workflow", {}):
            frozen_runtime["workflow"][role]["system_prompt"] = frozen_ref
        elif (
            extra_stages
            and role in extra_stages
            and isinstance(frozen_runtime.get("evaluation"), dict)
            and isinstance(frozen_runtime["evaluation"].get("evaluator"), dict)
        ):
            frozen_runtime["evaluation"]["evaluator"]["system_prompt"] = frozen_ref
    if not include_workflow_stages:
        frozen_runtime.pop("workflow", None)
    runtime_config_path = metadata_root / "runtime-config.yaml"
    runtime_config_path.write_text(
        yaml.safe_dump(frozen_runtime, sort_keys=False), encoding="utf-8"
    )

    benchmark_path = runtime.benchmark
    benchmark_root = benchmark_path.parent
    (metadata_root / "benchmark").mkdir(parents=True, exist_ok=True)
    (metadata_root / "benchmark/benchmark.yaml").write_text(
        yaml.safe_dump(benchmark.model_dump(mode="json", exclude_none=True), sort_keys=False),
        encoding="utf-8",
    )
    rubric_paths = (benchmark.rubrics.artifact,) if benchmark.rubrics is not None else ()
    for rubric_path in rubric_paths:
        source = benchmark_root / rubric_path
        destination = metadata_root / "benchmark" / rubric_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    source_metadata = benchmark_source_metadata(benchmark_root)
    if source_metadata is not None:
        (metadata_root / "benchmark/source.yaml").write_text(
            yaml.safe_dump(source_metadata, sort_keys=False), encoding="utf-8"
        )

    for resource in task.resources:
        source = Path(resource.path)
        if not source.is_absolute():
            source = task.resource_root / source
        source = source.resolve(strict=True)
        if not source.is_file():
            raise ValueError(f"Task resource is not a regular file: {source}")
        destination = root / "input/task" / resource.path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)

    role_dirs = {
        role: list(stage.skills or [])
        for role, stage in stages_by_role.items()
    }
    skills_by_role = {
        role: resolve_skill_directories(paths, integration_root)
        for role, paths in role_dirs.items()
    }
    task_json = metadata_root / "task.json"
    if task_source.name == HARBOR_MANIFEST_NAME:
        task_json.write_text(
            json.dumps(task.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    else:
        shutil.copyfile(task_source, task_json)
    return RunWorkspace(
        root, task, task_json, prompt_path, skills_by_role, metadata_root,
    )


def benchmark_source_metadata(benchmark_root: Path) -> dict[str, str] | None:
    repository_root = _git_output(benchmark_root, "rev-parse", "--show-toplevel")
    if repository_root is None:
        return None
    root = Path(repository_root).resolve()
    if not benchmark_root.resolve().is_relative_to(root):
        return None
    if (root / "src/blender_universe").is_dir():
        return None

    repository = _require_git_output(root, "remote", "get-url", "origin")
    revision = _git_output(root, "config", "--get", "pipeline.requestedRevision")
    if revision is None:
        raise ValueError(f"Benchmark repository lacks requested revision metadata: {root}")
    dirty = _git_output(root, "status", "--porcelain", "--untracked-files=all")
    if dirty is not None:
        raise ValueError(f"Benchmark repository checkout has local changes: {root}")

    commit = _require_git_output(root, "rev-parse", "HEAD")
    return {
        "repository": _sanitize_repository_url(repository),
        "commit": commit,
        "revision": revision,
    }


def _git_output(directory: Path, *arguments: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *arguments],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return None
    if result.returncode != 0:
        return None
    value = result.stdout.strip()
    return value or None


def _require_git_output(directory: Path, *arguments: str) -> str:
    value = _git_output(directory, *arguments)
    if value is None:
        command = " ".join(arguments)
        raise ValueError(
            f"Benchmark repository Git metadata is unavailable ({command}): {directory}"
        )
    return value


def _sanitize_repository_url(repository: str) -> str:
    parsed = urlsplit(repository)
    if parsed.scheme not in {"http", "https"} or "@" not in parsed.netloc:
        return repository
    host = parsed.netloc.rsplit("@", 1)[1]
    return urlunsplit((parsed.scheme, host, parsed.path, parsed.query, parsed.fragment))


def resolve_skill_directories(
    configured_paths: list[Path], integration_root: Path
) -> list[SkillIdentity]:
    identities: list[SkillIdentity] = []
    seen_names: set[str] = set()
    root = integration_root.resolve()
    for configured_path in configured_paths:
        if configured_path.is_absolute():
            raise ValueError(
                f"skill path must be relative to Integration Workspace: {configured_path}"
            )
        directory = (root / configured_path).resolve(strict=True)
        if not directory.is_relative_to(root) or not directory.is_dir():
            raise ValueError(f"skill directory escapes Integration Workspace: {configured_path}")
        skill_md = directory / "SKILL.md"
        if not skill_md.is_file():
            raise ValueError(f"skill directory lacks SKILL.md: {configured_path}")
        name = _skill_name(skill_md)
        if name in seen_names:
            raise ValueError(f"duplicate skill name for one role: {name}")
        seen_names.add(name)
        identities.append(
            SkillIdentity(
                name=name,
                path=directory.relative_to(root).as_posix(),
            )
        )
    return identities


def _skill_name(skill_md: Path) -> str:
    content = skill_md.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        raise ValueError(f"skill lacks YAML frontmatter: {skill_md}")
    try:
        frontmatter = content.split("---\n", 2)[1]
        document = yaml.safe_load(frontmatter)
    except (IndexError, yaml.YAMLError) as error:
        raise ValueError(f"invalid skill frontmatter: {skill_md}: {error}") from error
    name = document.get("name") if isinstance(document, dict) else None
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"skill frontmatter lacks name: {skill_md}")
    return name.strip()
