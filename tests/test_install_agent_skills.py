from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/install_agent_skills.py"
SPEC = importlib.util.spec_from_file_location("install_agent_skills", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
INSTALLER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSTALLER)


def test_install_agent_skills_converges_without_rewriting_current_files(tmp_path: Path) -> None:
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    (source / "SKILL.md").write_text("first\n", encoding="utf-8")
    (source / "nested").mkdir()
    (source / "nested/tool.py").write_text("print('one')\n", encoding="utf-8")

    INSTALLER.install(source, target)
    inode = (target / "SKILL.md").stat().st_ino
    INSTALLER.install(source, target)

    assert (target / "SKILL.md").stat().st_ino == inode
    assert not list(tmp_path.glob(".target-stage-*"))

    (source / "SKILL.md").write_text("second\n", encoding="utf-8")
    (source / "nested/tool.py").unlink()
    INSTALLER.install(source, target)

    assert (target / "SKILL.md").read_text(encoding="utf-8") == "second\n"
    assert not (target / "nested/tool.py").exists()
    assert not (tmp_path / ".target-previous").exists()


def test_install_agent_skills_recovers_abandoned_state(tmp_path: Path) -> None:
    source = tmp_path / "source"
    target = tmp_path / "target"
    previous = tmp_path / ".target-previous"
    abandoned = tmp_path / ".target-stage-abandoned"
    source.mkdir()
    previous.mkdir()
    abandoned.mkdir()
    (source / "SKILL.md").write_text("current\n", encoding="utf-8")
    (previous / "SKILL.md").write_text("previous\n", encoding="utf-8")
    (abandoned / "partial").write_text("partial\n", encoding="utf-8")

    INSTALLER.install(source, target)

    assert (target / "SKILL.md").read_text(encoding="utf-8") == "current\n"
    assert not previous.exists()
    assert not abandoned.exists()
