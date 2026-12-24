"""Export a Claude Code transcript into canonical segments.

Claude Code (``cc``) records, next to the conversation, the exact request it
issued: ``api-request-shape`` carries the ``system`` and ``tools`` arrays,
``api-request`` carries the parameters and a ``tail`` of content hashes, and
``system/compact_boundary`` marks each compaction. The conversation itself is
recorded as ``user`` / ``assistant`` entries.

The exporter replays those ``user`` / ``assistant`` entries. The
``api-request-blob`` records are an internal content-addressed cache and are not
written for every message (measured on 2.1.311: a request's ``tail`` can
reference hashes that were never materialised), so they cannot be the sole
source. ``system`` and ``tools`` are taken from the recorded request shape
instead of being inferred from observed calls, per docs/data.md.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from blender_universe.messages import function_tool
from blender_universe.runners._media import image_payload, persist

_IDENTITY_METADATA = frozenset(
    {"role", "session_id", "segment_ordinal", "model", "provider", "api_mode", "agent_id"}
)


def _function_tool(name: Any, description: Any, parameters: Any) -> dict[str, Any]:
    schema = parameters if isinstance(parameters, dict) and parameters else {
        "type": "object",
        "properties": {},
    }
    return function_tool(str(name), str(description or ""), schema)


def _canonical_tools(shape: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize Anthropic tool declarations to canonical ``function`` entries.

    Anthropic ships ``{name, description, input_schema}``; the canonical segment
    shape is the OpenAI ``function`` form every other harness exports, so the
    three runtimes' segments stay directly comparable.
    """
    tools: list[dict[str, Any]] = []
    for entry in shape.get("tools") or []:
        if not isinstance(entry, dict) or not entry.get("name"):
            continue
        tools.append(
            _function_tool(
                entry.get("name"),
                entry.get("description"),
                entry.get("input_schema") or entry.get("parameters"),
            )
        )
    return tools


def _system_text(shape: dict[str, Any]) -> str:
    """The effective system prompt: joined text blocks of the recorded request."""
    system = shape.get("system")
    if isinstance(system, str):
        return system
    parts: list[str] = []
    for block in system or []:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(str(block.get("text") or ""))
    return "\n\n".join(part for part in parts if part)


def read_records(transcript: Path) -> tuple[list[dict[str, Any]], int]:
    """Read a transcript, counting (not hiding) malformed lines."""
    records: list[dict[str, Any]] = []
    skipped = 0
    for line in transcript.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            skipped += 1
            continue
        if isinstance(record, dict):
            records.append(record)
    return records, skipped


def _windows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Split the transcript at each compaction boundary.

    A boundary precedes the continuation summary. Explicitly preserved records
    remain in the old transcript, but follow that summary in the next request.
    """
    windows: list[dict[str, Any]] = []
    records_by_id = {record["uuid"]: record for record in records if record.get("uuid")}
    current: dict[str, Any] = {"records": [], "compaction": None, "shape": None}
    for record in records:
        if record.get("type") == "system" and record.get("subtype") == "compact_boundary":
            if current["records"]:
                windows.append(current)
            metadata = record.get("compactMetadata") or {}
            preserved = metadata.get("preservedMessages") or {}
            current = {
                "records": [],
                "inherited_ids": set(preserved.get("allUuids") or preserved.get("uuids") or []),
                "preserved_ids": preserved.get("allUuids") or preserved.get("uuids") or [],
                "compaction": {
                    "trigger": metadata.get("trigger"),
                    "pre_tokens": metadata.get("preTokens"),
                    "post_tokens": metadata.get("postTokens"),
                    "dropped_tokens": metadata.get("cumulativeDroppedTokens"),
                },
                "shape": None,
            }
            continue
        if record.get("type") == "api-request-shape":
            current["shape"] = record.get("shape") or {}
        current["records"].append(record)
    if current["records"]:
        windows.append(current)
    for window in windows:
        preserved_ids = window.pop("preserved_ids", [])
        if not preserved_ids:
            continue
        # Match UUIDs, not similar text: a repeated user instruction is still a
        # distinct turn. Some transcripts repeat retained records after the boundary.
        retained = [records_by_id[record_id] for record_id in dict.fromkeys(preserved_ids)]
        continuation = [
            record for record in window["records"]
            if record.get("uuid") not in window["inherited_ids"]
        ]
        position = next(
            (index + 1 for index, record in enumerate(continuation)
             if record.get("isCompactSummary")),
            0,
        )
        window["records"] = continuation[:position] + retained + continuation[position:]
    return windows


def _image_blocks(
    content: Any,
    *,
    media_dir: Path | None,
    media_prefix: str,
    message_ordinal: int,
    images: list[str],
    ordinal_start: int,
) -> tuple[list[dict[str, Any]], str]:
    """Persist image blocks and return (blocks, joined text)."""
    blocks: list[dict[str, Any]] = []
    texts: list[str] = []
    image_ordinal = ordinal_start
    # A tool result is a plain string in the common case; only list content can
    # carry image blocks. Dropping the string here silently emptied every
    # successful shell result.
    if isinstance(content, str):
        return blocks, content
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            texts.append(str(block.get("text") or ""))
        elif block.get("type") == "image":
            source = block.get("source") or {}
            payload = image_payload(source.get("data"), source.get("media_type"))
            if payload is None:
                continue
            raw, extension = payload
            image_ordinal += 1
            reference = persist(
                media_dir,
                media_prefix=media_prefix,
                message_ordinal=message_ordinal,
                image_ordinal=image_ordinal,
                payload=raw,
                extension=extension,
            )
            if reference is None:
                continue
            images.append(reference)
            blocks.append({"type": "image_url", "image_url": {"url": reference}})
    return blocks, "\n".join(text for text in texts if text)


def _replay(
    window: dict[str, Any],
    *,
    role: str,
    segment_ordinal: int,
    media_dir: Path | None,
    images: list[str],
    tool_names: dict[str, str],
) -> list[dict[str, Any]]:
    system_text = _system_text(window.get("shape") or {})
    chat: list[dict[str, Any]] = [{"role": "system", "content": system_text}]
    media_prefix = f"{role}-segment-{segment_ordinal:03d}"
    pending: dict[str, Any] | None = None

    def flush() -> None:
        nonlocal pending
        if pending is None:
            return
        message: dict[str, Any] = {"role": "assistant", "content": pending["text"]}
        if pending["thinking"]:
            message["reasoning_content"] = "\n".join(pending["thinking"]).strip()
        # A genuine Anthropic model returns a signature per thinking block; a
        # compatible endpoint may return none. Store it when present and omit the
        # field entirely otherwise — never invent one (docs/data.md).
        if pending["signatures"]:
            message["reasoning_signature"] = "\n".join(pending["signatures"])
        if pending["calls"]:
            message["tool_calls"] = pending["calls"]
        if pending["loss_mask"]:
            message["loss_mask"] = True
        chat.append(message)
        pending = None

    for record in window["records"]:
        kind = record.get("type")
        if kind not in ("user", "assistant"):
            continue
        # Claude Code's API diagnostics are UI-only, not model output or input.
        # Keep them in the raw transcript, outside canonical training messages.
        if record.get("isApiErrorMessage"):
            continue
        message = record.get("message") or {}
        content = message.get("content")

        if kind == "assistant":
            inherited = (
                record.get("uuid") in window.get("inherited_ids", set())
                or message.get("loss_mask") is True
                or record.get("loss_mask") is True
            )
            if pending is not None and pending["loss_mask"] != inherited:
                flush()
            if pending is None:
                pending = {
                    "text": "", "thinking": [], "signatures": [], "calls": [],
                    "loss_mask": inherited,
                }
            blocks = content if isinstance(content, list) else [
                {"type": "text", "text": content}
            ]
            texts: list[str] = []
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                block_type = block.get("type")
                if block_type == "text":
                    texts.append(str(block.get("text") or ""))
                elif block_type == "thinking":
                    pending["thinking"].append(str(block.get("thinking") or ""))
                    signature = block.get("signature")
                    if isinstance(signature, str) and signature:
                        pending["signatures"].append(signature)
                elif block_type == "redacted_thinking":
                    data = block.get("data")
                    if isinstance(data, str) and data:
                        pending["signatures"].append(data)
                elif block_type == "tool_use":
                    call_id = block.get("id")
                    name = str(block.get("name") or "")
                    if call_id:
                        tool_names[str(call_id)] = name
                    pending["calls"].append(
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": block.get("input") or {},
                            },
                        }
                    )
            if texts:
                pending["text"] = "\n".join(filter(None, [pending["text"], *texts]))
            continue

        # A user record closes any assistant message being accumulated.
        flush()
        if isinstance(content, str):
            chat.append({"role": "user", "content": content})
            continue

        blocks = content if isinstance(content, list) else []
        text_parts: list[str] = []
        for block in blocks:
            if not isinstance(block, dict):
                continue
            block_type = block.get("type")
            if block_type == "tool_result":
                call_id = block.get("tool_use_id")
                result_blocks, text = _image_blocks(
                    block.get("content"),
                    media_dir=media_dir,
                    media_prefix=media_prefix,
                    message_ordinal=len(chat) + 1,
                    images=images,
                    ordinal_start=0,
                )
                tool_message: dict[str, Any] = {
                    "role": "tool",
                    "name": tool_names.get(str(call_id), ""),
                    "tool_call_id": call_id,
                    # ``is_error`` is cc's own report of the call outcome.
                    "success": not bool(block.get("is_error")),
                    "content": (
                        [{"type": "text", "text": text}, *result_blocks]
                        if result_blocks
                        else text
                    ),
                }
                chat.append(tool_message)
            elif block_type == "text":
                text_parts.append(str(block.get("text") or ""))
            elif block_type == "image":
                image_blocks, text = _image_blocks(
                    [block],
                    media_dir=media_dir,
                    media_prefix=media_prefix,
                    message_ordinal=len(chat) + 1,
                    images=images,
                    ordinal_start=0,
                )
                if text:
                    text_parts.append(text)
                if image_blocks:
                    chat.append(
                        {
                            "role": "user",
                            "content": [{"type": "text", "text": ""}, *image_blocks],
                        }
                    )
        if text_parts:
            chat.append({"role": "user", "content": "\n".join(text_parts)})

    flush()
    return chat


def export_segments(
    transcript: Path,
    *,
    role: str,
    critique_round: int | None,
    session_id: str,
    model_id: str,
    provider: str = "cc",
    api_mode: str = "anthropic_messages",
    agent_id: str = "pipeline",
    pipeline_metadata: dict[str, Any] | None = None,
    media_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Replay a cc transcript into one canonical segment per context window."""
    records, skipped = read_records(transcript)
    windows = _windows(records)
    images: list[str] = []
    tool_names: dict[str, str] = {}
    segments: list[dict[str, Any]] = []
    for index, window in enumerate(windows, start=1):
        image_start = len(images)
        chat = _replay(
            window,
            role=role,
            segment_ordinal=index,
            media_dir=media_dir,
            images=images,
            tool_names=tool_names,
        )
        tools = _canonical_tools(window.get("shape") or {})
        metadata: dict[str, Any] = {
            "role": role,
            "session_id": session_id,
            "segment_ordinal": index,
            "model": model_id,
            "provider": provider,
            "api_mode": api_mode,
            "agent_id": agent_id,
        }
        if critique_round is not None:
            metadata["critique_round"] = critique_round
        if window["compaction"]:
            metadata["compaction"] = window["compaction"]
        if index == len(windows) and skipped:
            metadata["skipped_records"] = skipped
        if isinstance(pipeline_metadata, dict):
            metadata.update(
                {k: v for k, v in pipeline_metadata.items() if k not in _IDENTITY_METADATA}
            )
        segments.append(
            {
                "messages": chat,
                "tools": tools,
                "metadata": metadata,
                "images": images[image_start:],
            }
        )
    return segments
