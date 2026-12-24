"""Single-task context engine for the pinned Hermes runtime.

Hermes owns session rotation. This plugin owns the fixed head/tail selection,
incremental factual summary, durable message identities and compression traces.
"""

from __future__ import annotations

import copy
import json
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
from agent.auxiliary_client import (
    aux_interrupt_protection,
    call_llm,
    capture_auxiliary_attempts,
    get_text_auxiliary_client,
)
from agent.context_compressor import ContextCompressor
from agent.image_routing import _lookup_supports_vision
from agent.model_metadata import estimate_messages_tokens_rough, get_model_context_length
from hermes_cli.config import load_config
from hermes_constants import get_hermes_home
from openai import OpenAIError

from blender_universe.contracts.files import atomic_write_json
from blender_universe.messages import (
    anthropic_messages as _anthropic_messages,
)
from blender_universe.messages import (
    assistant_message as _assistant,
)
from blender_universe.messages import (
    chat_messages as _chat_messages,
)
from blender_universe.messages import (
    responses_messages as _responses_messages,
)

_START = "[Single-task compression]\n"
_END = "\n[/Single-task compression]"
# The engine input omits system/tools. Observe the actual request prefix so
# compression audits can retain it without reconstructing it from templates.
_REQUEST_PREFIXES: dict[str, dict[str, Any]] = {}
_PROMPT = """You record facts from conversation history.

Input:
- previous_facts: a factual summary of earlier history; it may be empty.
- messages: the consecutive history fragment to compact now.

The original task and other messages are retained separately. You do not see the
complete conversation. Do not assess overall task completion, current global
progress, or what should happen next. Record only evidence explicitly supplied.
Do not infer events before or after this material.

Rules:
1. Distinguish user statements, assistant plans/inferences/claims, tool calls,
   and actual tool results. A plan, attempt, or claim of success is not verified
   success. Attribute statements to their source.
2. Preserve concrete objects, paths, commands, identifiers, values, errors,
   explicit decisions, and their stated reasons. Consolidate repetition without
   merging distinct outcomes or sources.
3. State describes this material's recording scope only. Write "the last test
   recorded in this fragment failed", not "the task is currently failing".
   Write "no repair verification appears in the supplied material", not
   "the issue remains unresolved". Absence here does not prove global absence.
4. Incorporate previous facts. Update an earlier state only when new evidence
   supports the change. If a later record verifies repair, retain the sequence
   of earlier failure and later verification. Otherwise retain uncertainty.
   Retain earlier distinct facts, including named materials, object counts,
   recorded errors, and artifact details, even when the new fragment concerns
   something else. New observations supplement older facts rather than replace
   them. File I/O records do not substitute for non-file observations.
5. Do not redefine the original task, decide that user requests are obsolete,
   prescribe future actions, or reconstruct later messages.
6. Summarize recorded file I/O by exact path: reads, successful creations,
   writes/edits, moves (source and destination), and deletions. For each file,
   briefly state its purpose only when the material supports it, what changed,
   and the last recorded operation/result. Distinguish requested/planned paths
   from confirmed writes, working checkpoints from requested final deliverables,
   and successful writes from independently verified file contents. If purpose
   or verification is absent, say so within this material's scope. Carry these
   file records into updates; combine edits to the same path without inventing
   its current filesystem state or losing a recorded move/deletion/failure.
7. Keep the record descriptive and neutral. Use attributed declarative sentences,
   not imperatives, recommendations, questions, reminders, judgments, or future
   action lists. Report "the assistant proposed X" when that proposal occurs in
   the source; do not turn it into advice from this record. File entries describe
   recorded operations and outcomes, not instructions to open, use, fix, or verify
   files. Missing evidence is a scoped observation, not a request for more work.
8. Record directly visible details of supplied image attachments as image
   observations, with the attachment number and originating user message or
   tool_call_id. Distinguish visible content from tool claims and verification:
   an image does not establish execution success, file writes, or task completion.
   State uncertainty when a visual detail cannot be determined. The record
   replaces this fragment; retain observable content rather than bare attachment
   references whose pixels will no longer be present in the conversation.

Use these headings; omit sections unsupported by the material:
## Recorded operations and results
## Explicitly stated requirements and decisions
## Last state recorded in the supplied material
## Errors and verification absent from the supplied material
## Recorded file I/O and artifact destinations
## Key references and values

Write the finished factual record directly in the source material's language.
Output no greeting, drafting notes, self-corrections, or wording discussion.
Image attachments correspond to numbered references in messages."""


def _project_request(request: dict[str, Any], api_mode: str | None, *, media_dir: Path,
                     prefix: str) -> tuple[list[dict[str, Any]], list[str]]:
    options: dict[str, Any] = {"media_dir": media_dir, "prefix": prefix, "known_success": {}}
    if api_mode == "anthropic_messages":
        messages, images, media = _anthropic_messages(
            request.get("messages", []), request.get("system"), **options,
        )
    elif api_mode == "codex_responses":
        messages, images, media = _responses_messages(
            request.get("input", []), request.get("instructions"), **options,
        )
    else:
        messages, images, media = _chat_messages(request.get("messages", []), **options)
    for path, payload in media:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    return messages, images


def _ranges(ids: list[int]) -> list[list[int]]:
    result: list[list[int]] = []
    for number in sorted(set(ids)):
        if result and number == result[-1][1] + 1:
            result[-1][1] = number
        else:
            result.append([number, number])
    return result


def _blocks(messages: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group calls with their results; a cut must never manufacture orphan tools."""
    result: list[list[dict[str, Any]]] = []
    index = 0
    while index < len(messages):
        message = messages[index]
        if message["role"] == "tool":
            raise ValueError("orphan tool result in compression input")
        block = [message]
        index += 1
        calls = message.get("tool_calls") or []
        if calls:
            expected = {call["id"] for call in calls}
            found: set[str] = set()
            while index < len(messages) and messages[index]["role"] == "tool":
                tool = messages[index]
                call_id = tool["tool_call_id"]
                if call_id not in expected or call_id in found:
                    raise ValueError("tool result does not match its compression input calls")
                found.add(call_id)
                block.append(tool)
                index += 1
            if found != expected:
                raise ValueError("incomplete tool-call group in compression input")
        result.append(block)
    return result


def _plain(message: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value for key, value in message.items()
        if not key.startswith("_") and key not in {
            "timestamp", "token_count", "finish_reason", "message_id", "observed",
        }
    }


class SingleTaskCompressor(ContextCompressor):
    def __init__(self, config: dict[str, Any]):
        # General plugins are deep-copied before update_model; no clients or DB here.
        self.config = copy.deepcopy(config)
        self._initialized = False
        self._session_db = None
        self._session_id = ""
        self._summary_vision: bool | None = None
        self._vision_checked = False

    @property
    def name(self) -> str:
        return "single-task"

    def update_model(
        self, model: str, context_length: int, base_url: str = "", api_key: Any = "",
        provider: str = "", api_mode: str = "", max_tokens: int | None = None,
    ) -> None:
        if not self._initialized:
            settings = self.config.get("compression", {})
            if not settings.get("abort_on_summary_failure", True):
                raise ValueError("single-task requires abort_on_summary_failure=true")
            if settings.get("protect_first_n", 2) < 1:
                raise ValueError("single-task requires protect_first_n >= 1")
            super().__init__(
                model=model, config_context_length=context_length,
                threshold_percent=settings.get("threshold", 0.50),
                protect_first_n=settings.get("protect_first_n", 2),
                protect_last_n=settings.get("protect_last_n", 20),
                summary_target_ratio=settings.get("target_ratio", 0.20),
                abort_on_summary_failure=True, quiet_mode=True,
                max_tokens=max_tokens or self.config.get("model", {}).get("max_tokens"),
                base_url=base_url, api_key=api_key, provider=provider, api_mode=api_mode,
            )
            self._initialized = True
        else:
            super().update_model(
                model=model, context_length=context_length, base_url=base_url,
                api_key=api_key, provider=provider, api_mode=api_mode, max_tokens=max_tokens,
            )

    def on_session_end(self, session_id: str, messages: list[dict[str, Any]]) -> None:
        # Hermes calls this on compression, too. Traces are already durable;
        # retain effectiveness/calibration until a genuine reset/start.
        pass

    def on_session_reset(self) -> None:
        _REQUEST_PREFIXES.pop(self._session_id, None)
        super().on_session_reset()

    def on_session_start(self, session_id: str, **kwargs: Any) -> None:
        if kwargs.get("boundary_reason") != "compression":
            self.on_session_reset()
        elif kwargs.get("old_session_id") in _REQUEST_PREFIXES:
            _REQUEST_PREFIXES[session_id] = _REQUEST_PREFIXES.pop(kwargs["old_session_id"])
        super().on_session_start(session_id, **kwargs)

    def _restore(
        self, messages: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        restored = copy.deepcopy(messages)
        state: dict[str, Any] = {}
        for message in list(restored):
            content = message.get("content")
            texts = [content] if isinstance(content, str) else [
                part.get("text", "") for part in content or []
                if isinstance(part, dict) and part.get("type") == "text"
            ]
            for text in texts:
                if _START not in text:
                    continue
                if state:
                    raise ValueError("multiple single-task summaries in live context")
                start = text.index(_START)
                end = text.index(_END, start) + len(_END)
                state = json.loads(text[start + len(_START):end - len(_END)])
                # Standalone summary, or a separately appended text section.
                if start == 0 and end == len(text) and isinstance(content, str):
                    restored.remove(message)
                elif isinstance(content, str):
                    message["content"] = text[:start - 2] + text[end:]
                else:
                    message["content"] = [
                        part for part in content or []
                        if not (part.get("type") == "text" and part.get("text") == text)
                    ]
        layout = state.get("layout", [])
        if len(layout) > len(restored):
            raise ValueError("compression layout exceeds restored live history")
        next_id = state.get("next_id", 0)
        has_original = any(entry["kind"] == "original_user_input" for entry in layout)
        for index, message in enumerate(restored):
            if index < len(layout):
                entry = layout[index]
            else:
                role = message["role"]
                kind = {
                    "user": "user_input", "tool": "tool_result",
                }.get(role, role)
                if role == "user" and not has_original:
                    kind = "original_user_input"
                    has_original = True
                entry = {"id": next_id, "kind": kind}
                next_id += 1
            message["_single_task_id"] = entry["id"]
            message["_single_task_kind"] = entry["kind"]
        state["next_id"] = next_id
        return restored, state

    def _regions(
        self, messages: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[list[dict[str, Any]]], list[dict[str, Any]]]:
        blocks = _blocks(messages)
        head: list[dict[str, Any]] = []
        while blocks and (
            sum(message["role"] != "system" for message in head) < self.protect_first_n
            or not any(
                message.get("_single_task_kind") == "original_user_input" for message in head
            )
        ):
            head.extend(blocks.pop(0))
        tail: list[dict[str, Any]] = []
        while blocks:
            candidate = blocks[-1] + tail
            tokens = estimate_messages_tokens_rough([_plain(message) for message in candidate])
            if tail and tokens > self.tail_token_budget:
                break
            if len(tail) >= self.protect_last_n:
                break
            tail = blocks.pop() + tail
        return head, blocks, tail

    def has_content_to_compress(self, messages: list[dict[str, Any]]) -> bool:
        restored, _ = self._restore(messages)
        _, middle, _ = self._regions(restored)
        return bool(middle)

    def _accepts_images(self) -> bool:
        if self._vision_checked:
            return self._summary_vision is True
        declared = self.config.get("compression", {}).get("supports_vision")
        auxiliary = self.config.get("auxiliary", {}).get("compression", {})
        if declared is None:
            declared = auxiliary.get("supports_vision")
        if isinstance(declared, bool):
            self._summary_vision = declared
        else:
            client, model = get_text_auxiliary_client("compression", main_runtime=self._runtime())
            if client is None or not model:
                raise RuntimeError("No auxiliary compression provider available")
            provider = auxiliary.get("provider")
            if provider in {None, "", "auto"}:
                provider = self.provider
            # This main-model shortcut must not label a separate summary model.
            capability_config = copy.deepcopy(self.config)
            capability_config.get("model", {}).pop("supports_vision", None)
            self._summary_vision = _lookup_supports_vision(provider, model, capability_config)
        self._vision_checked = True
        return self._summary_vision is True

    def _request(self, previous_facts: str, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        # Keep complete text/reasoning/tool data. Images are sent as actual parts,
        # rather than embedding base64 bytes in text or pretending to inspect them.
        source = copy.deepcopy([_plain(message) for message in messages])
        images: list[dict[str, Any]] = []
        for message in source:
            content = message.get("content")
            if isinstance(content, list):
                cleaned = []
                for part in content:
                    if part.get("type") in {"image_url", "input_image", "image"}:
                        if not self._accepts_images():
                            continue  # Text-only/unknown: omit pixels, never describe them.
                        if part["type"] == "image":
                            image_source = part["source"]
                            if image_source["type"] != "base64":
                                raise ValueError("compression audit requires inline images")
                            url = (
                                f"data:{image_source['media_type']};base64,{image_source['data']}"
                            )
                            images.append({"type": "image_url", "image_url": {"url": url}})
                        else:
                            images.append({**part, "type": "image_url"})
                        cleaned.append({
                            "type": "text", "text": f"[Image attachment {len(images)}]",
                        })
                    else:
                        cleaned.append(part)
                message["content"] = cleaned
        text = json.dumps(
            {"previous_facts": previous_facts, "messages": source}, ensure_ascii=False,
        )
        content: Any = text
        if images:
            content = [{"type": "text", "text": text}]
            for number, image in enumerate(images, 1):
                content.extend([
                    {"type": "text", "text": f"[Image attachment {number}]"}, image,
                ])
        return [{"role": "system", "content": _PROMPT}, {"role": "user", "content": content}]

    def _aux_context(self) -> int:
        settings = self.config.get("auxiliary", {}).get("compression", {})
        configured = settings.get("context_length")
        if configured:
            return int(configured)
        runtime = self._runtime()
        client, model = get_text_auxiliary_client("compression", main_runtime=runtime)
        if client is None or not model:
            raise RuntimeError("No auxiliary compression provider available")
        key = getattr(client, "api_key", "")
        base_url = str(getattr(client, "base_url", ""))
        same_route = model == self.model and base_url.rstrip("/") == self.base_url.rstrip("/")
        return get_model_context_length(
            model, base_url=base_url,
            api_key=key if isinstance(key, str) else "",
            provider=settings.get("provider", self.provider),
            config_context_length=self.context_length if same_route else None,
            custom_providers=self.config.get("custom_providers"),
        )

    def _runtime(self) -> dict[str, Any]:
        return {"model": self.model, "provider": self.provider, "base_url": self.base_url,
                "api_key": self.api_key, "api_mode": self.api_mode}

    def _assemble(
        self, head: list[dict[str, Any]], tail: list[dict[str, Any]], state: dict[str, Any],
    ) -> list[dict[str, Any]]:
        result = copy.deepcopy(head + tail)
        state["layout"] = [
            {"id": message["_single_task_id"], "kind": message["_single_task_kind"]}
            for message in result
        ]
        text = _START + json.dumps(state, ensure_ascii=False, separators=(",", ":")) + _END
        head_role = head[-1]["role"] if head else "system"
        tail_role = tail[0]["role"] if tail else None
        role = "user" if head_role in {"system", "assistant", "tool"} else "assistant"
        if role == tail_role == "assistant" and (
            tail[0].get("anthropic_content_blocks") or tail[0].get("codex_message_items")
        ):
            # Native replay bypasses content. Keep signed/phase-bearing assistant
            # items intact; Hermes already merges adjacent plain user messages.
            role = "user"
        if role != tail_role:
            result.insert(len(head), {
                "role": role, "content": text, "_compressed_summary": True,
                "_single_task_id": state["summary_id"],
                "_single_task_kind": "compression_summary",
            })
        else:
            # Preserve the entire original message, with a distinct suffix/part.
            message = result[len(head)]
            content = message.get("content", "")
            if isinstance(content, str):
                message["content"] = content + "\n\n" + text
            else:
                message["content"] = [*content, {"type": "text", "text": text}]
            message["_compressed_summary"] = True
        return result

    def _abort(self, messages: list[dict[str, Any]], reason: str) -> list[dict[str, Any]]:
        self._last_compress_aborted = True
        self._last_summary_error = reason
        self._ineffective_compression_count += 1
        return messages

    def compress(
        self, messages: list[dict[str, Any]], current_tokens: int | None = None,
        focus_topic: str | None = None, force: bool = False,
    ) -> list[dict[str, Any]]:
        self._last_compress_aborted = False
        self._last_summary_error = None
        self._summary_vision = None
        self._vision_checked = False
        if force:
            self._clear_compression_failure_cooldown()
        attempt = get_hermes_home() / "compression" / uuid.uuid4().hex
        original = copy.deepcopy(messages)
        atomic_write_json(attempt / "input.json", {
            "messages": original, "tools": [],
            "metadata": {
                "source_session_id": self._session_id, "operation": "compression_input",
                "observed_request_prefix": _REQUEST_PREFIXES.get(self._session_id),
            },
        })
        result = messages
        state: dict[str, Any] = {}
        reason = "No compressible middle region"
        step = 0
        try:
            working, state = self._restore(original)
            atomic_write_json(attempt / "input.json", {
                "messages": original, "tools": [],
                "metadata": {
                    "source_session_id": self._session_id, "operation": "compression_input",
                    "observed_request_prefix": _REQUEST_PREFIXES.get(self._session_id),
                    "source_layout": [
                        {"id": message["_single_task_id"], "kind": message["_single_task_kind"]}
                        for message in working
                    ],
                    "previous_summary_id": state.get("summary_id"),
                },
            })
            head, middle, tail = self._regions(working)
            try:
                aux_context = self._aux_context() if middle else 0
            except (httpx.HTTPError, OpenAIError, RuntimeError) as error:
                aux_context = 0
                reason = f"{type(error).__name__}: {error}"
                self._record_compression_failure_cooldown(30.0, reason)
            output_budget = self.config.get("auxiliary", {}).get("compression", {}).get(
                "max_output_tokens", 65535,
            )
            input_budget = aux_context - output_budget - max(1024, aux_context // 20)
            # current_tokens may include system/tools; compare message estimates
            # consistently and carry the observed overhead into the target.
            old_estimate = estimate_messages_tokens_rough([_plain(message) for message in original])
            overhead = max(0, (current_tokens or old_estimate) - old_estimate)
            target = max(0, self.threshold_tokens - overhead)
            protected_tokens = estimate_messages_tokens_rough([
                _plain(message) for message in head + tail
            ])
            if protected_tokens >= target:
                reason = "Protected first/last messages already exceed target"
            while middle and aux_context > 0 and protected_tokens < target:
                chunk: list[dict[str, Any]] = []
                count = 0
                for block in middle:
                    candidate = chunk + block
                    request = self._request(state.get("facts", ""), candidate)
                    if estimate_messages_tokens_rough(request) > input_budget:
                        break
                    chunk = candidate
                    count += 1
                if not chunk:
                    reason = "Next complete tool/message group exceeds auxiliary input budget"
                    break
                step += 1
                request = self._request(state.get("facts", ""), chunk)
                metadata: dict[str, Any] = {
                    "operation": "compression", "source_session_id": self._session_id,
                    "source_ids": [message["_single_task_id"] for message in chunk],
                    "previous_summary_id": state.get("summary_id"),
                    "main_model": self.model,
                    "summary_supports_vision": self._summary_vision,
                    "configured_summary_runtime": self.config.get("auxiliary", {}).get(
                        "compression", {},
                    ),
                }
                # Runtime configuration may contain credential literals. Preserve
                # routing facts only; the response identifies the model actually used.
                metadata["configured_summary_runtime"] = {
                    key: value for key, value in metadata["configured_summary_runtime"].items()
                    if key in {"provider", "model", "base_url", "api_mode", "context_length"}
                }
                canonical, images, media = _chat_messages(
                    request, media_dir=attempt / "trajectory-media",
                    prefix=f"step-{step}", known_success={},
                )
                for path, payload in media:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(payload)
                segment: dict[str, Any] = {"messages": canonical, "tools": [], "metadata": metadata}
                if images:
                    segment["images"] = images
                trace_path = attempt / f"{step:04d}.json"
                atomic_write_json(trace_path, [segment])
                physical_attempts: dict[int, dict[str, Any]] = {}

                def capture(event: dict[str, Any]) -> None:
                    number = event["attempt_id"]
                    record = physical_attempts.setdefault(number, {
                        "messages": [], "tools": [],
                        "metadata": {**metadata, "operation": "compression_attempt"},
                    })
                    record["metadata"].update(
                        api_mode=event["api_mode"], raw_request=event["raw_request"],
                        status=event["event"],
                    )
                    if event["event"] == "request":
                        record["messages"], found = _project_request(
                            event["raw_request"], event["api_mode"],
                            media_dir=attempt / "trajectory-media",
                            prefix=f"step-{step}-attempt-{number}",
                        )
                        if found:
                            record["images"] = found
                    if "raw_response" in event:
                        record["metadata"]["raw_response"] = event["raw_response"]
                    if "error" in event:
                        error = event["error"]
                        record["metadata"]["error"] = f"{type(error).__name__}: {error}"
                        for field in ("raw_response", "raw_request", "output_budget_enforced"):
                            if getattr(error, field, None) is not None:
                                key = "error_raw_request" if field == "raw_request" else field
                                record["metadata"][key] = getattr(error, field)
                    atomic_write_json(attempt / f"{step:04d}-attempt-{number:04d}.json", [record])

                try:
                    with aux_interrupt_protection(), capture_auxiliary_attempts(capture):
                        response = call_llm(
                            task="compression", main_runtime=self._runtime(),
                            messages=request, max_tokens=output_budget,
                        )
                except (httpx.HTTPError, OpenAIError, RuntimeError, TimeoutError) as error:
                    segment["metadata"]["error"] = f"{type(error).__name__}: {error}"
                    for field in (
                        "raw_response", "raw_request", "api_mode", "output_budget_enforced",
                    ):
                        if getattr(error, field, None) is not None:
                            segment["metadata"][field] = getattr(error, field)
                    if physical_attempts:
                        observed = physical_attempts[max(physical_attempts)]
                        segment["messages"] = copy.deepcopy(observed["messages"])
                        if observed.get("images"):
                            segment["images"] = observed["images"]
                        else:
                            segment.pop("images", None)
                        for field in ("raw_request", "api_mode", "raw_response"):
                            if field in observed["metadata"]:
                                segment["metadata"][field] = observed["metadata"][field]
                    atomic_write_json(trace_path, [segment])
                    reason = segment["metadata"]["error"]
                    self._record_compression_failure_cooldown(30.0, reason)
                    break
                message = response.choices[0].message
                if isinstance(message, dict):
                    message = SimpleNamespace(**message)
                if getattr(response, "raw_response", None) is not None:
                    segment["metadata"]["raw_response"] = response.raw_response
                elif hasattr(response, "model_dump"):
                    segment["metadata"]["raw_response"] = response.model_dump(mode="json")
                for field in ("raw_request", "api_mode", "output_budget_enforced"):
                    if getattr(response, field, None) is not None:
                        segment["metadata"][field] = getattr(response, field)
                if physical_attempts:
                    observed = physical_attempts[max(physical_attempts)]["metadata"]
                    for field in ("raw_request", "api_mode"):
                        segment["metadata"][field] = observed[field]
                finish_reason = getattr(response.choices[0], "finish_reason", None)
                segment["metadata"]["finish_reason"] = finish_reason
                if getattr(response, "usage", None) is not None:
                    usage = response.usage
                    segment["metadata"]["usage"] = (
                        usage.model_dump() if hasattr(usage, "model_dump")
                        else usage if isinstance(usage, dict) else vars(usage)
                    )
                if getattr(response, "model", None):
                    segment["metadata"]["model"] = response.model
                # Persist native output even if its canonical projection is invalid.
                atomic_write_json(trace_path, [segment])
                native_request = segment["metadata"].get("raw_request")
                api_mode = segment["metadata"].get("api_mode")
                if native_request:
                    canonical, images = _project_request(
                        native_request, api_mode, media_dir=attempt / "trajectory-media",
                        prefix=f"step-{step}",
                    )
                    segment["messages"] = canonical
                    segment.pop("images", None)
                    if images:
                        segment["images"] = images
                segment["messages"].append(_assistant(message))
                atomic_write_json(trace_path, [segment])
                if physical_attempts:
                    number = max(physical_attempts)
                    record = physical_attempts[number]
                    record["messages"].append(_assistant(message))
                    atomic_write_json(attempt / f"{step:04d}-attempt-{number:04d}.json", [record])
                if finish_reason not in {None, "stop", "end_turn"} or getattr(
                    message, "tool_calls", None,
                ):
                    reason = f"Auxiliary summary did not finish normally: {finish_reason}"
                    break
                facts = getattr(message, "content", None)
                if not isinstance(facts, str) or not facts.strip():
                    reason = "Auxiliary response contains no factual summary content"
                    break
                next_state = copy.deepcopy(state)
                covered = [
                    number for start, end in state.get("covered_ranges", [])
                    for number in range(start, end + 1)
                ] + metadata["source_ids"]
                next_state.update(
                    facts=facts, covered_ranges=_ranges(covered), summary_id=state["next_id"],
                    next_id=state["next_id"] + 1,
                )
                remainder = [message for block in middle[count:] for message in block] + tail
                candidate_result = self._assemble(head, remainder, next_state)
                before = estimate_messages_tokens_rough([_plain(message) for message in (
                    result if step > 1 else original
                )])
                after = estimate_messages_tokens_rough([
                    _plain(message) for message in candidate_result
                ])
                if after >= before:
                    reason = "Summary does not reduce context size"
                    break
                result = candidate_result
                state = next_state
                middle = middle[count:]
                reason = "Protected head, summary and tail exceed target" if not middle else ""
                atomic_write_json(attempt / "result.json", {
                    "messages": result, "tools": [],
                    "metadata": {"status": "progress", "state": state},
                })
                if after <= target:
                    reason = ""
                    break
        except BaseException as error:
            # Keep programming failures visible, while retaining interrupted traces.
            atomic_write_json(attempt / "result.json", {
                "messages": result, "tools": [],
                "metadata": {
                    "status": "interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
                    "error": f"{type(error).__name__}: {error}",
                },
            })
            if isinstance(error, TypeError):
                # Hermes retries TypeError as a legacy signature mismatch. An
                # internal defect must stop this operation, with its cause intact.
                raise ValueError("single-task compression implementation failed") from error
            raise
        if result is messages:
            result = self._abort(messages, reason)
            status = "aborted"
        else:
            self.compression_count += 1
            before = estimate_messages_tokens_rough([_plain(message) for message in original])
            after = estimate_messages_tokens_rough([_plain(message) for message in result])
            self._last_compression_savings_pct = 100 * (before - after) / max(1, before)
            self._ineffective_compression_count = (
                self._ineffective_compression_count + 1
                if self._last_compression_savings_pct < 10 else 0
            )
            status = "partial" if reason else "complete"
        atomic_write_json(attempt / "result.json", {
            "messages": result, "tools": [],
            "metadata": {"status": status, "reason": reason, "state": state},
        })
        return result


def _on_pre_api_request(**kwargs: Any) -> None:
    session_id = kwargs.get("session_id")
    if not session_id:
        return
    _REQUEST_PREFIXES[session_id] = copy.deepcopy({
        "system_messages": [
            message for message in kwargs.get("request_messages") or []
            if message.get("role") in {"system", "developer"}
        ],
        "system": kwargs.get("request_system"),
        "instructions": kwargs.get("request_instructions"),
        "tools": kwargs.get("request_tools") or [],
        "api_mode": kwargs.get("api_mode"),
    })


def register(ctx: Any) -> None:
    ctx.register_context_engine(SingleTaskCompressor(load_config()))
    ctx.register_hook("pre_api_request", _on_pre_api_request)
