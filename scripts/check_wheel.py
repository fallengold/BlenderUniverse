#!/usr/bin/env python3
"""Verify wheel package data, entry points, and non-editable installation."""

from __future__ import annotations

import argparse
import configparser
import sys
import zipfile
from importlib import metadata, resources
from pathlib import Path

REQUIRED_STATIC_FILES = (
    "blender_universe/evaluators/agent/artifact_assessment/plugin.yaml",
    "blender_universe/runners/hermes/single_task_compression/plugin.yaml",
    "blender_universe/runners/hermes/trajectory_export/plugin.yaml",
    "blender_universe/runners/codex/model-catalog.json",
    "blender_universe/static/visualizer.html",
    "blender_universe/skills/catalog.yaml",
    "blender_universe/skills/production/blender-driver-operation/SKILL.md",
    "blender_universe/blendkit/__init__.py",
    "blender_universe/blendkit/auth_cli.py",
    "blender_universe/blendkit/stack.py",
    "blender_universe/blendkit/clean_cli.py",
)

REQUIRED_CONSOLE_SCRIPTS = (
    "blender-universe",
    "blendkit-auth",
    "blendkit-stack",
    "blendkit-clean",
)

REQUIRED_RESOURCE_READS = (
    "evaluators/agent/artifact_assessment/plugin.yaml",
    "runners/hermes/trajectory_export/plugin.yaml",
    "runners/hermes/single_task_compression/plugin.yaml",
    "runners/codex/model-catalog.json",
    "static/visualizer.html",
    "skills/catalog.yaml",
)


def _expected_source_files(source_root: Path) -> set[str]:
    pkg_root = source_root / "src/blender_universe"
    if not pkg_root.is_dir():
        raise SystemExit(f"missing package root: {pkg_root}")
    expected = set(REQUIRED_STATIC_FILES)
    for pattern in ("contracts/schemas/*.json", "**/plugin.yaml", "skills/**/SKILL.md"):
        for path in pkg_root.glob(pattern):
            if path.is_file():
                expected.add(f"blender_universe/{path.relative_to(pkg_root).as_posix()}")
    return expected


def check_wheel_zip(wheel_path: Path, source_root: Path) -> None:
    expected = _expected_source_files(source_root)
    with zipfile.ZipFile(wheel_path) as zf:
        wheel_files = set(zf.namelist())
        missing = sorted(expected - wheel_files)
        if missing:
            raise AssertionError(f"wheel missing required files: {missing}")

        entry_points_names = [
            name for name in wheel_files if name.endswith(".dist-info/entry_points.txt")
        ]
        if len(entry_points_names) != 1:
            raise AssertionError(f"expected single entry_points.txt, got: {entry_points_names}")
        parser = configparser.ConfigParser()
        parser.read_string(zf.read(entry_points_names[0]).decode("utf-8"))
        if not parser.has_section("console_scripts"):
            raise AssertionError("wheel entry_points.txt missing [console_scripts]")
        wheel_scripts = set(parser.options("console_scripts"))
        missing_scripts = sorted(set(REQUIRED_CONSOLE_SCRIPTS) - wheel_scripts)
        if missing_scripts:
            raise AssertionError(f"wheel missing console_scripts: {missing_scripts}")


def check_installed(source_root: Path) -> None:
    import blender_universe
    import blender_universe.blendkit  # noqa: F401

    pkg_file = Path(blender_universe.__file__).resolve()
    prefix = Path(sys.prefix).resolve()
    repo_root = source_root.resolve()
    if not pkg_file.is_relative_to(prefix):
        raise AssertionError(f"blender_universe imported outside venv ({prefix}): {pkg_file}")
    if pkg_file.is_relative_to(repo_root):
        raise AssertionError(
            f"blender_universe imported from source tree ({repo_root}): {pkg_file}"
        )

    root_res = resources.files("blender_universe")
    schema_rels = [
        p.relative_to(source_root / "src/blender_universe").as_posix()
        for p in sorted((source_root / "src/blender_universe/contracts/schemas").glob("*.json"))
        if p.is_file()
    ]
    for rel in (*REQUIRED_RESOURCE_READS, *schema_rels):
        data = root_res.joinpath(rel).read_bytes()
        if not data:
            raise AssertionError(f"installed resource is empty: {rel}")

    dist = metadata.distribution("blender-universe")
    entries = {
        ep.name: ep for ep in dist.entry_points if ep.group == "console_scripts"
    }
    missing = sorted(set(REQUIRED_CONSOLE_SCRIPTS) - entries.keys())
    if missing:
        raise AssertionError(f"installed distribution missing console_scripts: {missing}")
    for name in REQUIRED_CONSOLE_SCRIPTS:
        target = entries[name].load()
        if not callable(target):
            raise AssertionError(f"console_script {name!r} did not load a callable: {target!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--check-installed", action="store_true")
    args = parser.parse_args()

    check_wheel_zip(args.wheel, args.source_root)
    if args.check_installed:
        check_installed(args.source_root)
    print(f"wheel check passed: {args.wheel.name}")


if __name__ == "__main__":
    main()
