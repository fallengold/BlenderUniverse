"""Boundaries the PR review pinned down, kept as executable expectations.

Three separate claims, each one observed on a native harness before it was
written here:

* Hermes' ``api_max_retries`` is a *total attempt budget*, not a retry count.
* Codex serves ``responses`` only; ``chat`` and ``anthropic`` are rejected by the
  binary before any request is sent.
* A retry verdict may only use the current attempt's evidence.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

import blender_universe
from blender_universe.contracts.models import load_runtime_config, render_system_prompt
from blender_universe.runners.codex import _wire_api_for
from blender_universe.runners.hermes import HermesRunner
from blender_universe.runners.session import (
    _is_retryable,
    _log_size,
    _shows_transient_fault,
)

INTEGRATION_ROOT = Path(blender_universe.__file__).resolve().parent


def _hermes_config(runtime_config_path: Path, tmp_path: Path, attempts: int) -> dict:
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["hermes"]["retry"] = {
        "attempts": attempts,
        "base_delay_seconds": 1,
        "max_delay_seconds": 4,
    }
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    home = tmp_path / f"home-{attempts}"
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home,
        workspace_root=tmp_path,
        system_prompt=render_system_prompt(runtime.workflow.producer.system_prompt),
        toolsets=["terminal"],
        mcp_bindings=[],
    )
    return yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("attempts", [1, 2, 3, 24])
def test_hermes_retry_budget_is_passed_through(
    runtime_config_path: Path, tmp_path: Path, attempts: int
) -> None:
    """Hermes clamps ``api_max_retries`` to >=1 and treats it as the total budget.

    ``agent_init`` documents ``1`` as "no retry (single attempt)" and
    ``conversation_loop`` runs ``retry_count = 0; while retry_count < max_retries``.
    Subtracting one here silently cost the run its last attempt (2/3/24 ran as
    1/2/23), so the configured budget must arrive unchanged.
    """
    generated = _hermes_config(runtime_config_path, tmp_path, attempts)
    assert generated["agent"]["api_max_retries"] == attempts


def test_codex_rejects_wire_protocols_it_cannot_serve() -> None:
    """Only ``responses`` is real: 0.159.2/0.162.1 refuse ``chat`` and ``anthropic``."""
    assert _wire_api_for("codex_responses") == "responses"
    for api_mode in ("chat_completions", "anthropic_messages"):
        with pytest.raises(ValueError) as excinfo:
            _wire_api_for(api_mode)
        # The message has to name the supported mode, or the operator cannot act.
        assert "codex_responses" in str(excinfo.value)


def test_retry_uses_only_the_current_attempt_log(tmp_path: Path) -> None:
    """A previous attempt's throttling error must not justify retrying a 401.

    The runner reports ``exited with status 1`` and leaves the cause in its
    console, so the console is evidence -- but only from this attempt onwards.
    """
    log_path = tmp_path / "producer-console.log"
    log_path.write_text("[attempt 1] rate_limit_exceeded\n", encoding="utf-8")
    offset = _log_size(log_path)
    log_path.write_text(
        "[attempt 1] rate_limit_exceeded\n"
        "[attempt 2] 401 unauthorized: invalid api key\n",
        encoding="utf-8",
    )

    error = RuntimeError("OpenClaw invocation exited with status 1")
    # Whole-file scanning used to see rate_limit_exceeded and retry.
    assert _is_retryable(error, log_path, since=offset) is False


def test_retry_reads_a_transient_cause_from_this_attempt(tmp_path: Path) -> None:
    log_path = tmp_path / "producer-console.log"
    log_path.write_text("", encoding="utf-8")
    offset = _log_size(log_path)
    log_path.write_text("[attempt 1] 503 service unavailable\n", encoding="utf-8")

    error = RuntimeError("OpenClaw invocation exited with status 1")
    assert _is_retryable(error, log_path, since=offset) is True


def test_retry_trusts_the_status_code_over_the_wording(tmp_path: Path) -> None:
    """A 5xx is a server-side fault even when the server explains it in prose.

    ``503 model 'x' not supported`` used to be treated as permanent because the
    word ``not supported`` was a veto. Wording is not a signal: the same sentence
    appears in echoed prompts and in tool results. A permanent cause is one that a
    provider reports as 4xx, and that is what this now keys on.
    """
    log_path = tmp_path / "producer-console.log"
    log_path.write_text("", encoding="utf-8")
    offset = _log_size(log_path)
    log_path.write_text(
        "[attempt 1] 503 model 'x' not supported for this provider\n", encoding="utf-8"
    )

    error = RuntimeError("invocation failed")
    assert _is_retryable(error, log_path, since=offset) is True


def test_retry_refuses_a_four_hundred_class_failure(tmp_path: Path) -> None:
    """A 4xx is the caller's problem: the same request fails the same way."""
    log_path = tmp_path / "producer-console.log"
    log_path.write_text("", encoding="utf-8")
    offset = _log_size(log_path)
    log_path.write_text(
        "[attempt 1] 400 unsupported model 'x' for this provider\n", encoding="utf-8"
    )

    error = RuntimeError("invocation failed")
    assert _is_retryable(error, log_path, since=offset) is False


def test_retry_survives_incidental_not_found_next_to_a_5xx(tmp_path: Path) -> None:
    """A bookkeeping warning must not veto a recoverable capacity failure.

    Measured on the mac codex cell (2026-10-29): the 503 memory-overload
    rejection and codex's own ``failed to record rollout items: thread ...
    not found`` warning landed in the same attempt. ``not found`` used to be a
    first-class permanent marker, so it won and the invocation died after 4m35s
    with zero of the configured six attempts spent.
    """
    log_path = tmp_path / "producer-console.log"
    log_path.write_text("", encoding="utf-8")
    offset = _log_size(log_path)
    log_path.write_text(
        "ERROR: Reconnecting... 5/5\n"
        "ERROR: unexpected status 503 Service Unavailable: system memory "
        "overloaded (current: 91.3%, threshold: 90%)\n"
        "2026-10-29T03:02:01Z ERROR codex_core::session: failed to record "
        "rollout items: thread 01a18597-0c8b-7b3d-8a11-2f1c9e4d5b6a not found\n",
        encoding="utf-8",
    )

    error = RuntimeError("Codex invocation exited with status 1")
    assert _is_retryable(error, log_path, since=offset) is True


def test_a_word_alone_is_not_evidence() -> None:
    """Permanent-sounding words carry no verdict; only codes and identifiers do.

    ``not found`` / ``invalid`` / ``unsupported`` appear in echoed prompts, in
    tool results the agent worked past, and in unrelated bookkeeping. Treating
    them as fatal evidence is what cost the mac codex run its retry budget, so
    they now contribute nothing at all.
    """
    assert _shows_transient_fault("error: blender binary not found") is False
    assert _shows_transient_fault("invalid argument: --frame") is False
    assert _shows_transient_fault("assertion failed in exporter") is False


def test_silent_evidence_shows_no_transient_fault() -> None:
    assert _shows_transient_fault("agent finished the scene") is False
