"""Canonical Segment message conversion and media persistence, independent of a runner."""

from __future__ import annotations

import base64
import copy
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any


def read_segments(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, list) or not all(isinstance(item, dict) for item in document):
        raise ValueError("trajectory file must contain a JSON array of Segment objects")
    return document


def write_segments(
    path: Path, segments: list[dict[str, Any]], *, atomic: bool = True,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not atomic:
        # Native exporters retain an existing file's permissions and use the
        # process umask for a new file; replacing it with mkstemp changes both.
        with path.open("w", encoding="utf-8") as stream:
            json.dump(segments, stream, ensure_ascii=False, indent=4)
        return
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(segments, stream, ensure_ascii=False, indent=4)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_media(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def parse_arguments(value: Any) -> dict[str, Any]:
    parsed = json.loads(value) if isinstance(value, str) else value
    if not isinstance(parsed, dict):
        raise ValueError("tool call arguments must be a JSON object")
    return parsed


def tool_call(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        call_id = value.get("id") or value.get("call_id")
        function = value.get("function", {})
        name = function.get("name") or value.get("name")
        arguments = function.get("arguments", value.get("arguments", "{}"))
    else:
        call_id = getattr(value, "id", None) or getattr(value, "call_id", None)
        function = getattr(value, "function", value)
        name = getattr(function, "name", None)
        arguments = getattr(function, "arguments", "{}")
    if not isinstance(call_id, str) or not call_id or not isinstance(name, str) or not name:
        raise ValueError("tool call requires id and function name")
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": parse_arguments(arguments)},
    }


def function_tool(name: Any, description: Any, parameters: Any) -> dict[str, Any]:
    """Wrap a normalized tool definition without changing its parameter schema."""
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": parameters},
    }


def attach_reasoning(
    message: dict[str, Any], texts: list[str], signatures: list[str],
) -> None:
    """Attach one assistant turn's reasoning and consume its pending buffers."""
    if texts:
        message["reasoning_content"] = "\n\n".join(texts).strip()
    if signatures:
        message["reasoning_signature"] = "\n".join(signatures)
    texts.clear()
    signatures.clear()


def media_extension(mime: str) -> str:
    return {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }.get(mime.lower(), ".bin")


def convert_content(
    value: Any,
    *,
    media_dir: Path,
    media_prefix: str,
    media_writes: list[tuple[Path, bytes]],
) -> tuple[Any, list[str]]:
    if not isinstance(value, list):
        return "" if value is None else str(value), []
    blocks: list[dict[str, Any]] = []
    images: list[str] = []
    image_ordinal = 0
    for block in value:
        if not isinstance(block, dict):
            raise TypeError("content blocks must be objects")
        block_type = block.get("type")
        if block_type in {"text", "input_text", "output_text"}:
            text = block.get("text", "")
            if not isinstance(text, str):
                raise TypeError("content block text must be a string")
            blocks.append({"type": "text", "text": text})
            continue
        if block_type == "image":
            anthropic_source = block.get("source")
            if not isinstance(anthropic_source, dict):
                raise ValueError("Anthropic image block requires a source object")
            if anthropic_source.get("type") != "base64":
                raise ValueError("canonical export requires an inline model-visible image")
            media_type = anthropic_source.get("media_type")
            encoded = anthropic_source.get("data")
            if not isinstance(media_type, str) or not isinstance(encoded, str):
                raise ValueError("Anthropic image source requires media_type and data")
            source = f"data:{media_type};base64,{encoded}"
        elif block_type in {"image_url", "input_image"}:
            source = block.get("image_url")
            if isinstance(source, dict):
                source = source.get("url")
        else:
            raise ValueError(f"unsupported model-visible content block: {block_type!r}")
        if not isinstance(source, str):
            raise ValueError("image block requires an image URL")
        image_ordinal += 1
        match = re.fullmatch(r"data:([^;,]+);base64,(.+)", source, re.DOTALL)
        if not match:
            raise ValueError("canonical export requires an inline model-visible image")
        payload = base64.b64decode(match.group(2), validate=True)
        filename = f"{media_prefix}-image-{image_ordinal:03d}{media_extension(match.group(1))}"
        destination = media_dir / filename
        media_writes.append((destination, payload))
        relative = f"trajectory-media/{filename}"
        blocks.append({"type": "image_url", "image_url": {"url": relative}})
        images.append(relative)
    return blocks, images


def chat_messages(
    raw: list[Any],
    *,
    media_dir: Path,
    prefix: str,
    known_success: dict[str, bool],
) -> tuple[list[dict[str, Any]], list[str], list[tuple[Path, bytes]]]:
    messages: list[dict[str, Any]] = []
    images: list[str] = []
    media_writes: list[tuple[Path, bytes]] = []
    for index, raw_message in enumerate(raw, start=1):
        if not isinstance(raw_message, dict):
            raise TypeError("request messages must be objects")
        role = raw_message.get("role")
        if role not in {"system", "developer", "user", "assistant", "tool"}:
            raise ValueError(f"unsupported message role: {role!r}")
        content, found_images = convert_content(
            raw_message.get("content", ""),
            media_dir=media_dir,
            media_prefix=f"{prefix}-message-{index:03d}",
            media_writes=media_writes,
        )
        images.extend(found_images)
        canonical_role = "system" if role == "developer" and not messages else role
        if canonical_role == "developer":
            raise ValueError("developer messages are only supported as the effective system")
        message: dict[str, Any] = {"role": canonical_role, "content": content}
        if role == "assistant":
            calls = raw_message.get("tool_calls")
            if calls:
                message["tool_calls"] = [tool_call(call) for call in calls]
            reasoning = raw_message.get("reasoning_content") or raw_message.get("reasoning")
            if isinstance(reasoning, str) and reasoning:
                message["reasoning_content"] = reasoning
            signature = raw_message.get("reasoning_signature")
            if isinstance(signature, str) and signature:
                message["reasoning_signature"] = signature
        elif role == "tool":
            call_id = raw_message.get("tool_call_id")
            name = raw_message.get("name") or raw_message.get("tool_name")
            if not isinstance(call_id, str) or not isinstance(name, str):
                raise ValueError("tool result requires name and tool_call_id")
            # Without a recorded outcome, leave success unknown. This includes
            # unresolved tool names and turns interrupted before execution.
            message.update({
                "name": name,
                "tool_call_id": call_id,
                "success": known_success.get(call_id),
            })
        messages.append(message)
    if not messages or messages[0]["role"] != "system":
        raise ValueError("canonical trajectory requires an effective system message")
    return messages, images, media_writes


def responses_messages(
    raw: list[Any],
    instructions: Any,
    *,
    media_dir: Path,
    prefix: str,
    known_success: dict[str, bool],
) -> tuple[list[dict[str, Any]], list[str], list[tuple[Path, bytes]]]:
    if not isinstance(instructions, str) or not instructions:
        raise ValueError("Responses request requires effective instructions")
    chat: list[dict[str, Any]] = [{"role": "system", "content": instructions}]
    call_names: dict[str, str] = {}
    pending_reasoning: list[str] = []
    pending_signatures: list[str] = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError("Responses input items must be objects")
        item_type = item.get("type")
        if item_type == "reasoning":
            summary = item.get("summary") or item.get("content") or []
            chunks = []
            for part in summary:
                if isinstance(part, dict) and isinstance(part.get("text"), str) and part["text"]:
                    chunks.append(part["text"])
            reasoning_text = "\n".join(chunks).strip()
            if reasoning_text:
                pending_reasoning.append(reasoning_text)
            encrypted = item.get("encrypted_content")
            if isinstance(encrypted, str) and encrypted:
                pending_signatures.append(encrypted)
            continue
        if item_type == "function_call":
            call_id = item.get("call_id")
            name = item.get("name")
            if not isinstance(call_id, str) or not isinstance(name, str):
                raise ValueError("Responses function call requires call_id and name")
            call_names[call_id] = name
            call = {
                "id": call_id,
                "type": "function",
                "function": {"name": name, "arguments": item.get("arguments", "{}")},
            }
            if chat and chat[-1].get("role") == "assistant":
                chat[-1].setdefault("tool_calls", []).append(call)
            else:
                chat.append({"role": "assistant", "content": "", "tool_calls": [call]})
            continue
        if item_type == "function_call_output":
            call_id = item.get("call_id")
            if not isinstance(call_id, str) or call_id not in call_names:
                raise ValueError("Responses tool result has no preceding function call")
            chat.append({
                "role": "tool",
                "name": call_names[call_id],
                "tool_call_id": call_id,
                "content": item.get("output", ""),
            })
            continue
        role = item.get("role")
        if role in {"user", "assistant"}:
            message: dict[str, Any] = {"role": role, "content": item.get("content", "")}
            if role == "assistant":
                attach_reasoning(message, pending_reasoning, pending_signatures)
            elif pending_reasoning or pending_signatures:
                raise ValueError(
                    "Responses reasoning items are not followed by an assistant message"
                )
            chat.append(message)
            continue
        raise ValueError(f"unsupported Responses input item: {item_type!r}")
    if pending_reasoning or pending_signatures:
        raise ValueError("Responses reasoning items are not followed by an assistant message")
    return chat_messages(chat, media_dir=media_dir, prefix=prefix, known_success=known_success)


def assistant_message(value: Any) -> dict[str, Any]:
    content = getattr(value, "content", None)
    message: dict[str, Any] = {
        "role": "assistant",
        "content": normalize_assistant_content("" if content is None else str(content)),
    }
    calls = getattr(value, "tool_calls", None)
    if calls:
        message["tool_calls"] = [tool_call(call) for call in calls]
    reasoning = getattr(value, "reasoning_content", None) or getattr(value, "reasoning", None)
    if isinstance(reasoning, str) and reasoning:
        message["reasoning_content"] = reasoning
    provider_data = getattr(value, "provider_data", None) or {}
    signature = getattr(value, "reasoning_signature", None) or provider_data.get(
        "reasoning_signature"
    )
    if not signature:
        codex_items = provider_data.get("codex_reasoning_items") or []
        encrypted = [
            item["encrypted_content"]
            for item in codex_items
            if isinstance(item, dict)
            and isinstance(item.get("encrypted_content"), str)
            and item["encrypted_content"]
        ]
        if encrypted:
            signature = "\n".join(encrypted)
    if not signature:
        details = provider_data.get("reasoning_details") or []
        signatures = [
            detail.get("signature") or detail.get("data")
            for detail in details
            if isinstance(detail, dict)
            and (detail.get("signature") or detail.get("type") == "redacted_thinking")
        ]
        signatures = [item for item in signatures if isinstance(item, str) and item]
        signature = "\n".join(signatures) if signatures else None
    if isinstance(signature, str) and signature:
        message["reasoning_signature"] = signature
    return message


def normalize_assistant_content(content: Any) -> Any:
    """The content form a later request carries for the same message.

    Hermes normalizes assistant content at its storage boundary
    (``_strip_think_blocks(content).strip()``), so a raw response and its replay
    differ by that normalization alone. Comparing the raw form would start a new
    Segment on every turn, which multiplies the stored context and re-writes every
    in-context image once per turn.
    """
    if isinstance(content, list) and all(block.get("type") == "text" for block in content):
        content = "".join(block["text"] for block in content)
    return _strip_think_blocks(content).strip() if isinstance(content, str) else content


# Match Hermes storage normalization while keeping this module runtime-independent.
def _strip_think_blocks(content: str) -> str:
    """Match the Hermes visible-content cleanup used by existing exports."""
    if not content:
        return ""
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r"<thinking>.*?</thinking>", "", content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r"<reasoning>.*?</reasoning>", "", content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(
        r"<REASONING_SCRATCHPAD>.*?</REASONING_SCRATCHPAD>",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    content = re.sub(r"<thought>.*?</thought>", "", content, flags=re.DOTALL | re.IGNORECASE)
    for _tc_name in ("tool_call", "tool_calls", "tool_result", "function_call", "function_calls"):
        content = re.sub(
            rf"<{_tc_name}\b[^>]*>.*?</{_tc_name}>",
            "",
            content,
            flags=re.DOTALL | re.IGNORECASE,
        )
    content = re.sub(
        r"(?:(?<=^)|(?<=[\n\r.!?:]))[ \t]*"
        r"<function\b[^>]*\bname\s*=[^>]*>"
        r"(?:(?:(?!</function>).)*)</function>",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    content = re.sub(
        r"(?:^|\n)[ \t]*<(?:think|thinking|reasoning|thought|REASONING_SCRATCHPAD)\b[^>]*>.*$",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    content = re.sub(
        r"</?(?:think|thinking|reasoning|thought|REASONING_SCRATCHPAD)>\s*",
        "",
        content,
        flags=re.IGNORECASE,
    )
    content = re.sub(
        r"</(?:tool_call|tool_calls|tool_result|function_call|function_calls|function)>\s*",
        "",
        content,
        flags=re.IGNORECASE,
    )
    return content


def anthropic_messages(
    raw: list[Any],
    system: Any,
    *,
    media_dir: Path,
    prefix: str,
    known_success: dict[str, bool],
) -> tuple[list[dict[str, Any]], list[str], list[tuple[Path, bytes]]]:
    media_writes: list[tuple[Path, bytes]] = []
    system_content, images = convert_content(
        system,
        media_dir=media_dir,
        media_prefix=f"{prefix}-message-001",
        media_writes=media_writes,
    )
    if not system_content:
        raise ValueError("Anthropic request requires an effective system message")
    messages: list[dict[str, Any]] = [{"role": "system", "content": system_content}]
    call_names: dict[str, str] = {}
    for raw_message in raw:
        if not isinstance(raw_message, dict):
            raise TypeError("Anthropic request messages must be objects")
        role = raw_message.get("role")
        blocks = raw_message.get("content", "")
        if role == "assistant" and isinstance(blocks, list):
            text_parts: list[str] = []
            reasoning_parts: list[str] = []
            signatures: list[str] = []
            calls: list[dict[str, Any]] = []
            for block in blocks:
                if not isinstance(block, dict):
                    raise TypeError("Anthropic assistant content blocks must be objects")
                block_type = block.get("type")
                if block_type == "text":
                    text = block.get("text", "")
                    if not isinstance(text, str):
                        raise TypeError("Anthropic text must be a string")
                    text_parts.append(text)
                elif block_type == "thinking":
                    thinking = block.get("thinking", "")
                    if isinstance(thinking, str) and thinking:
                        reasoning_parts.append(thinking)
                    signature = block.get("signature")
                    if isinstance(signature, str) and signature:
                        signatures.append(signature)
                elif block_type == "redacted_thinking":
                    signature = block.get("data")
                    if isinstance(signature, str) and signature:
                        signatures.append(signature)
                elif block_type == "tool_use":
                    call_id = block.get("id")
                    name = block.get("name")
                    if not isinstance(call_id, str) or not isinstance(name, str):
                        raise ValueError("Anthropic tool_use requires id and name")
                    call_names[call_id] = name
                    calls.append(
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": block.get("input", {}),
                            },
                        }
                    )
                else:
                    raise ValueError(f"unsupported Anthropic assistant block: {block_type!r}")
            message: dict[str, Any] = {"role": "assistant", "content": "".join(text_parts)}
            if reasoning_parts:
                message["reasoning_content"] = "\n".join(reasoning_parts)
            if signatures:
                message["reasoning_signature"] = "\n".join(signatures)
            if calls:
                message["tool_calls"] = [tool_call(call) for call in calls]
            messages.append(message)
            continue
        if role == "user" and isinstance(blocks, list):
            user_blocks: list[dict[str, Any]] = []

            def flush_user_blocks() -> None:
                if not user_blocks:
                    return
                content, found_images = convert_content(
                    user_blocks,
                    media_dir=media_dir,
                    media_prefix=f"{prefix}-message-{len(messages) + 1:03d}",
                    media_writes=media_writes,
                )
                images.extend(found_images)
                messages.append({"role": "user", "content": content})
                user_blocks.clear()

            for block in blocks:
                if not isinstance(block, dict):
                    raise TypeError("Anthropic user content blocks must be objects")
                if block.get("type") != "tool_result":
                    user_blocks.append(block)
                    continue
                flush_user_blocks()
                call_id = block.get("tool_use_id")
                if not isinstance(call_id, str) or call_id not in call_names:
                    raise ValueError("Anthropic tool_result has no preceding tool_use")
                content, found_images = convert_content(
                    block.get("content", ""),
                    media_dir=media_dir,
                    media_prefix=f"{prefix}-message-{len(messages) + 1:03d}",
                    media_writes=media_writes,
                )
                images.extend(found_images)
                is_error = block.get("is_error")
                success = (
                    not is_error
                    if isinstance(is_error, bool)
                    else known_success.get(call_id)
                )
                messages.append(
                    {
                        "role": "tool",
                        "name": call_names[call_id],
                        "tool_call_id": call_id,
                        "content": content,
                        "success": success,
                    }
                )
            flush_user_blocks()
            continue
        if role not in {"user", "assistant"}:
            raise ValueError(f"unsupported Anthropic message role: {role!r}")
        messages.append({"role": role, "content": "" if blocks is None else str(blocks)})
    return messages, images, media_writes


def function_tools(raw: list[Any]) -> list[dict[str, Any]]:
    converted: list[dict[str, Any]] = []
    for tool in raw:
        if not isinstance(tool, dict):
            raise ValueError("canonical trajectory supports function tools only")
        if tool.get("type") == "function" and isinstance(tool.get("function"), dict):
            function = copy.deepcopy(tool["function"])
        elif tool.get("type") == "function":
            function = {
                key: copy.deepcopy(tool[key])
                for key in ("name", "description", "parameters", "strict")
                if key in tool
            }
        elif isinstance(tool.get("name"), str) and isinstance(tool.get("input_schema"), dict):
            function = {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": copy.deepcopy(tool["input_schema"]),
            }
        else:
            raise ValueError("canonical trajectory supports function tools only")
        if not isinstance(function.get("name"), str):
            raise ValueError("function tool requires a name")
        converted.append({"type": "function", "function": function})
    return converted
