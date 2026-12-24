from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INSPECTOR = (
    ROOT
    / "src/blender_universe/skills/evaluation/blender-evaluation/scripts/inspect_scene.py"
)
BLENDER = os.environ.get("BLENDER_EXECUTABLE") or shutil.which("blender")


@pytest.mark.skipif(
    os.environ.get("BLENDER_INTEGRATION") != "1" or not BLENDER,
    reason="set BLENDER_INTEGRATION=1 and BLENDER_EXECUTABLE to run Blender integration",
)
def test_inspector_handles_evaluated_budgets_orphans_and_random_access(tmp_path: Path) -> None:
    output = tmp_path / "facts.json"
    setup = """
import bpy
cube = bpy.data.objects['Cube']
material = bpy.data.materials.new('InspectedMaterial')
material.diffuse_color = (0.2, 0.4, 0.8, 1.0)
cube.data.materials.append(material)
cube.location.x = 0.0
cube.keyframe_insert(data_path='location', frame=1)
cube.location.x = 2.0
cube.keyframe_insert(data_path='location', frame=12)
dense = cube.copy()
dense.data = cube.data.copy()
dense.name = 'Dense'
bpy.context.scene.collection.objects.link(dense)
modifier = dense.modifiers.new('DenseSubdivision', 'SUBSURF')
modifier.levels = 4
for item in bpy.context.selected_objects:
    item.select_set(False)
cube.select_set(True)
bpy.context.view_layer.objects.active = cube
bpy.ops.rigidbody.object_add()
armature_data = bpy.data.armatures.new('InspectionArmatureData')
armature = bpy.data.objects.new('InspectionArmature', armature_data)
bpy.context.scene.collection.objects.link(armature)
bpy.context.view_layer.objects.active = armature
cube.select_set(False)
armature.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bone = armature.data.edit_bones.new('InspectionBone')
bone.head = (0.0, 0.0, 0.0)
bone.tail = (0.0, 0.0, 1.0)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.data.objects.new('Orphan', None)
bpy.context.scene.frame_set(7)
"""
    completed = subprocess.run(
        [
            str(BLENDER),
            "--background",
            "--factory-startup",
            "--python-expr",
            setup,
            "--python",
            str(INSPECTOR),
            "--",
            "--output",
            str(output),
            "--object",
            "Cube",
            "--object",
            "Dense",
            "--object",
            "InspectionArmature",
            "--object",
            "Orphan",
            "--object",
            "Missing",
            "--frame",
            "12",
            "--allow-intrusive-frame-evaluation",
            "--frame",
            "1",
            "--frame",
            "12",
            "--max-evaluated-vertices",
            "100",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )

    report = json.loads(output.read_text(encoding="utf-8"))
    objects = {item["name"]: item for item in report["objects"]}
    assert "BLENDER_SCENE_FACTS=" in completed.stdout
    assert report["schema"] == "blender-scene-facts/v3"
    assert report["scene"]["current_frame"] == 7
    assert [item["frame"] for item in report["frame_observations"]] == [12, 1, 12]
    assert [item["observation_index"] for item in report["frame_observations"]] == [0, 1, 2]
    assert report["selection"]["missing_objects"] == ["Orphan", "Missing"]
    assert report["timeline_restoration"]["restored"] is True
    assert report["timeline_restoration"]["frame_evaluation_is_intrusive"] is True
    assert (
        report["timeline_restoration"]["document_or_cache_state_restored_by_collector"]
        is False
    )
    assert report["timeline_restoration"]["final_frame"] == 7
    assert objects["Cube"]["mesh"]["topology_analysis"]["status"] == "complete"
    assert objects["Cube"]["mesh"]["uv_analysis"]["status"] == "complete"
    assert "InspectedMaterial" in {
        item["material"] for item in objects["Cube"]["materials"]
    }
    assert objects["Cube"]["rigid_body"]["type"] == "ACTIVE"
    assert objects["Dense"]["mesh"]["topology_analysis"]["status"] == "omitted_budget"
    assert objects["InspectionArmature"]["armature"] == {"bones": 1, "pose_bones": 1}
    assert report["collector"]["blender_version"].startswith("5.2")
    assert report["collector"]["path"] == "inspect_scene.py"
    assert "sha256" not in report["collector"]
    assert "blender_build_hash" not in report["collector"]


@pytest.mark.skipif(
    os.environ.get("BLENDER_INTEGRATION") != "1" or not BLENDER,
    reason="set BLENDER_INTEGRATION=1 and BLENDER_EXECUTABLE to run Blender integration",
)
def test_inspector_reports_general_simulation_and_effect_surfaces(tmp_path: Path) -> None:
    output = tmp_path / "simulation-facts.json"
    setup = """
import bpy
cube = bpy.data.objects['Cube']
fluid = cube.modifiers.new('InspectionFluidDomain', 'FLUID')
fluid.fluid_type = 'DOMAIN'
bpy.context.view_layer.update()
bpy.context.scene.frame_set(1)
assert fluid.domain_settings is not None
fluid.domain_settings.domain_type = 'LIQUID'
fluid.domain_settings.cache_directory = '//inspection-fluid-cache'
ocean = cube.modifiers.new('InspectionOcean', 'OCEAN')
ocean.use_foam = True
ocean.depth = 42.0
ocean.fetch_jonswap = 75.0
ocean.repeat_x = 2
ocean.repeat_y = 3
wave = cube.modifiers.new('InspectionWave', 'WAVE')
wave.height = 0.25
geometry_nodes = cube.modifiers.new('InspectionGeometryNodes', 'NODES')
geometry_nodes.node_group = bpy.data.node_groups.new(
    'InspectionGeometryNodesTree', 'GeometryNodeTree'
)
geometry_nodes.bake_target = 'DISK'
geometry_nodes.bake_directory = '//inspection-geometry-nodes-cache'
bpy.ops.object.effector_add(type='WIND', location=(3.0, 0.0, 0.0))
wind = bpy.context.object
wind.name = 'InspectionWind'
wind.field.strength = 12.0
bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, -2.0))
canvas = bpy.context.object
canvas.name = 'InspectionCanvas'
bpy.ops.object.modifier_add(type='DYNAMIC_PAINT')
assert bpy.ops.dpaint.type_toggle(type='CANVAS') == {'FINISHED'}
canvas.modifiers[0].canvas_settings.canvas_surfaces[0].frame_substeps = 2
bpy.ops.mesh.primitive_uv_sphere_add(location=(0.0, 0.0, 1.0))
brush = bpy.context.object
brush.name = 'InspectionBrush'
bpy.ops.object.modifier_add(type='DYNAMIC_PAINT')
assert bpy.ops.dpaint.type_toggle(type='BRUSH') == {'FINISHED'}
brush.modifiers[0].brush_settings.paint_color = (0.1, 0.2, 0.3)
volume_data = bpy.data.volumes.new('InspectionVolumeData')
volume = bpy.data.objects.new('InspectionVolume', volume_data)
bpy.context.scene.collection.objects.link(volume)
compositor = bpy.data.node_groups.new('InspectionCompositor', 'CompositorNodeTree')
compositor.interface.new_socket(
    name='Image', in_out='OUTPUT', socket_type='NodeSocketColor'
)
render_layers = compositor.nodes.new('CompositorNodeRLayers')
unused_output = compositor.nodes.new('NodeGroupOutput')
unused_output.name = 'UnusedOutput'
final_output = compositor.nodes.new('NodeGroupOutput')
final_output.name = 'FinalOutput'
final_output.is_active_output = True
compositor.links.new(render_layers.outputs['Image'], final_output.inputs['Image'])
bpy.context.scene.compositing_node_group = compositor
"""
    completed = subprocess.run(
        [
            str(BLENDER),
            "--background",
            "--factory-startup",
            "--python-expr",
            setup,
            "--python",
            str(INSPECTOR),
            "--",
            "--output",
            str(output),
            "--object",
            "Cube",
            "--object",
            "InspectionWind",
            "--object",
            "InspectionCanvas",
            "--object",
            "InspectionBrush",
            "--object",
            "InspectionVolume",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )

    report = json.loads(output.read_text(encoding="utf-8"))
    objects = {item["name"]: item for item in report["objects"]}
    modifiers = {item["type"]: item for item in objects["Cube"]["modifiers"]}
    assert "BLENDER_SCENE_FACTS=" in completed.stdout
    assert modifiers["FLUID"]["fluid"]["fluid_type"] == "DOMAIN"
    assert modifiers["FLUID"]["fluid"]["settings"]["domain_type"] == "LIQUID"
    assert modifiers["OCEAN"]["ocean"]["use_foam"] is True
    assert modifiers["OCEAN"]["ocean"]["depth"] == pytest.approx(42.0)
    assert modifiers["OCEAN"]["ocean"]["fetch_jonswap"] == pytest.approx(75.0)
    assert modifiers["OCEAN"]["ocean"]["repeat_x"] == 2
    assert modifiers["OCEAN"]["ocean"]["repeat_y"] == 3
    assert modifiers["WAVE"]["wave"]["height"] == pytest.approx(0.25)
    assert modifiers["NODES"]["geometry_nodes"]["bake_target"] == "DISK"
    assert modifiers["NODES"]["geometry_nodes"]["bakes"] == []
    assert objects["InspectionWind"]["field"]["type"] == "WIND"
    canvas_modifier = objects["InspectionCanvas"]["modifiers"][0]
    assert canvas_modifier["dynamic_paint"]["canvas_initialized"] is True
    assert canvas_modifier["dynamic_paint"]["surfaces"][0]["surface_type"] == "PAINT"
    assert canvas_modifier["dynamic_paint"]["surfaces"][0]["frame_substeps"] == 2
    brush_modifier = objects["InspectionBrush"]["modifiers"][0]
    assert brush_modifier["dynamic_paint"]["brush"]["paint_color"] == pytest.approx(
        [0.1, 0.2, 0.3]
    )
    assert objects["InspectionVolume"]["volume"]["grid_names"] == []
    assert report["scene"]["compositor"]["enabled"] is True
    assert report["scene"]["compositor"]["composite_output_count"] == 2
    assert report["scene"]["compositor"]["active_output_count"] == 1
    assert report["scene"]["compositor"]["linked_composite_output_count"] == 1
    outputs = {
        item["name"]: item for item in report["scene"]["compositor"]["outputs"]
    }
    assert outputs["UnusedOutput"]["active"] is False
    assert outputs["FinalOutput"]["reachable_node_types"] == [
        "CompositorNodeRLayers"
    ]
    assert report["scene"]["render"]["resolution"] == [1920, 1080, 100]


@pytest.mark.skipif(
    os.environ.get("BLENDER_INTEGRATION") != "1" or not BLENDER,
    reason="set BLENDER_INTEGRATION=1 and BLENDER_EXECUTABLE to run Blender integration",
)
def test_inspector_restores_timeline_when_frame_sampling_fails() -> None:
    source = f"""
import bpy
from pathlib import Path
script = Path({str(INSPECTOR)!r})
scope = {{'__file__': str(script), '__name__': 'blender_evaluation_inspector'}}
exec(compile(script.read_text(), str(script), 'exec'), scope)
observe = scope['_frame_observation']
def fail_after_observation(*args, **kwargs):
    observe(*args, **kwargs)
    raise RuntimeError('injected observation failure')
scope['_frame_observation'] = fail_after_observation
bpy.context.scene.frame_set(7)
try:
    scope['collect'](
        object_names=['Cube'],
        frames=[12],
        allow_intrusive_frame_evaluation=True,
    )
except RuntimeError as error:
    assert str(error) == 'injected observation failure'
else:
    raise AssertionError('injected failure was not raised')
assert bpy.context.scene.frame_current == 7
print('BLENDER_SCENE_FACTS_EXCEPTION_RESTORED=7')
"""

    completed = subprocess.run(
        [
            str(BLENDER),
            "--background",
            "--factory-startup",
            "--python-expr",
            source,
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert "BLENDER_SCENE_FACTS_EXCEPTION_RESTORED=7" in completed.stdout


@pytest.mark.skipif(
    os.environ.get("BLENDER_INTEGRATION") != "1" or not BLENDER,
    reason="set BLENDER_INTEGRATION=1 and BLENDER_EXECUTABLE to run Blender integration",
)
@pytest.mark.parametrize("frames", [None, [], [12]])
def test_inspector_changes_frames_only_for_requested_sampling(frames: list[int] | None) -> None:
    source = f"""
import bpy
from pathlib import Path
script = Path({str(INSPECTOR)!r})
scope = {{'__file__': str(script), '__name__': 'blender_evaluation_inspector'}}
exec(compile(script.read_text(), str(script), 'exec'), scope)
scene = bpy.context.scene
scene.frame_set(7, subframe=0.25)
observed_frames = []
def on_frame_change(scene, *args):
    observed_frames.append((scene.frame_current, scene.frame_subframe))
bpy.app.handlers.frame_change_post.append(on_frame_change)
try:
    report = scope['collect'](
        object_names=['Cube'],
        frames={frames!r},
        allow_intrusive_frame_evaluation={bool(frames)!r},
    )
finally:
    bpy.app.handlers.frame_change_post.remove(on_frame_change)
expected = [(12, 0.0), (7, 0.25)] if {bool(frames)!r} else []
assert observed_frames == expected, observed_frames
assert report['timeline_restoration']['restored'] is True
assert report['timeline_restoration']['frame_evaluation_is_intrusive'] is {bool(frames)!r}
assert scene.frame_current == 7 and scene.frame_subframe == 0.25
print('FRAME_HANDLER_PROBE_PASSED')
"""
    completed = subprocess.run(
        [
            str(BLENDER),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python-expr",
            source,
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert "FRAME_HANDLER_PROBE_PASSED" in completed.stdout
