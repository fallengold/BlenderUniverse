# Render Effects Evaluation

Use this reference when the task materially claims volume appearance, optical
effects, compositing, NPR, render passes, or live-action integration. Similar
pixels may come from different stages, so inspect both final pixels and causal
graph.

## Orthogonal Axes

| Axis | Question | Evidence |
| --- | --- | --- |
| Representation choice | Does the selected 3D, camera, render, or image-space method satisfy the actual task? | declared backend, scene/node/pass facts, effect-off comparison |
| Effect quality | Is the phenomenon visually convincing at required scale and resolution? | final pixels, full-resolution crops, alternate background/light |
| Causal integration | Does the effect respond to the intended geometry, depth, vectors, masks, lights, or tracked motion? | diagnostic passes, node links, matte/vector/depth inspection |
| Temporal stability | Is the effect continuous without flicker, chatter, popping, line gaps, or unstable blur? | playback, event frames, neighboring frames, sequence statistics |
| Composition and restraint | Does the effect improve hierarchy and communication without obscuring the subject or defects? | effect-off/on comparison, exposure and silhouette review |
| Delivery integrity | Are resolution, dynamic range, alpha, passes, color space, frame range, and dependencies complete? | output manifest, EXR/pass inventory, reopen/recompute checks |

## Domain Checks

### Volumes

Inspect volume bounds, clipping, density range, spatial detail, step artifacts,
anisotropy, light penetration, shadowing, noise, and temporal flicker. For
simulated gas, prove evolving grids separately from the volume shader. For
imported OpenVDB, verify grid names, transforms, frame mapping, and retained
files. Volume-off establishes participating-medium influence, not
heterogeneity. When spatial variation is material to the task, compare against
a homogeneous control that preserves the finite owner and edge mask with a
declared representative density. Record any color or coefficient changes in the
control; they confound attribution to density heterogeneity. Even when all
non-target inputs are held constant, treat the comparison as qualitative unless
the representative density has an explicit matching method.

### Camera And Light Transport

For depth of field, locate the focus plane and inspect foreground/background
edge transitions. For motion blur, inspect fast edges, deformation, occlusion
reveals, shutter timing, and held frames. For panoramic/fisheye output, inspect
projection, seams, poles, horizon, and display target. For caustics, distinguish
intentional patterns from fireflies and denoising artifacts. Localize effect-off
pixel changes and inspect them at delivery resolution; a nonzero metric can
establish causal influence while remaining too weak, too broad, or too
destructive to earn quality credit. Include the first and last delivered frames
when motion or camera effects can push the subject or titles out of frame.

### Compositor

Verify that the intended branch reaches the Composite output and uses current
Render Layer passes. Inspect alpha and color-space handling. Judge glare,
defocus, vector blur, lens distortion, depth fog, masks, and grades at the
resolution where their pixel radii matter. Node presence and Viewer output do
not prove delivered output. Compare the final-on control, total bypass, and
source-branch ablations while holding frozen revision, frame, camera, View Layer,
render engine/settings, random state, color management, resolution, and all
non-target node inputs constant. Change only the tested branch; mixed-resolution
or mixed-state comparisons confound compositor causality with kernel scaling or
unrelated scene change.

Distinguish source/graph causality from temporal and delivery completeness. A
valid pass producer, reachable graph, and materially different still can pass
their own gates while a missing required frame range fails the delivery gate.
Report a failed Task Rule directly instead of averaging it into a score vector. A
completed resource
pilot, sampled event stills, or a partial prefix is not a complete authoritative
sequence unless the task declared that exact range and role in advance.

An honest resource-bound cancellation can earn process-integrity credit, but it
does not waive required output. Report observed idle, active, and post-render
process memory separately when available. Do not infer a Blender, renderer,
driver, or Driver root cause from RSS alone without component-level profiling.

### NPR

Inspect line hierarchy, thickness, joins, gaps, intersections, occlusion,
material boundaries, hidden-line policy, camera dependence, and temporal
coherence. Separate toon shading quality from generated line quality so one
does not conceal the other.

Use same-state line-on/line-off pixels to establish causal contribution and a
line-only diagnostic to inspect spatial support. Keep revision, frame, camera,
View Layer, engine/settings, random state, color management, resolution, and
non-line inputs constant. A nonzero localized difference passes only the causal
question; score contrast, hierarchy, restraint, and readability from final
pixels. Inspect line-only subject bounds at the endpoints of every camera
segment. Touching a frame boundary is crop-risk evidence, not a backend failure.
Judge framing intent and whether required subject structure demonstrably
continues out of frame before calling it a crop.

Structural feature-selection facts establish what the line system can request,
not how well every delivered frame reads. Likewise, edge-density or adjacent-
frame statistics only identify frames for review; they cannot prove the absence
of popping, leakage, or unstable joins. Inspect the selected neighboring frames
or playback, and treat declared camera cuts separately from within-shot
continuity.

### Tracking, Keying, And Integration

Inspect feature coverage, outliers, lens model, reprojection error, solve range,
orientation, contact, parallax, and drift. Then judge lighting, shadow, blur,
grain, exposure, black level, and color match. For keying, inspect matte core,
fine edges, despill, transparency, motion blur, and temporal chatter.

Read every coefficient that belongs to the retained distortion model, not only
the coefficients named in the Producer report. Compare that full snapshot with
the camera solve, any undistort/redistort operation, and the delivered compositor
path. A hidden nonzero higher-order term lowers confidence in a claimed zero-
distortion solve even when final pixels happen to bypass lens correction.

Separate registration from physical occupancy. Stable screen-space motion can
pass the tracking gate while weak support contact still makes the CG float. At
several frames, inspect a native-resolution crop around each load-bearing support
and compare its projected footprint with the tight contact core, broader shadow,
floor perspective, and light direction. Object and shadow moving together is not
enough when the response is too broad or faint to establish weight.

For mirrors, distinguish a ray-traced reflection, a composited plate reflection,
and an authored geometric proxy. Alternate methods are valid, but their final
pixels must remain inside the mirror support, follow reflection geometry and
occlusion, meet the reflected floor plausibly, and match plate roughness, tint,
contrast, and edge behavior. A proxy containing support or contact geometry
inconsistent with the mirror plane, reflected floor intersection, visibility,
or framing is evidence of an overlay rather than a convincing reflection.

Use source/final pairs and local crops to judge black level, highlight rolloff,
saturation, edge spread, grain/compression texture, and blur near the insertion.
Global frame means or nonzero source differences establish contribution, not
integration quality. Persistent floating, mirror-overlay behavior, or a hard
clean CG edge against a soft compressed plate can fail the visual-integration
gate despite a valid solve and complete delivery.

## Confidence

A beauty render can establish appeal but not pass correctness, tracking
accuracy, volume-grid existence, or temporal stability. Lower confidence when
the required diagnostic surface is unavailable; do not invent a technical
failure solely from missing evidence unless the task requires that evidence.
