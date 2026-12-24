from __future__ import annotations

import json
import os
import shutil
import threading
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from blender_universe.contracts.benchmarks import load_benchmark
from blender_universe.contracts.critique import parse_critique_decision
from blender_universe.contracts.files import atomic_write_json
from blender_universe.contracts.models import (
    RoleStage,
    RuntimeConfig,
    render_system_prompt,
)
from blender_universe.contracts.tasks import Task
from blender_universe.providers.blender_environment import (
    BlenderEnvironment,
    BlenderEnvironmentFailed,
)
from blender_universe.providers.mcp import (
    MCP_TOOLSET_NAMES,
    McpBinding,
    preflight_mcp_providers,
)
from blender_universe.runners import InvocationRecord, create_runner
from blender_universe.runners.session import (
    invoke_new_session,
    invoke_with_recovery,
    stage_needs_blender,
)
from blender_universe.workflows.prompts import (
    critique_prompt,
    producer_feedback_prompt,
    producer_initial_prompt,
)
from blender_universe.workflows.state import RunState
from blender_universe.workspace import (
    RunWorkspace,
    allocate_run_workspace,
    resolve_skill_directories,
)

ROLE_NAMES = ("producer", "critique")
_UNSET: Any = object()


@dataclass(frozen=True)
class TaskResult:
    task_id: str
    workspace: Path | None
    status: str
    disposition: str | None = None
    error: str | None = None
    archive: dict[str, Any] | None = None
    metadata_root: Path | None = None

    @property
    def technical_failure(self) -> bool:
        return self.status == "failed"


def _structured_response(content: str) -> dict[str, Any]:
    stripped = content.strip()
    if not stripped:
        raise ValueError(
            "agent returned no final response; its invocation may have exhausted max_turns"
        )
    if stripped.startswith("```") and stripped.endswith("```"):
        lines = stripped.splitlines()
        stripped = "\n".join(lines[1:-1]).strip()
    document = json.loads(stripped)
    if not isinstance(document, dict):
        raise ValueError("final assistant response must be one JSON object")
    return document


class RolloutController:
    def __init__(
        self, runtime: RuntimeConfig, integration_root: Path, *, runner: Any = None
    ) -> None:
        self.runtime = runtime
        self.integration_root = integration_root.resolve()
        self.benchmark = load_benchmark(runtime.benchmark)
        self.cancellation_requested = threading.Event()
        self.runner = (
            runner
            if runner is not None
            else create_runner(
                runtime, self.integration_root, cancellation_event=self.cancellation_requested
            )
        )

    def cancel(self) -> None:
        self.cancellation_requested.set()

    def _check_cancelled(self) -> None:
        if self.cancellation_requested.is_set():
            raise KeyboardInterrupt("batch cancelled")

    def _build_evaluator(self) -> Any:
        from blender_universe.evaluators import build_evaluator

        return build_evaluator(self.runtime, self.benchmark, self.integration_root)

    def preflight(self, tasks: list[tuple[Path, Task]]) -> None:
        runtime = self.runtime.runtime
        blender = self.runtime.blender
        evaluator = self._build_evaluator()
        self._require_command(runtime.uv, "uv executable")
        if not runtime.python.resolve().is_file():
            raise FileNotFoundError(f"configured Python is unavailable: {runtime.python}")
        if self._workflow_needs_blender(evaluator):
            if not (blender.project_dir.resolve() / "pyproject.toml").is_file():
                raise FileNotFoundError(
                    f"Blender Driver uv project is unavailable: {blender.project_dir}"
                )
        if not blender.executable.resolve().is_file():
            raise FileNotFoundError(
                f"configured Blender executable is unavailable: {blender.executable}"
            )
        for role in ROLE_NAMES:
            stage = getattr(self.runtime.workflow, role)
            if stage is None:
                continue
            model = self.runtime.model_for(role)
            if not os.environ.get(model.api_key_env):
                raise ValueError(
                    f"required API key environment variable is unset for {role}: "
                    f"{model.api_key_env}"
                )
        self._preflight_system_prompt()
        runtime.run_root.resolve().mkdir(parents=True, exist_ok=True)
        self._preflight_role_capabilities(evaluator)
        from blender_universe.evaluators import call_evaluator_hook

        call_evaluator_hook(evaluator, "preflight")
        for task_path, task in tasks:
            self._preflight_task(task_path, task, evaluator=evaluator)

    def run_task(self, task_path: Path, task: Task) -> TaskResult:
        result = self._run_task(task_path, task)
        archive_root = self.runtime.runtime.archive_root
        if result.workspace is not None and archive_root is not None:
            from blender_universe.workflows.archive import archive_and_record

            result = replace(
                result,
                archive=archive_and_record(
                    result.workspace, archive_root, metadata_root=result.metadata_root,
                ),
            )
        if result.status == "cancelled":
            raise KeyboardInterrupt(result.error or "batch cancelled")
        return result

    def _all_toolsets(self, evaluator: Any = _UNSET) -> set[str]:
        from blender_universe.evaluators import call_evaluator_hook

        resolved = self._build_evaluator() if evaluator is _UNSET else evaluator
        toolsets: set[str] = set()
        for role in ROLE_NAMES:
            stage = getattr(self.runtime.workflow, role)
            if stage is not None:
                toolsets.update(stage.toolsets)
        toolsets.update(call_evaluator_hook(resolved, "required_toolsets", default=()))
        return toolsets

    def _workflow_needs_blender(self, evaluator: Any = _UNSET) -> bool:
        return bool(self._all_toolsets(evaluator) & {"blender", "blender_desktop"})

    def _run_task(self, task_path: Path, task: Task) -> TaskResult:
        workspace: RunWorkspace | None = None
        state: RunState | None = None
        blender_environment: BlenderEnvironment | None = None
        environment_id: str | None = None
        try:
            self._check_cancelled()
            workspace = allocate_run_workspace(
                run_root=self.runtime.runtime.run_root,
                task_path=task_path,
                task=task,
                benchmark=self.benchmark,
                runtime=self.runtime,
                integration_root=self.integration_root,
            )
            state = RunState(workspace)
            if any(
                self._stage_needs_blender(stage)
                for stage in (self.runtime.workflow.producer, self.runtime.workflow.critique)
            ):
                environment_id = f"hermes-blender-{task.id}-{workspace.root.name}-producer"
                state.update("starting_driver", environment_id=environment_id)
                blender_environment = BlenderEnvironment(
                    runtime=self.runtime,
                    workspace=workspace.root,
                    environment_id=environment_id,
                    cancellation_event=self.cancellation_requested,
                )
                blender_environment.start()
                state.update("environment_ready")
            else:
                state.update("environment_skipped")

            producer_failure: BlenderEnvironmentFailed | None = None
            satisfied = False
            critique_limit_reached = False
            try:
                satisfied, critique_limit_reached = self._run_producer(
                    workspace, state, blender_environment, environment_id
                )
                self._check_cancelled()
                state.update("submitting")
                if blender_environment is not None:
                    if self.runtime.evaluation is None or self.runtime.evaluation.evaluator is None:
                        blender_environment.capture_submission()
                        # An explicit delivery may come from CLI Blender even when
                        # MCP is enabled. Never replace it with the MCP live scene.
                        if self._stage_needs_blender(self.runtime.workflow.producer) and not any(
                            path.is_file() for path in workspace.root.glob("output/*.blend")
                        ):
                            blender_environment.save_submission(
                                workspace.root / "output/submission.blend"
                            )
                    blender_environment.finish("producer_complete")
                    blender_environment = None
                state.update("producer_environment_stopped")
            except BlenderEnvironmentFailed as error:
                producer_failure = error
                state.update(
                    "producer_environment_crashed",
                    failure={"type": type(error).__name__, "message": str(error)[-4000:]},
                )
                assert blender_environment is not None
                blender_environment.cleanup("producer_environment_crashed")
                blender_environment = None

            self._check_cancelled()
            state.update("submitting")
            if (
                self.runtime.evaluation is not None
                and self.runtime.evaluation.evaluator is not None
            ):
                if producer_failure is not None and not (
                    workspace.root / "output/submission.blend"
                ).is_file():
                    raise producer_failure
                # The Producer environment is stopped above. Explicit evaluators
                # consume its saved delivery through their own preparation protocol.
                state.update("submitted")
                from blender_universe.evaluators import Submission, evaluate_submission

                evaluator = self._build_evaluator()
                assert evaluator is not None
                state.update("artifact_evaluation_running")
                evaluated = evaluate_submission(
                    evaluator,
                    task,
                    Submission(workspace.root / "output/submission.blend"),
                    workspace.root / "evaluation/artifact",
                )
                disposition = (
                    evaluated.outcome or "evaluated"
                    if evaluated.status == "completed"
                    else evaluated.status
                )
                state.update("complete", status="complete", disposition=disposition)
                return TaskResult(
                    task.id, workspace.root, "complete", disposition,
                    metadata_root=workspace.metadata_root,
                )
            try:
                self._select_submission(workspace)
            except (FileNotFoundError, ValueError) as error:
                if producer_failure is not None:
                    raise producer_failure from error
                raise
            state.update("submitted")

            disposition = (
                "critique_limit_reached"
                if critique_limit_reached
                else "satisfied"
                if satisfied
                else "submitted"
            )
            self._check_cancelled()
            if producer_failure is not None:
                state.update("failed", status="failed", disposition=disposition)
                return TaskResult(
                    task.id,
                    workspace.root,
                    "failed",
                    disposition,
                    error=f"{type(producer_failure).__name__}: {producer_failure}",
                    metadata_root=workspace.metadata_root,
                )
            state.update("complete", status="complete", disposition=disposition)
            return TaskResult(
                task.id, workspace.root, "complete", disposition,
                metadata_root=workspace.metadata_root,
            )
        except (Exception, KeyboardInterrupt) as error:
            cancelled = isinstance(error, KeyboardInterrupt)
            if state is not None:
                state.update(
                    "cancelled" if cancelled else "failed",
                    status="cancelled" if cancelled else "failed",
                    failure={
                        "type": type(error).__name__,
                        "message": str(error)[-4000:],
                    },
                )
            if blender_environment is not None:
                try:
                    blender_environment.cleanup(
                        "controller_cancelled" if cancelled else "controller_failed"
                    )
                except Exception as cleanup_error:
                    if state is not None:
                        state.cleanup_error(
                            f"Driver cleanup: {type(cleanup_error).__name__}: {cleanup_error}"
                        )
            return TaskResult(
                task.id,
                workspace.root if workspace is not None else None,
                "cancelled" if cancelled else "failed",
                error=f"{type(error).__name__}: {error}",
                metadata_root=workspace.metadata_root if workspace is not None else None,
            )

    @staticmethod
    def _stage_needs_blender(stage: RoleStage | None) -> bool:
        return stage_needs_blender(stage)

    @staticmethod
    def _select_submission(workspace: RunWorkspace) -> Path:
        standard = workspace.root / "output/submission.blend"
        candidates = (
            [standard]
            if standard.is_file()
            else sorted(path for path in workspace.root.glob("output/*.blend") if path.is_file())
        )
        selected = candidates[0] if len(candidates) == 1 else None
        nonempty = selected is not None and selected.stat().st_size > 0
        atomic_write_json(
            workspace.root / "trace/submission-selection.json",
            {
                "status": "selected" if nonempty else "unavailable",
                "source": str(selected.relative_to(workspace.root)) if selected else None,
                "candidates": [str(path.relative_to(workspace.root)) for path in candidates],
            },
        )
        if selected is None:
            if not candidates:
                raise FileNotFoundError(
                    "No submitted .blend in output/; artifact evaluation skipped"
                )
            raise ValueError("Ambiguous submitted .blend files; artifact evaluation skipped")
        if not nonempty:
            raise ValueError("Submitted .blend is empty; artifact evaluation skipped")
        return selected

    def _run_producer(
        self,
        workspace: RunWorkspace,
        state: RunState,
        blender_environment: BlenderEnvironment | None,
        environment_id: str | None,
    ) -> tuple[bool, bool]:
        producer_stage = self.runtime.workflow.producer
        producer_home = workspace.root / "orchestration/producer-home"
        state.update("producer_initial_running")
        producer_invocation, producer_bindings = self._invoke_new_session(
            role="producer",
            stage=producer_stage,
            home=producer_home,
            workspace=workspace,
            query=producer_initial_prompt(workspace),
            blender_environment=blender_environment,
            max_turns=producer_stage.initial.max_turns,
            timeout_seconds=producer_stage.initial.timeout_seconds,
            log_path=workspace.root / "orchestration/producer-console.log",
            environment_id=environment_id,
        )
        producer_session_ref = producer_invocation.session_ref
        state.update("producer_initial_complete")

        satisfied = False
        critique_limit_reached = False
        critique = self.runtime.workflow.critique
        if critique is not None:
            for round_number in range(1, critique.max_rounds + 1):
                critique_home = (
                    workspace.root / "orchestration/critique-homes" / f"round-{round_number:03d}"
                )
                state.update(f"critique_round_{round_number:03d}_running")
                critique_invocation, _ = self._invoke_new_session(
                    role="critique",
                    stage=critique,
                    home=critique_home,
                    workspace=workspace,
                    query=critique_prompt(workspace, round_number),
                    blender_environment=blender_environment,
                    max_turns=critique.max_turns,
                    timeout_seconds=critique.timeout_seconds,
                    log_path=(
                        workspace.root
                        / "orchestration"
                        / f"critique-round-{round_number:03d}-console.log"
                    ),
                    environment_id=environment_id,
                    critique_round=round_number,
                )
                decision_document = _structured_response(critique_invocation.final_response)
                decision = parse_critique_decision(decision_document)
                decision_path = (
                    workspace.root / "evaluation" / f"critique-round-{round_number:03d}.json"
                )
                atomic_write_json(decision_path, decision.model_dump())
                state.update(f"critique_round_{round_number:03d}_complete")
                if decision.satisfied:
                    satisfied = True
                    break
                state.update(f"producer_repair_{round_number:03d}_running")
                self._invoke_with_recovery(
                    home=producer_home,
                    workspace=workspace,
                    query=producer_feedback_prompt(workspace, decision.model_dump()),
                    skills=workspace.skills_by_role["producer"],
                    toolsets=producer_stage.toolsets,
                    mcp_bindings=producer_bindings,
                    max_turns=producer_stage.repair.max_turns,
                    timeout_seconds=producer_stage.repair.timeout_seconds,
                    log_path=workspace.root / "orchestration/producer-console.log",
                    resume=producer_session_ref,
                    role="producer",
                    environment_id=environment_id,
                    execution_guard=(
                        blender_environment.check_alive
                        if blender_environment is not None
                        and self._stage_needs_blender(producer_stage)
                        else None
                    ),
                )
                state.update(f"producer_repair_{round_number:03d}_complete")
                if round_number == critique.max_rounds:
                    critique_limit_reached = True
                    state.update("critique_limit_reached", critique_limit_reached=True)

        return satisfied, critique_limit_reached

    def _preflight_task(
        self, task_path: Path, task: Task, *, evaluator: Any = _UNSET
    ) -> None:
        from blender_universe.evaluators import call_evaluator_hook

        resolved = self._build_evaluator() if evaluator is _UNSET else evaluator
        call_evaluator_hook(resolved, "preflight_task", task)
        for resource in task.resources:
            source = Path(resource.path)
            if not source.is_absolute():
                source = task.resource_root / source
            if not source.resolve().is_file():
                raise FileNotFoundError(f"Task resource is unavailable: {source}")
        for role in ROLE_NAMES:
            stage = getattr(self.runtime.workflow, role)
            if stage is not None:
                resolve_skill_directories(list(stage.skills or []), self.integration_root)

    def _preflight_system_prompt(self) -> None:
        for role in ROLE_NAMES:
            stage = getattr(self.runtime.workflow, role)
            if stage is None:
                continue
            source = stage.system_prompt
            if source.path is not None and (
                source.path.suffix.lower() != ".md" or not source.path.is_file()
            ):
                raise FileNotFoundError(
                    f"{role} system prompt Markdown file is unavailable: {source.path}"
                )
            render_system_prompt(source)

    def _preflight_role_capabilities(self, evaluator: Any = _UNSET) -> None:
        preflight_mcp_providers(self._all_toolsets(evaluator) & MCP_TOOLSET_NAMES, self.runtime)

    def _invoke_with_recovery(self, *, runner: Any = None, **kwargs: Any) -> InvocationRecord:
        return invoke_with_recovery(
            runtime=self.runtime,
            runner=self.runner if runner is None else runner,
            **kwargs,
        )

    def _invoke_new_session(
        self,
        *,
        role: str,
        stage: RoleStage,
        runner_override: Any = None,
        **kwargs: Any,
    ) -> tuple[InvocationRecord, list[McpBinding]]:
        extra_role = role not in ROLE_NAMES
        kwargs.setdefault("skill_loading", stage.skill_loading if extra_role else None)
        return invoke_new_session(
            runtime=self.runtime,
            runner=self.runner if runner_override is None else runner_override,
            role=role,
            stage=stage,
            **kwargs,
        )

    @staticmethod
    def _require_command(command: str, label: str) -> None:
        candidate = Path(command)
        if candidate.is_absolute() or "/" in command:
            if not candidate.resolve().is_file():
                raise FileNotFoundError(f"{label} is unavailable: {command}")
        elif shutil.which(command) is None:
            raise FileNotFoundError(f"{label} is unavailable on PATH: {command}")
