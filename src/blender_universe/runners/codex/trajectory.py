"""Codex rollout -> canonical data.md trajectory segments.

Codex is a subprocess; its trajectory lives in a rollout JSONL under
``CODEX_HOME/sessions/...``. This module replays that event stream into the
canonical ``docs/data.md`` shape (Chat-Completions-style messages, with
``tool_calls`` / ``role=tool`` / ``reasoning_content`` / ``reasoning_signature``).

Key facts about the Codex rollout (verified against real samples):

- ``session_meta.base_instructions.text`` is the effective system prompt;
  ``role=developer`` messages carry injected instructions (skills, multi-agent
  role/mode) and are merged into the system message.
- Regular tool mode surfaces tool calls as ``function_call`` (``name`` plus a
  JSON-encoded ``arguments`` string), matched 1:1 by ``function_call_output``
  on ``call_id``. Pipeline runs Codex in this regular tool mode. The legacy
  freeform ``custom_tool_call`` (``exec`` with raw JavaScript in ``input``) is
  still accepted so older rollouts remain readable.
- Canonical form preserves the wire shape: ``function_call`` arguments are
  parsed from JSON and kept as an object; ``custom_tool_call`` becomes one
  call with ``{"input": <full source>}``, without decomposing the JavaScript
  into synthetic nested calls.
- The model-visible ``tools`` are absent from the rollout JSONL; they are read
  from the exact request payload recorded by Codex's rollout trace
  (``CODEX_ROLLOUT_TRACE_ROOT``) and normalized to the canonical shape.
- ``reasoning`` items carry ``summary`` (plaintext) and ``encrypted_content``
  (opaque signature). We accumulate them onto the next assistant message,
  mirroring the ``_responses_messages`` treatment in the Hermes exporter.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from blender_universe.messages import attach_reasoning, function_tool
from blender_universe.runners._media import image_url_payload, persist
from blender_universe.runners._tool_schema import sanitize_schema

# Metadata the exporter owns: a caller-supplied blob (``PIPELINE_TRAJECTORY_METADATA``)
# must not overwrite the identity of the window it is merged into.
_IDENTITY_METADATA = frozenset(
    {"role", "session_id", "segment_ordinal", "model", "provider", "api_mode",
     "agent_id", "compaction"}
)


def _function_tool(name: Any, description: Any, parameters: Any) -> dict[str, Any]:
    """One canonical ``function`` tool entry."""
    return function_tool(
        name, description or "",
        sanitize_schema(parameters) if parameters else {"type": "object", "properties": {}},
    )


def _canonical_tool_entries(entry: Any) -> list[dict[str, Any]]:
    """Normalize one Codex tool declaration to canonical ``function`` entries.

    Canonical form A (mirrors codex-datagen): ``function`` passes through,
    ``custom`` (freeform, e.g. ``exec``) becomes a function taking a single
    ``input`` string, and ``namespace`` members flatten to ``<ns>__<name>``.
    Client-executed tool search keeps its actual parameter schema. Hosted tools
    such as web search are omitted.
    """
    if not isinstance(entry, dict):
        return []
    kind = entry.get("type")
    if kind == "tool_search" and entry.get("execution") == "client":
        return [_function_tool("tool_search", entry.get("description"), entry.get("parameters"))]
    if kind == "function":
        return [
            _function_tool(entry.get("name"), entry.get("description"), entry.get("parameters"))
        ]
    if kind == "custom":
        description = (
            str(entry.get("description") or "")
            + "\n(freeform tool: pass the full text in `input`)"
        ).strip()
        return [
            _function_tool(
                entry.get("name"),
                description,
                {"type": "object", "properties": {"input": {"type": "string"}},
                 "required": ["input"]},
            )
        ]
    if kind == "namespace":
        entries: list[dict[str, Any]] = []
        for sub in entry.get("tools") or []:
            if isinstance(sub, dict) and sub.get("type") == "function":
                entries.append(
                    _function_tool(
                        f"{entry.get('name')}__{sub.get('name')}",
                        sub.get("description"),
                        sub.get("parameters"),
                    )
                )
        return entries
    return []


def _load_request_tools(trace_dir: Path | None) -> list[dict[str, Any]]:
    """The model-visible ``tools``, read from Codex's recorded request payload.

    Codex's rollout trace (``CODEX_ROLLOUT_TRACE_ROOT``) writes the exact
    endpoint payloads; the request body carries the top-level ``tools`` array.
    Reading it keeps the declared tools equal to what the model actually saw,
    instead of inferring them from observed calls.
    """
    if trace_dir is None or not trace_dir.is_dir():
        return []
    for payload in sorted(trace_dir.rglob("payloads/*.json")):
        try:
            data = json.loads(payload.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("tools"), list):
            tools: list[dict[str, Any]] = []
            for entry in data["tools"]:
                tools.extend(_canonical_tool_entries(entry))
            return tools
    return []


def _output_blocks(
    content: Any,
    *,
    media_dir: Path | None,
    media_prefix: str,
    message_ordinal: int,
    images: list[str],
) -> tuple[list[str], list[dict[str, Any]]]:
    """Split a tool output into text parts and persisted image blocks."""
    parts: list[str] = []
    blocks: list[dict[str, Any]] = []
    if isinstance(content, str):
        return [content], blocks
    if not isinstance(content, list):
        return parts, blocks
    for block in content:
        if not isinstance(block, dict):
            continue
        if isinstance(block.get("text"), str):
            parts.append(block["text"])
            continue
        if block.get("type") != "input_image":
            continue
        decoded = image_url_payload(block.get("image_url"))
        if decoded is None:
            continue
        payload, extension = decoded
        relative = persist(
            media_dir,
            media_prefix=media_prefix,
            message_ordinal=message_ordinal,
            image_ordinal=len(images) + 1,
            payload=payload,
            extension=extension,
        )
        if relative is None:
            continue
        images.append(relative)
        blocks.append({"type": "image_url", "image_url": {"url": relative}})
    return parts, blocks


def _extract_text(content: Any) -> str:
    """Flatten Responses-style content parts into a plain string."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    return ""


def _reasoning_text(item: dict[str, Any]) -> str:
    summary = item.get("summary") or item.get("content") or []
    if not isinstance(summary, list):
        return ""
    return "\n".join(
        part.get("text", "")
        for part in summary
        if isinstance(part, dict) and isinstance(part.get("text"), str) and part["text"]
    ).strip()


def _context_windows(rollout_path: Path) -> tuple[list[dict[str, Any]], str, int]:
    """Split a rollout into context windows at ``compacted`` events.

    Codex appends a ``compacted`` record when native compaction runs. Its
    ``replacement_history`` is the exact item list the following request carried,
    so replaying that list — not the pre-compaction items — is what makes the
    exported segment match the model-visible context. Before this split the
    exporter emitted one segment holding every item of the whole rollout and still
    labelled it ``segment_ordinal: 1``, i.e. it presented turns the model had
    already compacted away as context the model still had.

    Returns ``(windows, base_instructions, skipped_records)``; each window is
    ``{"items": [...], "compaction": {...} | None}`` and ``compaction`` carries the
    window identity Codex recorded.
    """
    windows: list[dict[str, Any]] = [{"items": [], "compaction": None, "inherited": 0}]
    base_instructions = ""
    skipped = 0
    for line in rollout_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            # A truncated tail is possible while the rollout is still being
            # written. Count it instead of dropping it silently, so a short
            # export is visible in the segment metadata.
            skipped += 1
            continue
        kind = event.get("type")
        if kind == "session_meta":
            payload = event.get("payload") or {}
            bi = payload.get("base_instructions") or {}
            base_instructions = bi.get("text") or base_instructions
        elif kind == "response_item":
            windows[-1]["items"].append(event.get("payload") or {})
        elif kind == "compacted":
            payload = event.get("payload") or {}
            history = payload.get("replacement_history")
            replacement = [item for item in history or [] if isinstance(item, dict)]
            if windows[-1]["items"] or windows[-1]["compaction"] is not None:
                windows.append({"items": [], "compaction": None, "inherited": 0})
            windows[-1]["items"] = replacement
            # ``replacement_history`` is the protected block carried into this
            # window: the model already generated those turns in an earlier
            # window, so they are prefill here and must not be supervised twice.
            windows[-1]["inherited"] = len(replacement)
            windows[-1]["compaction"] = {
                "window_number": payload.get("window_number"),
                "window_id": payload.get("window_id"),
                "first_window_id": payload.get("first_window_id"),
                "previous_window_id": payload.get("previous_window_id"),
                "summary_chars": len(payload.get("message") or ""),
            }
    if len(windows) > 1 and not windows[-1]["items"] and windows[-1]["compaction"] is not None:
        # The rollout was cut right after a compaction; that empty tail window is
        # not a context the model ever ran with.
        windows.pop()
    return windows, base_instructions, skipped


def _execution_statuses(rollout_path: Path) -> dict[str, bool]:
    """Tool call id -> whether the runtime recorded that call as successful.

    Codex keeps the outcome on the execution record, not on the
    ``function_call_output`` the canonical message is built from: that item carries
    only ``call_id`` and ``output``. ``CommandExecution.id`` and ``FileChange.id``
    are the same identifiers as ``call_id`` (verified 31/31 on a real rollout), so
    the join is by identifier, never by reading the result text.

    A call with no execution record — ``view_image`` and ``write_stdin`` in
    codex-cli 0.162.1 — is simply absent from the map; the exporter then records
    the outcome as unknown rather than guessing.
    """
    statuses: dict[str, bool] = {}

    def verdict(status: Any, exit_code: Any) -> bool | None:
        if isinstance(exit_code, int):
            return exit_code == 0
        if status == "completed":
            return True
        if status == "failed":
            return False
        return None

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            kind = node.get("type")
            if kind in ("CommandExecution", "FileChange", "McpToolCall"):
                call_id = node.get("id")
                decided = verdict(node.get("status"), node.get("exit_code"))
                if kind == "McpToolCall":
                    is_error = (node.get("result") or {}).get("isError")
                    if isinstance(is_error, bool):
                        decided = not is_error
                if isinstance(call_id, str) and decided is not None:
                    statuses[call_id] = decided
            elif kind in ("custom_tool_call", "tool_search_call"):
                call_id = node.get("call_id")
                decided = verdict(node.get("status"), None)
                if isinstance(call_id, str) and decided is not None:
                    statuses[call_id] = decided
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)

    try:
        text = rollout_path.read_text(encoding="utf-8")
    except OSError:
        return statuses
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            visit(json.loads(line))
        except json.JSONDecodeError:
            continue
    return statuses


def _replay_items(
    items: list[dict[str, Any]],
    *,
    base_instructions: str,
    role: str,
    media_dir: Path | None,
    segment_ordinal: int,
    images: list[str],
    success_by_call: dict[str, bool] | None = None,
    inherited_items: int = 0,
) -> list[dict[str, Any]]:
    """Replay one context window's ``response_item`` payloads into messages.

    ``inherited_items`` is how many leading items came from the window's
    ``replacement_history``. Those assistant messages were generated in an
    earlier window and are prefill here, so they carry ``loss_mask: true`` and
    stay out of this segment's supervised loss.
    """
    media_prefix = f"{role}-segment-{segment_ordinal:03d}"
    success_by_call = success_by_call or {}
    chat: list[dict[str, Any]] = [{"role": "system", "content": base_instructions}]
    call_names: dict[str, str] = {}
    pending_reasoning: list[str] = []
    pending_signatures: list[str] = []

    for item_index, item in enumerate(items):
        kind = item.get("type")
        if kind == "message":
            item_role = item.get("role")
            content = _extract_text(item.get("content"))
            if item_role == "developer":
                chat[0]["content"] = (chat[0]["content"] + "\n" + content).strip()
                continue
            if item_role == "assistant":
                message: dict[str, Any] = {"role": "assistant", "content": content}
                if item_index < inherited_items:
                    message["loss_mask"] = True
                attach_reasoning(message, pending_reasoning, pending_signatures)
                chat.append(message)
            elif item_role == "user":
                # Reasoning items precede the assistant message they belong to.
                # Clearing here keeps an unpaired reasoning item from being
                # attached to an answer produced after a later user turn.
                pending_reasoning.clear()
                pending_signatures.clear()
                chat.append({"role": "user", "content": content})
        elif kind == "reasoning":
            text = _reasoning_text(item)
            if text:
                pending_reasoning.append(text)
            encrypted = item.get("encrypted_content")
            if isinstance(encrypted, str) and encrypted:
                pending_signatures.append(encrypted)
        elif kind in ("custom_tool_call", "function_call", "tool_search_call"):
            if kind == "tool_search_call" and item.get("execution") != "client":
                continue
            call_id = item.get("call_id")
            name = "tool_search" if kind == "tool_search_call" else str(item.get("name") or "exec")
            if item.get("namespace"):
                name = f"{item['namespace']}__{name}"
            call_names[call_id] = name
            if kind == "custom_tool_call":
                arguments = {"input": item.get("input") or ""}
            elif isinstance(item.get("arguments"), dict):
                arguments = item["arguments"]
            else:
                raw_arguments = item.get("arguments")
                try:
                    arguments = (
                        json.loads(raw_arguments)
                        if isinstance(raw_arguments, str) and raw_arguments
                        else {}
                    )
                except json.JSONDecodeError:
                    arguments = {"input": raw_arguments or ""}
            call = {
                "id": call_id,
                "type": "function",
                "function": {"name": name, "arguments": arguments},
            }
            if chat and chat[-1].get("role") == "assistant":
                target = chat[-1]
                target.setdefault("tool_calls", []).append(call)
            else:
                target = {"role": "assistant", "content": "", "tool_calls": [call]}
                if item_index < inherited_items:
                    target["loss_mask"] = True
                chat.append(target)
            attach_reasoning(target, pending_reasoning, pending_signatures)
        elif kind in ("custom_tool_call_output", "function_call_output", "tool_search_output"):
            if kind == "tool_search_output" and item.get("execution") != "client":
                continue
            call_id = item.get("call_id")
            # ``exec`` may return model-visible images next to its text (the
            # model calls ``tools.view_image`` inside the script). The canonical
            # segment references them as run-relative files.
            parts, image_blocks = _output_blocks(
                json.dumps(item, ensure_ascii=False)
                if kind == "tool_search_output" else item.get("output"),
                media_dir=media_dir,
                media_prefix=media_prefix,
                message_ordinal=len(chat) + 1,
                images=images,
            )
            output = "".join(parts)
            chat.append(
                {
                    "role": "tool",
                    "name": call_names.get(call_id, "exec"),
                    "tool_call_id": call_id,
                    # ``None`` means the runtime recorded no outcome for this call.
                    # It is not a failure claim, and it is never inferred from
                    # ``output``.
                    "success": success_by_call.get(call_id),
                    "content": (
                        [{"type": "text", "text": output}, *image_blocks]
                        if image_blocks
                        else output
                    ),
                }
            )

    return chat


def export_segments(
    rollout_path: Path,
    *,
    role: str,
    critique_round: int | None,
    session_id: str,
    model_id: str,
    provider: str,
    agent_id: str = "pipeline",
    pipeline_metadata: dict[str, Any] | None = None,
    trace_dir: Path | None = None,
    media_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Replay a Codex rollout into one canonical segment per context window.

    ``trace_dir`` is the Codex rollout-trace root (``CODEX_ROLLOUT_TRACE_ROOT``);
    when present, the model-visible ``tools`` come from the recorded request
    payload rather than from observed calls.
    """
    windows, base_instructions, skipped = _context_windows(rollout_path)
    tools = _load_request_tools(trace_dir)
    success_by_call = _execution_statuses(rollout_path)
    images: list[str] = []
    segments: list[dict[str, Any]] = []
    for index, window in enumerate(windows, start=1):
        # ``images`` is one accumulator so media names stay unique across the run,
        # but a segment may only publish the images its own messages reference.
        # Inheritance is legitimate and preserved: a segment that keeps the
        # previous window's tail protection block re-emits those image blocks
        # while replaying, so they land after ``segment_image_start`` and belong to
        # this segment. Publishing the whole accumulator instead declared every
        # earlier segment's media as this one's (measured 2026-10-29: segment 3
        # listed 10 images while its own messages carried 2).
        segment_image_start = len(images)
        chat = _replay_items(
            window["items"],
            base_instructions=base_instructions,
            role=role,
            media_dir=media_dir,
            segment_ordinal=index,
            images=images,
            success_by_call=success_by_call,
            inherited_items=window.get("inherited", 0),
        )
        # Deferred MCP schemas are provided to the model in search results,
        # rather than in the request's top-level tools. Preserve their discovery
        # messages and use these actual declarations, never observed call names.
        window_tools = {tool["function"]["name"]: tool for tool in tools}
        for item in window["items"]:
            if item.get("type") == "tool_search_output" and item.get("execution") == "client":
                for entry in item.get("tools") or []:
                    for tool in _canonical_tool_entries(entry):
                        window_tools[tool["function"]["name"]] = tool
        metadata: dict[str, Any] = {
            "role": role,
            "session_id": session_id,
            "segment_ordinal": index,
            "model": model_id,
            "provider": provider,
            "api_mode": "codex_responses",
            "agent_id": agent_id,
        }
        if critique_round is not None:
            metadata["critique_round"] = critique_round
        if window["compaction"]:
            metadata["compaction"] = window["compaction"]
        if index == len(windows) and skipped:
            metadata["skipped_records"] = skipped
        provided = pipeline_metadata
        if provided is None:
            raw = os.environ.get("PIPELINE_TRAJECTORY_METADATA")
            if raw:
                try:
                    provided = json.loads(raw)
                except (TypeError, ValueError):
                    provided = None
        if isinstance(provided, dict):
            # ``PIPELINE_TRAJECTORY_METADATA`` is written once per invocation and
            # pins ``segment_ordinal: 1``. Letting it win re-labelled every context
            # window as the first one, which is exactly the confusion the split
            # removes: two windows both exported as ``segment_ordinal: 1``.
            metadata.update(
                {k: v for k, v in provided.items() if k not in _IDENTITY_METADATA}
            )
        segments.append(
            {
                "messages": chat,
                "tools": list(window_tools.values()),
                "metadata": metadata,
                "images": images[segment_image_start:],
            }
        )
    return segments


def export_trajectory(
    rollout_path: Path,
    *,
    role: str,
    critique_round: int | None,
    session_id: str,
    model_id: str,
    provider: str,
    agent_id: str = "pipeline",
    pipeline_metadata: dict[str, Any] | None = None,
    trace_dir: Path | None = None,
    media_dir: Path | None = None,
) -> dict[str, Any]:
    """The final context window of a Codex rollout.

    Kept for callers that only need the context in force at the end of a run; use
    :func:`export_segments` to keep every window.
    """
    return export_segments(
        rollout_path,
        role=role,
        critique_round=critique_round,
        session_id=session_id,
        model_id=model_id,
        provider=provider,
        agent_id=agent_id,
        pipeline_metadata=pipeline_metadata,
        trace_dir=trace_dir,
        media_dir=media_dir,
    )[-1]


if __name__ == "__main__":
    import sys

    segment = export_trajectory(
        Path(sys.argv[1]),
        role="producer",
        critique_round=None,
        session_id="s",
        model_id="gpt-5.4",
        provider="codex",
    )
    print(json.dumps(segment, ensure_ascii=False, indent=2))
