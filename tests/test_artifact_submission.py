from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest
from jsonschema import Draft202012Validator

from blender_universe.evaluators.agent.artifact_submission import (
    RESULT_NAME,
    assessment_schema,
    prepare_submission_tool,
    read_submitted_assessment,
    register,
)


def assessment():
    return {
        "dimensions": {
            key: {"score": 7.5, "reason": "Observed mesh", "evidence": ["Scene, frame 1"]}
            for key in ["task_fulfillment", "geometry"]
        },
        "rule_results": {
            "R1": {"score": 2, "reason": "Matches the reference", "evidence": ["render.png"]}
        },
    }


def test_tool_rejects_invalid_submission_then_commits_valid_result(tmp_path, monkeypatch):
    import hermes_constants

    monkeypatch.setattr(hermes_constants, "get_hermes_home", lambda: tmp_path)
    prepare_submission_tool(tmp_path, ("task_fulfillment", "geometry"), ("R1",))
    tools = []
    register(SimpleNamespace(register_tool=lambda **tool: tools.append(tool)))
    (tool,) = tools
    assert tool["return_direct"] is True
    invalid = assessment()
    invalid["rule_results"]["R1"]["score"] = 3
    response = json.loads(tool["handler"](invalid))
    assert response["error"]
    assert not (tmp_path / RESULT_NAME).exists()
    invalid["rule_results"]["R1"]["score"] = 2.0
    assert json.loads(tool["handler"](invalid))["error"]
    assert not (tmp_path / RESULT_NAME).exists()

    with pytest.raises(ValueError, match="without submitting"):
        read_submitted_assessment(tmp_path)
    assert json.loads(tool["handler"](assessment())) == {"submitted": True}
    assert read_submitted_assessment(tmp_path) == assessment()


@pytest.mark.parametrize(
    "change",
    ["missing_rule", "nested_capabilities", "extra_field", "missing_score", "bad_dimension_score"],
)
def test_generated_schema_rejects_observed_failure_modes(change):
    value = copy.deepcopy(assessment())
    if change == "missing_rule":
        value["rule_results"] = {}
    elif change == "nested_capabilities":
        value["dimensions"]["capabilities"] = {"geometry": value["dimensions"].pop("geometry")}
    elif change == "extra_field":
        value["dimensions"]["geometry"]["_note"] = "Extra annotation"
    elif change == "missing_score":
        del value["dimensions"]["geometry"]["score"]
    else:
        value["dimensions"]["geometry"]["score"] = 11
    validator = Draft202012Validator(assessment_schema(("task_fulfillment", "geometry"), ("R1",)))
    assert list(validator.iter_errors(value))
