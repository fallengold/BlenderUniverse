from __future__ import annotations

import json
import tarfile
from pathlib import Path

import yaml
from conftest import INTEGRATION_ROOT

from blender_universe.cli import main
from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.workflows.rollout import RolloutController


def test_terminal_workflow_archives_all_homes_after_cleanup(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["runtime"]["archive_root"] = "archive"
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    runtime = load_runtime_config(runtime_config_path)
    assert runtime.runtime.archive_root == tmp_path / "archive"
    result = RolloutController(runtime, INTEGRATION_ROOT).run_task(
        run_spec_path, load_task(run_spec_path)
    )
    assert result.status == "complete", result.error
    assert result.disposition == "evaluated"
    assert result.archive is not None and result.archive["status"] == "archived"
    archive = Path(result.archive["path"])
    assert archive.suffix == ".tar"
    with tarfile.open(archive) as packed:
        states = [m for m in packed.getmembers() if m.name.endswith("orchestration/run.json")]
        assert len(states) == 1
        stream = packed.extractfile(states[0])
        assert stream is not None
        assert json.load(stream)["status"] == "complete"
        names = [m.name for m in packed.getmembers()]
        assert any(n.endswith("producer-home/state.db") for n in names)
        assert any(n.rstrip("/").endswith("producer-home/home") for n in names)
        assert any(n.endswith("artifact-evaluation-home/state.db") for n in names)
        events = next(m for m in packed.getmembers() if m.name.endswith("trace/fake-events.txt"))
        stream = packed.extractfile(events)
        assert stream is not None
        assert "stop\n" in stream.read().decode()
    assert result.workspace is not None and result.workspace.is_dir()


def test_archive_failure_preserves_verdict(
    runtime_config_path: Path, run_spec_path: Path, tmp_path: Path,
    capsys, monkeypatch,
) -> None:
    monkeypatch.setenv("FAKE_PRODUCER_SAVE_SUBMISSION", "1")
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("keep", encoding="utf-8")
    document = yaml.safe_load(runtime_config_path.read_text(encoding="utf-8"))
    document["runtime"]["archive_root"] = str(blocker)
    runtime_config_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    assert main(["run", "--config", str(runtime_config_path), str(run_spec_path)]) == 1
    output = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert output[-1]["archive_failures"] == 1
    assert output[-1]["technical_failures"] == 0
    assert output[0]["disposition"] == "evaluated"
    run = Path(output[0]["workspace"])
    assert json.loads((run / "orchestration/run.json").read_text())["disposition"] == "evaluated"
    assert blocker.read_text() == "keep"
    assert json.loads((run / "orchestration/archive.json").read_text())["status"] == "failed"
