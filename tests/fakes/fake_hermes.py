#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import yaml
from hermes_state import SessionDB


def option(arguments: list[str], name: str) -> str | None:
    try:
        return arguments[arguments.index(name) + 1]
    except (ValueError, IndexError):
        return None


def record_event(workspace: Path, event: str) -> None:
    trace = workspace / "trace"
    trace.mkdir(exist_ok=True)
    with (trace / "fake-events.txt").open("a", encoding="utf-8") as stream:
        stream.write(event + "\n")


def response(role: str, workspace: Path, query: str) -> str:
    if role == "critique":
        round_number = int(Path(os.environ["HERMES_HOME"]).name.split("-")[-1])
        satisfied = (
            os.environ.get("FAKE_CRITIQUE_ALWAYS_UNSATISFIED") != "1" and round_number >= 2
        )
        return json.dumps(
            {
                "satisfied": satisfied,
                "feedback": (
                    "The repaired artifact now satisfies the user."
                    if satisfied
                    else "Increase the visible material contrast and inspect again."
                ),
            }
        )
    if role == "artifact_evaluation":
        schema_path = Path(os.environ["HERMES_HOME"]) / "assessment-schema.json"
        if schema_path.exists():
            schema = json.loads(schema_path.read_text())
            assessment = {
                key: value["properties"] for key, value in schema["properties"].items()
            }
        else:
            task_file = workspace / "input/task/task.json"
            if not task_file.is_file():
                base = workspace.parent if workspace.name == "artifact-evaluation" else workspace
                task_file = (
                    base.parents[2] / "control" / base.parents[1].name
                    / base.parent.name / base.name / "task.json"
                )
            frozen = json.loads(task_file.read_text())
            assessment = {
                "dimensions": dict.fromkeys([
                    "task_fulfillment", *frozen["capabilities"]["primary"],
                    *frozen["capabilities"]["secondary"],
                ]),
                "rule_results": {rule["id"]: {} for rule in frozen["rules"]},
            }
        dimensions = assessment["dimensions"]
        return json.dumps(
            {
                "dimensions": {
                    dimension: {
                        "score": 8.0,
                        "reason": "The fake evidence supports this dimension.",
                        "evidence": ["trace/submission.json"],
                    }
                    for dimension in dimensions
                },
                "rule_results": {
                    rule_id: {
                        "score": int(os.environ.get("FAKE_RULE_SCORE", "2")),
                        "reason": "The fake rule evidence supports this result.",
                        "evidence": ["trace/submission.json"],
                    }
                    for rule_id in assessment["rule_results"]
                },
            }
        )
    if role == "producer" and os.environ.get("FAKE_PRODUCER_SAVE_SUBMISSION") == "1":
        (workspace / "output").mkdir(exist_ok=True)
        (workspace / "output/submission.blend").write_bytes(b"FAKE-SUBMISSION")
    return f"Producer completed invocation: {query}"


def append_trajectory(
    *, home: Path, session_id: str, role: str, query: str, content: str
) -> None:
    metadata = json.loads(os.environ["PIPELINE_TRAJECTORY_METADATA"])
    config = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    messages = [{"role": "system", "content": config["agent"]["system_prompt"]}]
    trajectory = Path(os.environ["PIPELINE_TRAJECTORY_PATH"])
    existing = json.loads(trajectory.read_text(encoding="utf-8")) if trajectory.exists() else []
    current = next(
        (
            item
            for item in reversed(existing)
            if (item.get("metadata") or {}).get("role") == role
            and (item.get("metadata") or {}).get("critique_round")
            == metadata.get("critique_round")
            and (item.get("metadata") or {}).get("session_id") == session_id
        ),
        None,
    )
    if current is not None:
        current["messages"].extend(
            [
                {"role": "user", "content": query},
                {"role": "assistant", "content": content},
            ]
        )
        segments = existing
    else:
        messages.extend(
            [
                {"role": "user", "content": query},
                {"role": "assistant", "content": content},
            ]
        )
        ordinal = 1 + sum(
            1
            for item in existing
            if (item.get("metadata") or {}).get("role") == role
            and (item.get("metadata") or {}).get("critique_round")
            == metadata.get("critique_round")
        )
        segment = {
            "messages": messages,
            "tools": [],
            "metadata": {
                **metadata,
                "session_id": session_id,
                "segment_ordinal": ordinal,
                "model": "fake-model",
                "provider": "fake",
                "api_mode": "chat_completions",
            },
        }
        segments = [*existing, segment]
    trajectory.parent.mkdir(parents=True, exist_ok=True)
    temporary = trajectory.with_name(f".{trajectory.name}.tmp")
    temporary.write_text(
        json.dumps(segments, ensure_ascii=False, indent=4) + "\n",
        encoding="utf-8",
    )
    temporary.replace(trajectory)


def main() -> None:
    arguments = sys.argv[1:]
    if not arguments or arguments[0] != "chat":
        raise SystemExit("fake Hermes only supports chat")
    home = Path(os.environ["HERMES_HOME"])
    workspace = Path(os.environ["TERMINAL_CWD"])
    db = SessionDB(db_path=home / "state.db")
    metadata = json.loads(os.environ["PIPELINE_TRAJECTORY_METADATA"])
    role = str(metadata["role"])
    query = option(arguments, "--query") or ""
    resume = option(arguments, "--resume")
    record_event(workspace, "producer_repair" if role == "producer" and resume else role)
    if role == "producer" and resume:
        session_id = db.get_compression_tip(resume) or resume
        db.reopen_session(session_id)
    else:
        session_id = f"segment-{role}-{time.time_ns()}"
        db.create_session(session_id, "cli", model="fake-model", cwd=str(workspace))
    db.append_message(session_id, "user", query)
    content = response(role, workspace, query)
    if role == "artifact_evaluation" and (home / "assessment-schema.json").exists():
        from types import SimpleNamespace

        from blender_universe.evaluators.agent.artifact_submission import register

        registered = []
        register(SimpleNamespace(register_tool=lambda **tool: registered.append(tool)))
        result = json.loads(registered[0]["handler"](json.loads(content)))
        assert result == {"submitted": True}, result
        content = "Assessment submitted."

    db.append_message(session_id, "assistant", content, finish_reason="stop")
    db.end_session(session_id, "agent_close")
    append_trajectory(
        home=home,
        session_id=session_id,
        role=role,
        query=query,
        content=content,
    )
    print(content)


if __name__ == "__main__":
    main()
