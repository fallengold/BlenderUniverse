from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from hermes_state import SessionDB
from starlette.testclient import TestClient

from blender_universe.cli import main
from blender_universe.visualizer import create_visualizer_app


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _run_fixture(tmp_path: Path) -> tuple[Path, str, Path]:
    run_root = tmp_path / "runs"
    run_key = "scene-study/20260827T120000000000Z"
    run_dir = run_root / run_key
    producer_home = run_dir / "orchestration/producer-home"
    producer_home.mkdir(parents=True)
    _write_json(
        run_dir / "orchestration/run.json",
        {
            "task_id": "scene-study",
            "run_id": "20260827T120000000000Z",
            "status": "running",
            "stage": "producer_running",
            "updated_at": "2026-08-27T12:00:01Z",
        },
    )
    db = SessionDB(db_path=producer_home / "state.db")
    db.create_session("producer-session", "cli", model="test-model")
    db.append_message("producer-session", "user", "Make a cube")
    db.append_message(
        "producer-session",
        "assistant",
        "I will inspect the scene.",
        reasoning_content="The provider exposed this concise rationale.",
        tool_calls=[
            {
                "id": "call-1",
                "type": "function",
                "function": {"name": "blender_scene_info", "arguments": '{"detail":true}'},
            }
        ],
    )
    db.append_message(
        "producer-session",
        "tool",
        '{"objects":["Cube"]}',
        tool_name="blender_scene_info",
        tool_call_id="call-1",
    )
    db.close()
    trace = run_dir / "trace"
    trace.mkdir()
    (trace / "audit.jsonl").write_text(
        json.dumps({"timestamp": "2026-08-27T12:00:01Z", "event": "tool.completed"}) + "\n",
        encoding="utf-8",
    )
    (run_dir / "orchestration/producer-console.log").write_text(
        "MODEL_API_KEY=sk-test-secret-that-must-not-leak\nproducer output\n",
        encoding="utf-8",
    )
    artifact = run_dir / "output/render.png"
    artifact.parent.mkdir()
    artifact.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
    _write_json(
        run_dir / "evaluation/artifact.json",
        {
            "dimensions": {
                "task_fulfillment": {
                    "score": 8.5,
                    "reason": "The requested scene is complete.",
                    "evidence": ["output/render.png"],
                }
            },
            "rule_results": {
                "scene_created": {
                    "score": 2,
                    "reason": "The scene contains the requested geometry.",
                    "evidence": ["output/scene.blend"],
                }
            },
        },
    )
    _write_json(
        run_dir / "evaluation/process.json",
        {
            "dimensions": {
                "T1": {
                    "score": 7.5,
                    "rationale": "The workflow was efficient.",
                    "evidence": ["trace/audit.jsonl"],
                }
            },
            "findings": [
                {
                    "severity": "minor",
                    "summary": "One redundant inspection was performed.",
                    "evidence": ["trajectories/producer.json"],
                }
            ],
            "confidence": 0.8,
        },
    )
    (run_dir / "orchestration/connection.json").write_text("reviewer-token", encoding="utf-8")
    return run_root, run_key, run_dir


def test_visualizer_exposes_live_trajectory_without_sensitive_files(tmp_path: Path) -> None:
    run_root, run_key, _ = _run_fixture(tmp_path)
    client = TestClient(create_visualizer_app(run_root))

    runs = client.get("/api/runs").json()["runs"]
    assert [run["key"] for run in runs] == [run_key]

    response = client.get("/api/snapshot", params={"run": run_key})
    assert response.status_code == 200
    payload = response.json()
    assert payload["counts"] == {
        "messages": 3,
        "reasoning": 1,
        "tool_calls": 1,
        "tool_results": 1,
        "audit_events": 1,
    }
    assert payload["roles"][0]["key"] == "producer"
    assert payload["roles"][0]["label"] == "Producer"
    messages = payload["roles"][0]["messages"]
    assert messages[1]["text"] == "I will inspect the scene."
    assert messages[1]["reasoning"] == "The provider exposed this concise rationale."
    assert messages[1]["id"] is not None
    assert messages[1]["session_id"] == "producer-session"
    assert messages[1]["tool_calls"][0]["id"] == "call-1"
    assert messages[1]["tool_calls"][0]["name"] == "blender_scene_info"
    assert messages[2]["role"] == "tool"
    assert messages[2]["tool_call_id"] == "call-1"
    assert payload["evaluation"]["artifact"]["dimensions"]["task_fulfillment"] == {
        "score": 8.5,
        "reason": "The requested scene is complete.",
        "evidence": ["output/render.png"],
    }
    assert set(payload["evaluation"]["artifact"]) == {"dimensions", "rule_results"}
    assert payload["evaluation"]["artifact"]["rule_results"]["scene_created"] == {
        "score": 2,
        "reason": "The scene contains the requested geometry.",
        "evidence": ["output/scene.blend"],
    }
    assert payload["evaluation"]["process"]["dimensions"]["T1"]["score"] == 7.5
    assert payload["evaluation"]["process"]["findings"][0]["severity"] == "minor"
    assert payload["evaluation"]["process"]["confidence"] == 0.8
    assert "sk-test-secret-that-must-not-leak" not in payload["consoles"][0]["text"]

    media = client.get("/api/media", params={"run": run_key, "path": "output/render.png"})
    assert media.status_code == 200
    assert media.content.startswith(b"\x89PNG")
    assert (
        client.get(
            "/api/media", params={"run": run_key, "path": "orchestration/connection.json"}
        ).status_code
        == 404
    )
    assert (
        client.get(
            "/api/media", params={"run": run_key, "path": "orchestration/producer-home/state.db"}
        ).status_code
        == 404
    )
    assert client.get("/api/media", params={"run": run_key, "path": "../env.sh"}).status_code == 404


def test_visualizer_page_contains_live_views(tmp_path: Path) -> None:
    run_root, _, _ = _run_fixture(tmp_path)
    response = TestClient(create_visualizer_app(run_root)).get("/")

    assert response.status_code == 200
    assert "Hermes Blender Live" in response.text
    assert "role: 'producer'" in response.text
    assert "Model reasoning · upstream-provided" in response.text
    assert 'data-tab="driver"' in response.text
    assert "data-detail-key=" in response.text
    assert "rememberDetailState(stream)" in response.text
    assert "restoreDetailState(stream)" in response.text
    assert "detailScroll: new Map()" in response.text
    assert "content.scrollTop = scroll.top" in response.text
    assert "content.scrollLeft = scroll.left" in response.text
    assert 'class="tool-response"' in response.text
    assert "const jsonHtml = value =>" in response.text
    assert "document.dimensions || {}" in response.text
    assert "document.rule_results || {}" in response.text
    assert "document.weighted_score" in response.text
    assert "document.confidence" in response.text
    assert "value.rationale" in response.text
    assert "finding.evidence" in response.text
    assert "document.scores" not in response.text
    assert "document.hard_gates" not in response.text
    assert "document.weighted_total" not in response.text
    assert "setInterval(refresh, 1000)" in response.text


@pytest.mark.skipif(
    shutil.which("node") is None, reason="Node.js is needed to execute UI rendering"
)
def test_visualizer_renders_three_value_rules_and_process_assessment(tmp_path: Path) -> None:
    run_root, _, _ = _run_fixture(tmp_path)
    page = TestClient(create_visualizer_app(run_root)).get("/").text
    # Run the actual renderer without requiring a browser or a DOM implementation.
    helpers = "\n".join(
        line.strip()
        for line in page.splitlines()
        if line.strip().startswith(("const escapeHtml =", "const label ="))
    )
    renderer = page.split("    function evaluationBlock(", 1)[1].split(
        "    function renderEvaluation()", 1
    )[0]
    artifact = {
        "rule_results": {
            f"R{score}": {
                "score": score,
                "reason": f"Rule {score} reason <checked>",
                "evidence": [f"evaluation/rule-{score}.png"],
            }
            for score in range(3)
        },
        "dimensions": {
            "geometry": {
                "score": 8.5,
                "reason": "Geometry reason",
                "evidence": ["evaluation/back.png"],
            }
        },
    }
    process = {
        "dimensions": {"T1": {"score": 7, "rationale": "Process rationale"}},
        "findings": [{"severity": "minor", "summary": "Process finding"}],
        "confidence": 0.8,
    }
    script = (
        helpers
        + "\nfunction evaluationBlock("
        + renderer
        + "\nconsole.log(JSON.stringify(["
        + f"evaluationBlock('artifact', {json.dumps(artifact)}),"
        + f"evaluationBlock('process', {json.dumps(process)})]));"
    )
    completed = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    artifact_html, process_html = json.loads(completed.stdout)
    for score, verdict in enumerate(("NOT MET", "PARTIALLY MET", "FULLY MET")):
        assert f"{score}/2 · {verdict}" in artifact_html
        assert f"Rule {score} reason &lt;checked&gt;" in artifact_html
        assert f"evaluation/rule-{score}.png" in artifact_html
    assert "Geometry reason" in artifact_html
    assert "evaluation/back.png" in artifact_html
    for removed in ("outcome", "weighted score", "confidence", "Findings", "undefined"):
        assert removed not in artifact_html
    assert "Process rationale" in process_html
    assert "Process finding" in process_html
    assert "confidence" in process_html


def test_visualize_cli_accepts_only_loopback(tmp_path: Path) -> None:
    run_root = tmp_path / "runs"
    run_root.mkdir()
    with patch("blender_universe.cli.run_visualizer") as visualizer:
        assert (
            main([
                "visualize",
                "--run-root",
                str(run_root),
                "--host",
                "127.0.0.1",
                "--port",
                "9121",
            ])
            == 0
        )
    visualizer.assert_called_once_with(run_root=run_root, host="127.0.0.1", port=9121)

    assert (
        main([
            "visualize",
            "--run-root",
            str(run_root),
            "--host",
            "0.0.0.0",
        ])
        == 2
    )


def test_visualizer_reads_explicit_evaluator_metrics(tmp_path: Path) -> None:
    run_root, run_key, run_dir = _run_fixture(tmp_path)
    result = {
        "task_id": "scene-study",
        "evaluator": "agent_rubric",
        "status": "completed",
        "metrics": {"chamfer": 0.02},
        "details": {},
        "evidence": [],
        "error": None,
    }
    _write_json(run_dir / "evaluation/artifact/result.json", result)
    client = TestClient(create_visualizer_app(run_root))
    response = client.get("/api/snapshot", params={"run": run_key})
    assert response.status_code == 200
    assert response.json()["evaluation"]["artifact"] == result
    image = run_dir / "evaluation/artifact/generated/Image_005.png"
    image.parent.mkdir(parents=True)
    image.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
    media = client.get("/api/media", params={"run": run_key, "path": image.relative_to(run_dir)})
    assert media.status_code == 200
