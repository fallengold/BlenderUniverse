from pathlib import Path

from blender_universe.contracts.models import load_runtime_config

ROOT = Path(__file__).resolve().parents[1]


def test_canonical_configs_resolve_from_their_own_directory() -> None:
    for name in ("agent.yaml", "blender-universe.yaml"):
        config = load_runtime_config(ROOT / "configs" / name)
        assert config.benchmark == ROOT.parent / "BlenderUniverse-v1-public/benchmark.yaml"
        assert config.runtime.run_root == Path("/tmp/agent-runs") / Path(name).stem
        assert config.runtime.archive_root == ROOT / "runs" / Path(name).stem
        assert config.blender.project_dir == ROOT / "externals/blender-driver"
        assert config.workflow.producer.system_prompt.path.is_file()
        assert config.workflow.producer.skills == [
            Path("skills/production/tool-contract-workspace")
        ]
