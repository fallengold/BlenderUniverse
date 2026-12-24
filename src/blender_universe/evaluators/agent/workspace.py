"""Isolated workspace preparation for AgentRubricEvaluator."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

from blender_universe.workspace import RunWorkspace, copytree_writable


def prepare_artifact_workspace(
    workspace: RunWorkspace, submission_path: Path, benchmark_root: Path,
    *, delivery_root: Path | None = None,
) -> tuple[RunWorkspace, Path]:
    """Combine fresh task inputs with a copied delivery and its relative dependencies."""
    root = workspace.root / "artifact-evaluation"
    delivery_root = (delivery_root or workspace.root).resolve()
    sources = [delivery_root / directory for directory in ("output", "work")]
    if any(root.is_relative_to(source) for source in sources):
        raise ValueError("Evaluation workspace must be outside the source output/ and work/")
    relative_submission = submission_path.resolve().relative_to(delivery_root)
    root.mkdir()
    copytree_writable(workspace.root / "input/task", root / "input/task")
    for source in sources:
        if source.is_dir():
            shutil.copytree(source, root / source.name)
        else:
            (root / source.name).mkdir()
    for directory in ("trace", "evaluation", "orchestration"):
        (root / directory).mkdir()
    private_source = benchmark_root / "evaluation" / workspace.task.id / "evaluator.json"
    if private_source.is_file():
        destination = root / "input/evaluation"
        # Stage this task's private references alongside its criteria, keeping
        # hidden targets out of the Producer's public input/task directory.
        copytree_writable(private_source.parent, destination)
    return replace(
        workspace, root=root, prompt_path=root / "input/task/task.md",
        record_root=workspace.root,
    ), root / relative_submission
