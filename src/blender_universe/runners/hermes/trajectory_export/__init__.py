from __future__ import annotations

import copy
import json
import os
import re
import tempfile
import threading
from pathlib import Path
from typing import Any

from blender_universe.messages import (
    anthropic_messages,
    assistant_message,
    chat_messages,
    function_tools,
    normalize_assistant_content,
    read_segments,
    responses_messages,
    write_media,
    write_segments,
)

_pending: dict[str, dict[str, Any]] = {}
_tool_success: dict[str, bool] = {}
_state_lock = threading.RLock()


def _paths() -> tuple[Path, Path, Path]:
    trajectory = Path(os.environ["PIPELINE_TRAJECTORY_PATH"])
    media = Path(os.environ["PIPELINE_TRAJECTORY_MEDIA_DIR"])
    error = Path(os.environ["PIPELINE_TRAJECTORY_ERROR_PATH"])
    return trajectory, media, error


def _record_error(error: Exception) -> None:
    _, _, path = _paths()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{type(error).__name__}: {error}\n", encoding="utf-8")


def _status_path() -> Path:
    _, _, error = _paths()
    return error.with_name("trajectory-tool-status.json")


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _metadata() -> dict[str, Any]:
    value = json.loads(os.environ["PIPELINE_TRAJECTORY_METADATA"])
    if not isinstance(value, dict):
        raise TypeError("PIPELINE_TRAJECTORY_METADATA must be a JSON object")
    return value


def _stream_matches(segment: dict[str, Any], metadata: dict[str, Any]) -> bool:
    current = segment.get("metadata", {})
    return current.get("role") == metadata.get("role") and current.get(
        "critique_round"
    ) == metadata.get("critique_round")


def _persisted_success() -> dict[str, bool]:
    status_path = _status_path()
    persisted = json.loads(status_path.read_text(encoding="utf-8")) if status_path.is_file() else {}
    if not isinstance(persisted, dict) or not all(
        isinstance(key, str) and isinstance(value, bool) for key, value in persisted.items()
    ):
        raise ValueError("trajectory tool status state is invalid")
    return persisted


def _known_success(segments: list[dict[str, Any]]) -> dict[str, bool]:
    known: dict[str, bool] = {}
    for segment in segments:
        for message in segment.get("messages", []):
            if message.get("role") == "tool" and isinstance(message.get("success"), bool):
                known[str(message.get("tool_call_id"))] = message["success"]
    with _state_lock:
        known.update(_persisted_success())
        known.update(_tool_success)
    return known


def _message_context(message: dict[str, Any]) -> dict[str, Any]:
    """Compare visible context without training masks or equivalent text encoding."""
    context = {key: value for key, value in message.items() if key != "loss_mask"}
    context["content"] = normalize_assistant_content(context.get("content"))
    return context


def _on_pre_api_request(**kwargs: Any) -> None:
    try:
        request_id = str(kwargs["api_request_id"])
        _pending[request_id] = {
            "messages": copy.deepcopy(kwargs.get("request_messages") or []),
            "tools": copy.deepcopy(kwargs.get("request_tools") or []),
            "instructions": kwargs.get("request_instructions"),
            "system": kwargs.get("request_system"),
            "api_mode": kwargs.get("api_mode"),
            "model": kwargs.get("model"),
            "provider": kwargs.get("provider"),
            "session_id": kwargs.get("session_id"),
        }
    except Exception as error:
        _record_error(error)
        raise


def _on_post_tool_call(**kwargs: Any) -> None:
    try:
        call_id = kwargs.get("tool_call_id")
        if isinstance(call_id, str) and call_id:
            with _state_lock:
                _tool_success.update(_persisted_success())
                _tool_success[call_id] = kwargs.get("status") == "ok"
                _write_json(_status_path(), _tool_success)
    except Exception as error:
        _record_error(error)
        raise


def _on_post_api_request(**kwargs: Any) -> None:
    try:
        request_id = str(kwargs["api_request_id"])
        request = _pending.pop(request_id)
        assistant = kwargs["assistant_message"]
        finish_reason = kwargs.get("finish_reason")
        if finish_reason not in {None, "stop", "tool_calls", "end_turn"}:
            return
        if not getattr(assistant, "content", None) and not getattr(
            assistant, "tool_calls", None
        ):
            return
        path, media_dir, _ = _paths()
        segments = read_segments(path)
        metadata = _metadata()
        matching = [segment for segment in segments if _stream_matches(segment, metadata)]
        current = matching[-1] if matching else None
        ordinal = int(current["metadata"]["segment_ordinal"]) if current else 1
        safe_role = re.sub(r"[^A-Za-z0-9_.-]", "-", str(metadata["role"]))
        round_number = metadata.get("critique_round")
        stream_prefix = (
            f"{safe_role}-round-{int(round_number):03d}"
            if isinstance(round_number, int)
            else safe_role
        )
        prefix = f"{stream_prefix}-segment-{ordinal:03d}"
        known_success = _known_success(segments)
        if request["api_mode"] == "codex_responses":
            messages, images, media_writes = responses_messages(
                request["messages"],
                request["instructions"],
                media_dir=media_dir,
                prefix=prefix,
                known_success=known_success,
            )
        elif request["api_mode"] == "anthropic_messages":
            messages, images, media_writes = anthropic_messages(
                request["messages"],
                request["system"],
                media_dir=media_dir,
                prefix=prefix,
                known_success=known_success,
            )
        else:
            raw_messages = request["messages"]
            messages, images, media_writes = chat_messages(
                raw_messages,
                media_dir=media_dir,
                prefix=prefix,
                known_success=known_success,
            )
        tools = function_tools(request["tools"])
        previous_messages = current.get("messages", []) if current else []
        same_session = bool(
            current
            and current.get("metadata", {}).get("session_id") == request["session_id"]
        )
        if same_session:
            assert current is not None
            if current.get("tools") != tools:
                raise ValueError("available tools changed inside one Agent Session")
        same_segment = bool(
            same_session
            and len(messages) >= len(previous_messages)
            and [_message_context(message) for message in messages[: len(previous_messages)]]
            == [_message_context(message) for message in previous_messages]
        )
        if same_segment:
            assert current is not None
            # Position-based media names alone cannot detect replacement image bytes.
            previous_images = {Path(image).name for image in current.get("images", [])}
            same_segment = all(
                media_path.name not in previous_images or media_path.read_bytes() == payload
                for media_path, payload in media_writes
            )
        segment: dict[str, Any]
        if same_segment:
            assert current is not None
            for index, message in enumerate(messages):
                if (
                    index < len(previous_messages)
                    and message.get("role") == "assistant"
                    and previous_messages[index].get("loss_mask") is True
                ):
                    message["loss_mask"] = True
            current["messages"] = messages
            current.pop("images", None)
            if images:
                current["images"] = images
            segment = current
        else:
            if current is not None:
                ordinal += 1
                prefix = f"{stream_prefix}-segment-{ordinal:03d}"
                if request["api_mode"] == "codex_responses":
                    messages, images, media_writes = responses_messages(
                        request["messages"], request["instructions"], media_dir=media_dir,
                        prefix=prefix, known_success=known_success,
                    )
                elif request["api_mode"] == "anthropic_messages":
                    messages, images, media_writes = anthropic_messages(
                        request["messages"],
                        request["system"],
                        media_dir=media_dir,
                        prefix=prefix,
                        known_success=known_success,
                    )
                else:
                    raw_messages = request["messages"]
                    messages, images, media_writes = chat_messages(
                        raw_messages, media_dir=media_dir, prefix=prefix,
                        known_success=known_success,
                    )
            for message in messages:
                if message["role"] == "assistant":
                    message["loss_mask"] = True
            segment_metadata = {
                **metadata,
                "session_id": request["session_id"],
                "segment_ordinal": ordinal,
                "model": request["model"],
                "provider": request["provider"],
                "api_mode": request["api_mode"],
            }
            segment = {
                "messages": messages,
                "tools": tools,
                "metadata": segment_metadata,
            }
            if images:
                segment["images"] = images
            segments.append(segment)
        segment["messages"].append(assistant_message(assistant))
        for media_path, payload in media_writes:
            write_media(media_path, payload)
        write_segments(path, segments)
        media_dir.mkdir(parents=True, exist_ok=True)
        referenced = {
            Path(image).name
            for trajectory_path in path.parent.glob("*.json")
            for stored_segment in read_segments(trajectory_path)
            for image in stored_segment.get("images", [])
        }
        for media_path in media_dir.iterdir():
            if media_path.is_file() and media_path.name not in referenced:
                media_path.unlink()
    except Exception as error:
        _record_error(error)
        raise


def register(ctx: Any) -> None:
    ctx.register_hook("pre_api_request", _on_pre_api_request)
    ctx.register_hook("post_api_request", _on_post_api_request)
    ctx.register_hook("post_tool_call", _on_post_tool_call)
