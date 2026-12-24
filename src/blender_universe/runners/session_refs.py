"""Persist a harness session handle so a retried invocation can continue it.

Each adapter creates its session on the first model turn but only reports the
handle on success (``InvocationRecord.session_ref``). A rate-limited or
timed-out call raises before that, which used to force the whole task to start
over. The adapters therefore record whatever handle they can see *before* they
raise; the controller's retry layer reads it back and resumes in place.

Only OpenClaw accepts a caller-assigned session id (``--session-id``). Codex and
Hermes generate their own id, so for them the handle is captured after the fact
(``session id:`` line / session database) and reused through
``codex exec resume`` and ``hermes chat --resume``.
"""

from __future__ import annotations

import json
from pathlib import Path

FILE_NAME = "session-refs.json"


def ref_path(log_path: Path, role: str) -> Path:
    """Return the sidecar path for one role's console log."""
    return log_path.parent / "session-refs" / f"{role}.json"


def save_session_ref(
    log_path: Path,
    role: str,
    *,
    harness: str,
    session_ref: str | None = None,
    session_key: str | None = None,
) -> None:
    """Record the resumable handle of an invocation (idempotent, best effort)."""
    if not session_ref and not session_key:
        return
    path = ref_path(log_path, role)
    payload: dict[str, str] = {"harness": harness, "role": role}
    if session_ref:
        payload["session_ref"] = session_ref
    if session_key:
        payload["session_key"] = session_key
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except OSError:
        # A missing sidecar only costs us the ability to resume, never the run.
        return


def load_session_ref(log_path: Path, role: str) -> dict[str, str] | None:
    try:
        document = json.loads(ref_path(log_path, role).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return document if isinstance(document, dict) else None


def read_session_ref(log_path: Path, role: str) -> str | None:
    document = load_session_ref(log_path, role)
    return None if document is None else document.get("session_ref")