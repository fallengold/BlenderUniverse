"""Tests for the OpenClaw request-capture patch.

The patch edits an installed dependency, so the tests cover the two ways that
goes wrong: applying it twice, and applying it to a layout whose anchors moved.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

import pytest

from blender_universe.runners.openclaw import capture_patch as patch

_ANCHORED = """\
\tsomeFunction();
\tconst captureParams = {
\t\turl: parsedUrl.toString(),
\t\tmethod: currentInit?.method ?? "GET",
\t\trequestHeaders: currentInit?.headers,
\t\trequestBody: currentInit?.body ?? null,
\t};
\ttry {
\t\tresponse = await fetchImpl(parsedUrl.toString(), init);
\t} catch (error) {
\t\tthrow error;
\t}
"""

_SHIM = 'export * from "./fetch-guard-abc.mjs";\n'


def _make_package(root: Path, *, anchored: bool = True) -> Path:
    package = root / "openclaw"
    (package / "dist" / "native-hook-relay").mkdir(parents=True)
    (package / "package.json").write_text(
        json.dumps({"name": "openclaw", "version": "2026.9.9"}), encoding="utf-8"
    )
    body = _ANCHORED if anchored else "export const nothing = 1;\n"
    (package / "dist" / "fetch-guard-main.mjs").write_text(body, encoding="utf-8")
    (package / "dist" / "native-hook-relay" / "fetch-guard-relay.mjs").write_text(
        body, encoding="utf-8"
    )
    (package / "dist" / "fetch-guard-shim.mjs").write_text(_SHIM, encoding="utf-8")
    return package


def test_probe_reports_patchable_then_patched(tmp_path: Path) -> None:
    package = _make_package(tmp_path)

    before = patch.probe(package)
    assert before.patched is False
    # The re-export shim matches the filename glob but carries no anchor, so it
    # must be skipped rather than treated as a failure.
    assert len(before.pending) == 2
    assert any(f.path.name == "fetch-guard-shim.mjs" and not f.has_anchor for f in before.files)

    touched = patch.apply(package)
    assert len(touched) == 2

    after = patch.probe(package)
    assert after.patched is True
    assert after.pending == ()


def test_apply_is_idempotent(tmp_path: Path) -> None:
    package = _make_package(tmp_path)
    patch.apply(package)
    text_after_first = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")

    assert patch.apply(package) == ()

    text_after_second = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")
    assert text_after_first == text_after_second
    assert text_after_second.count(patch.PATCH_MARKER) == 1


def test_inserted_block_precedes_the_capture_params(tmp_path: Path) -> None:
    package = _make_package(tmp_path)
    patch.apply(package)
    text = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")

    assert text.index(patch.PATCH_MARKER) < text.index(patch._INSERT_ANCHOR)
    # The block has to run where the body is still in scope and the enclosing
    # function is async, which is exactly the capture-params call site.
    assert patch.CAPTURE_DIR_ENV in text
    assert '"prompt_cache_key"' in text


def test_moved_anchor_refuses_to_patch(tmp_path: Path) -> None:
    package = _make_package(tmp_path, anchored=False)
    with pytest.raises(patch.OpenClawCapturePatchError):
        patch.ensure(package)


def test_syntax_failure_restores_the_original(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = _make_package(tmp_path)
    original = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")
    monkeypatch.setattr(patch, "_syntax_check", lambda _path: "SyntaxError: unexpected token")

    with pytest.raises(patch.OpenClawCapturePatchError):
        patch.apply(package)

    restored = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")
    assert restored == original


def test_locate_package_root_from_entry_point(tmp_path: Path) -> None:
    package = _make_package(tmp_path)
    entry = package / "openclaw.mjs"
    entry.write_text("#!/usr/bin/env node\n", encoding="utf-8")

    assert patch.locate_package_root(["node", str(entry)]) == package


def test_env_override_is_honoured(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    package = _make_package(tmp_path)
    monkeypatch.setenv("OPENCLAW_PACKAGE_ROOT", str(package))
    assert patch.locate_package_root([]) == package


def test_env_override_pointing_nowhere_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENCLAW_PACKAGE_ROOT", str(tmp_path / "missing"))
    with pytest.raises(patch.OpenClawCapturePatchError):
        patch.locate_package_root([])


def test_concurrent_ensure_inserts_exactly_one_block(tmp_path: Path) -> None:
    """The batch runner is a thread pool, so invocations race into the check."""
    package = _make_package(tmp_path)
    barrier = threading.Barrier(8)
    results: list[tuple] = []
    errors: list[BaseException] = []

    def worker() -> None:
        barrier.wait()
        try:
            results.append(patch.ensure(package))
        except BaseException as error:  # noqa: BLE001 - the assertion reports it
            errors.append(error)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert not errors, errors
    patched = patch.probe(package)
    assert patched.patched is True
    text = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")
    assert text.count(patch.PATCH_MARKER) == 1


def test_concurrent_apply_without_the_lock_still_inserts_once(tmp_path: Path) -> None:
    """Cross-process safety has to come from the marker re-check, not the lock."""
    package = _make_package(tmp_path)
    barrier = threading.Barrier(8)

    def worker() -> None:
        barrier.wait()
        patch.apply(package)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    text = (package / "dist" / "fetch-guard-main.mjs").read_text(encoding="utf-8")
    assert text.count(patch.PATCH_MARKER) == 1
