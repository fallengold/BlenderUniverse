"""Configuration recipes exercise the current loader without network services."""

import re
from pathlib import Path

import pytest
import yaml

from blender_universe.contracts.models import (
    RuntimeConfig,
    _deep_merge,
    load_runtime_config,
    validate_document,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
RECIPES = re.findall(r"```yaml\n(.*?)```", (CONFIGS / "README.md").read_text(), re.DOTALL)


@pytest.mark.parametrize("text", RECIPES, ids=lambda text: text.splitlines()[0])
def test_documented_recipe_composes_with_its_supported_base(text):
    overlay = yaml.safe_load(text)
    base = yaml.safe_load((CONFIGS / "blender-universe.yaml").read_text())
    if "openclaw" in overlay:
        base = _deep_merge(base, yaml.safe_load((CONFIGS / "runners/openclaw.yaml").read_text()))
    merged = _deep_merge(base, overlay)
    validate_document(merged, "runtime-config")
    RuntimeConfig.model_validate(merged)


def test_asset_overlay_exposes_blendkit_service_and_skills():
    runtime = load_runtime_config(CONFIGS / "agent.yaml", [CONFIGS / "assets.yaml"])
    stage = runtime.workflow.producer
    assert stage.toolsets == ["terminal", "file", "vision", "blender", "blendkit-assets"]
    assert stage.skills == [Path("skills/production") / name for name in (
        "tool-contract-workspace", "blender-blendkit-assets",
    )]
    for skill in stage.skills:
        assert (ROOT / "src/blender_universe" / skill / "SKILL.md").is_file()
    assert runtime.blendkit.auth_file == ROOT / "runtime/blendkit/auth.json"
    assert runtime.blendkit.client_binary == ROOT / "runtime/blendkit/bk_client"


def test_optional_asset_proxy_configuration_uses_the_existing_environment_contract(tmp_path):
    overlay = yaml.safe_load((CONFIGS / "assets.yaml").read_text())
    overlay["blendkit"]["proxy_url_env"] = "BLENDKIT_PROXY_URL"
    path = tmp_path / "assets-private.yaml"
    path.write_text(yaml.safe_dump(overlay))
    runtime = load_runtime_config(CONFIGS / "agent.yaml", [path])
    assert runtime.blendkit.proxy_url_env == "BLENDKIT_PROXY_URL"
    assert runtime.blendkit.auth_file == ROOT / "runtime/blendkit/auth.json"
