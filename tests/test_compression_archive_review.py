"""Compression raw data and media must survive the existing Run archive."""
from __future__ import annotations

import tarfile

from test_run_archive import workspace as workspace

from blender_universe.workflows.archive import archive_run


def test_archive_retains_compression_inputs_outputs_and_both_media_roots(workspace, tmp_path):
    retained = {
        "orchestration/producer-home/compression/attempt/input.json": (
            b'{"messages": ["full input"]}'
        ),
        "orchestration/producer-home/compression/attempt/0001.json": b'[{"raw_response": "full"}]',
        "orchestration/producer-home/compression/attempt/result.json": b'{"status": "complete"}',
        "orchestration/producer-home/compression/attempt/trajectory-media/step.png": (
            b"summary pixels"
        ),
        "orchestration/producer-home/state.db": b"retained database",
        "trajectories/producer.json": b'[{"messages": ["actual main context"]}]',
        "trajectory-media/producer.png": b"main pixels",
    }
    for relative, payload in retained.items():
        path = workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    receipt = archive_run(workspace, tmp_path / "archive")
    with tarfile.open(receipt["path"]) as archive:
        restored = {
            member.name: archive.extractfile(member).read()
            for member in archive if member.isfile() and member.name in retained
        }
    assert restored == retained
