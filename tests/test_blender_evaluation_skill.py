from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "src/blender_universe/skills/evaluation/blender-evaluation"
INSPECTOR = SKILL / "scripts" / "inspect_scene.py"


def _load_inspector() -> ModuleType:
    spec = importlib.util.spec_from_file_location("blender_evaluation_inspector", INSPECTOR)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_general_evaluation_skill_has_valid_shape_and_local_references() -> None:
    content = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert content.startswith("---\nname: blender-evaluation\n")
    assert "sole source for dimensions" in content
    assert "Scripts report facts and never decide a score" in content
    assert "every applicable Rubric dimension and Task Rule" in content
    assert "do not count the same defect again" in content
    for reference in (
        "mechanical-checks.md",
        "evaluation-workflow.md",
        "simulation-evaluation.md",
        "render-effects-evaluation.md",
        "animation-rigging-evaluation.md",
    ):
        assert (SKILL / "references" / reference).is_file()

    metadata = (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8")
    assert "$blender-evaluation" in metadata
    assert [path.name for path in (SKILL / "scripts").glob("*.py")] == ["inspect_scene.py"]


def test_evaluation_skills_leave_scoring_policy_to_rubrics() -> None:
    evaluation_root = SKILL.parent
    assert not (SKILL / "references" / "capability-dimensions.md").exists()
    assert not (SKILL / "references" / "scoring-anchors.md").exists()

    skill_text = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(evaluation_root.glob("*/SKILL.md"))
    )
    metadata_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(evaluation_root.glob("*/agents/openai.yaml"))
    )

    for duplicated_policy in (
        "0, 2.5, 5, 7, 8.5, 9.5, 10",
        "weighted_total",
        "primary task capability is below",
        "T1",
        "T2",
        "T3",
        "T4",
        "blender-driver-evaluation/v1",
        "Hermes Session ID",
        "skill identities",
    ):
        assert duplicated_policy not in skill_text
        assert duplicated_policy not in metadata_text


def test_simulation_evaluation_requires_independent_hair_curves_evidence() -> None:
    simulation = (SKILL / "references" / "simulation-evaluation.md").read_text(
        encoding="utf-8"
    )

    assert "surface/UV ownership" in simulation
    assert "outgoing-normal direction" in simulation
    assert "construction-time `length` attribute" in simulation
    assert "path/chord" in simulation
    assert "none is an aesthetic score by itself" in simulation
    assert "does not prove continuous segment" in simulation
    assert "attachment relative to the evaluated surface" in simulation
    assert "transform or displacement field" in simulation


def test_inspector_imports_without_blender_and_exposes_fact_collector() -> None:
    compile(INSPECTOR.read_text(encoding="utf-8"), str(INSPECTOR), "exec")
    module = _load_inspector()

    assert module.SCHEMA == "blender-scene-facts/v3"
    assert callable(module.collect)


def test_inspector_cli_preserves_frame_order_and_declares_budgets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_inspector()
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "blender",
            "--",
            "--output",
            str(tmp_path / "facts.json"),
            "--frame",
            "120",
            "--allow-intrusive-frame-evaluation",
            "--frame",
            "1",
            "--frame",
            "120",
            "--max-evaluated-vertices",
            "500",
        ],
    )

    arguments = module._arguments()

    assert arguments.frames == [120, 1, 120]
    assert arguments.allow_intrusive_frame_evaluation is True
    assert arguments.max_evaluated_vertices == 500
    assert arguments.max_uv_loops == 1_000_000


def test_inspector_cli_rejects_nonpositive_resource_budgets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_inspector()
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "blender",
            "--",
            "--output",
            str(tmp_path / "facts.json"),
            "--max-uv-loops",
            "0",
        ],
    )

    with pytest.raises(SystemExit, match="2"):
        module._arguments()


def test_inspector_requires_explicit_intrusive_frame_acknowledgement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _load_inspector()
    fake_bpy = ModuleType("bpy")
    monkeypatch.setitem(sys.modules, "bpy", fake_bpy)

    with pytest.raises(ValueError, match="frame sampling evaluates simulations"):
        module.collect(frames=[1])


def test_inspector_serializes_numeric_arrays_and_named_pointers() -> None:
    module = _load_inspector()

    class IndexableColor:
        def __len__(self) -> int:
            return 3

        def __getitem__(self, index: int) -> float:
            values = (0.4, 0.5, 0.6)
            return values[index]

    class Source:
        paint_color = (0.1, 0.2, 0.3, 1.0)
        indexable_color = IndexableColor()
        particle_system = SimpleNamespace(name="BrushParticles")

        @property
        def unavailable(self) -> None:
            raise RuntimeError("context unavailable")

    facts = module._properties(
        Source(),
        ("paint_color", "indexable_color", "particle_system", "unavailable"),
    )

    assert facts["paint_color"] == pytest.approx([0.1, 0.2, 0.3, 1.0])
    assert facts["indexable_color"] == pytest.approx([0.4, 0.5, 0.6])
    assert facts["particle_system"] == "BrushParticles"
    assert "unavailable" not in facts


def test_compositor_facts_use_active_group_output_image_reachability() -> None:
    module = _load_inspector()

    source = SimpleNamespace(
        bl_idname="CompositorNodeRLayers",
        mute=False,
        inputs=[],
        as_pointer=lambda: 1,
    )
    effect_input = SimpleNamespace(links=[SimpleNamespace(from_node=source)])
    effect = SimpleNamespace(
        bl_idname="CompositorNodeGlare",
        mute=False,
        inputs=[effect_input],
        as_pointer=lambda: 2,
    )
    active_image = SimpleNamespace(
        name="Image",
        type="RGBA",
        is_linked=True,
        links=[SimpleNamespace(from_node=effect)],
    )
    inactive_image = SimpleNamespace(
        name="Image",
        type="RGBA",
        is_linked=True,
        links=[SimpleNamespace(from_node=source)],
    )
    active = SimpleNamespace(
        name="Final",
        bl_idname="NodeGroupOutput",
        is_active_output=True,
        inputs=[SimpleNamespace(name="Value", type="VALUE"), active_image],
    )
    inactive = SimpleNamespace(
        name="Unused",
        bl_idname="NodeGroupOutput",
        is_active_output=False,
        inputs=[inactive_image],
    )
    tree = SimpleNamespace(nodes=[source, effect, inactive, active], links=[1, 2, 3])
    scene = SimpleNamespace(compositing_node_group=tree)

    facts = module._compositor_facts(scene)

    assert facts["active_output_count"] == 1
    assert facts["linked_composite_output_count"] == 1
    outputs = {output["name"]: output for output in facts["outputs"]}
    assert outputs["Unused"]["reachable_node_types"] == []
    assert outputs["Final"]["image_input"] == "Image"
    assert outputs["Final"]["reachable_node_types"] == [
        "CompositorNodeGlare",
        "CompositorNodeRLayers",
    ]


def test_mechanical_reference_distinguishes_live_and_file_artifact_modes() -> None:
    reference = (SKILL / "references" / "mechanical-checks.md").read_text(encoding="utf-8")

    assert "bind facts to its environment, submitted revision" in reference
    assert "--background --factory-startup" in reference
    assert "frames=[120, 1, 120]" in reference
    assert "orphan datablocks are reported" in reference


def test_simulation_reference_separates_population_activity_and_diagnostics() -> None:
    reference = (SKILL / "references" / "simulation-evaluation.md").read_text(
        encoding="utf-8"
    )

    assert "normalize stable-ID net displacement" in reference
    assert "cannot prove that the public population made contact" in reference
    assert "Static full-history trajectories" in reference
    normalized = " ".join(reference.split())
    assert "score temporal storytelling and representation from the actual particles" in normalized


def test_simulation_and_render_effects_references_remain_orthogonal() -> None:
    simulation = " ".join(
        (SKILL / "references" / "simulation-evaluation.md")
        .read_text(encoding="utf-8")
        .split()
    )
    effects = (SKILL / "references" / "render-effects-evaluation.md").read_text(
        encoding="utf-8"
    )

    assert "Co-presence is not coupling" in simulation
    assert "Uniform all-zero or all-one output" in simulation
    assert "Brush-correlated support" in simulation
    assert "collision configuration and collision response" in simulation
    assert "positive clearance is decisive negative evidence" in simulation
    assert "interior panel-gap distributions" in simulation
    assert "Pressure-on versus Pressure-off" in simulation
    assert "constant-mean render" in simulation
    assert "exact tile offsets" in simulation
    assert "No finite edge or hard seam" in simulation
    assert "overflow samples" in simulation
    assert "not prove delivered output" in effects


def test_render_effects_evaluation_requires_controls_and_rna_capability_probes() -> None:
    effects = " ".join(
        (SKILL / "references" / "render-effects-evaluation.md")
        .read_text(encoding="utf-8")
        .split()
    )
    mechanical = " ".join(
        (SKILL / "references" / "mechanical-checks.md")
        .read_text(encoding="utf-8")
        .split()
    )

    assert (
        "Volume-off establishes participating-medium influence, not heterogeneity"
        in effects
    )
    assert "homogeneous control" in effects
    assert "confound attribution to density heterogeneity" in effects
    assert "non-target inputs are held constant" in effects
    assert "explicit matching method" in effects
    assert "treat the comparison as qualitative" in effects
    assert "a nonzero metric can establish causal influence" in effects
    assert "first and last delivered frames" in effects
    assert "holding frozen revision, frame, camera, View Layer" in effects
    assert "render engine/settings, random state" in effects
    assert "all non-target node inputs constant" in effects
    assert "Change only the tested branch" in effects
    assert "mixed-resolution or mixed-state" in effects
    assert "every coefficient that belongs to the retained distortion model" in effects
    assert "Separate registration from physical occupancy" in effects
    assert "native-resolution crop around each load-bearing support" in effects
    assert "inside the mirror support" in effects
    assert "support or contact geometry inconsistent with the mirror plane" in effects
    assert "second complete base" not in effects
    assert "Global frame means or nonzero source differences" in effects
    assert "can fail the visual-integration gate" in effects
    assert "Report a failed Task Rule directly instead of averaging it" in effects
    assert "resource pilot" in effects
    assert "does not waive required output" in effects
    assert "root cause from RSS alone" in effects
    assert "same-state line-on/line-off pixels" in effects
    assert "Touching a frame boundary is crop-risk evidence" in effects
    assert "Judge framing intent" in effects
    assert "only identify frames for review" in effects
    workflow = " ".join(
        (SKILL / "references" / "evaluation-workflow.md").read_text(encoding="utf-8").split()
    )
    assert "Persistent scene revisions are audit signals" in workflow
    assert "state uncertainty instead of inventing a budget breach" in workflow
    assert "affects process quality" in workflow
    assert "probe capability before access" in mechanical
    assert "value.bl_rna.properties" in mechanical
    assert "repeated exception-led schema discovery" in mechanical
