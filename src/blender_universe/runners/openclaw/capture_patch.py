"""Patch OpenClaw's guarded fetch so the LLM request body reaches disk.

Why this exists
---------------
OpenClaw's own capture records request *headers* and the response, never the
request body. Measured on a real run: 37 outbound requests, every one with a
zero-length body. Anything downstream that claims to reproduce "what the model
saw" is therefore reconstructing, not recording — and the reconstruction is
provably wrong (the trace's system prompt carries boundary comments the model
never received, and the runtime-generated user turns are absent from the store).

The guarded fetch is a better seam: it already assembles ``requestBody`` into its
capture params on the exact line whose value is handed to ``fetch``. Writing that
same string therefore cannot drift from what was sent. Because the file is keyed
by the request's ``prompt_cache_key`` (``<sessionId>:<boundaryCount>``) and
overwritten on every request in that window, the file left on disk is by
construction the *last* request of the window — no runtime prediction of "is this
the last one" is needed.

Patching a dependency is a liability, so everything here is defensive:

* Detection is a marker string, so an already-patched install is left alone.
* Insertion is anchored on two independent strings; a new OpenClaw version that
  moves them raises instead of silently producing an unpatched run.
* The patched file is syntax-checked with ``node --check`` before it replaces the
  original, and the original is restored if the check fails.
* Nothing here is POSIX-only: paths, newlines and atomic replacement are handled
  explicitly so macOS, Linux and Windows behave the same.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

#: Unique insertion marker. Its presence means "this copy of the fetch guard has
#: been patched"; its absence is what triggers the patch.
PATCH_MARKER = "pipeline-request-capture:v1"

#: The line the block is inserted *before*. Verified to occur exactly once in
#: each real copy of ``fetch-guard-*.mjs`` (2026.9.9).
_INSERT_ANCHOR = "const captureParams = {"

#: A second, independent string that must also be present. If a future version
#: keeps the anchor but rewrites the capture params, the patch refuses to apply
#: rather than writing a block that reads a variable that no longer exists.
_CORROBORATING_ANCHOR = "requestBody: currentInit?.body ?? null"

#: Env var the injected block reads. The runner points it at the run's directory.
CAPTURE_DIR_ENV = "OPENCLAW_REQUEST_CAPTURE_DIR"

# The batch runner is a ThreadPoolExecutor, so several invocations can reach the
# check at the same moment. Serialising it in-process keeps the check-then-write
# pair atomic for threads; the cross-process case is handled by the marker
# re-check in ``apply`` plus the atomic replace.
_ENSURE_LOCK = threading.Lock()

_SNIPPET = """\
/* {marker} */
{indent}{{
{indent}\tconst __pipelineCaptureDir = process.env.{env};
{indent}\tif (__pipelineCaptureDir) {{
{indent}\t\ttry {{
{indent}\t\t\tconst __pipelineBody = currentInit?.body;
{indent}\t\t\t// The transport hands ``fetch`` bytes, not a string: a JSON body
{indent}\t\t\t// arrives as a Uint8Array. Normalise only to read the cache key,
{indent}\t\t\t// and write the original bytes so the file matches the send.
{indent}\t\t\tconst __pipelineBuf = typeof __pipelineBody === "string"
{indent}\t\t\t\t? Buffer.from(__pipelineBody, "utf8")
{indent}\t\t\t\t: __pipelineBody instanceof Uint8Array
{indent}\t\t\t\t\t? Buffer.from(__pipelineBody)
{indent}\t\t\t\t\t: null;
{indent}\t\t\tconst __pipelineKey = __pipelineBuf
{indent}\t\t\t\t? /"prompt_cache_key"\\s*:\\s*"([^"]+)"/.exec(__pipelineBuf.toString("utf8"))
{indent}\t\t\t\t: null;
{indent}\t\t\tif (__pipelineKey) {{
{indent}\t\t\t\tconst __pipelineFs = await import("node:fs/promises");
{indent}\t\t\t\tconst __pipelinePath = await import("node:path");
{indent}\t\t\t\t// The cache key is <sessionId>:<boundaryCount>; ":" cannot appear
{indent}\t\t\t\t// in a Windows filename, so sanitise rather than special-case.
{indent}\t\t\t\tconst __pipelineName = __pipelineKey[1].replace(/[^A-Za-z0-9._-]/g, "_");
{indent}\t\t\t\tconst __pipelineOut = __pipelinePath.join(
{indent}\t\t\t\t\t__pipelineCaptureDir, `${{__pipelineName}}.json`
{indent}\t\t\t\t);
{indent}\t\t\t\tconst __pipelineTmp = __pipelinePath.join(
{indent}\t\t\t\t\t__pipelineCaptureDir, `.${{__pipelineName}}.${{process.pid}}.tmp`
{indent}\t\t\t\t);
{indent}\t\t\t\tawait __pipelineFs.writeFile(__pipelineTmp, __pipelineBuf);
{indent}\t\t\t\ttry {{
{indent}\t\t\t\t\tawait __pipelineFs.rename(__pipelineTmp, __pipelineOut);
{indent}\t\t\t\t}} catch {{
{indent}\t\t\t\t\t// Windows can refuse the replace while the destination is
{indent}\t\t\t\t\t// briefly held open; a direct write still leaves a whole body.
{indent}\t\t\t\t\tawait __pipelineFs.writeFile(__pipelineOut, __pipelineBuf);
{indent}\t\t\t\t\tawait __pipelineFs.rm(__pipelineTmp, {{ force: true }});
{indent}\t\t\t\t}}
{indent}\t\t\t}}
{indent}\t\t}} catch {{
{indent}\t\t\t// Recording is diagnostics: it must never fail the agent run.
{indent}\t\t}}
{indent}\t}}
{indent}}}
"""


class OpenClawCapturePatchError(RuntimeError):
    """The installed OpenClaw cannot be patched, or cannot be found."""


@dataclass(frozen=True)
class FileState:
    path: Path
    has_anchor: bool
    has_marker: bool
    error: str | None = None

    @property
    def needs_patch(self) -> bool:
        return self.has_anchor and not self.has_marker


@dataclass(frozen=True)
class PatchState:
    package_root: Path
    version: str | None
    files: tuple[FileState, ...]

    @property
    def patched(self) -> bool:
        """True when every copy that can carry the patch already carries it."""
        return bool(self.files) and all(
            f.has_marker or not f.has_anchor for f in self.files
        ) and any(f.has_marker for f in self.files)

    @property
    def pending(self) -> tuple[FileState, ...]:
        return tuple(f for f in self.files if f.needs_patch)

    def describe(self) -> str:
        if not self.files:
            return f"no fetch-guard module under {self.package_root}"
        parts = []
        for f in self.files:
            mark = "patched" if f.has_marker else ("patchable" if f.has_anchor else "skipped")
            parts.append(f"{f.path.name}={mark}")
        return f"openclaw {self.version or '?'} at {self.package_root}: " + ", ".join(parts)


def locate_package_root(command_prefix: Sequence[str] | None = None) -> Path:
    """Find the installed ``openclaw`` package directory.

    Resolution order, because the same runner has to work on three platforms:

    1. ``OPENCLAW_PACKAGE_ROOT`` — explicit override for unusual installs.
    2. Walk up from the entry point the runner actually invokes. npm's global
       prefix differs per platform (``lib/node_modules`` vs ``node_modules``),
       but in every case the entry point lives inside the package.
    3. ``npm root -g`` — the last resort when the entry point is a shim that
       lives outside the package tree.
    """
    override = os.environ.get("OPENCLAW_PACKAGE_ROOT")
    if override:
        root = Path(override).expanduser()
        if (root / "package.json").is_file():
            return root
        raise OpenClawCapturePatchError(
            f"OPENCLAW_PACKAGE_ROOT={override} does not look like the openclaw package"
        )

    for entry in reversed(list(command_prefix or ())):
        candidate = Path(entry).expanduser()
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        for parent in (candidate, *candidate.parents):
            manifest = parent / "package.json"
            if not manifest.is_file():
                continue
            try:
                name = json.loads(manifest.read_text(encoding="utf-8")).get("name")
            except (OSError, json.JSONDecodeError):
                continue
            if name == "openclaw":
                return parent

    npm = shutil.which("npm")
    if npm is not None:
        try:
            out = subprocess.run(
                [npm, "root", "-g"], capture_output=True, text=True, timeout=60,
                encoding="utf-8", errors="replace",
            )
        except (OSError, subprocess.SubprocessError):
            out = None
        if out is not None and out.returncode == 0 and out.stdout.strip():
            candidate = Path(out.stdout.strip()) / "openclaw"
            if (candidate / "package.json").is_file():
                return candidate

    raise OpenClawCapturePatchError(
        "could not locate the installed openclaw package; set OPENCLAW_PACKAGE_ROOT"
    )


def _read(path: Path) -> str:
    # ``newline=""`` keeps the file's own line endings, so a Windows checkout is
    # not rewritten from LF to CRLF (or back) just by patching it.
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def _write_atomic(path: Path, text: str) -> None:
    handle, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _replace_with_retry(path: Path, text: str, *, attempts: int = 5) -> None:
    """Atomic write, retried: a concurrent openclaw may hold the module open.

    Windows refuses to replace a file another process has mapped and raises a
    sharing violation; the holder is normally a short-lived ``node --check`` or
    a starting CLI, so a few hundred milliseconds of backoff is enough.
    """
    last: OSError | None = None
    for attempt in range(attempts):
        try:
            _write_atomic(path, text)
            return
        except OSError as error:
            last = error
            time.sleep(0.05 * (attempt + 1))
    assert last is not None
    raise last


def _version(root: Path) -> str | None:
    try:
        data = json.loads((root / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    value = data.get("version")
    return value if isinstance(value, str) else None


def _candidate_files(root: Path) -> tuple[Path, ...]:
    """Every module that could carry the guarded fetch.

    A package has at least two: ``dist/fetch-guard-*.mjs`` for the main process
    and ``dist/native-hook-relay/fetch-guard-*.mjs`` for worker/relay contexts.
    Patching only the first leaves worker-side calls unrecorded, so the glob is
    recursive by design. Small re-export shims also match the name and are
    skipped automatically because they contain neither anchor.
    """
    return tuple(sorted(root.glob("dist/**/fetch-guard-*.mjs")))


def probe(package_root: Path) -> PatchState:
    root = package_root
    files = []
    for path in _candidate_files(root):
        try:
            text = _read(path)
        except OSError as error:
            files.append(FileState(path=path, has_anchor=False, has_marker=False, error=str(error)))
            continue
        files.append(
            FileState(
                path=path,
                has_anchor=_INSERT_ANCHOR in text and _CORROBORATING_ANCHOR in text,
                has_marker=PATCH_MARKER in text,
            )
        )
    return PatchState(package_root=root, version=_version(root), files=tuple(files))


def _insert(text: str) -> str:
    index = text.find(_INSERT_ANCHOR)
    if index < 0:
        raise OpenClawCapturePatchError(f"insertion anchor missing: {_INSERT_ANCHOR!r}")
    line_start = text.rfind("\n", 0, index) + 1
    prefix = text[line_start:index]
    indent = prefix[: len(prefix) - len(prefix.lstrip("\t "))]
    snippet = _SNIPPET.format(marker=PATCH_MARKER, env=CAPTURE_DIR_ENV, indent=indent)
    return text[: line_start] + snippet + text[line_start:]


def _syntax_check(path: Path) -> str | None:
    """Return an error message when ``node --check`` rejects the file."""
    node = shutil.which("node")
    if node is None:
        return None
    try:
        result = subprocess.run(
            [node, "--check", str(path)], capture_output=True, text=True, timeout=120,
            encoding="utf-8", errors="replace",
        )
    except (OSError, subprocess.SubprocessError) as error:
        return f"node --check could not run: {error}"
    if result.returncode != 0:
        lines = [line.strip() for line in (result.stderr or result.stdout or "").splitlines()]
        # ``node --check`` prints its version banner after the diagnostic, so the
        # last line is never the useful one.
        useful = [
            line for line in lines
            if line and not line.startswith("Node.js v") and not line.startswith("at ")
        ]
        return useful[0] if useful else f"node --check exited {result.returncode}"
    return None


def apply(package_root: Path, *, dry_run: bool = False) -> tuple[Path, ...]:
    """Insert the capture block into every unpatched copy. Idempotent."""
    state = probe(package_root)
    if not state.files:
        raise OpenClawCapturePatchError(
            f"no fetch-guard module found under {package_root}; openclaw layout changed"
        )

    touched: list[Path] = []
    for file_state in state.pending:
        if file_state.error:
            raise OpenClawCapturePatchError(
                f"cannot read {file_state.path}: {file_state.error}"
            )
        original = _read(file_state.path)
        if PATCH_MARKER in original:
            # Another thread or process patched this copy between our probe and
            # this read. Inserting again would leave two capture blocks.
            continue
        patched = _insert(original)
        if dry_run:
            touched.append(file_state.path)
            continue
        try:
            _replace_with_retry(file_state.path, patched)
        except OSError as error:
            raise OpenClawCapturePatchError(
                f"cannot write {file_state.path}: {error}. If openclaw is installed "
                f"globally, patching needs write access to that directory."
            ) from error
        problem = _syntax_check(file_state.path)
        if problem is not None:
            _write_atomic(file_state.path, original)
            raise OpenClawCapturePatchError(
                f"patched {file_state.path.name} failed node --check ({problem}); "
                f"the original file was restored"
            )
        touched.append(file_state.path)

    if state.files and not state.pending and not state.patched:
        raise OpenClawCapturePatchError(
            f"no patchable module in {package_root}: {state.describe()}"
        )
    return tuple(touched)


def ensure(package_root: Path | None = None, *, command_prefix: Sequence[str] | None = None,
           dry_run: bool = False) -> tuple[PatchState, tuple[Path, ...]]:
    """Detect the patch before a run and apply it when missing.

    Returns the state after the call plus the files that were written. Raises
    :class:`OpenClawCapturePatchError` when the install cannot be patched — a run
    must not proceed pretending its captured prompts are faithful when they are
    not.
    """
    with _ENSURE_LOCK:
        return _ensure_locked(
            package_root=package_root, command_prefix=command_prefix, dry_run=dry_run
        )


def _ensure_locked(
    *, package_root: Path | None, command_prefix: Sequence[str] | None, dry_run: bool
) -> tuple[PatchState, tuple[Path, ...]]:
    root = package_root or locate_package_root(command_prefix)
    before = probe(root)
    if before.patched:
        return before, ()
    if not before.files:
        raise OpenClawCapturePatchError(
            f"{root} has no dist/**/fetch-guard-*.mjs; cannot instrument request bodies"
        )
    touched = apply(root, dry_run=dry_run)
    after = probe(root)
    if not dry_run and not after.patched:
        raise OpenClawCapturePatchError(
            f"patch did not take effect: {after.describe()}"
        )
    return after, touched


def main(argv: Iterable[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Check or apply the request-capture patch")
    parser.add_argument("--check", action="store_true", help="report state, change nothing")
    parser.add_argument("--dry-run", action="store_true", help="report what would be patched")
    parser.add_argument("--package-root", default=None, help="override the package directory")
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        root = Path(args.package_root) if args.package_root else locate_package_root()
        if args.check:
            print(probe(root).describe())
            return 0
        state, touched = ensure(root, dry_run=args.dry_run)
    except OpenClawCapturePatchError as error:
        print(f"error: {error}")
        return 1
    print(state.describe())
    if touched:
        print("patched: " + ", ".join(str(p) for p in touched))
    elif not args.dry_run:
        print("already patched")
    return 0


if __name__ == "__main__":  # pragma: no cover - operator entry point
    raise SystemExit(main())