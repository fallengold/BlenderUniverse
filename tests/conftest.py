from __future__ import annotations

import json
import socket
import sys
from pathlib import Path

import pytest
import yaml

import blender_universe
from blender_universe.runners.hermes import HermesRunner

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
INTEGRATION_ROOT = Path(blender_universe.__file__).resolve().parent
PROVIDER_ROOT = REPOSITORY_ROOT / "externals/blender-driver"
FAKES = Path(__file__).parent / "fakes"
BENCHMARK_FIXTURE = Path(__file__).parent / "fixtures" / "benchmark"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def runtime_config_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("TEST_MODEL_API_KEY", "test-secret")
    monkeypatch.setattr(
        HermesRunner,
        "_command_prefix",
        lambda self: [sys.executable, str(FAKES / "fake_hermes.py")],
    )
    # A hermetic stand-in for the configured Blender runtime: real files at
    # platform-native paths, so preflight and terminal/PATH resolution work on
    # every host without pretending the test interpreter is Blender's python.
    blender_runtime = tmp_path / "blender-runtime"
    blender_runtime.mkdir(parents=True, exist_ok=True)
    blender_python = blender_runtime / "python"
    blender_python.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    blender_python.chmod(0o755)
    blender_executable = blender_runtime / (
        "blender.exe" if sys.platform == "win32" else "blender"
    )
    blender_executable.write_text("\n", encoding="utf-8")
    document = {
        "schema_version": 2,
        "benchmark": str(BENCHMARK_FIXTURE / "benchmark.yaml"),
        "runtime": {
            "uv": str(FAKES / "fake_uv.py"),
            "python": str(blender_python),
            "run_root": str(tmp_path / "runs"),
        },
        "model": {
        "id": "fake-model",
        "base_url": "http://127.0.0.1:9/v1",
        "api_key_env": "TEST_MODEL_API_KEY",
        "api_mode": "chat_completions",
        "context_length": 200000,
        "reasoning_effort": "high",
        "reasoning_summary": "off",
        },
        "hermes": {
            "retry": {"attempts": 3, "base_delay_seconds": 1, "max_delay_seconds": 4},
        },
        "blender": {
            "project_dir": str(PROVIDER_ROOT),
            "executable": str(blender_executable),
            "display_size": [1280, 800],
            "render_policy": "any",
        },
        "workflow": {
            "producer": {
                "system_prompt": {
                    "text": "You are the fake Producer."
                },
                "skills": ["skills/production/tool-contract-workspace"],
                "toolsets": [
                    "terminal", "file", "web", "vision", "blender", "blender_desktop"
                ],
                "initial": {"max_turns": 1, "timeout_seconds": 60},
                "repair": {"max_turns": 1, "timeout_seconds": 60},
            },
            "critique": {
                "system_prompt": {
                    "text": "You are the fake Critique."
                },
                "skills": [],
                "toolsets": ["terminal", "file", "vision", "blender"],
                "max_rounds": 2,
                "max_turns": 1, "timeout_seconds": 60,
            },
        },
        "evaluation": {
            "evaluator": {
                "_class_name": "blender_universe.evaluators.agent.AgentRubricEvaluator",
                "system_prompt": {
                    "text": "You are the fake Artifact Evaluator."
                },
                "skills": ["skills/evaluation/blender-evaluation"],
                "toolsets": ["terminal", "file", "vision", "blender"],
                "max_turns": 1,
                "timeout_seconds": 60,
            },
            "timeout_seconds": 300,
            "device": "cpu",
        },
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(document, sort_keys=True), encoding="utf-8")
    return path


@pytest.fixture
def run_spec_path(tmp_path: Path) -> Path:
    document = {
        "id": "fake-scene",
        "title": "Fake scene",
        "subject": "test",
        "scale": "single_object",
        "difficulty": 1,
        "capabilities": {"primary": ["A"], "secondary": ["D", "F"]},
        "resources": [
            {
                "path": "reference.txt",
                "kind": "reference",
                "role": "shape",
                "source": "test",
                "license": "test",
            }
        ],
        "rules": [
            {
                "id": "scene_created",
                "statement": "A small Blender scene is created and inspected.",
            }
        ],
    }
    path = tmp_path / "task.json"
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    (tmp_path / "reference.txt").write_text("reference\n", encoding="utf-8")
    (tmp_path / "task.md").write_text(
        "Create and inspect a small Blender scene for the contract test.\n",
        encoding="utf-8",
    )
    return path
