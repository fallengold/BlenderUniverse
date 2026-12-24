"""Shared single-session invocation and transient-fault retry helpers."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from blender_universe.contracts.models import RoleStage, RuntimeConfig
from blender_universe.providers.blender_environment import BlenderEnvironment
from blender_universe.providers.mcp import McpBinding, build_mcp_bindings
from blender_universe.runners import InvocationRecord
from blender_universe.runners.session_refs import load_session_ref
from blender_universe.workspace import RunWorkspace

_CONTINUATION_QUERY = (
    "上一次调用被模型侧限流或超时中断。请基于当前会话和 Run Workspace 中已有的状态继续完成原任务："
    "先检查已经产出的文件与场景脚本，不要重做已经完成的工作，也不要重复生成或重新提交资产。"
)

# Retrying is only legitimate for faults that can heal on their own, and only two
# kinds of evidence are worth anything here. Neither is prose.
#
# * **HTTP status codes.** A provider cannot phrase ``503`` ambiguously. 408, 429
#   and 5xx are transport or capacity faults that heal by themselves; the other
#   4xx are the caller's problem and fail identically on every retry.
# * **Machine identifiers for faults that never carry a status.** A local timeout,
#   a reset socket and a killed worker happen below HTTP, so the harness can only
#   say so in words. This list stays short for that reason.
#
# Words that merely *suggest* a permanent cause (``not found``, ``invalid``,
# ``unsupported``) are deliberately absent. Measured across 129 console logs on
# 2026-10-29: every ``not found`` occurrence was noise (``tirith not found --
# downloading``, an empty ``read_file`` result, a prompt echo), and all 21
# ``unsupported`` occurrences were echoed prompt text rather than errors. A
# permanence word list never produced a correct verdict on its own, and it did
# cost a recoverable run: on the mac codex cell a 503 memory-overload rejection
# was vetoed by codex's own ``failed to record rollout items: thread ... not
# found`` bookkeeping warning, so the invocation died after 4m35s with zero of the
# configured six attempts spent.
_TRANSIENT_MARKERS = (
    "rate_limit_exceeded",
    "no_capacity",
    "too_many_requests",
    "rate limit",
    "overloaded",
    "worker task timed out",
    "connection reset",
    "connection aborted",
    "connection refused",
    "connection closed",
    "broken pipe",
    "econnreset",
    "econnaborted",
    "temporarily unavailable",
    "service unavailable",
    "stream failure",
    "incomplete_turn",
    "timed out",
    "timeout",
)

# A bare three-digit match is not a status code: ``23,456`` in a timestamp and
# ``0.503`` in a duration both look like one. Digits glued to a separator are
# not codes, which is what keeps a timing line from being read as a 5xx.
_STATUS_CODE = re.compile(r"(?<![\d.,])([45]\d\d)(?![\d.,])")


# Only the slice an attempt appended to the console is evidence about that
# attempt. Scanning the whole file lets an earlier attempt's throttling error
# justify retrying a permanent failure now.
_ATTEMPT_EVIDENCE_LIMIT = 400_000

# The cause of termination is what the harness printed last. A whole-attempt scan
# also sees the echoed task prompt and every tool error the agent hit and worked
# past, and neither says anything about why the invocation ended. Measured
# 2026-10-29 on the mac codex cell: the terminal lines carried the real cause
# (``503 ... system memory overloaded``), while line 1283 of 1993 carried a
# recoverable ``unable to process image: invalid or unsupported image data`` and
# the prompt text itself used the word ``unsupported`` three times.
_TERMINAL_EVIDENCE_LINES = 40


def _terminal_evidence(text: str) -> str:
    """The tail of a console, where the termination cause is reported."""
    lines = text.rstrip().splitlines()
    return "\n".join(lines[-_TERMINAL_EVIDENCE_LINES:])


def _shows_transient_fault(text: str) -> bool:
    """Whether this evidence shows a fault worth another invocation.

    Only positive evidence is looked for. Finding none is not a verdict of
    permanence; it only means nothing here justifies a retry.
    """
    codes = {int(code) for code in _STATUS_CODE.findall(text)}
    if any(code in (408, 429) or 500 <= code <= 599 for code in codes):
        return True
    return any(marker in text for marker in _TRANSIENT_MARKERS)


def _log_size(log_path: Path) -> int:
    """Current length of the console log, used as an attempt's start offset."""
    try:
        return log_path.stat().st_size
    except OSError:
        return 0


def _attempt_evidence(log_path: Path, since: int) -> str:
    """What this attempt appended to the console log."""
    try:
        with log_path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            end = handle.tell()
            start = min(max(0, since), end)
            if end - start > _ATTEMPT_EVIDENCE_LIMIT:
                start = end - _ATTEMPT_EVIDENCE_LIMIT
            handle.seek(start)
            return handle.read().decode("utf-8", "replace")
    except OSError:
        return ""


def _is_retryable(error: BaseException, log_path: Path, since: int = 0) -> bool:
    """Whether this failure may heal by itself.

    Only transient evidence is looked for, in two places: the exception text, and
    the tail of what *this attempt* logged -- the console's end is where a harness
    reports why it stopped, whereas the echoed prompt and tool errors the agent
    worked past also live in that file without deciding the outcome.

    Nothing here tries to prove a failure permanent. The harness owns that
    judgement and has already spent its own retry budget; the absence of
    transient evidence is enough to leave the attempt unretried.
    """
    if _shows_transient_fault(f"{type(error).__name__}: {error}".lower()):
        return True
    if _shows_transient_fault(
        _terminal_evidence(_attempt_evidence(log_path, since)).lower()
    ):
        return True
    # A bare timeout carries no cause in its text. It stays retryable, but only
    # after the evidence above has had its chance.
    return isinstance(error, TimeoutError)


def _retry_budget(config: RuntimeConfig) -> tuple[int, float, float]:
    """Retry budget from the runtime config (defaults to a single attempt).

    Environments cannot change it: a run has to be reproducible from its config
    alone. Campaigns that cannot afford to lose a task opt in by raising
    ``invocation_retry_attempts`` in their base config.
    """
    base = max(1.0, float(config.invocation_retry_base_delay_seconds))
    cap = max(base, float(config.invocation_retry_max_delay_seconds))
    return max(1, int(config.invocation_retry_attempts)), base, cap


def stage_needs_blender(stage: RoleStage | None) -> bool:
    return stage is not None and bool(set(stage.toolsets) & {"blender", "blender_desktop"})


def _record_invocation_retry(
    log_path: Path,
    role: str,
    attempt: int,
    attempts: int,
    delay: float,
    error: BaseException,
    resume: str | None,
) -> None:
    line = (
        f"[retry {attempt}/{attempts}] role={role} "
        f"session={'resume' if resume else 'fresh'} delay={delay:.0f}s error={error}\n"
    )
    try:
        with (log_path.parent / "invocation-retries.log").open("a", encoding="utf-8") as log:
            log.write(line)
    except OSError:
        pass


def invoke_with_recovery(
    *,
    runtime: RuntimeConfig,
    runner: Any,
    role: str,
    home: Path,
    workspace: RunWorkspace,
    query: str,
    skills: list[Any],
    toolsets: list[str],
    mcp_bindings: list[McpBinding],
    max_turns: int,
    timeout_seconds: int,
    log_path: Path,
    environment_id: str | None,
    resume: str | None = None,
    critique_round: int | None = None,
    model: Any = None,
    execution_guard: Any = None,
    skill_loading: str | None = None,
    extra_toolsets: Sequence[str] = (),
) -> InvocationRecord:
    """Invoke one stage, resuming the same session after throttling.

    Each harness retries provider errors internally for seconds, not for the
    minutes a TPM cooldown can last, and then exits non-zero. Restarting the
    task would discard completed work, so re-enter the session the failed
    attempt left behind and ask it to continue from the workspace state.
    """
    attempts, delay, cap = _retry_budget(runtime)
    current_resume = resume
    has_session = resume is not None
    extra_kwargs: dict[str, Any] = {}
    if skill_loading is not None:
        extra_kwargs["skill_loading"] = skill_loading
    if extra_toolsets:
        extra_kwargs["extra_toolsets"] = extra_toolsets
    for attempt in range(1, attempts + 1):
        use_continuation = attempt > 1 and has_session
        attempt_log_start = _log_size(log_path)
        try:
            return runner.invoke(
                home=home,
                workspace=workspace,
                query=_CONTINUATION_QUERY if use_continuation else query,
                skills=skills,
                toolsets=toolsets,
                mcp_bindings=mcp_bindings,
                max_turns=max_turns,
                timeout_seconds=timeout_seconds,
                log_path=log_path,
                resume=current_resume,
                role=role,
                environment_id=environment_id,
                critique_round=critique_round,
                model=model,
                execution_guard=execution_guard,
                **extra_kwargs,
            )
        except (RuntimeError, TimeoutError) as error:
            if attempt >= attempts:
                raise
            if not _is_retryable(error, log_path, since=attempt_log_start):
                raise
            document = load_session_ref(log_path, role) or {}
            if document.get("session_ref"):
                current_resume = document["session_ref"]
            has_session = has_session or bool(document)
            _record_invocation_retry(
                log_path, role, attempt, attempts, delay, error, current_resume
            )
            time.sleep(delay)
            delay = min(delay * 2, cap)
    raise RuntimeError("invocation retry loop exhausted without a result")


def invoke_new_session(
    *,
    runtime: RuntimeConfig,
    runner: Any,
    role: str,
    stage: RoleStage,
    home: Path,
    workspace: RunWorkspace,
    query: str,
    blender_environment: BlenderEnvironment | None,
    max_turns: int,
    timeout_seconds: int,
    log_path: Path,
    environment_id: str | None,
    critique_round: int | None = None,
    before_invoke: Callable[[Path], None] | None = None,
    skill_loading: str | None = None,
    extra_plugins: Sequence[tuple[str, Path]] = (),
    extra_toolsets: Sequence[str] = (),
) -> tuple[InvocationRecord, list[McpBinding]]:
    model = stage.model if stage.model is not None else runtime.model
    bindings = build_mcp_bindings(
        toolsets=stage.toolsets,
        runtime=runtime,
        blender_environment=blender_environment,
        restore_after_execution=role != "producer",
    )
    prepare_kwargs: dict[str, Any] = {}
    if skill_loading is not None:
        prepare_kwargs["skill_loading"] = skill_loading
    if extra_plugins:
        prepare_kwargs["extra_plugins"] = extra_plugins
    runner.prepare_home(
        home=home,
        workspace_root=workspace.root,
        system_prompt=workspace.system_prompt_path(role).read_text(encoding="utf-8"),
        toolsets=stage.toolsets,
        mcp_bindings=bindings,
        model=model,
        skills=workspace.skills_by_role[role],
        role=role,
        **prepare_kwargs,
    )
    if before_invoke is not None:
        before_invoke(home)
    invocation = invoke_with_recovery(
        runtime=runtime,
        runner=runner,
        home=home,
        workspace=workspace,
        query=query,
        skills=workspace.skills_by_role[role],
        toolsets=stage.toolsets,
        mcp_bindings=bindings,
        max_turns=max_turns,
        timeout_seconds=timeout_seconds,
        log_path=log_path,
        role=role,
        environment_id=environment_id,
        critique_round=critique_round,
        model=model,
        execution_guard=(
            blender_environment.check_alive
            if blender_environment is not None and stage_needs_blender(stage)
            else None
        ),
        skill_loading=skill_loading,
        extra_toolsets=extra_toolsets,
    )
    return invocation, bindings
