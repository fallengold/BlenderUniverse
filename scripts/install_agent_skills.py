from __future__ import annotations

import filecmp
import shutil
import sys
import tempfile
from pathlib import Path

IGNORED_NAMES = {"__pycache__"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def _remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _entries(root: Path) -> dict[Path, Path]:
    return {
        path.relative_to(root): path
        for path in root.rglob("*")
        if not any(part in IGNORED_NAMES for part in path.relative_to(root).parts)
        and path.suffix not in IGNORED_SUFFIXES
    }


def _same_tree(left: Path, right: Path) -> bool:
    left_entries = _entries(left)
    right_entries = _entries(right)
    if left_entries.keys() != right_entries.keys():
        return False
    for relative, left_path in left_entries.items():
        right_path = right_entries[relative]
        if left_path.is_symlink() or right_path.is_symlink():
            if not left_path.is_symlink() or not right_path.is_symlink():
                return False
            if left_path.readlink() != right_path.readlink():
                return False
        elif left_path.is_dir() != right_path.is_dir():
            return False
        elif left_path.is_file() and not filecmp.cmp(left_path, right_path, shallow=False):
            return False
    return True


def install(source: Path, target: Path) -> None:
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError(f"skill source is not a directory: {source}")
    target = target.absolute()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        raise ValueError(f"skill target must not be a symlink: {target}")

    previous = target.parent / f".{target.name}-previous"
    if not target.exists() and previous.is_dir() and not previous.is_symlink():
        previous.rename(target)
    elif previous.exists() or previous.is_symlink():
        _remove(previous)
    for abandoned in target.parent.glob(f".{target.name}-stage-*"):
        _remove(abandoned)

    stage = Path(tempfile.mkdtemp(prefix=f".{target.name}-stage-", dir=target.parent))
    try:
        shutil.copytree(
            source,
            stage,
            dirs_exist_ok=True,
            symlinks=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )
        if target.is_dir() and _same_tree(stage, target):
            return
        if target.exists():
            target.rename(previous)
        try:
            stage.rename(target)
        except BaseException:
            if not target.exists() and previous.exists():
                previous.rename(target)
            raise
        if previous.exists():
            _remove(previous)
    finally:
        if stage.exists():
            _remove(stage)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: install_agent_skills.py SOURCE TARGET")
    install(Path(sys.argv[1]), Path(sys.argv[2]))


if __name__ == "__main__":
    main()
