# Mechanical Checks

Mechanical checks answer bounded factual questions that are unreliable or
expensive to judge from pixels. They assist the Evaluation Agent; they do not
select dimensions, define thresholds, apply gates, or issue scores.

## Use A Check When

- the task makes a measurable claim about dimensions, topology, transforms,
  UVs, links, hierarchy, constraints, frame behavior, cache state, or files;
- visual evidence is ambiguous, such as contact versus penetration or material
  naming versus actual node wiring;
- repeated manual inspection would be less reproducible than a small script.

Do not use node, polygon, material, keyframe, or action counts as quality proxies.
An axis-aligned bounds overlap is broad-phase evidence only. A finite sampled
trajectory does not prove every intervening frame. Every reported fact needs a
unit or coordinate basis when applicable, object/frame selection, source
revision, and limitation.

For simulation and render effects, useful general facts include solver owners
and roles, cache status and paths, generated attributes or grids, particle
population state, evaluated geometry over selected frames, active render passes,
compositor output reachability, volume/image dependencies, and camera/render
metadata. These facts establish causality and provenance, not visual quality.

## Bundled Scene Inspector

`scripts/inspect_scene.py` exports general scene, object, mesh, UV, material,
relationship, animation, and selected-frame facts. It has no case IDs,
reference topology, score weights, or pass thresholds. Its `collect()` function
may inspect the current frame directly. Cross-frame evaluation is intrusive:
`Scene.frame_set()` can populate simulation runtime caches, and restoring the
timeline does not undo that state. A Driver evaluation transaction restores the
Blender document, but it does not remove files written to an external cache
directory. Use cross-frame collection only in an evaluation transaction over an
immutable/already-baked cache, or in a disposable process and filesystem copy.

Use the packaged script and the Workspace paths supplied by the Controller.
Driver does not guarantee `/workspace`; do not guess the root from a fixed parent
depth. Load without invoking the CLI,
call `collect()`, and retain the returned JSON. For example:

```python
import json
from pathlib import Path

script = Path("<orchestrator-validated-inspector-absolute-path>")
facts_path = Path("<orchestrator-validated-workspace-absolute-path>") / "evaluation/scene-facts.json"
scope = {"__file__": str(script), "__name__": "blender_evaluation_inspector"}
exec(compile(script.read_text(), str(script), "exec"), scope)
facts = scope["collect"](
    object_names=["Mechanism"],
    frames=[120, 1, 120],
    allow_intrusive_frame_evaluation=True,
)
facts_path.write_text(
    json.dumps(facts, indent=2, sort_keys=True, allow_nan=False)
)
```

For a Live Submission, bind facts to its environment, submitted revision and audited
Driver operation; an older saved file may differ from that live scene. For a retained
artifact, the caller-selected file is authoritative. A fresh MCP evaluation scene
has its own environment, revision and Audit history; bind checks to that loaded scene.

For an explicitly retained `.blend` artifact, the standalone CLI is also
available. This evaluates that file artifact, not an unsaved Live Submission:

```bash
blender --background --factory-startup retained-submission.blend \
  --python "<provided-skill-directory>/scripts/inspect_scene.py" -- \
  --output "<workspace>/evaluation/scene-facts.json" \
  --object Mechanism \
  --frame 120 --frame 1 --frame 120 \
  --allow-intrusive-frame-evaluation
```

Use the actual skill directory supplied in the role context. In CLI artifact mode,
retain the selected input `.blend` path, process invocation and resulting fact file.

Omit `--object` to inspect current-scene objects up to `--max-objects`. Explicit
names are also restricted to the current Scene; orphan datablocks are reported
missing. Frame order and repetition are preserved for random-access/replay
checks only after explicit intrusive-evaluation acknowledgement. The original
timeline frame is restored, but simulation document/cache state is not; that
requires the surrounding evaluation transaction or disposable process. External
cache files are outside document rollback and require an immutable or disposable
filesystem. Per-object evaluated vertices and UV loops plus per-material nodes have
configurable budgets; omitted detail is explicit in the report. The report records
the Blender version and inspector filename. Create it after submission; bind MCP
checks to their environment, revision and Audit operation, and CLI checks to their
selected input file and process invocation.

## Scene-Specific Checks

When generic facts are insufficient, write the smallest read-only check for the
claim. Parameterize object identity, frames, basis, and tolerance from the task
or evaluator input. Emit measurements and uncertainty rather than `pass`,
`fail`, or a numeric grade. If the same measurement recurs across unrelated
cases, generalize it, test it adversarially, document its limits, and only then
promote it into this skill.

For version-sensitive Blender facts, probe capability before access. Prefer
`hasattr`, `getattr(..., default)`, and membership in `value.bl_rna.properties`
for optional engine, node, modifier, and render fields. Collections and pointer
properties may not be JSON scalars; serialize only the bounded facts needed for
the claim and fall back to names or explicit unavailable markers. A failed
evaluation transaction may be safely document-restored, but repeated exception-led
schema discovery wastes checkpoints and should not replace live-RNA probing.

The bundled `_properties()` currently skips some access or serialization
failures without an unavailable marker. Treat a missing field as `unknown`,
never `false`. New collectors must distinguish `unavailable_version`,
`unavailable_context`, `omitted_budget`, and `missing_selection`; do not claim
the current generic inspector already provides that distinction for every
field.
