"""Export an OpenClaw session into the canonical trajectory segment (docs/data.md).

Locked to OpenClaw 2026.9.9, which keeps every record in the per-agent SQLite
store at ``$OPENCLAW_HOME/agents/<agent>/agent/openclaw-agent.sqlite`` (there is
no per-session JSONL file any more):

* ``transcript_events``         -- the session transcript, one row per record
                                   (``session`` / ``model_change`` /
                                   ``thinking_level_change`` / ``custom`` /
                                   ``message``) ordered by ``seq``. A record's
                                   body lives in ``event_json`` or, once
                                   large/old enough to be compressed, in
                                   ``event_zstd``; both columns share the same
                                   schema. Assistant ``content`` is a block
                                   array of ``thinking`` / ``text`` /
                                   ``toolCall``.
* ``trajectory_runtime_events`` -- the runtime trace whose ``data`` payloads
                                   carry what the transcript does not: the
                                   compiled tool schemas (``context.compiled``),
                                   the system prompt (``prompt.submitted``) and
                                   usage / prompt-cache facts
                                   (``model.completed``).

Neither record fabricates content: missing reasoning stays missing, and empty
strings stay empty (harness adaptation principle: zero rewriting).

Under the OpenAI Responses transport OpenClaw stores the whole reasoning item
(``{"id", "type", "summary", "encrypted_content"}``) as a thinking block's
``thinkingSignature``. The canonical format (docs/data.md) keeps only the
reasoning ``encrypted_content`` (newline-joined when several items share one
assistant message) and forbids folding the item id, summary or runner metadata
into that value, so ``_reasoning_signature_values`` unwraps the envelope here
instead of changing the harness.
"""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

from blender_universe.messages import attach_reasoning, function_tool
from blender_universe.runners._media import image_payload, persist
from blender_universe.runners._tool_schema import sanitize_schema

# Metadata the exporter owns: a caller-supplied blob (``PIPELINE_TRAJECTORY_METADATA``)
# is written once per invocation with ``segment_ordinal: 1``, so merging it
# unconditionally re-labelled every context window as the first one.
_IDENTITY_METADATA = frozenset(
    {"role", "session_id", "segment_ordinal", "model", "provider", "api_mode",
     "agent_id", "compaction"}
)


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
        return "".join(parts)
    return ""


def _content_blocks(
    content: Any,
    *,
    media_dir: Path | None,
    media_prefix: str,
    message_ordinal: int,
    images: list[str],
) -> tuple[list[str], list[dict[str, Any]]]:
    """Split one content list into text parts and persisted image blocks.

    OpenClaw records model-visible images as ``{"type": "image", "data": <b64>}``
    inside a tool result. They are persisted beside the trajectory and referenced
    by run-relative path, matching the canonical segment shape consumed by the
    delivery packager.
    """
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
        if block.get("type") != "image":
            continue
        decoded = image_payload(block.get("data"), block.get("mimeType"))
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


def _reasoning_signature_values(signature: Any) -> list[str]:
    """Normalise an OpenClaw ``thinkingSignature`` to canonical opaque value(s).

    OpenAI Responses items are surfaced as a JSON envelope; per docs/data.md we
    keep only ``encrypted_content`` (the value that continues the reasoning
    chain) and drop the item id, summary and runner metadata. Transports that
    hand us a provider signature verbatim (e.g. Anthropic) pass through
    unchanged. A malformed envelope is preserved as-is rather than dropped.
    """
    if not isinstance(signature, str) or not signature:
        return []
    try:
        parsed = json.loads(signature)
    except (TypeError, json.JSONDecodeError):
        return [signature]
    items = parsed if isinstance(parsed, list) else [parsed]
    values = [
        item["encrypted_content"]
        for item in items
        if isinstance(item, dict)
        and isinstance(item.get("encrypted_content"), str)
        and item["encrypted_content"]
    ]
    return values or [signature]


def _load_trace(trace_db_path: Path) -> dict[str, Any]:
    """Collect tool schemas + system prompt + usage facts from the runtime trace.

    OpenClaw 2026.9.9 stores the trace in ``trajectory_runtime_events.event_json``
    inside the per-agent SQLite store.
    """
    facts: dict[str, Any] = {"tools": [], "system_prompt": "", "usage": {}, "prompt_cache": {}}
    if not trace_db_path.is_file():
        return facts
    import sqlite3

    events: list[dict[str, Any]] = []
    conn = sqlite3.connect(f"file:{trace_db_path}?mode=ro", uri=True)
    try:
        for (raw,) in conn.execute("select event_json from trajectory_runtime_events order by seq"):
            if not raw:
                continue
            try:
                event = json.loads(raw)
            except (TypeError, json.JSONDecodeError):
                continue
            if isinstance(event, dict):
                events.append(event)
    finally:
        conn.close()

    for event in events:
        kind = event.get("type")
        data = event.get("data")
        if not isinstance(data, dict):
            continue
        if kind == "context.compiled":
            tools = data.get("tools")
            if isinstance(tools, list) and tools:
                facts["tools"] = tools
        elif kind == "prompt.submitted":
            system_prompt = data.get("systemPrompt")
            if isinstance(system_prompt, str) and system_prompt:
                facts["system_prompt"] = system_prompt
        elif kind == "model.completed":
            if isinstance(data.get("usage"), dict):
                facts["usage"] = data["usage"]
            if isinstance(data.get("promptCache"), dict):
                facts["prompt_cache"] = data["promptCache"]
    return facts


def _decompress_zstd(blob: bytes) -> str | None:
    """Decode a zstd-compressed transcript record, or ``None`` if unavailable."""
    try:
        import zstandard

        return (
            zstandard.ZstdDecompressor().stream_reader(io.BytesIO(blob))
            .read().decode("utf-8", "replace")
        )
    except Exception:  # noqa: BLE001 - fall through to the CLI, then give up
        pass
    try:
        import shutil
        import subprocess

        if shutil.which("zstd"):
            done = subprocess.run(
                ["zstd", "-d", "-c"], input=blob, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
            )
            if done.returncode == 0:
                return done.stdout.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 - a missing decoder degrades to the JSON column only
        pass
    return None


def _read_records(db_path: Path, stats: dict[str, int] | None = None) -> list[dict[str, Any]]:
    """Load session records from the OpenClaw 2026.9.9 agent SQLite store.

    The transcript lives in ``agents/<id>/agent/openclaw-agent.sqlite`` ordered
    by ``seq``. A record's body lives in ``event_json`` or, once large/old enough
    to be compressed, in ``event_zstd``; both columns carry the same schema, so a
    reader that only looks at ``event_json`` silently drops whole messages.
    """
    if not db_path.is_file():
        return []
    import sqlite3

    records: list[dict[str, Any]] = []
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        columns = {row[1] for row in conn.execute("pragma table_info(transcript_events)")}
        if "event_zstd" in columns:
            rows = conn.execute("select event_json, event_zstd from transcript_events order by seq")
        else:
            rows = conn.execute("select event_json, null from transcript_events order by seq")
        for raw, blob in rows:
            text = raw if isinstance(raw, str) and raw else None
            if not text and isinstance(blob, (bytes, bytearray)) and blob:
                text = _decompress_zstd(bytes(blob))
                if not text and stats is not None:
                    # The record body exists but no decoder could read it. Count it:
                    # a silent skip turns a partial export into an apparently complete one.
                    stats["skipped"] = stats.get("skipped", 0) + 1
            if not text:
                continue
            try:
                record = json.loads(text)
            except (TypeError, json.JSONDecodeError):
                if stats is not None:
                    stats["skipped"] = stats.get("skipped", 0) + 1
                continue
            if isinstance(record, dict):
                records.append(record)
    finally:
        conn.close()
    return records


def _canonical_tools(entries: list[Any]) -> list[dict[str, Any]]:
    """Normalise a tool directory into the canonical OpenAI ``function`` form.

    The canonical trajectory (``docs/data.md``) requires
    ``{type: "function", function: {...}}``, the same shape the Codex and Hermes
    exporters emit. Three source shapes are accepted and flattened alike:

    * ``{type, function: {...}}``          -- already canonical;
    * ``{type, name, description, parameters, strict}`` -- the OpenAI Responses
      request/response wire shape (what the provider actually received);
    * ``{name, description, parameters}``  -- OpenClaw's compiled directory.
    """
    converted: list[dict[str, Any]] = []
    for tool in entries:
        if not isinstance(tool, dict):
            continue
        source = tool.get("function") if isinstance(tool.get("function"), dict) else tool
        name = source.get("name")
        if not name:
            continue
        entry = function_tool(
            name, source.get("description") or "",
            sanitize_schema(source.get("parameters"))
            if source.get("parameters") else {"type": "object", "properties": {}},
        )
        strict = source.get("strict", tool.get("strict"))
        if strict is not None:
            entry["function"]["strict"] = strict
        converted.append(entry)
    return converted


def _capture_payloads(capture_db_path: Path) -> list[tuple[str, str, str]]:
    """Read the debug-proxy capture and return ``(direction, kind, text)`` payloads.

    OpenClaw can record the HTTP exchanges it performs itself
    (``OPENCLAW_DEBUG_PROXY_ENABLED``); the store lives in the shared state DB
    (``<home>/.openclaw/state/openclaw.sqlite`` -> ``capture_events`` /
    ``capture_blobs``). Request bodies are stored inline and response streams are
    gzip'd into ``capture_blobs``; the inline ``data_text`` is capped, so the blob
    wins whenever it decodes to more text.
    """
    if capture_db_path is None or not capture_db_path.is_file():
        return []
    import gzip
    import sqlite3

    try:
        conn = sqlite3.connect(f"file:{capture_db_path}?mode=ro", uri=True)
        try:
            rows = conn.execute(
                "select e.direction, e.kind, e.data_text, b.encoding, b.data "
                "from capture_events e "
                "left join capture_blobs b on b.blob_id = e.data_blob_id "
                "order by e.id"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return []

    payloads: list[tuple[str, str, str]] = []
    for direction, kind, data_text, encoding, data in rows:
        text = data_text if isinstance(data_text, str) else ""
        if isinstance(data, (bytes, bytearray)) and data:
            raw = bytes(data)
            if encoding == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except OSError:
                    pass
            decoded = raw.decode("utf-8", "replace")
            if len(decoded) > len(text):
                text = decoded
        if text:
            payloads.append((direction or "", kind or "", text))
    return payloads


def _find_tools_list(node: Any) -> list[Any]:
    """Return the first ``tools`` list of named tool objects found in ``node``."""
    if isinstance(node, dict):
        tools = node.get("tools")
        if isinstance(tools, list) and tools and all(isinstance(t, dict) for t in tools):
            if any(t.get("name") for t in tools):
                return tools
        for value in node.values():
            found = _find_tools_list(value)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = _find_tools_list(value)
            if found:
                return found
    return []


def _tools_from_text(text: str) -> list[Any]:
    """Extract the tool directory from a captured request body or SSE stream."""
    chunks: list[str] = []
    stripped = text.lstrip()
    if stripped.startswith("{"):
        chunks.append(text)
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            chunk = line[len("data:"):].strip()
            if chunk and chunk != "[DONE]":
                chunks.append(chunk)
    for chunk in chunks:
        try:
            parsed = json.loads(chunk)
        except json.JSONDecodeError:
            continue
        tools = _find_tools_list(parsed)
        if tools:
            return tools
    return []


def _tools_from_capture(capture_db_path: Path) -> list[Any]:
    """Resolve the model-visible tool directory from the captured provider traffic.

    The outbound request body is the authoritative record; the OpenAI Responses
    stream echoes the same request object back (``response.created``), which is the
    fallback when the transport streams the body too late to capture it. The request
    body is tried first, so an echo can never displace it.
    """
    payloads = _capture_payloads(capture_db_path)
    ordered = sorted(payloads, key=lambda p: (p[0] != "outbound", p[1] != "request"))
    for _direction, _kind, text in ordered:
        tools = _tools_from_text(text)
        if tools:
            return tools
    return []


def _normalize_conversation(chat: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Make the replayed conversation satisfy the canonical message rules.

    Two shapes OpenClaw's store can emit are not legal in the canonical segment:

    * A turn aborted by the provider timeout (OpenClaw records
      ``openclaw:turn-aborted``) can leave an assistant ``tool_calls`` entry with
      no matching ``role=tool`` message; the canonical conversation pairs every
      call with its result, so calls that never returned are dropped (as are tool
      results with no originating call).
    * An assistant record that carries only reasoning (no text, no call) has both
      ``content`` and ``tool_calls`` empty, which the canonical format forbids.
      Its reasoning is carried onto the next assistant message — the same
      forward-attachment the Codex exporter uses for standalone reasoning items.

    Only unfinished plumbing is removed; no content is rewritten or invented.
    """
    result_ids = {
        m["tool_call_id"]
        for m in chat
        if m.get("role") == "tool" and isinstance(m.get("tool_call_id"), str) and m["tool_call_id"]
    }
    call_ids = {
        call.get("id")
        for m in chat
        if m.get("role") == "assistant"
        for call in (m.get("tool_calls") or [])
        if isinstance(call, dict)
    }

    paired: list[dict[str, Any]] = []
    for message in chat:
        role = message.get("role")
        if role == "assistant" and message.get("tool_calls"):
            kept = [call for call in message["tool_calls"] if call.get("id") in result_ids]
            if len(kept) != len(message["tool_calls"]):
                if kept:
                    message["tool_calls"] = kept
                else:
                    message.pop("tool_calls")
        elif role == "tool" and message.get("tool_call_id") not in call_ids:
            continue
        paired.append(message)

    normalized: list[dict[str, Any]] = []
    carried_reasoning: list[str] = []
    carried_signatures: list[str] = []
    for message in paired:
        if message.get("role") != "assistant":
            if message.get("role") in {"user", "system"}:
                # Reasoning belongs to the assistant turn that produced it. Carrying
                # it across a user/system boundary re-attributes it to a later
                # answer, which rewrites assistant content (§2.3 of the adaptation
                # doc): keep it where it was, or drop it with the shell.
                carried_reasoning, carried_signatures = [], []
            normalized.append(message)
            continue
        if not message.get("content") and not message.get("tool_calls"):
            # Reasoning-only (or fully empty) shell: never emit it on its own.
            if message.get("reasoning_content"):
                carried_reasoning.append(message["reasoning_content"])
            if message.get("reasoning_signature"):
                carried_signatures.append(message["reasoning_signature"])
            continue
        if carried_reasoning or carried_signatures:
            reasoning = [
                *carried_reasoning,
                *([message["reasoning_content"]] if message.get("reasoning_content") else []),
            ]
            signatures = [
                *carried_signatures,
                *([message["reasoning_signature"]] if message.get("reasoning_signature") else []),
            ]
            if reasoning:
                message["reasoning_content"] = "\n\n".join(reasoning).strip()
            if signatures:
                message["reasoning_signature"] = "\n".join(signatures)
            carried_reasoning, carried_signatures = [], []
        normalized.append(message)
    return normalized


def _replay_records(
    records: list[dict[str, Any]],
    *,
    system_prompt: str | None,
    user_query: str | None,
    media_dir: Path | None,
    role: str,
    segment_ordinal: int,
    inherited_records: int = 0,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Replay one context window's message records into canonical messages.

    ``inherited_records`` is how many leading records were kept by the previous
    compaction. Their assistant turns were generated before this window, so they
    are prefill and carry ``loss_mask: true``.
    """
    media_prefix = f"{role}-segment-{segment_ordinal:03d}"
    chat: list[dict[str, Any]] = []
    # OpenClaw's trace redacts the system prompt and the opening user turn
    # (placeholder text / empty message lists), so the caller supplies both.
    if system_prompt:
        chat.append({"role": "system", "content": system_prompt})
    # Do **not** prepend the caller's query unconditionally: a resumed invocation
    # replays a session that already holds the earlier user turns, so prepending
    # duplicated the prompt and moved the current request ahead of history. The
    # query is inserted only when the native records carry no usable user turn.
    query_pending = bool(user_query)

    call_names: dict[str, str] = {}
    last_call_name: str | None = None
    pending_reasoning: list[str] = []
    pending_signatures: list[str] = []
    images: list[str] = []

    for record_index, record in enumerate(records):
        if record.get("type") != "message":
            continue
        message = record.get("message") or {}
        item_role = message.get("role")

        if item_role == "assistant":
            blocks = message.get("content")
            blocks = blocks if isinstance(blocks, list) else []
            text_parts: list[str] = []
            reasoning: list[str] = []
            signatures: list[str] = []
            calls: list[dict[str, Any]] = []
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                kind = block.get("type")
                if kind == "text" and isinstance(block.get("text"), str):
                    text_parts.append(block["text"])
                elif kind == "thinking" and isinstance(block.get("thinking"), str):
                    reasoning.append(block["thinking"])
                    signatures.extend(
                        _reasoning_signature_values(block.get("thinkingSignature"))
                    )
                elif kind == "toolCall":
                    call_id = block.get("id")
                    name = str(block.get("name") or "tool")
                    args = block.get("arguments")
                    if not isinstance(args, dict):
                        args = args if isinstance(args, (list, str, int, float, bool)) else {}
                    call_names[str(call_id)] = name
                    last_call_name = name
                    calls.append({
                        "id": call_id,
                        "type": "function",
                        "function": {"name": name, "arguments": args},
                    })
            entry: dict[str, Any] = {"role": "assistant", "content": "".join(text_parts).strip()}
            if not entry["content"] and not calls and not reasoning:
                # OpenClaw records empty assistant frames around compaction; they
                # carry nothing the model saw and would open a window with a blank
                # turn, so they are dropped rather than exported as training data.
                continue
            pending_reasoning.extend(reasoning)
            pending_signatures.extend(signatures)
            attach_reasoning(entry, pending_reasoning, pending_signatures)
            if record_index < inherited_records:
                # Inherited from the compaction's kept tail: this segment saw it
                # as prefill, so it must not be supervised a second time.
                entry["loss_mask"] = True
            if calls:
                entry["tool_calls"] = calls
            chat.append(entry)

        elif item_role == "toolResult":
            blocks = message.get("content")
            # A tool result may carry model-visible images next to its text
            # (``view_image`` returns the rendered pixels inline). The canonical
            # segment references them as run-relative files, so persist each one
            # and keep the block list; text-only results stay a plain string.
            parts, image_blocks = _content_blocks(
                blocks,
                media_dir=media_dir,
                media_prefix=media_prefix,
                message_ordinal=len(chat) + 1,
                images=images,
            )
            output = "".join(parts)
            # OpenClaw carries the originating call id (and tool name) at the
            # message level; older layouts nested the id in a content block.
            call_id = message.get("toolCallId")
            if not isinstance(call_id, str) or not call_id:
                call_id = None
                if isinstance(blocks, list):
                    for block in blocks:
                        if isinstance(block, dict) and block.get("toolCallId"):
                            call_id = str(block["toolCallId"])
                            break
            name = (
                message.get("toolName") or call_names.get(str(call_id)) or last_call_name or "tool"
            )
            chat.append({
                "role": "tool",
                "name": name,
                "tool_call_id": call_id,
                # OpenClaw's captured state carries no per-tool execution outcome:
                # ``capture_events.status`` is the provider HTTP status (200/503)
                # and ``worker_session_tool_operations`` is empty, so the outcome
                # is unknown. Reporting it as ``False`` would claim a failure the
                # runtime never recorded.
                "success": None,
                "content": (
                    [{"type": "text", "text": output}, *image_blocks]
                    if image_blocks
                    else output
                ),
            })

        elif item_role == "user":
            parts, image_blocks = _content_blocks(
                message.get("content"),
                media_dir=media_dir,
                media_prefix=media_prefix,
                message_ordinal=len(chat) + 1,
                images=images,
            )
            text = "".join(parts)
            if not text.strip() and query_pending:
                # The trace kept the turn but redacted its body; restore the exact
                # string the CLI received instead of adding a second user message.
                text = user_query or ""
            query_pending = False
            # A user boundary ends the assistant turn that preceded it: reasoning
            # must not be carried onto an answer produced after this message.
            pending_reasoning.clear()
            pending_signatures.clear()
            chat.append({
                "role": "user",
                "content": (
                    [{"type": "text", "text": text}, *image_blocks]
                    if image_blocks
                    else text
                ),
            })

    if query_pending and user_query:
        # No native user turn at all (fresh session whose opening turn the trace
        # dropped): insert it right after the system message, keeping order.
        position = 1 if chat and chat[0].get("role") == "system" else 0
        chat.insert(position, {"role": "user", "content": user_query})

    return _normalize_conversation(chat), images


def _compaction_summary_message(summary: str) -> dict[str, Any]:
    """The summary OpenClaw substituted for the compacted turns."""
    return {
        "role": "user",
        "content": (
            "[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted into "
            "the summary below. This is a handoff from a previous context window.\n\n"
            + summary.strip()
        ),
    }


_REDACTED_PLACEHOLDERS = ("[Oversized diagnostic JSON redacted]", "[Truncated]")


def _is_redacted_text(value: Any) -> bool:
    """True when a stored prompt carries no usable text (the trace redacted it)."""
    if not isinstance(value, str) or not value.strip():
        return True
    return value.strip() in _REDACTED_PLACEHOLDERS


def _task_prompt_message(user_query: str) -> dict[str, Any]:
    """The task statement, re-stated at the head of a compacted window.

    A summary records what was already done; it does not say what the run is for.
    The training record needs the instruction inside every window the model worked
    in, otherwise the later window reads as an unattended continuation.
    """
    return {"role": "user", "content": user_query}


_BOUNDARY_RE = re.compile(r":(\d+)$")


def _capture_windows(capture_dir: Path | None) -> tuple[dict[int, Path], list[Path]]:
    """Recorded requests indexed by context window.

    The fetch patch writes one file per ``prompt_cache_key`` and overwrites it on
    every request in that key, so a file *is* that window's last request. The key
    is ``<session ID>:<boundaryCount>``; the boundary is what lines a capture up
    with a segment, because compaction increments it once per window.

    A key without the suffix is not a window request (OpenClaw issues small
    auxiliary calls under the bare session id), so those are returned separately
    instead of being mistaken for window 0.
    """
    by_boundary: dict[int, Path] = {}
    unbound: list[Path] = []
    if capture_dir is None or not capture_dir.is_dir():
        return by_boundary, unbound
    for path in capture_dir.glob("*.json"):
        if path.name.startswith("."):
            continue
        body = _load_capture_request(path)
        if body is None:
            continue
        key = body.get("prompt_cache_key")
        match = _BOUNDARY_RE.search(key) if isinstance(key, str) else None
        if match is None:
            unbound.append(path)
            continue
        by_boundary[int(match.group(1))] = path
    return by_boundary, unbound


def _load_capture_request(path: Path) -> dict[str, Any] | None:
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return body if isinstance(body, dict) else None


def _wire_text(item: dict[str, Any]) -> str:
    content = item.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "") for block in content
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        )
    return ""


def _replace_text(content: Any, text: str) -> Any:
    """Swap a message's text while keeping any media blocks alongside it."""
    if not isinstance(content, list):
        return text
    kept = [
        block for block in content
        if isinstance(block, dict) and block.get("type") not in {"text", None}
    ]
    if not kept:
        return text
    return [{"type": "text", "text": text}, *kept]


def _apply_captured_request(
    chat: list[dict[str, Any]],
    body: dict[str, Any],
    metadata: dict[str, Any],
    *,
    path: Path,
) -> list[Any]:
    """Overwrite the reconstructed prompt head with the bytes actually sent.

    The session store cannot reproduce two things the model definitely saw: the
    runtime-generated user turns (timestamp prefix, internal-context block) and
    the system prompt as sent (the trace snapshot carries cache-boundary comments
    and a redacted model name). The captured request has all of it, so it wins
    wherever it can be lined up. Returns the tool directory as sent, or an empty
    list when the request carried none.
    """
    items = body.get("input")
    items = items if isinstance(items, list) else []
    if not items:
        metadata["capture"] = {"source": "request", "file": path.name, "empty": True}
        return []

    adjusted: dict[str, int] = {}
    developer = next(
        (
            item for item in items
            if isinstance(item, dict)
            and item.get("type") == "message"
            and item.get("role") in {"developer", "system"}
        ),
        None,
    )
    if developer is not None:
        text = _wire_text(developer)
        already_matches = (
            bool(chat) and chat[0].get("role") == "system" and chat[0].get("content") == text
        )
        if text and not already_matches:
            if chat and chat[0].get("role") == "system":
                chat[0]["content"] = text
            else:
                chat.insert(0, {"role": "system", "content": text})
            adjusted["system"] = 1

    wire_users = [
        _wire_text(item)
        for item in items
        if isinstance(item, dict) and item.get("type") == "message" and item.get("role") == "user"
    ]
    if wire_users:
        leading: list[int] = []
        for position, message in enumerate(chat):
            if message.get("role") == "assistant":
                break
            if message.get("role") == "user":
                leading.append(position)
        if len(leading) == len(wire_users):
            for position, text in zip(leading, wire_users):
                if chat[position].get("content") != text:
                    chat[position]["content"] = _replace_text(chat[position].get("content"), text)
                    adjusted["user"] = adjusted.get("user", 0) + 1
        else:
            # Counts disagree, so the head is rebuilt rather than paired: the wire
            # order is authoritative and guessing a pairing would misplace turns.
            rebuilt = [
                {"role": "user", "content": text} for text in wire_users
            ]
            for position in reversed(leading):
                del chat[position]
            start = 1 if chat and chat[0].get("role") == "system" else 0
            chat[start:start] = rebuilt
            adjusted["user_rebuilt"] = len(rebuilt)

    wire_calls = [
        item.get("call_id")
        for item in items
        if isinstance(item, dict) and item.get("type") == "function_call"
    ]
    if wire_calls:
        remaining = list(wire_calls)
        for message in chat:
            if message.get("role") != "assistant":
                continue
            for call in message.get("tool_calls") or []:
                if not remaining:
                    break
                current = call.get("id")
                target = remaining.pop(0)
                if not target or current == target:
                    continue
                # The store joins the provider's call id with its response item id
                # (``call_...|fc_...``); the wire carries only the first half.
                call["id"] = target
                for other in chat:
                    if other.get("role") == "tool" and other.get("tool_call_id") == current:
                        other["tool_call_id"] = target
                adjusted["call_ids"] = adjusted.get("call_ids", 0) + 1

    # Calls made *after* the window's last request have no wire counterpart (the
    # window was cut mid-exchange), so their ids can only be normalised, not
    # confirmed: the store joins ``<call id>|<response item id>`` and the wire
    # carries the first half.
    normalised = 0
    for message in chat:
        if message.get("role") != "assistant":
            continue
        for call in message.get("tool_calls") or []:
            current = call.get("id")
            if not isinstance(current, str) or "|" not in current:
                continue
            trimmed = current.split("|", 1)[0]
            call["id"] = trimmed
            for other in chat:
                if other.get("role") == "tool" and other.get("tool_call_id") == current:
                    other["tool_call_id"] = trimmed
            normalised += 1
    if normalised:
        adjusted["call_ids_normalised"] = normalised

    metadata["capture"] = {
        "source": "request",
        "file": path.name,
        "bytes": path.stat().st_size,
        **({"adjusted": adjusted} if adjusted else {}),
    }
    tools = body.get("tools")
    return tools if isinstance(tools, list) else []


def export_segments(
    *,
    db_path: Path,
    api_mode: str = "openai-responses",
    system_prompt: str | None = None,
    user_query: str | None = None,
    role: str,
    critique_round: int | None,
    session_id: str,
    model_id: str,
    provider: str,
    agent_id: str = "pipeline",
    capture_db_path: Path | None = None,
    capture_dir: Path | None = None,
    media_dir: Path | None = None,
    pipeline_metadata: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Replay an OpenClaw session store into one segment per context window.

    OpenClaw records a ``compaction`` node carrying ``summary`` and
    ``firstKeptEntryId``; the messages after it hang off that node. Splitting the
    export there keeps it honest: turns the model compacted away are no longer
    context it holds, so presenting them inside one ``segment_ordinal: 1`` segment
    overstates what the model saw. The summary the harness actually injected
    heads the following segment.
    """
    facts = _load_trace(db_path)
    stats: dict[str, int] = {}
    records = _read_records(db_path, stats=stats)
    # Requests recorded by the fetch patch: one file per context window, in the
    # same order as the segments below.
    capture_windows, capture_unbound = _capture_windows(capture_dir)
    if not capture_windows and capture_unbound:
        # Older patches wrote <session>.json without the boundary suffix. Keep
        # them usable, but only in the order they were captured.
        capture_windows = {n: path for n, path in enumerate(capture_unbound)}

    groups: list[tuple[dict[str, Any] | None, list[dict[str, Any]]]] = [(None, [])]
    inherited: list[int] = [0]
    for record in records:
        if record.get("type") == "compaction":
            # ``firstKeptEntryId`` names the first turn this compaction kept. That
            # kept tail stays in the model's context, so it has to head the next
            # window: replaying only the summary would drop turns the model could
            # still see. Those assistant messages are prefill for the new window
            # and are marked ``loss_mask`` there.
            kept_id = record.get("firstKeptEntryId")
            tail: list[dict[str, Any]] = []
            if isinstance(kept_id, str) and kept_id:
                previous = groups[-1][1]
                for position, candidate in enumerate(previous):
                    if candidate.get("id") == kept_id:
                        tail = list(previous[position:])
                        break
            groups.append((record, list(tail)))
            inherited.append(len(tail))
            continue
        groups[-1][1].append(record)

    # Tool directory: prefer the captured provider traffic (the exact request the
    # model saw) over the runtime trace, whose ``context.compiled`` snapshot
    # truncates deep schemas at a fixed depth (OpenClaw's runtime depth limit) and
    # would silently drop enum/pattern constraints. The trace stays as fallback.
    raw_tools = _tools_from_capture(capture_db_path) if capture_db_path else []
    if not raw_tools:
        raw_tools = facts["tools"] or []
    # Trace-derived entries can be "[Truncated]" string sentinels; only entries that
    # still carry a schema survive as tool definitions.
    tool_entries = [t for t in raw_tools if isinstance(t, dict) and t.get("name")]

    segments: list[dict[str, Any]] = []
    for index, (compaction, window_records) in enumerate(groups, start=1):
        chat, images = _replay_records(
            window_records,
            # The trace keeps the system prompt only when it is small; large ones are
            # stored as "[Oversized diagnostic JSON redacted]". The caller holds the
            # exact text it sent, so it wins whenever the trace kept a placeholder.
            system_prompt=(
                system_prompt
                if system_prompt and _is_redacted_text(facts["system_prompt"])
                else (facts["system_prompt"] or system_prompt)
            ),
            # Only the opening window can be missing the caller's query; a resumed
            # invocation replays a session that already holds the earlier turns.
            user_query=user_query if index == 1 else None,
            media_dir=media_dir,
            role=role,
            segment_ordinal=index,
            inherited_records=inherited[index - 1],
        )
        if compaction is not None:
            summary = compaction.get("summary")
            if isinstance(summary, str) and summary.strip():
                position = 1 if chat and chat[0].get("role") == "system" else 0
                chat.insert(position, _compaction_summary_message(summary))
        if index > 1 and user_query:
            # Head order for a compacted window: system prompt, the summary of the
            # turns that left the context, then the task statement itself.
            position = 1 if chat and chat[0].get("role") == "system" else 0
            if compaction is not None and isinstance(compaction.get("summary"), str) \
                    and compaction["summary"].strip():
                position += 1
            chat.insert(position, _task_prompt_message(user_query))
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
        if compaction is not None:
            metadata["compaction"] = {
                "id": compaction.get("id"),
                "tokens_before": compaction.get("tokensBefore"),
                "summary_chars": len(compaction.get("summary") or ""),
                "first_kept_entry_id": compaction.get("firstKeptEntryId"),
            }
        if index == len(groups):
            if facts["usage"]:
                metadata["usage"] = facts["usage"]
            if facts["prompt_cache"]:
                metadata["prompt_cache"] = facts["prompt_cache"]
            if stats.get("skipped"):
                metadata["skipped_records"] = stats["skipped"]
        provided = pipeline_metadata
        if provided is None:
            import os

            raw = os.environ.get("PIPELINE_TRAJECTORY_METADATA")
            if raw:
                try:
                    provided = json.loads(raw)
                except (TypeError, ValueError):
                    provided = None
        if isinstance(provided, dict):
            metadata.update(
                {k: v for k, v in provided.items() if k not in _IDENTITY_METADATA}
            )
        wire_tools: list[Any] = []
        capture_path = capture_windows.get(index - 1)
        capture_body = _load_capture_request(capture_path) if capture_path else None
        if capture_body is not None:
            # A capture only describes *this* window if it carries at least as
            # much context as the reconstructed segment; a shorter one is an
            # auxiliary request that happens to share the session.
            wire_items = capture_body.get("input")
            wire_items = wire_items if isinstance(wire_items, list) else []
            if len(wire_items) + 1 < len(chat):
                metadata["capture"] = {
                    "source": "request-mismatch",
                    "file": capture_path.name,
                    "bytes": capture_path.stat().st_size,
                    "reason": "captured request is shorter than the reconstructed window",
                }
            else:
                wire_tools = _apply_captured_request(
                    chat, capture_body, metadata, path=capture_path
                )
        else:
            # No recorded request for this window: the prompt below is a
            # reconstruction, and saying so is the point (see ADR 0006).
            metadata["capture"] = {"source": "reconstructed"}
        segments.append(
            {
                "messages": chat,
                "tools": _canonical_tools(wire_tools or tool_entries),
                "metadata": metadata,
                "images": images,
            }
        )
    return segments


def export_trajectory(
    *,
    db_path: Path,
    api_mode: str = "openai-responses",
    system_prompt: str | None = None,
    user_query: str | None = None,
    role: str,
    critique_round: int | None,
    session_id: str,
    model_id: str,
    provider: str,
    agent_id: str = "pipeline",
    capture_db_path: Path | None = None,
    capture_dir: Path | None = None,
    media_dir: Path | None = None,
    pipeline_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The final context window of an OpenClaw session store.

    Kept for callers that only need the context in force at the end of a run; use
    :func:`export_segments` to keep every window.
    """
    return export_segments(
        db_path=db_path,
        api_mode=api_mode,
        system_prompt=system_prompt,
        user_query=user_query,
        role=role,
        critique_round=critique_round,
        session_id=session_id,
        model_id=model_id,
        provider=provider,
        agent_id=agent_id,
        capture_db_path=capture_db_path,
        capture_dir=capture_dir,
        media_dir=media_dir,
        pipeline_metadata=pipeline_metadata,
    )[-1]
