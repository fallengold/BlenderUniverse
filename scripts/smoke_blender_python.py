from __future__ import annotations

import importlib.util

import bpy

for module in ("control", "casadi", "osqp"):
    if importlib.util.find_spec(module) is not None:
        raise RuntimeError(f"Blender Python must not import Agent dependency: {module}")

print(f"Blender Python isolation smoke passed ({bpy.app.version_string})")
