"""Skill text loading shared by the Codex and OpenClaw runners.

Hermes materialises skills as files and lets the model read them on demand
(``skills.external_dirs`` + ``skill_view``), so every supporting file stays
reachable. Codex and OpenClaw inline the ``SKILL.md`` bodies into the prompt
instead, which used to leave every ``references/*.md`` link relative: the model
resolved it against the Run Workspace, found nothing, and continued without the
guidance (observed on ssv1-095, where the clearance rules were never read).

Rewriting the links to absolute Integration Workspace paths keeps the inline
delivery but makes every reference readable with whatever file tool the harness
exposes.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from blender_universe.workspace import SkillIdentity

# ``[text](references/x.md)`` and friends, but never absolute or remote links.
_RELATIVE_LINK = re.compile(r"\]\((?![/#]|[a-zA-Z][a-zA-Z0-9+.-]*:)([^)\s#]+\.md)(#[^)]*)?\)")

_READ_NOTE = (
    "Supporting skill files are referenced above by absolute path; read the ones "
    "that apply with the file tools before acting on that guidance."
)


def load_skill_texts(integration_root: Path, skills: list[SkillIdentity]) -> str:
    parts: list[str] = []
    for skill in skills:
        directory = integration_root / skill.path
        skill_md = directory / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = skill_md.read_text(encoding="utf-8")
        text = _RELATIVE_LINK.sub(
            lambda match: f"]({(directory / match.group(1)).resolve()}{match.group(2) or ''})",
            text,
        )
        parts.append(text)
    if not parts:
        return ""
    parts.append(_READ_NOTE)
    return "\n\n".join(parts)


_CATALOG_NOTE = (
    "The skills for this task are listed above by absolute path. Read the "
    "SKILL.md files (and any referring supporting file) that apply before "
    "acting on that guidance."
)


def skill_loading_for(runtime: Any, role: str) -> str:
    """Per-role ``skill_loading`` mode, defaulting to ``preload``.

    Roles that do not exist on the workflow (or fixtures without a workflow) keep
    the historical behaviour instead of failing the invocation.
    """
    stage = getattr(getattr(runtime, "workflow", None), role, None)
    return getattr(stage, "skill_loading", "preload")


def render_skill_texts(
    integration_root: Path, skills: list[SkillIdentity], mode: str
) -> str:
    """Render skills according to the shared ``skill_loading`` contract.

    ``preload`` inlines every SKILL.md; ``catalog`` inlines only the paths and
    leaves the bodies on disk; ``none`` surfaces nothing. Codex and OpenClaw used
    to inline unconditionally, which ignored the per-role setting and made their
    system prompt differ from Hermes' for the same task.
    """
    if mode == "none" or not skills:
        return ""
    if mode == "preload":
        return load_skill_texts(integration_root, skills)
    if mode == "catalog":
        lines: list[str] = []
        for skill in skills:
            skill_md = integration_root / skill.path / "SKILL.md"
            if not skill_md.is_file():
                continue
            lines.append(f"- {skill.name}: {skill_md.resolve()}")
        if not lines:
            return ""
        return "\n".join(["# Available skills", *lines, "", _CATALOG_NOTE])
    raise ValueError(f"unsupported skill_loading mode: {mode!r}")