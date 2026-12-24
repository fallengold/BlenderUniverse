# Evaluation Workflow

## Observation Order

1. Follow the caller's observation mode; choose `live_submission` or
   `retained_artifact` when unspecified. Bind live observations to the submitted
   revision in the same environment. For retained artifacts, identify the selected
   input and its derivatives by their declared paths. A fresh MCP environment is
   an inspection of that retained input, with its own revision and audit history.
2. Inspect final public pixels at useful scale.
3. Choose diagnostic views from likely failure modes, not a fixed camera list.
4. Inspect evaluated scene facts and temporal samples for claims pixels cannot
   establish.
5. Re-open or replay deliverables when persistence is part of the task.
6. Reconcile contradictions. Prefer direct, fresh evidence and record unresolved
   uncertainty.

Before and after each decisive live observation, compare current and submitted
revision in the same environment. For retained MCP inspection, bind observations
to the loaded evaluation scene and its own environment, revision and Audit operation.
For CLI inspection, retain the input path, process invocation and resulting facts.
Evaluation preserves the submission. Desktop actions, destructive-preview renders
and persistent changes invalidate the affected observation. Public
render with non-destructive options is still conditional: it does not restore
external caches, handlers, modules or every frame-evaluation side effect.

## Cache Evidence

Evaluate each cache owner and mode independently. For ordinary Blender Point
Cache Disk Cache, the saved `.blend` uses an implicit sibling directory named
`blendcache_<blend-stem>`; a custom `PointCache.filepath` is not its write
destination. `filepath` selects a source only when External Cache read mode is
enabled. Preserve the blend filename and sibling directory name in a clone,
inventory the actual files, and then perform fresh replay. Do not infer an
ordinary disk-bake failure from an empty `filepath` directory.

For Point Cache owners, record `use_disk_cache`, `use_external`, baked metadata,
blend filename, actual dependency path, file inventory, first-access order, and
numerical replay facts. Implicit sibling cache directories may be absent from
`bpy.utils.blend_paths()`; enumerate them explicitly. Geometry Nodes Simulation
Zones and other cache backends use their own documented path and metadata
contracts; do not require Point Cache RNA fields from them.

A valid cache for one Cloth, Soft Body, rigid-body, or Geometry Nodes owner does
not establish another owner's persistence. A monotonic fresh replay and a
random-first fresh replay answer different questions and must not be substituted
for each other. Declare task-appropriate comparison tolerances before opening
either clone and retain both raw errors and pass/fail gates.

## Assessment Content

Use the Pipeline output contract supplied in the Evaluation brief. The Rubric defines
the requested dimensions and score meanings; it does not replace the output contract.
For each judgment, cite evidence and record confidence or limitations. Do not emit
weights, aggregation, or acceptance fields that the Controller derives.

Evidence references may point to Driver observations, renders, frame
sequences, Audit operations, or mechanical fact files. Keep Producer process
observations separate when they are assessed. The Controller validates the Assessment
against its Pipeline contract, Task, and Rubric.

When a rubric scores repair discipline, delimit cycles from retained diagnoses,
acceptance predicates, repair intents, and critique restarts. Persistent scene
revisions are audit signals, not repair steps by themselves; several bounded
mutations may implement one intent, while a new repair after restarted critique
begins another cycle. Restored candidates are calibration. If the record cannot
establish cycle boundaries, state uncertainty instead of inventing a budget
breach. Exceeding a defined budget affects process quality unless the Task declares
it as a Rule; it does not erase genuine artifact quality. Judge any
surviving defect directly.
