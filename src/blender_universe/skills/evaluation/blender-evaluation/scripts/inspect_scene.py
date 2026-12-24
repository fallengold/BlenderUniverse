#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

SCHEMA = "blender-scene-facts/v3"


def _arguments() -> argparse.Namespace:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export general facts from a Blender scene")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--object", dest="objects", action="append", default=[])
    parser.add_argument("--frame", dest="frames", action="append", type=int, default=[])
    parser.add_argument(
        "--allow-intrusive-frame-evaluation",
        action="store_true",
        help=(
            "acknowledge that frame_set evaluates simulations and may populate runtime "
            "caches; use only in a disposable process or a Driver evaluation transaction"
        ),
    )
    parser.add_argument("--max-objects", type=int, default=200)
    parser.add_argument("--max-evaluated-vertices", type=int, default=500_000)
    parser.add_argument("--max-uv-loops", type=int, default=1_000_000)
    parser.add_argument("--max-material-nodes", type=int, default=2_000)
    parsed = parser.parse_args(arguments)
    for name in (
        "max_objects",
        "max_evaluated_vertices",
        "max_uv_loops",
        "max_material_nodes",
    ):
        if getattr(parsed, name) < 1:
            parser.error(f"--{name.replace('_', '-')} must be positive")
    return parsed


def _finite(value: float) -> float | None:
    converted = float(value)
    return converted if math.isfinite(converted) else None


def _vector(values: Any) -> list[float | None]:
    return [_finite(value) for value in values]


def _properties(source: Any, names: tuple[str, ...]) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    for name in names:
        try:
            value = getattr(source, name)
        except (AttributeError, RuntimeError, TypeError):
            continue
        if isinstance(value, bool | int | str) or value is None:
            facts[name] = value
        elif isinstance(value, float):
            facts[name] = _finite(value)
        elif hasattr(value, "__len__"):
            try:
                items = list(value)
            except (TypeError, ValueError):
                continue
            if all(isinstance(item, bool | int | float) for item in items):
                facts[name] = [
                    _finite(item) if isinstance(item, float) else item for item in items
                ]
        elif isinstance(getattr(value, "name", None), str):
            facts[name] = value.name
    return facts


def _rna_scalar_facts(source: Any) -> dict[str, Any]:
    if source is None or not hasattr(source, "bl_rna"):
        return {}
    names = tuple(
        prop.identifier
        for prop in source.bl_rna.properties
        if prop.identifier != "rna_type"
    )
    return _properties(source, names)


def _cache_facts(cache: Any) -> dict[str, Any] | None:
    if cache is None:
        return None
    return _properties(
        cache,
        (
            "frame_start",
            "frame_end",
            "frame_step",
            "is_baked",
            "is_baking",
            "is_outdated",
            "use_disk_cache",
            "use_external",
            "filepath",
            "info",
        ),
    )


def _world_bounds(obj: Any) -> dict[str, list[float | None]] | None:
    if not getattr(obj, "bound_box", None):
        return None
    points = [obj.matrix_world @ type(obj.location)(corner) for corner in obj.bound_box]
    return {
        "min": [_finite(min(point[axis] for point in points)) for axis in range(3)],
        "max": [_finite(max(point[axis] for point in points)) for axis in range(3)],
    }


def _material_facts(obj: Any, max_nodes: int) -> list[dict[str, Any]]:
    facts: list[dict[str, Any]] = []
    for index, slot in enumerate(obj.material_slots):
        material = slot.material
        if material is None:
            facts.append({"slot": index, "material": None})
            continue
        node_types: list[str] = []
        images: list[dict[str, Any]] = []
        node_tree = material.node_tree
        node_count = len(node_tree.nodes) if node_tree is not None else 0
        if node_tree is not None:
            for index, node in enumerate(node_tree.nodes):
                if index >= max_nodes:
                    break
                node_types.append(node.bl_idname)
                image = getattr(node, "image", None)
                if image is not None:
                    images.append(
                        {
                            "name": image.name,
                            "filepath": image.filepath,
                            "packed": image.packed_file is not None,
                            "size": list(image.size),
                        }
                    )
        facts.append(
            {
                "slot": index,
                "material": material.name,
                "has_node_tree": node_tree is not None,
                "node_count": node_count,
                "nodes_truncated": node_count > max_nodes,
                "node_types": sorted(node_types),
                "images": images,
            }
        )
    return facts


def _mesh_facts(
    obj: Any,
    depsgraph: Any,
    max_evaluated_vertices: int,
    max_uv_loops: int,
) -> dict[str, Any]:
    import bmesh

    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.data
    evaluated_counts = {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "polygons": len(mesh.polygons),
        "loops": len(mesh.loops),
    }

    if evaluated_counts["vertices"] <= max_evaluated_vertices:
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            topology_analysis = {
                "status": "complete",
                "boundary_edges": sum(1 for edge in bm.edges if edge.is_boundary),
                "non_manifold_edges": sum(1 for edge in bm.edges if not edge.is_manifold),
                "loose_vertices": sum(1 for vertex in bm.verts if not vertex.link_edges),
            }
        finally:
            bm.free()
    else:
        topology_analysis = {
            "status": "omitted_budget",
            "vertex_budget": max_evaluated_vertices,
        }

    if evaluated_counts["loops"] <= max_uv_loops:
        uv_layers: list[dict[str, Any]] = []
        for layer in mesh.uv_layers:
            coordinates = layer.data
            uv_layers.append(
                {
                    "name": layer.name,
                    "active": layer == mesh.uv_layers.active,
                    "loop_count": len(coordinates),
                    "bounds": None
                    if not coordinates
                    else {
                        "min": [
                            _finite(min(loop.uv[axis] for loop in coordinates))
                            for axis in range(2)
                        ],
                        "max": [
                            _finite(max(loop.uv[axis] for loop in coordinates))
                            for axis in range(2)
                        ],
                    },
                    "outside_0_1_loop_count": sum(
                        1
                        for loop in coordinates
                        if loop.uv[0] < 0.0
                        or loop.uv[0] > 1.0
                        or loop.uv[1] < 0.0
                        or loop.uv[1] > 1.0
                    ),
                }
            )
        uv_analysis = {"status": "complete", "layers": uv_layers}
    else:
        uv_analysis = {
            "status": "omitted_budget",
            "loop_budget": max_uv_loops,
            "layer_count": len(mesh.uv_layers),
        }

    return {
        "source": {
            "vertices": len(obj.data.vertices),
            "edges": len(obj.data.edges),
            "polygons": len(obj.data.polygons),
            "loops": len(obj.data.loops),
        },
        "evaluated": evaluated_counts,
        "topology_analysis": topology_analysis,
        "uv_analysis": uv_analysis,
    }


def _fluid_modifier_facts(modifier: Any) -> dict[str, Any]:
    role = modifier.fluid_type
    facts: dict[str, Any] = {"fluid_type": role}
    settings = getattr(modifier, f"{role.lower()}_settings", None)
    if settings is None:
        facts["settings_initialized"] = False
        return facts
    facts["settings_initialized"] = True
    if role == "DOMAIN":
        facts["settings"] = _properties(
            settings,
            (
                "domain_type",
                "resolution_max",
                "time_scale",
                "cache_type",
                "cache_directory",
                "cache_frame_start",
                "cache_frame_end",
                "cache_data_format",
                "cache_mesh_format",
                "cache_particle_format",
                "cache_noise_format",
                "cache_resumable",
                "use_adaptive_domain",
                "use_adaptive_timesteps",
                "use_mesh",
                "use_noise",
                "use_viscosity",
                "viscosity_value",
                "surface_tension",
                "use_spray_particles",
                "use_foam_particles",
                "use_bubble_particles",
                "use_tracer_particles",
                "use_guide",
                "has_cache_baked_data",
                "has_cache_baked_mesh",
                "has_cache_baked_particles",
                "has_cache_baked_noise",
                "has_cache_baked_guide",
            ),
        )
    elif role == "FLOW":
        facts["settings"] = _properties(
            settings,
            (
                "flow_type",
                "flow_behavior",
                "flow_source",
                "use_inflow",
                "subframes",
                "surface_distance",
                "use_plane_init",
                "use_initial_velocity",
                "velocity_factor",
                "density",
                "fuel_amount",
                "temperature",
            ),
        )
    elif role == "EFFECTOR":
        facts["settings"] = _properties(
            settings,
            (
                "effector_type",
                "surface_distance",
                "subframes",
                "use_plane_init",
                "use_effector",
                "velocity_factor",
                "guide_mode",
            ),
        )
    return facts


def _dynamic_paint_facts(modifier: Any) -> dict[str, Any]:
    facts: dict[str, Any] = {"ui_type": modifier.ui_type}
    canvas = modifier.canvas_settings
    brush = modifier.brush_settings
    facts["canvas_initialized"] = canvas is not None
    facts["brush_initialized"] = brush is not None
    if canvas is not None:
        surfaces = []
        for surface in canvas.canvas_surfaces:
            surface_facts = _properties(
                surface,
                (
                    "name",
                    "is_active",
                    "surface_type",
                    "surface_format",
                    "frame_start",
                    "frame_end",
                    "frame_substeps",
                    "image_resolution",
                    "image_fileformat",
                    "image_output_path",
                    "use_drying",
                    "use_dissolve",
                    "use_spread",
                    "use_drip",
                    "wave_speed",
                    "wave_damping",
                    "wave_spring",
                ),
            )
            surface_facts["point_cache"] = _cache_facts(
                getattr(surface, "point_cache", None)
            )
            surfaces.append(surface_facts)
        facts["surfaces"] = surfaces
    if brush is not None:
        facts["brush"] = _properties(
            brush,
            (
                "paint_source",
                "paint_color",
                "paint_alpha",
                "paint_wetness",
                "particle_system",
                "wave_type",
                "wave_factor",
            ),
        )
    return facts


def _modifier_facts(modifier: Any) -> dict[str, Any]:
    facts: dict[str, Any] = {
        "name": modifier.name,
        "type": modifier.type,
        "visible_viewport": modifier.show_viewport,
        "visible_render": modifier.show_render,
    }
    if modifier.type == "FLUID":
        facts["fluid"] = _fluid_modifier_facts(modifier)
    elif modifier.type == "CLOTH":
        facts["cloth"] = {
            "settings": _properties(
                modifier.settings,
                (
                    "mass",
                    "air_damping",
                    "tension_stiffness",
                    "compression_stiffness",
                    "shear_stiffness",
                    "bending_stiffness",
                    "use_sewing_springs",
                    "sewing_force_max",
                    "use_internal_springs",
                    "use_pressure",
                    "uniform_pressure_force",
                    "pressure_factor",
                    "vertex_group_mass",
                ),
            ),
            "collision": _properties(
                modifier.collision_settings,
                (
                    "use_collision",
                    "use_self_collision",
                    "distance_min",
                    "self_distance_min",
                    "collision_quality",
                    "self_friction",
                ),
            ),
            "point_cache": _cache_facts(modifier.point_cache),
        }
    elif modifier.type == "SOFT_BODY":
        facts["point_cache"] = _cache_facts(modifier.point_cache)
    elif modifier.type == "DYNAMIC_PAINT":
        facts["dynamic_paint"] = _dynamic_paint_facts(modifier)
    elif modifier.type == "OCEAN":
        facts["ocean"] = _properties(
            modifier,
            (
                "geometry_mode",
                "spectrum",
                "resolution",
                "viewport_resolution",
                "spatial_size",
                "wave_scale",
                "choppiness",
                "wind_velocity",
                "wave_alignment",
                "wave_direction",
                "damping",
                "depth",
                "fetch_jonswap",
                "sharpen_peak_jonswap",
                "repeat_x",
                "repeat_y",
                "random_seed",
                "frame_start",
                "frame_end",
                "time",
                "use_foam",
                "foam_layer_name",
                "foam_coverage",
                "bake_foam_fade",
                "use_spray",
                "spray_layer_name",
                "is_cached",
                "filepath",
            ),
        )
    elif modifier.type == "WAVE":
        facts["wave"] = _properties(
            modifier,
            (
                "use_x",
                "use_y",
                "use_cyclic",
                "use_normal",
                "height",
                "width",
                "narrowness",
                "speed",
                "damping_time",
                "falloff_radius",
                "start_position_x",
                "start_position_y",
            ),
        )
    elif modifier.type == "NODES":
        node_group = modifier.node_group
        facts["geometry_nodes"] = {
            "node_group": node_group.name if node_group else None,
            "node_count": len(node_group.nodes) if node_group else 0,
            "simulation_input_count": (
                sum(node.bl_idname == "GeometryNodeSimulationInput" for node in node_group.nodes)
                if node_group
                else 0
            ),
            "simulation_output_count": (
                sum(node.bl_idname == "GeometryNodeSimulationOutput" for node in node_group.nodes)
                if node_group
                else 0
            ),
            "bake_directory": getattr(modifier, "bake_directory", None),
            "bake_target": getattr(modifier, "bake_target", None),
            "bakes": [
                _rna_scalar_facts(bake) for bake in getattr(modifier, "bakes", [])
            ],
        }
    return facts


def _particle_facts(obj: Any) -> list[dict[str, Any]]:
    systems = []
    for system in obj.particle_systems:
        settings = system.settings
        facts = {
            "name": system.name,
            "settings": settings.name,
            "type": settings.type,
            "physics_type": settings.physics_type,
            "count": settings.count,
            "frame_start": _finite(settings.frame_start),
            "frame_end": _finite(settings.frame_end),
            "lifetime": _finite(settings.lifetime),
            "particle_size": _finite(settings.particle_size),
            "point_cache": _cache_facts(system.point_cache),
        }
        boids = getattr(settings, "boids", None)
        if settings.physics_type == "BOIDS" and boids is not None:
            facts["boids"] = {
                "settings": _rna_scalar_facts(boids),
                "rules": [
                    {
                        "name": rule.name,
                        "type": rule.type,
                        "settings": _rna_scalar_facts(rule),
                    }
                    for rule in boids.rules
                ],
            }
        systems.append(facts)
    return systems


def _field_facts(obj: Any) -> dict[str, Any] | None:
    field = getattr(obj, "field", None)
    if field is None or field.type == "NONE":
        return None
    return _properties(
        field,
        (
            "type",
            "shape",
            "strength",
            "flow",
            "noise",
            "seed",
            "apply_to_location",
            "apply_to_rotation",
            "use_min_distance",
            "distance_min",
            "use_max_distance",
            "distance_max",
            "falloff_power",
        ),
    )


def _volume_facts(obj: Any) -> dict[str, Any]:
    grids = getattr(obj.data, "grids", None)
    return {
        "filepath": getattr(obj.data, "filepath", None),
        "is_sequence": bool(getattr(obj.data, "is_sequence", False)),
        "frame_start": getattr(obj.data, "frame_start", None),
        "frame_duration": getattr(obj.data, "frame_duration", None),
        "grid_names": sorted(grid.name for grid in grids) if grids is not None else [],
    }


def _object_facts(
    obj: Any,
    depsgraph: Any,
    max_evaluated_vertices: int,
    max_uv_loops: int,
    max_material_nodes: int,
) -> dict[str, Any]:
    evaluated = obj.evaluated_get(depsgraph)
    translation, rotation, scale = evaluated.matrix_world.decompose()
    facts: dict[str, Any] = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "world_transform": {
            "location": _vector(translation),
            "rotation_quaternion_wxyz": _vector(rotation),
            "scale": _vector(scale),
        },
        "dimensions": _vector(evaluated.dimensions),
        "world_bounds": _world_bounds(evaluated),
        "visible_render": not obj.hide_render,
        "modifiers": [_modifier_facts(modifier) for modifier in obj.modifiers],
        "constraints": [
            {"name": constraint.name, "type": constraint.type, "enabled": not constraint.mute}
            for constraint in obj.constraints
        ],
        "materials": _material_facts(obj, max_material_nodes),
        "animation": {
            "action": (
                obj.animation_data.action.name
                if obj.animation_data and obj.animation_data.action
                else None
            ),
            "nla_tracks": len(obj.animation_data.nla_tracks) if obj.animation_data else 0,
            "drivers": len(obj.animation_data.drivers) if obj.animation_data else 0,
        },
    }
    if obj.type == "MESH":
        facts["mesh"] = _mesh_facts(
            obj,
            depsgraph,
            max_evaluated_vertices,
            max_uv_loops,
        )
    if obj.type == "ARMATURE":
        facts["armature"] = {
            "bones": len(obj.data.bones),
            "pose_bones": len(obj.pose.bones),
        }
    if obj.type == "VOLUME":
        facts["volume"] = _volume_facts(obj)
    if obj.type == "CURVES":
        curves = obj.data
        surface = getattr(curves, "surface", None)
        facts["curves"] = {
            "curve_count": len(curves.curves),
            "point_count": len(curves.points),
            "surface": surface.name if surface else None,
            "surface_uv_map": getattr(curves, "surface_uv_map", None),
            "attributes": [
                {
                    "name": attribute.name,
                    "domain": attribute.domain,
                    "data_type": attribute.data_type,
                }
                for attribute in curves.attributes
            ],
        }
    particle_systems = _particle_facts(obj)
    if particle_systems:
        facts["particle_systems"] = particle_systems
    field = _field_facts(obj)
    if field is not None:
        facts["field"] = field
    if obj.soft_body is not None:
        facts["soft_body"] = _properties(
            obj.soft_body,
            (
                "mass",
                "speed",
                "friction",
                "use_goal",
                "vertex_group_goal",
                "goal_default",
                "goal_min",
                "goal_max",
                "use_edges",
                "pull",
                "push",
                "damping",
                "bend",
                "plastic",
                "use_edge_collision",
                "use_face_collision",
                "use_self_collision",
            ),
        )
    rigid_body = getattr(obj, "rigid_body", None)
    if rigid_body is not None:
        facts["rigid_body"] = {
            "type": rigid_body.type,
            "mass": _finite(rigid_body.mass),
            "collision_shape": rigid_body.collision_shape,
            "kinematic": bool(rigid_body.kinematic),
        }
    rigid_body_constraint = getattr(obj, "rigid_body_constraint", None)
    if rigid_body_constraint is not None:
        facts["rigid_body_constraint"] = {
            "type": rigid_body_constraint.type,
            "object1": (
                rigid_body_constraint.object1.name if rigid_body_constraint.object1 else None
            ),
            "object2": (
                rigid_body_constraint.object2.name if rigid_body_constraint.object2 else None
            ),
        }
    return facts


def _render_facts(scene: Any) -> dict[str, Any]:
    render = scene.render
    view = scene.view_settings
    view_layers = []
    for layer in scene.view_layers:
        enabled_passes = sorted(
            prop.identifier
            for prop in layer.bl_rna.properties
            if prop.identifier.startswith("use_pass_") and bool(getattr(layer, prop.identifier))
        )
        view_layers.append(
            {
                "name": layer.name,
                "use": layer.use,
                "enabled_passes": enabled_passes,
                "aovs": [
                    {
                        "name": aov.name,
                        "type": aov.type,
                        "is_valid": bool(getattr(aov, "is_valid", True)),
                    }
                    for aov in layer.aovs
                ],
                "lightgroups": [group.name for group in layer.lightgroups],
            }
        )
    return {
        "engine": render.engine,
        "resolution": [
            render.resolution_x,
            render.resolution_y,
            render.resolution_percentage,
        ],
        "image_format": render.image_settings.file_format,
        "color_mode": render.image_settings.color_mode,
        "color_depth": render.image_settings.color_depth,
        "filepath": render.filepath,
        "film_transparent": bool(render.film_transparent),
        "use_motion_blur": bool(getattr(render, "use_motion_blur", False)),
        "view_transform": view.view_transform,
        "look": view.look,
        "exposure": _finite(view.exposure),
        "gamma": _finite(view.gamma),
        "view_layers": view_layers,
    }


def _upstream_node_types(socket: Any) -> list[str]:
    pending = [link.from_node for link in socket.links]
    visited: set[int] = set()
    node_types: set[str] = set()
    while pending:
        node = pending.pop()
        pointer = node.as_pointer() if hasattr(node, "as_pointer") else id(node)
        if pointer in visited:
            continue
        visited.add(pointer)
        if bool(getattr(node, "mute", False)):
            for input_socket in node.inputs:
                pending.extend(link.from_node for link in input_socket.links)
            continue
        node_types.add(node.bl_idname)
        for input_socket in node.inputs:
            pending.extend(link.from_node for link in input_socket.links)
    return sorted(node_types)


def _compositor_facts(scene: Any) -> dict[str, Any]:
    node_tree = getattr(scene, "compositing_node_group", None)
    if node_tree is None:
        node_tree = getattr(scene, "node_tree", None)
    if node_tree is None:
        return {"enabled": False}
    nodes = list(node_tree.nodes)
    legacy_outputs = [node for node in nodes if node.bl_idname == "CompositorNodeComposite"]
    group_outputs = [node for node in nodes if node.bl_idname == "NodeGroupOutput"]
    composites = [*legacy_outputs, *group_outputs]
    viewers = [node for node in nodes if node.bl_idname == "CompositorNodeViewer"]
    outputs = []
    for node in composites:
        is_group_output = node.bl_idname == "NodeGroupOutput"
        active = (
            bool(getattr(node, "is_active_output", len(group_outputs) == 1))
            if is_group_output
            else True
        )
        image_inputs = [
            socket
            for socket in node.inputs
            if socket.name == "Image" or getattr(socket, "type", None) == "RGBA"
        ]
        image_input = image_inputs[0] if image_inputs else None
        outputs.append(
            {
                "name": node.name,
                "type": node.bl_idname,
                "active": active,
                "image_input": image_input.name if image_input else None,
                "image_linked": bool(image_input and image_input.is_linked),
                "reachable_node_types": (
                    _upstream_node_types(image_input)
                    if active and image_input and image_input.is_linked
                    else []
                ),
            }
        )
    active_outputs = [output for output in outputs if output["active"]]
    return {
        "enabled": True,
        "node_count": len(nodes),
        "link_count": len(node_tree.links),
        "node_types": sorted(node.bl_idname for node in nodes),
        "output_node_types": sorted(node.bl_idname for node in composites),
        "composite_output_count": len(composites),
        "active_output_count": len(active_outputs),
        "linked_composite_output_count": sum(
            bool(output["image_linked"]) for output in active_outputs
        ),
        "outputs": outputs,
        "viewer_count": len(viewers),
    }


def _rigid_body_world_facts(scene: Any) -> dict[str, Any] | None:
    world = scene.rigidbody_world
    if world is None:
        return None
    return {
        "collection": world.collection.name if world.collection else None,
        "constraints": world.constraints.name if world.constraints else None,
        "time_scale": _finite(world.time_scale),
        "substeps_per_frame": world.substeps_per_frame,
        "solver_iterations": world.solver_iterations,
        "point_cache": _cache_facts(world.point_cache),
    }


def _frame_observation(
    scene: Any,
    objects: list[Any],
    depsgraph: Any,
    frame: int,
    observation_index: int,
) -> dict[str, Any]:
    scene.frame_set(frame)
    evaluated_objects = [obj.evaluated_get(depsgraph) for obj in objects]
    return {
        "observation_index": observation_index,
        "frame": frame,
        "subframe": _finite(scene.frame_subframe),
        "objects": [
            {
                "name": obj.name,
                "world_transform": {
                    "location": _vector(obj.matrix_world.decompose()[0]),
                    "rotation_quaternion_wxyz": _vector(obj.matrix_world.decompose()[1]),
                    "scale": _vector(obj.matrix_world.decompose()[2]),
                },
                "world_bounds": _world_bounds(obj),
            }
            for obj in evaluated_objects
        ],
    }


def collect(
    *,
    object_names: list[str] | None = None,
    frames: list[int] | None = None,
    max_objects: int = 200,
    max_evaluated_vertices: int = 500_000,
    max_uv_loops: int = 1_000_000,
    max_material_nodes: int = 2_000,
    allow_intrusive_frame_evaluation: bool = False,
) -> dict[str, Any]:
    import bpy

    budgets = {
        "max_objects": max_objects,
        "max_evaluated_vertices": max_evaluated_vertices,
        "max_uv_loops": max_uv_loops,
        "max_material_nodes": max_material_nodes,
    }
    invalid_budgets = [name for name, value in budgets.items() if value < 1]
    if invalid_budgets:
        raise ValueError(f"budgets must be positive: {', '.join(invalid_budgets)}")
    if frames and not allow_intrusive_frame_evaluation:
        raise ValueError(
            "frame sampling evaluates simulations and may populate runtime caches; "
            "set allow_intrusive_frame_evaluation=True only inside a disposable "
            "process or Driver evaluation transaction"
        )

    script_path = Path(__file__).resolve()
    scene = bpy.context.scene
    requested = list(dict.fromkeys(object_names or []))
    scene_objects = {obj.name: obj for obj in scene.objects}
    missing = [name for name in requested if name not in scene_objects]
    if requested:
        requested_objects = [scene_objects[name] for name in requested if name not in missing]
        objects = requested_objects[:max_objects]
        truncated = len(requested_objects) > len(objects)
    else:
        all_objects = sorted(scene.objects, key=lambda item: item.name)
        objects = all_objects[:max_objects]
        truncated = len(all_objects) > len(objects)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    original_frame = scene.frame_current
    original_subframe = scene.frame_subframe
    frame_sampling_started = False
    try:
        object_facts = [
            _object_facts(
                obj,
                depsgraph,
                max_evaluated_vertices,
                max_uv_loops,
                max_material_nodes,
            )
            for obj in objects
        ]
        frame_observations = []
        for index, frame in enumerate(frames or []):
            frame_sampling_started = True
            frame_observations.append(
                _frame_observation(scene, objects, depsgraph, frame, index)
            )
    finally:
        if frame_sampling_started:
            scene.frame_set(original_frame, subframe=original_subframe)

    return {
        "schema": SCHEMA,
        "collector": {
            "path": script_path.name,
            "blender_version": bpy.app.version_string,
        },
        "blend_file": bpy.data.filepath or None,
        "scene": {
            "name": scene.name,
            "frame_range": [scene.frame_start, scene.frame_end],
            "fps": _finite(scene.render.fps / scene.render.fps_base),
            "current_frame": original_frame,
            "render_engine": scene.render.engine,
            "camera": scene.camera.name if scene.camera else None,
            "object_count": len(scene.objects),
            "object_type_counts": {
                object_type: sum(1 for obj in scene.objects if obj.type == object_type)
                for object_type in sorted({obj.type for obj in scene.objects})
            },
            "gravity": _vector(scene.gravity),
            "unit_system": scene.unit_settings.system,
            "scale_length": _finite(scene.unit_settings.scale_length),
            "rigid_body_world": _rigid_body_world_facts(scene),
            "render": _render_facts(scene),
            "compositor": _compositor_facts(scene),
        },
        "timeline_restoration": {
            "original_frame": original_frame,
            "original_subframe": _finite(original_subframe),
            "final_frame": scene.frame_current,
            "final_subframe": _finite(scene.frame_subframe),
            "restored": (
                scene.frame_current == original_frame
                and math.isclose(scene.frame_subframe, original_subframe, abs_tol=1e-9)
            ),
            "frame_evaluation_is_intrusive": frame_sampling_started,
            "document_or_cache_state_restored_by_collector": False,
        },
        "selection": {
            "requested_objects": requested,
            "missing_objects": missing,
            "truncated": truncated,
            "budgets": {
                "max_objects": max_objects,
                "max_evaluated_vertices_per_object": max_evaluated_vertices,
                "max_uv_loops_per_object": max_uv_loops,
                "max_material_nodes_per_material": max_material_nodes,
            },
        },
        "objects": object_facts,
        "frame_observations": frame_observations,
        "limitations": [
            "MCP evidence binds to its environment, revision and Driver Audit operation; "
            "CLI evidence binds to the selected input file and process invocation.",
            "Bounds are axis-aligned broad-phase observations, not intersection proof.",
            "Topology counts and node inventories are facts, not quality judgments.",
            "Physics settings and cache flags do not prove correct temporal behavior.",
            "Compositor reachability does not prove visual effect quality.",
            "Only explicitly requested frames are sampled.",
            "Frame sampling may populate simulation runtime caches; timeline restoration "
            "does not restore document/cache state.",
            "Detailed topology, UV, and material-node facts may be omitted at declared budgets.",
            "Budgets do not bound Blender dependency-graph evaluation required before inspection.",
        ],
    }


def main() -> None:
    arguments = _arguments()
    report = collect(
        object_names=arguments.objects,
        frames=arguments.frames,
        max_objects=arguments.max_objects,
        max_evaluated_vertices=arguments.max_evaluated_vertices,
        max_uv_loops=arguments.max_uv_loops,
        max_material_nodes=arguments.max_material_nodes,
        allow_intrusive_frame_evaluation=arguments.allow_intrusive_frame_evaluation,
    )
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"BLENDER_SCENE_FACTS={arguments.output}")


if __name__ == "__main__":
    main()
