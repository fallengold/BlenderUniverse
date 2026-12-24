"""External agent runtime adapters."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InvocationRecord:
    session_ref: str
    response_session_id: str
    final_response: str


def create_runner(
    runtime, integration_root, *, cancellation_event=None
):
    """Instantiate the AgentRunner selected by ``runtime.agent_runtime``.

    ADR 0004: each adapter owns its runtime integration; callers only depend on
    the ``prepare_home`` / ``invoke`` contract and ``InvocationRecord``.
    """
    # ``agent_runtime`` is a required, typed field on RuntimeConfig with an
    # explicit ``hermes`` default. Access it directly instead of a silent
    # ``getattr(..., "hermes")`` fallback: a missing/renamed attribute must
    # fail loudly rather than quietly demote a run to the hermes runner.
    name = runtime.agent_runtime
    if name == "hermes":
        from blender_universe.runners.hermes import HermesRunner
        return HermesRunner(runtime, integration_root, cancellation_event=cancellation_event)
    if name == "codex":
        from blender_universe.runners.codex import CodexRunner
        return CodexRunner(runtime, integration_root, cancellation_event=cancellation_event)
    if name == "openclaw":
        from blender_universe.runners.openclaw import OpenClawRunner
        return OpenClawRunner(runtime, integration_root, cancellation_event=cancellation_event)
    if name == "cc":
        from blender_universe.runners.cc import ClaudeRunner
        return ClaudeRunner(runtime, integration_root, cancellation_event=cancellation_event)
    raise ValueError(f"unknown agent runtime: {name!r}")
