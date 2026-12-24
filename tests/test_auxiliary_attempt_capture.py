"""Every physical auxiliary attempt survives retries before final normalization."""
import asyncio
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock

import pytest
from agent import auxiliary_client as auxiliary


def completed(text="Facts", marker="raw marker"):
    return NS(choices=[NS(message=NS(content=text), finish_reason="stop")], marker=marker)


@pytest.fixture
def route(monkeypatch):
    def configure(create, fallback=None):
        client = NS(base_url="https://primary.test/v1", chat=NS(completions=NS(create=create)))
        monkeypatch.setattr(auxiliary, "_resolve_task_provider_model", lambda *args: (
            "custom", "local-model", client.base_url, "private-key", "chat_completions",
        ))
        monkeypatch.setattr(auxiliary, "_get_cached_client", lambda *args, **kwargs: (
            client, "local-model",
        ))
        monkeypatch.setattr(auxiliary, "_get_task_extra_body", lambda *args: {})
        monkeypatch.setattr(auxiliary, "_get_task_timeout", lambda *args, **kwargs: 30)
        monkeypatch.setattr(auxiliary, "_recoverable_pool_provider", lambda *args, **kwargs: None)
        monkeypatch.setattr(auxiliary, "_try_configured_fallback_chain", lambda *args, **kwargs: (
            fallback, "fallback-model", "custom",
        ))
        return client
    return configure


def call_args():
    return {"task": "compression", "messages": [{"role": "user", "content": "Facts"}],
            "max_tokens": 1234}


@pytest.mark.parametrize("asynchronous", [False, True])
def test_temperature_retry_retains_failed_attempt_before_success(route, asynchronous):
    error = RuntimeError("unsupported parameter: temperature")
    error.raw_response = {"marker": "early failure", "detail": "rejected temperature"}
    events = []

    def create(**kwargs):
        assert events[-1]["event"] == "request"  # already archived before network I/O
        if "temperature" in kwargs:
            raise error
        return completed()

    sdk = AsyncMock(side_effect=create) if asynchronous else Mock(side_effect=create)
    route(sdk)
    with auxiliary.capture_auxiliary_attempts(events.append):
        if asynchronous:
            result = asyncio.run(auxiliary.async_call_llm(**call_args(), temperature=0.5))
        else:
            result = auxiliary.call_llm(**call_args(), temperature=0.5)
    assert result.choices[0].message.content == "Facts"
    assert [event["event"] for event in events] == ["request", "error", "request", "response"]
    assert [event["attempt_id"] for event in events] == [1, 1, 2, 2]
    assert events[1]["error"] is error
    assert events[1]["error"].raw_response["marker"] == "early failure"
    assert events[0]["raw_request"]["temperature"] == 0.5
    assert "temperature" not in events[2]["raw_request"]
    assert events[3]["raw_response"]["marker"] == "raw marker"


def test_same_provider_transient_retry_keeps_both_attempts(route):
    error = RuntimeError("server dropped response")
    error.status_code = 503
    route(Mock(side_effect=[error, completed()]))
    events = []
    with auxiliary.capture_auxiliary_attempts(events.append):
        auxiliary.call_llm(**call_args())
    assert [event["event"] for event in events] == ["request", "error", "request", "response"]
    assert events[0]["raw_request"] == events[2]["raw_request"]


def test_provider_fallback_keeps_early_raw_error_and_effective_model(route):
    error = RuntimeError("credits exhausted")
    error.status_code = 402
    error.raw_response = {"marker": "early provider failure"}
    fallback = NS(base_url="https://fallback.test/v1", chat=NS(completions=NS(
        create=Mock(return_value=completed()),
    )))
    route(Mock(side_effect=error), fallback)
    events = []
    with auxiliary.capture_auxiliary_attempts(events.append):
        auxiliary.call_llm(**call_args())
    assert [event["event"] for event in events] == ["request", "error", "request", "response"]
    assert events[1]["error"].raw_response["marker"] == "early provider failure"
    assert events[0]["raw_request"]["model"] == "local-model"
    assert events[2]["raw_request"]["model"] == "fallback-model"


def test_observer_write_failure_aborts_without_network_or_fallback(route):
    sdk = Mock(return_value=completed())
    route(sdk)
    failure = OSError("disk write failed while storing request")

    def broken_observer(event):
        raise failure

    with pytest.raises(OSError) as caught:
        with auxiliary.capture_auxiliary_attempts(broken_observer):
            auxiliary.call_llm(**call_args())
    assert caught.value is failure
    sdk.assert_not_called()
    # Scope restoration means subsequent unrelated requests retain ordinary behavior.
    auxiliary.call_llm(**call_args())
    sdk.assert_called_once()


def test_existing_factory_exposes_each_http_attempt_without_sdk_retries(route, monkeypatch):
    import httpx

    events = []
    requests = []

    def handler(request):
        # Each physical request is observed before the transport sees it.
        assert events[-1]["event"] == "request"
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(503, json={"error": {"message": "Transient server failure"}})
        return httpx.Response(200, json={
            "id": "completion-test", "object": "chat.completion", "created": 1,
            "model": "local-model", "choices": [{
                "index": 0, "finish_reason": "stop",
                "message": {"role": "assistant", "content": "Facts"},
            }],
        })

    route(Mock())
    monkeypatch.setattr(auxiliary, "_openai_http_client_kwargs", lambda *args, **kwargs: {})
    with httpx.Client(transport=httpx.MockTransport(handler)) as http_client:
        client = auxiliary._create_openai_client(
            api_key="test-key", base_url="https://primary.test/v1", http_client=http_client,
        )
        assert client.max_retries == 0
        monkeypatch.setattr(auxiliary, "_get_cached_client", lambda *args, **kwargs: (
            client, "local-model",
        ))
        with auxiliary.capture_auxiliary_attempts(events.append):
            result = auxiliary.call_llm(**call_args())
    assert result.choices[0].message.content == "Facts"
    assert len(requests) == 2
    assert [event["event"] for event in events] == ["request", "error", "request", "response"]
    assert [event["attempt_id"] for event in events] == [1, 1, 2, 2]
    assert events[1]["error"].status_code == 503


def test_chat_raw_response_captured_before_validation_failure(route):
    raw = {"marker": "malformed complete raw response"}
    route(Mock(return_value=raw))
    events = []
    with pytest.raises(RuntimeError):
        with auxiliary.capture_auxiliary_attempts(events.append):
            auxiliary.call_llm(**call_args())
    assert events[0]["event"] == "request"
    assert events[1]["raw_response"] == raw


def test_native_responses_raw_response_captured_before_normalization_error(monkeypatch):
    final = NS(status="failed", output=[], error={"marker": "native failure before converter"})
    sdk = NS(base_url="https://api.openai.com/v1", responses=NS(create=Mock(return_value=[])))
    adapter = auxiliary._CodexCompletionsAdapter(sdk, "gpt-5.4")
    monkeypatch.setattr(
        "agent.codex_runtime._consume_codex_event_stream", lambda *args, **kwargs: final,
    )
    events = []
    with pytest.raises(RuntimeError):
        with auxiliary.capture_auxiliary_attempts(events.append):
            adapter.create(messages=[{"role": "user", "content": "Facts"}], max_tokens=1234)
    assert [event["event"] for event in events] == ["request", "response", "error"]
    assert events[0]["api_mode"] == "codex_responses"
    assert events[0]["raw_request"]["max_output_tokens"] == 1234
    assert "messages" not in events[0]["raw_request"]
    assert events[1]["raw_response"]["error"]["marker"] == "native failure before converter"
    assert events[2]["error"].raw_response == events[1]["raw_response"]


def test_native_anthropic_stream_fallback_records_each_physical_call(monkeypatch):
    from agent.anthropic_adapter import create_anthropic_message

    failure = RuntimeError("stream not supported")
    final = NS(content=[{"type": "text", "text": "Facts"}], marker="native raw")
    sdk = NS(messages=NS(stream=Mock(side_effect=failure), create=Mock(return_value=final)))
    events = []
    with auxiliary.capture_auxiliary_attempts(events.append):
        result = create_anthropic_message(
            sdk, {"model": "claude-sonnet-4-6", "messages": [], "max_tokens": 1234},
            attempt_capture=lambda kwargs, operation: auxiliary._capture_auxiliary_operation(
                "anthropic_messages", kwargs, operation,
            ),
        )
    assert result is final
    assert [event["event"] for event in events] == ["request", "error", "request", "response"]
    assert events[1]["error"] is failure
    assert events[3]["raw_response"]["marker"] == "native raw"
    assert all(event["api_mode"] == "anthropic_messages" for event in events)


def test_anthropic_adapter_keeps_raw_output_before_internal_conversion_error(monkeypatch):
    final = NS(content=[{"type": "text", "text": "Facts"}], marker="before conversion")
    sdk = NS(messages=NS(create=Mock(return_value=final)))
    adapter = auxiliary._AnthropicCompletionsAdapter(sdk, "claude-sonnet-4-6")
    failure = TypeError("normalizer defect")
    monkeypatch.setattr("agent.transports.get_transport", lambda *args: NS(
        normalize_response=Mock(side_effect=failure),
    ))
    events = []
    with pytest.raises(TypeError) as caught:
        with auxiliary.capture_auxiliary_attempts(events.append):
            adapter.create(messages=[{"role": "user", "content": "Facts"}], max_tokens=1234)
    assert caught.value is failure
    assert [event["event"] for event in events] == ["request", "response"]
    assert events[0]["raw_request"]["max_tokens"] == 1234
    assert events[1]["raw_response"]["marker"] == "before conversion"
