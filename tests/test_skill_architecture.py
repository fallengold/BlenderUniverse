from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src/blender_universe/skills"
SKILL_DIRS = {
    path.parent.name: path.parent for path in SKILLS.glob("*/*/SKILL.md")
}
KEPT_SKILLS = {
    "tool-contract-workspace",
    "blender-driver-operation",
    "blender-cli-operation",
    "blender-blendkit-assets",
    "blender-evaluation",
    "blender-dimensional-evaluation",
}


def _skill_text(name: str) -> str:
    return (SKILL_DIRS[name] / "SKILL.md").read_text(encoding="utf-8")


def test_skill_surface_is_categorized_complete_and_self_consistent() -> None:
    assert set(SKILL_DIRS) == KEPT_SKILLS

    for name in KEPT_SKILLS:
        text = _skill_text(name)
        assert text.startswith(f"---\nname: {name}\ndescription: ")
        assert "TODO" not in text
        for reference in re.findall(r"\]\(references/([^)]+)\)", text):
            assert (SKILL_DIRS[name] / "references" / reference).is_file()


def test_skill_catalog_matches_packaged_skills() -> None:
    catalog = (SKILLS / "catalog.yaml").read_text(encoding="utf-8")
    assert catalog.startswith("schema: blender-universe-skill-catalog/v1\n")
    assert "repository:" not in catalog
    assert "skills/docs" not in catalog
    for name in KEPT_SKILLS:
        assert f"/{name}" in catalog


def test_harness_operation_resources_are_complete() -> None:
    harness = SKILL_DIRS["blender-driver-operation"]
    harness_metadata = (harness / "agents/openai.yaml").read_text(encoding="utf-8")
    assert 'display_name: "Blender Driver Operation"' in harness_metadata
    example = json.loads(
        (harness / "references/critique-ledger.example.json").read_text(
            encoding="utf-8"
        )
    )
    operation_ids = [item["operation_id"] for item in example["observations"]]
    artifacts = [item["artifact"] for item in example["observations"]]
    assert example["schema"] == "blender-universe-critique/v1"
    assert len(operation_ids) == len(set(operation_ids))
    assert len(artifacts) == len(set(artifacts))
    validator = harness / "scripts/validate_critique.py"
    ast.parse(validator.read_text(encoding="utf-8"), filename=str(validator))
