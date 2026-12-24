"""Existing rubric evaluation against an independently reopened delivery."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from pydantic import Field

from blender_universe.contracts.models import RoleStage, render_system_prompt
from blender_universe.evaluators import (
    EvaluationContext,
    EvaluationResult,
    Submission,
    summarize_coverage,
)
from blender_universe.evaluators.agent.prompt import artifact_evaluation_prompt
from blender_universe.evaluators.agent.rubric import (
    RubricTaskSpec,
    build_artifact_result,
    load_artifact_rubric,
    load_rubric_spec,
    parse_artifact_assessment,
)
from blender_universe.evaluators.agent.workspace import prepare_artifact_workspace
from blender_universe.workspace import (
    RunWorkspace,
    allocate_run_workspace,
    resolve_skill_directories,
)

_EVALUATION_ROLE = "artifact_evaluation"


class EvaluationStage(RoleStage):
    max_turns: int = Field(gt=0)
    timeout_seconds: int = Field(ge=60)


def _resolve_relative(path: Path, base_dir: Path | None, label: str) -> Path:
    if not str(path).strip() or str(path) == ".":
        raise ValueError(f"{label} must not be empty")
    if path.is_absolute():
        return path
    if base_dir is None:
        raise ValueError(f"Cannot resolve relative {label} without config_dir: {path}")
    return (base_dir / path).resolve()


class AgentRubricEvaluator:
    def __init__(
        self,
        *,
        context: EvaluationContext,
        rubric_path: str | Path | None = None,
        **stage_config: Any,
    ) -> None:
        self.context = context
        self.stage = EvaluationStage.model_validate(stage_config)
        if self.stage.system_prompt.path is not None:
            self.stage.system_prompt.path = _resolve_relative(
                self.stage.system_prompt.path, context.config_dir, "system_prompt.path"
            )
        if rubric_path is not None:
            if not str(rubric_path).strip():
                raise ValueError("rubric_path must not be empty")
            resolved = _resolve_relative(Path(rubric_path), context.config_dir, "rubric_path")
            self.rubric_path: Path | None = resolved
            self.rubric = load_artifact_rubric(resolved)
        else:
            self.rubric_path = None
            self.rubric = load_artifact_rubric(context.benchmark.artifact_rubric_path)

    def required_toolsets(self) -> set[str]:
        return set(self.stage.toolsets)

    def validate_config(self) -> None:
        """Validate system prompt file and skill paths without requiring runtime secrets."""
        source = self.stage.system_prompt
        if source.path is not None and (
            source.path.suffix.lower() != ".md" or not source.path.is_file()
        ):
            raise FileNotFoundError(
                f"{_EVALUATION_ROLE} system prompt Markdown file is unavailable: {source.path}"
            )
        render_system_prompt(source)
        resolve_skill_directories(list(self.stage.skills or []), self.context.integration_root)

    def preflight(self) -> None:
        """Validate evaluator config and required API key environment variable."""
        self.validate_config()
        model = self.stage.model or self.context.runtime.model
        if not os.environ.get(model.api_key_env):
            raise ValueError(
                f"required API key environment variable is unset for {_EVALUATION_ROLE}: "
                f"{model.api_key_env}"
            )

    def preflight_task(self, task: Any) -> None:
        """Validate that the task's rubric capabilities are defined by the active rubric."""
        self.rubric.dimension_ids(load_rubric_spec(task))

    def evaluate(
        self, task: Any, submission: Submission, output_dir: Path
    ) -> EvaluationResult:
        name = f"{type(self).__module__}.{type(self).__qualname__}"
        spec = load_rubric_spec(task)
        self.rubric.dimension_ids(spec)
        if not submission.blend_path.is_file():
            return EvaluationResult(
                task.id,
                name,
                "invalid_submission",
                error=f"submission file not found: {submission.blend_path}",
            )
        runtime = self.context.runtime.model_copy(deep=True)
        stage = self.stage.model_copy(deep=True)
        runtime.runtime.run_root = output_dir / "workspaces"
        runtime.runtime.archive_root = None

        workspace, delivery, run_id, error = self._prepare_workspace(
            runtime, stage, task, submission, output_dir
        )
        if error is not None:
            return EvaluationResult(task.id, name, "invalid_submission", error=error)

        assessment = self._run_session(runtime, stage, spec, task, workspace, delivery, run_id)
        return EvaluationResult(
            task.id,
            name,
            "completed",
            details={"assessment": assessment.model_dump()},
            evidence=[str(workspace.root)],
        )

    def _prepare_workspace(
        self,
        runtime: Any,
        stage: EvaluationStage,
        task: Any,
        submission: Submission,
        output_dir: Path,
    ) -> tuple[RunWorkspace, Path, str, str | None]:
        workspace = allocate_run_workspace(
            run_root=runtime.runtime.run_root,
            task_path=task.source_path,
            task=task,
            benchmark=self.context.benchmark,
            runtime=runtime,
            integration_root=self.context.integration_root,
            extra_stages={_EVALUATION_ROLE: stage},
            include_workflow_stages=False,
        )
        if self.rubric_path is not None and workspace.metadata_root is not None:
            rel_rubric = (
                self.context.benchmark.rubrics.artifact
                if self.context.benchmark.rubrics is not None
                else "rubrics/artifact.rubric.yaml"
            )
            frozen_rubric = workspace.metadata_root / "benchmark" / rel_rubric
            frozen_rubric.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.rubric_path, frozen_rubric)
            frozen_cfg_path = workspace.metadata_root / "runtime-config.yaml"
            if frozen_cfg_path.is_file():
                import yaml

                frozen_cfg = yaml.safe_load(frozen_cfg_path.read_text(encoding="utf-8"))
                if (
                    isinstance(frozen_cfg, dict)
                    and isinstance(frozen_cfg.get("evaluation"), dict)
                    and isinstance(frozen_cfg["evaluation"].get("evaluator"), dict)
                ):
                    frozen_cfg["evaluation"]["evaluator"]["rubric_path"] = (
                        f"benchmark/{rel_rubric}"
                    )
                    frozen_cfg_path.write_text(
                        yaml.safe_dump(frozen_cfg, sort_keys=False), encoding="utf-8"
                    )

        run_id = workspace.root.name
        source = submission.blend_path.resolve()
        if source.parent.name == "output":
            delivery_root = source.parent.parent
            delivery = source
        else:
            delivery_root = workspace.root
            delivery = workspace.root / "output/submission.blend"
            error = self._pack_standalone(source, delivery, output_dir)
            if error is not None:
                return workspace, delivery, run_id, error

        workspace, delivery = prepare_artifact_workspace(
            workspace, delivery, runtime.benchmark.parent, delivery_root=delivery_root,
        )
        return workspace, delivery, run_id, None

    def _run_session(
        self,
        runtime: Any,
        stage: EvaluationStage,
        spec: RubricTaskSpec,
        task: Any,
        workspace: RunWorkspace,
        delivery: Path,
        run_id: str,
    ) -> Any:
        from blender_universe.evaluators.agent.artifact_submission import (
            TOOLSET,
            prepare_submission_tool,
            read_submitted_assessment,
        )
        from blender_universe.providers.blender_environment import BlenderEnvironment
        from blender_universe.runners.hermes import HermesRunner
        from blender_universe.runners.session import invoke_new_session, stage_needs_blender

        hermes = HermesRunner(runtime, self.context.integration_root)
        uses_blender_mcp = stage_needs_blender(stage)
        plugin_dir = Path(__file__).resolve().parent / "artifact_assessment"
        environment_id = f"evaluation-{task.id}-{run_id}" if uses_blender_mcp else None
        environment = None
        home = workspace.root / "orchestration/artifact-evaluation-home"
        try:
            if uses_blender_mcp:
                environment = BlenderEnvironment(
                    runtime=runtime,
                    workspace=workspace.root,
                    environment_id=environment_id,
                    desktop_input="blender_desktop" in stage.toolsets,
                )
                environment.start()
                environment.load_submission(delivery)
                environment.capture_submission(trace_name="evaluation-scene.json")
            invoke_new_session(
                runtime=runtime,
                runner=hermes,
                role=_EVALUATION_ROLE,
                stage=stage,
                home=home,
                workspace=workspace,
                query=artifact_evaluation_prompt(
                    workspace,
                    self.rubric,
                    submission_path=delivery,
                    uses_blender_mcp=uses_blender_mcp,
                ),
                blender_environment=environment,
                max_turns=stage.max_turns,
                timeout_seconds=stage.timeout_seconds,
                log_path=workspace.root / "orchestration/artifact-evaluation-console.log",
                environment_id=environment_id,
                skill_loading=stage.skill_loading,
                extra_plugins=((TOOLSET, plugin_dir),),
                extra_toolsets=(TOOLSET,),
                before_invoke=lambda h: prepare_submission_tool(
                    h, self.rubric.dimension_ids(spec), tuple(r.id for r in spec.rules)
                ),
            )
            return build_artifact_result(
                parse_artifact_assessment(read_submitted_assessment(home)),
                spec,
                self.rubric,
            )
        finally:
            if environment is not None:
                environment.cleanup("evaluation_finished")

    def summarize(self, expected_task_ids: list[str], results: list[EvaluationResult]) -> dict:
        return summarize_coverage(expected_task_ids, results)

    def _pack_standalone(self, source: Path, delivery: Path, output_dir: Path) -> str | None:
        """Resolve standalone-file resources at their source and pack an evaluation copy."""
        staging = delivery.parent.parent / "work/stage-submission.py"
        staging.write_text(
            "import bpy, json\n"
            "from pathlib import Path\n"
            f"report = Path({str(output_dir / 'submission-status.json')!r})\n"
            "try:\n"
            f"    bpy.ops.wm.open_mainfile(filepath={str(source)!r}, "
            "use_scripts=False)\n"
            "except RuntimeError as error:\n"
            "    report.write_text(json.dumps({'valid': False, 'error': str(error)}))\n"
            "else:\n"
            "    bpy.ops.file.pack_all()\n"
            f"    bpy.ops.wm.save_as_mainfile(filepath={str(delivery)!r})\n"
            "    report.write_text(json.dumps({'valid': True}))\n",
            encoding="utf-8",
        )
        with (output_dir / "submission-open.log").open("w", encoding="utf-8") as log:
            subprocess.run(
                [
                    str(self.context.runtime.blender.executable),
                    "--background", "--factory-startup", "--python-exit-code", "1",
                    "--python", str(staging),
                ],
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=(
                    self.context.runtime.evaluation.timeout_seconds
                    if self.context.runtime.evaluation else 300
                ),
            )
        staged = json.loads((output_dir / "submission-status.json").read_text(encoding="utf-8"))
        return None if staged["valid"] else staged["error"]
