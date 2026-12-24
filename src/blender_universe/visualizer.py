from __future__ import annotations

import json
import re
from importlib.resources import files
from pathlib import Path, PurePosixPath
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.routing import Route

from blender_universe.contracts.files import read_json
from blender_universe.runners.hermes import redact_trace_text, session_snapshots

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
MAX_TEXT_CHARS = 24_000
MAX_MESSAGES = 1_000
MAX_AUDIT_EVENTS = 1_000
MAX_CONSOLE_BYTES = 64 * 1024


def _bounded_text(value: object, limit: int = MAX_TEXT_CHARS) -> str:
    if value is None:
        return ""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = redact_trace_text(text)
    if len(text) <= limit:
        return text
    head = int(limit * 0.7)
    tail = limit - head
    return f"{text[:head]}\n...[{len(text) - limit} characters omitted]...\n{text[-tail:]}"


def _safe_run(run_root: Path, key: str) -> Path | None:
    try:
        pure = PurePosixPath(key)
    except TypeError:
        return None
    if pure.is_absolute() or len(pure.parts) != 2 or ".." in pure.parts:
        return None
    candidate = run_root.joinpath(*pure.parts)
    try:
        if candidate.is_symlink() or not candidate.is_dir():
            return None
        candidate.resolve(strict=True).relative_to(run_root.resolve(strict=True))
    except (OSError, ValueError):
        return None
    return candidate


def _discover_runs(run_root: Path) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    if not run_root.is_dir():
        return runs
    for task_dir in run_root.iterdir():
        if not task_dir.is_dir() or task_dir.is_symlink():
            continue
        for run_dir in task_dir.iterdir():
            state_path = run_dir / "orchestration/run.json"
            if not run_dir.is_dir() or run_dir.is_symlink() or not state_path.is_file():
                continue
            try:
                state = read_json(state_path)
            except (OSError, ValueError, json.JSONDecodeError):
                continue
            runs.append(
                {
                    "key": f"{task_dir.name}/{run_dir.name}",
                    "task_id": state.get("task_id", task_dir.name),
                    "run_id": state.get("run_id", run_dir.name),
                    "status": state.get("status", "unknown"),
                    "stage": state.get("stage", "unknown"),
                    "disposition": state.get("disposition"),
                    "updated_at": state.get("updated_at"),
                }
            )
    runs.sort(key=lambda item: str(item.get("updated_at") or ""), reverse=True)
    return runs


def _role_homes(run_dir: Path) -> list[tuple[str, str, Path]]:
    orchestration = run_dir / "orchestration"
    values: list[tuple[str, str, Path]] = []
    producer = orchestration / "producer-home"
    if producer.is_dir():
        values.append(("producer", "Producer", producer))
    critique_root = orchestration / "critique-homes"
    if critique_root.is_dir():
        for home in sorted(critique_root.glob("round-*")):
            if home.is_dir():
                values.append((f"critique:{home.name}", home.name.replace("-", " ").title(), home))
    artifact = orchestration / "artifact-evaluation-home"
    if artifact.is_dir():
        values.append(("artifact_evaluation", "Artifact Evaluation", artifact))
    return values


def _message_snapshot(role_key: str, label: str, home: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "key": role_key,
        "label": label,
        "sessions": [],
        "messages": [],
        "error": None,
    }
    try:
        snapshots = session_snapshots(home)
    except Exception as error:
        result["error"] = str(error)
        return result
    try:
        for ordinal, (session, messages) in enumerate(snapshots, start=1):
            session_id = str(session["id"])
            result["sessions"].append(
                {
                    "id": session_id,
                    "parent_session_id": session.get("parent_session_id"),
                    "ordinal": ordinal,
                    "started_at": session.get("started_at"),
                    "ended_at": session.get("ended_at"),
                    "end_reason": session.get("end_reason"),
                    "model": session.get("model"),
                }
            )
            for message in messages[-MAX_MESSAGES:]:
                tool_calls = message.get("tool_calls")
                if not isinstance(tool_calls, list):
                    tool_calls = []
                result["messages"].append(
                    {
                        "id": message.get("id"),
                        "session_id": session_id,
                        "session_ordinal": ordinal,
                        "timestamp": message.get("timestamp"),
                        "role": message.get("role"),
                        "text": _bounded_text(message.get("content")),
                        "reasoning": _bounded_text(
                            message.get("reasoning_content")
                            or message.get("reasoning")
                            or message.get("reasoning_details")
                        ),
                        "tool_name": message.get("tool_name"),
                        "tool_call_id": message.get("tool_call_id"),
                        "tool_calls": [
                            {
                                "id": call.get("id"),
                                "name": (call.get("function") or {}).get("name"),
                                "arguments": _bounded_text(
                                    (call.get("function") or {}).get("arguments")
                                ),
                            }
                            for call in tool_calls
                            if isinstance(call, dict)
                        ],
                        "finish_reason": message.get("finish_reason"),
                    }
                )
        result["messages"] = result["messages"][-MAX_MESSAGES:]
    except Exception as error:
        result["error"] = str(error)
    return result


def _read_jsonl_tail(path: Path, limit: int) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    values: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    value = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(value, dict):
                    values.append(value)
    except OSError:
        return []
    return values[-limit:]


def _console_snapshots(run_dir: Path) -> list[dict[str, Any]]:
    orchestration = run_dir / "orchestration"
    paths = [("producer", orchestration / "producer-console.log")]
    paths.extend(
        (f"critique:{path.stem}", path)
        for path in sorted(orchestration.glob("critique-round-*-console.log"))
    )
    paths.extend(
        [
            ("artifact_evaluation", orchestration / "artifact-evaluation-console.log"),
            ("driver", orchestration / "driver-console.log"),
        ]
    )
    values = []
    for key, path in paths:
        if not path.is_file():
            continue
        try:
            with path.open("rb") as handle:
                handle.seek(max(0, path.stat().st_size - MAX_CONSOLE_BYTES))
                text = handle.read().decode("utf-8", errors="replace")
        except OSError:
            continue
        values.append(
            {
                "key": key,
                "size": path.stat().st_size,
                "text": _bounded_text(ANSI_RE.sub("", text), MAX_CONSOLE_BYTES),
            }
        )
    return values


def _artifacts(run_dir: Path, run_key: str) -> list[dict[str, Any]]:
    values = []
    for root_name in ("trace/artifacts", "output", "evaluation/artifact/generated"):
        root = run_dir / root_name
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.is_symlink() or path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            relative = path.relative_to(run_dir).as_posix()
            values.append(
                {
                    "path": relative,
                    "name": path.name,
                    "size": path.stat().st_size,
                    "updated_at": path.stat().st_mtime,
                    "url": f"/api/media?run={run_key}&path={relative}",
                }
            )
    values.sort(key=lambda item: float(item["updated_at"]), reverse=True)
    return values[:100]


def _snapshot(run_dir: Path, run_key: str) -> dict[str, Any]:
    try:
        state = read_json(run_dir / "orchestration/run.json")
    except (OSError, ValueError, json.JSONDecodeError):
        state = {}
    roles = [_message_snapshot(key, label, home) for key, label, home in _role_homes(run_dir)]
    audit = _read_jsonl_tail(run_dir / "trace/audit.jsonl", MAX_AUDIT_EVENTS)
    evaluation = {}
    for name in ("artifact", "process"):
        path = run_dir / f"evaluation/{name}.json"
        if name == "artifact" and (run_dir / "evaluation/artifact/result.json").is_file():
            path = run_dir / "evaluation/artifact/result.json"
        if path.is_file():
            try:
                evaluation[name] = read_json(path)
            except (OSError, ValueError, json.JSONDecodeError):
                pass
    critique = []
    for path in sorted((run_dir / "evaluation").glob("critique-round-*.json")):
        try:
            critique.append(read_json(path))
        except (OSError, ValueError, json.JSONDecodeError):
            continue
    counts = {
        "messages": sum(len(role["messages"]) for role in roles),
        "reasoning": sum(
            1 for role in roles for message in role["messages"] if message["reasoning"]
        ),
        "tool_calls": sum(
            len(message["tool_calls"]) for role in roles for message in role["messages"]
        ),
        "tool_results": sum(
            1 for role in roles for message in role["messages"] if message["role"] == "tool"
        ),
        "audit_events": len(audit),
    }
    return {
        "run": run_key,
        "state": state,
        "roles": roles,
        "audit": audit,
        "consoles": _console_snapshots(run_dir),
        "artifacts": _artifacts(run_dir, run_key),
        "evaluation": evaluation,
        "critique": critique,
        "counts": counts,
    }


def _media_path(run_dir: Path, relative: str) -> Path | None:
    try:
        pure = PurePosixPath(relative)
    except TypeError:
        return None
    if pure.is_absolute() or not pure.parts or ".." in pure.parts:
        return None
    if pure.suffix.lower() not in IMAGE_SUFFIXES:
        return None
    if (
        pure.parts[:2] != ("trace", "artifacts")
        and pure.parts[0] != "output"
        and pure.parts[:3] != ("evaluation", "artifact", "generated")
    ):
        return None
    candidate = run_dir.joinpath(*pure.parts)
    try:
        if candidate.is_symlink() or not candidate.is_file():
            return None
        candidate.resolve(strict=True).relative_to(run_dir.resolve(strict=True))
    except (OSError, ValueError):
        return None
    return candidate


def create_visualizer_app(run_root: Path) -> Starlette:
    root = run_root.resolve()

    async def index(_: Request) -> HTMLResponse:
        path = files("blender_universe").joinpath("static", "visualizer.html")
        return HTMLResponse(path.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})

    async def runs(_: Request) -> JSONResponse:
        return JSONResponse({"runs": _discover_runs(root)}, headers={"Cache-Control": "no-store"})

    async def snapshot(request: Request) -> Response:
        key = request.query_params.get("run", "")
        run_dir = _safe_run(root, key)
        if run_dir is None:
            return JSONResponse({"error": "run not found"}, status_code=404)
        return JSONResponse(_snapshot(run_dir, key), headers={"Cache-Control": "no-store"})

    async def media(request: Request) -> Response:
        key = request.query_params.get("run", "")
        relative = request.query_params.get("path", "")
        run_dir = _safe_run(root, key)
        if run_dir is None:
            return JSONResponse({"error": "run not found"}, status_code=404)
        path = _media_path(run_dir, relative)
        if path is None:
            return JSONResponse({"error": "media not available"}, status_code=404)
        return FileResponse(
            path,
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )

    return Starlette(
        routes=[
            Route("/", index),
            Route("/api/runs", runs),
            Route("/api/snapshot", snapshot),
            Route("/api/media", media),
        ]
    )


def run_visualizer(*, run_root: Path, host: str, port: int) -> None:
    uvicorn.run(create_visualizer_app(run_root), host=host, port=port, log_level="warning")
