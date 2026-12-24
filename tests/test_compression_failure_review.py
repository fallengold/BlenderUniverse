"""Document the confirmed pre-summary TypeError boundary regression."""

import json

import pytest
from test_single_task_compression_integration import selected_agent as selected_agent


def test_internal_group_failure_is_recorded_once_without_legacy_signature_retry(selected_agent):
    agent, _, _, calls, home = selected_agent
    messages = [
        {"role": "user", "content": "Build the scene."},
        {"role": "assistant", "content": "Inspect the scene.", "tool_calls": [{"id": []}]},
    ]
    with pytest.raises(ValueError) as caught:
        agent._compress_context(messages, "Make the scene.", approx_tokens=50000)
    assert isinstance(caught.value.__cause__, TypeError)
    assert not calls
    attempts = list((home / "compression").iterdir())
    assert len(attempts) == 1
    result = json.loads((attempts[0] / "result.json").read_text(encoding="utf-8"))
    assert result["metadata"]["status"] == "failed"
    assert result["metadata"]["error"].startswith("TypeError:")
