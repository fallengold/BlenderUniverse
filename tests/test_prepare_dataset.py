from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/prepare_dataset.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("prepare_dataset", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_synthetic_dataset(root: Path) -> Path:
    present_rel = "tasks/t1/environment/inputs/resources/present.png"
    present = root / present_rel
    present.parent.mkdir(parents=True, exist_ok=True)
    present.write_bytes(b"ok")
    manifest = {
        "schema_version": 1,
        "dataset": "BlenderUniverse",
        "entries": [
            {
                "task_id": "t1",
                "scope": "public",
                "rel_path": "present.png",
                "target_paths": [present_rel],
                "status": "prepare",
                "provider": "http_file",
                "source_url": "https://example.invalid/present.png",
                "fallback_urls": [],
                "license": "test",
                "params": {},
            },
            {
                "task_id": "t2",
                "scope": "public",
                "rel_path": "missing.png",
                "target_paths": ["tasks/t2/environment/inputs/resources/missing.png"],
                "status": "prepare",
                "provider": "http_file",
                "source_url": "https://example.invalid/missing.png",
                "fallback_urls": [],
                "license": "test",
                "params": {},
            },
            {
                "task_id": "t3",
                "scope": "public",
                "rel_path": "manual.pdf",
                "target_paths": [
                    "tasks/t3/environment/inputs/resources/manual.pdf",
                    "tasks/t3/tests/dataset/tasks/t3/resources/manual.pdf",
                ],
                "status": "manual_download_required",
                "provider": "http_pdf_page",
                "source_url": "https://example.invalid/manual.pdf",
                "fallback_urls": [],
                "license": "test",
                "params": {"page": 1, "dpi": 150},
            },
            {
                "task_id": "t4",
                "scope": "public",
                "rel_path": "gone.blend",
                "target_paths": ["tasks/t4/environment/inputs/resources/gone.blend"],
                "status": "unavailable_upstream",
                "provider": "blenderkit",
                "source_url": "https://example.invalid/gone",
                "fallback_urls": [],
                "license": "test",
                "params": {},
            },
        ],
    }
    (root / "prepare_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


def test_help_documents_download_and_restore_flags() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    for flag in ("--download", "--repo-id", "--check", "--dry-run", "--local-source"):
        assert flag in proc.stdout


def test_check_reports_exact_counts(tmp_path: Path) -> None:
    root = _write_synthetic_dataset(tmp_path / "ds")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--dataset-root", str(root), "--check"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "prepare:http_file" in proc.stdout
    assert "present=  1 missing=  1" in proc.stdout
    assert "manual_download_required:http_pdf_page" in proc.stdout
    assert "unavailable_upstream:blenderkit" in proc.stdout


def test_dry_run_lists_only_missing_prepare_entries(tmp_path: Path) -> None:
    root = _write_synthetic_dataset(tmp_path / "ds")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--dataset-root", str(root), "--dry-run"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Would prepare 1 missing entries" in proc.stdout
    assert "t2/missing.png" in proc.stdout
    assert "t1/present.png" not in proc.stdout
    assert "t3/manual.pdf" not in proc.stdout
    assert "t4/gone.blend" not in proc.stdout


def test_local_source_copies_manual_file_to_all_targets(tmp_path: Path) -> None:
    root = _write_synthetic_dataset(tmp_path / "ds")
    local_dir = tmp_path / "manual"
    src_file = local_dir / "t3/manual.pdf"
    src_file.parent.mkdir(parents=True)
    src_file.write_bytes(b"%PDF-1.4 test")

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--dataset-root",
            str(root),
            "--tasks",
            "t3",
            "--local-source",
            str(local_dir),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "manual_copied=1" in proc.stdout
    assert (root / "tasks/t3/environment/inputs/resources/manual.pdf").read_bytes() == b"%PDF-1.4 test"
    assert (root / "tasks/t3/tests/dataset/tasks/t3/resources/manual.pdf").read_bytes() == b"%PDF-1.4 test"


def test_download_only_invokes_snapshot_download(tmp_path: Path, monkeypatch) -> None:
    mod = _load_module()
    dest = tmp_path / "hf-ds"
    captured: dict[str, object] = {}

    fake_hub = types.ModuleType("huggingface_hub")

    def fake_snapshot_download(**kwargs):
        captured.update(kwargs)
        return str(dest)

    fake_hub.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake_hub)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(SCRIPT),
            "--dataset-root",
            str(dest),
            "--download",
            "--repo-id",
            "org/BlenderUniverse",
            "--revision",
            "v1.0",
            "--download-only",
        ],
    )
    assert mod.main() == 0
    assert captured == {
        "repo_id": "org/BlenderUniverse",
        "repo_type": "dataset",
        "revision": "v1.0",
        "local_dir": str(dest.resolve()),
    }


def test_prepare_http_file_converts_gif_to_png(tmp_path: Path, monkeypatch) -> None:
    import io

    from PIL import Image

    mod = _load_module()
    gif_buf = io.BytesIO()
    Image.new("RGB", (8, 6), color=(10, 20, 30)).save(gif_buf, format="GIF")
    gif_bytes = gif_buf.getvalue()
    assert gif_bytes.startswith(b"GIF")

    monkeypatch.setattr(mod, "_fetch_with_fallbacks", lambda entry, hf_token: gif_bytes)
    entry = {
        "task_id": "m16",
        "rel_path": "ref-03.png",
        "target_paths": ["tasks/m16/environment/inputs/resources/ref-03.png"],
        "source_url": "https://example.invalid/engaged.gif",
        "fallback_urls": [],
        "params": {},
    }
    mod._prepare_http_file(entry, tmp_path, tmp_path / "cache", None, None)
    out = tmp_path / "tasks/m16/environment/inputs/resources/ref-03.png"
    assert out.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_skip_gated_skips_hf_token_entries(tmp_path: Path, monkeypatch, capsys) -> None:
    ds = tmp_path / "ds"
    ds.mkdir()
    manifest = {
        "entries": [
            {
                "task_id": "nvs-N01",
                "rel_path": "inputs/view.jpg",
                "status": "prepare",
                "provider": "http_file",
                "source_url": "https://huggingface.co/datasets/DL3DV/example.jpg",
                "target_paths": ["tasks/nvs-N01/environment/inputs/view.jpg"],
                "params": {"requires_hf_token": True},
            }
        ]
    }
    (ds / "prepare_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(
        sys,
        "argv",
        ["prepare_dataset.py", "--dataset-root", str(ds), "--providers", "http_file", "--skip-gated"],
    )
    mod = _load_module()
    rc = mod.main()
    out = capsys.readouterr().out
    assert rc == 0
    assert "skipped_gated=1" in out
    assert "failed=0" in out
