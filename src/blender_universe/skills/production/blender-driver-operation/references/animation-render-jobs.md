# Animation Render Jobs

Use the Environment-owned asynchronous job for a complete retained frame
sequence. Do not wrap a long animation render or frame loop inside one code
request.

## Start And Poll

Start only after the last intended scene mutation. One Environment has at most
one active job. Record the returned fixed sequence contract: frozen scene
revision, camera, inclusive integer frame range, PNG format, Driver-owned
`output/animation/<job-id>/` location, and expected inventory. The current API
has no frame-step, output-format, or output-path start parameter. While active,
Driver excludes conflicting mutation.

Poll no faster than once per second and preferably at an interval based on
observed frame time and meaningful progress; do not start duplicate jobs.
Terminal states are `completed`, `failed`, and `cancelled`. Cancellation occurs
at frame boundaries and can retain a valid partial prefix.

## Completion Evidence

Only `completed` plus a terminal manifest/inventory covering the
expected range proves complete Driver sequence delivery. Failed or cancelled
jobs may provide diagnostic frames but must be labeled partial. Verify exact
frame count/order/resolution/byte counts and decode derived media.

Extract contact sheets and named event cells from the completed source sequence,
not a second live timeline evaluation. Bind every cell to its exact frame.
Derived video may intentionally change resolution or cadence, but its decoded
frame count, duration and sampling map must be declared.

If any later scene mutation advances revision, regenerate authoritative
sequence evidence. Filesystem-only post-processing that does not mutate Blender
may proceed.

## Temporal Side Effects

The job evaluates frames and can populate or modify runtime/external caches even
though ordinary scene mutation is locked. Revision checks do not detect every
external cache change. Evaluation jobs are appropriate only for baked/immutable
caches or an explicitly disclosed disposable copy. Preserve original cache
identity and sampling order when replay is part of the claim.
