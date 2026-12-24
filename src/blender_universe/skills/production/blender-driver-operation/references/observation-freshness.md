# Observation Freshness

## Bind Every Observation

Bind scene revision, frame/FPS, camera or window identity, artifact
path and byte count, and source dimensions. Public image responses do not return Audit
`operation_id`: correlate the event ID embedded in artifact path with Audit, or
use a caller-provided `X-Request-ID`. `render_id` identifies the render/probe
relationship and is not the Audit operation identity. A requested action or
filename is not evidence of its outcome.

`capture_screenshot` is a Blender application observation and not a Desktop
coordinate image. Desktop uses its own latest unscaled X11 frame. `probe` is
valid only for the revision/frame/camera state it reports; stale rejection is
not a negative spatial fact.

Scene revision tracks Driver-known scene mutations. It does not cover external
file/cache changes or same-principal tampering. After any mutation affecting a
claim, mark older visual, structural, temporal, or delivery observations stale.

## Public Render

Public render binds camera, revision and artifact, and restores selected camera,
output and format settings. It is not an ADR 0019 document transaction. Frame
evaluation, handlers, simulation, or cache can still have side effects not
captured by scene revision.

For current evidence, ensure render postdates the last relevant
mutation and inspect its pixels. For evaluation, establish the selected saved
submission and the loaded scene in `trace/evaluation-scene.json`. Scope revision
identity to `(environment_id, scene_revision)`; the new Evaluator Runtime has
its own revision sequence. Prefer baked/immutable state for inspection. When
temporary cameras or instrumentation are needed, prefer one restored code call
that creates, renders/writes evidence, and restores the Blender document; disclose
external side effects.

Use render calls with `destroy_after_preview=false` and keep Desktop input
disabled during evaluation. Bind observations to the loaded Evaluator scene.
If its current revision changes from that baseline, report the mismatch before
scoring. Use restored inspection calls and retained render
outputs; preserve the submitted file and resources.

## Audit Semantics

Audit is an ordered account of actions directly witnessed by Driver. It does
not contain private reasoning, prove semantic truth, or resist a same-principal
adversary. Correlate source and artifact paths with operations, but keep
process evidence separate from artifact quality.
