# Animation And Rigging Evaluation

Use this reference when the task materially claims rig usability, deformation,
pose, retargeting, facing, ground contact, authored motion, attachment, loop, or
exported action correctness.

## Select Axes

Choose only exercised axes:

- rig graph: armature/rest bones, controls/helpers, constraints/drivers,
  hierarchy, axes/limits, target compatibility;
- deformation: weights/influences, volume, collapse, twist, clipping, shape-key
  combinations and extreme poses;
- orientation/retarget: clean baseline, semantic mapping, world up/forward/
  side, root travel, baseline-to-animated scale/shear;
- contact/attachment: planted support, floor penetration, complete payload/
  connector transforms, guide/clearance and release;
- authored motion: pose readability, timing, spacing, arcs, transitions,
  impact/settling, loop continuity and final sequence;
- delivery: hierarchy, actions/ranges, root policy, morphs, orientation and
  runtime semantics retained at the claimed representation.

Do not double-charge one axis/import error under several dimensions unless it
independently harms each claimed outcome.

## Baseline Before Diagnosis

Inventory meshes, armatures, controls, empties, helpers/proxies, hidden objects,
materials, parents, modifiers, clean bounds and animated bounds. Identify the
intended subject; largest/selected mesh is not sufficient.

Map semantic bones/parts from hierarchy and geometry with explicit uncertainty.
Determine forward/up/side jointly from pelvis, spine, shoulders, head, hips,
feet and root travel. Do not assume an import convention. Preserve rest/bind
pose and clean mesh before blaming source motion or editing proportions.

## Risk Sampling

Select start, planted contact, airborne, turn, extreme, attachment/release,
landing, loop boundary and settle samples that apply; add adjacent frames around
fast changes. Use complete playback/sequence when timing, causality, flicker or
continuity matters.

Measure or inspect task-relevant root heading, pelvis height, selected rest/pose
bases, foot/hand support points and clearance, left/right ordering, mesh bounds,
deformation, attachment/connector residuals, limits and visible pose/contact.
Record frame, object/bone selection, coordinate basis, unit, method, threshold
provenance and sampling limitation.

Bounds can disprove proximity but overlapping AABBs do not prove contact. Use a
bounded evaluated world-space narrow-phase/closest-distance check for selected
pairs when the claim requires it. Finite samples do not prove continuous time.

## Facts, Causes And Score

Separate confirmed failure, likely causal layer, unresolved uncertainty and
required repair owner. Ground penetration, planted sliding, limb crossover,
roll/twist damage, baseline scale drift and facing/root-travel conflict are
different diagnoses.

Do not use universal centimeter, percentage, degrees-per-frame, influence,
root, FPS or action-layout thresholds. Derive task gates from character/object
scale, sampling rate, target runtime, style and visible consequence.

The generic `inspect_scene.py` currently supplies armature counts plus sampled
object transforms/AABBs, not semantic bone or contact facts. Any additional
collector must report selection, availability, emitted or omitted budget, Blender
version, frames, basis, and limitations, and must not emit a score.
