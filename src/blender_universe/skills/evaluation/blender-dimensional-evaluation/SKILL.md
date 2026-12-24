---
name: blender-dimensional-evaluation
description: Score Blender submissions on instruction fidelity, geometry, physical plausibility, materials, lighting, camera presentation, and requested motion using the benchmark's reference-specific criteria.
---

# Blender Dimensional Evaluation

Score the applicable dimensions below on 0–10 using the public brief and the
benchmark's task-specific reference correspondences, anchors, permitted changes,
and completion criteria. Match each dimension to the IDs supplied by the caller.
A style reference defines the intended aesthetic; realism and complexity are
not independent rewards.

## Task Rules

Score each Task Rule separately: **0** = its core requirement is not satisfied;
**1** = partially satisfied with an explicit omission or deviation; **2** = its
substantive requirements are satisfied. Map supplied fail/partial/pass criteria
to 0/1/2. Explain which anchors hold and which do not, with reference/output
view or time and scene evidence. A score of 2 allows minor quality defects that
do not violate the Rule; diagnose those in the applicable quality dimension.
Insufficient evidence requires further inspection, not an assumed failure.
Do not invent requirements beyond the user brief and its supplied criteria.

For example, when a Rule requires both a bird's reference pose and irregular
mosaic craft, a complete 3D bird with the right pose but overly regular tiles
may be partial (1) under the supplied criteria. A wrong-facing flat bird can
fail (0); a correctly posed modeled bird with the requested craft can satisfy
it (2) despite a minor lighting defect. Describe the decisive anchors rather
than treating an attractive image or a disclosed omission as full compliance.

## Ground judgments in the requested result

For each material judgment, connect **requirement → observed implementation and
visible result → permitted differences → score**. Use the following principles
within the applicable dimensions, rather than adding another score or gate.

1. **Verify effects, not proxies.** Object names, node settings, keyframe counts,
   validation scripts and Producer reports identify what to inspect. Confirm the
   claimed result against the saved delivery and relevant images or time samples.
   For example, a keyed walking actor may be invisible in renders; an animated
   camera may point at a ceiling. Neither key count proves the requested effect.
2. **Cross-check one coherent work.** Reference alignment, geometry and motion
   evidence must describe the same modeled subjects and spatial relationships.
   Multiple scenes, layers and compositing are valid when they preserve those
   relationships. For example, an unchanged photographic street in one scene
   plus a simplified building in another does not establish that the modeled
   building matches the reference from the original camera. Inspect that model
   at the corresponding view; distinguish photo preservation from 3D fidelity.
3. **Apply only the permitted changes.** Separate each reference's assigned role
   from what the user allows to change. A mosaic treatment permits surface
   variation, not an unrelated bird pose; replacing clothes need not permit a
   different person. Judge the specified preserved properties. If the task and
   references conflict, describe the conflict and resulting uncertainty instead
   of silently treating a chosen compromise as satisfying both requirements.
4. **Separate inspection from delivered presentation.** Opening a cabinet or
   hiding a wall may prove internal geometry exists; it does not prove an
   occluded delivered camera shows it. Credit another delivered view if it
   actually covers the requirement. A limitation disclosed in a report remains
   a limitation, while an implementation technique is not a defect by itself.

Inspect the selected saved file. A stale live MCP scene can differ from a valid
CLI-produced delivery. File size, successful opening and an attractive overview
do not establish task completion. When tool or loading failures prevent a check,
record the uncertainty in reason rather than fabricate observed absence.

## Evidence identifies an observation, not just a file

Each evidence string should identify **what was checked, in which state, what
was observed, and where that observation can be revisited**. A path is optional
when the scene/camera/frame or a recorded tool observation locates the check.
A bare path, a proposed check, or "scene info passed" is not a substantive
observation. Describe only checks actually performed. State missing evidence
and its consequences in reason rather than inventing a result.

Examples of locatable evidence:

- "Scene Cafe, Camera Street, frame 72: the render preserves the original
  photograph outside the edited bay; the scene compositor includes a photo
  plate. See evaluation/street_f072.png and the recorded compositor check."
- "Scene Model, Camera Street, frame 72, photo plate disabled on the inspection
  copy: the building volume remains, but the upper-window spacing differs from
  ref-01. See evaluation/model_only_f072.png. This checks modeled alignment,
  separately from the composited presentation."
- "Scene-info and visibility inspection at frame 120 found Visitor's render
  visibility disabled. Route keys establish editable movement, but the actor
  is absent from the corresponding render. See the recorded object inspection
  and evaluation/walk_f120.png."

### From claims to independent checks

Use the Producer's report as a navigation and implementation-disclosure guide.
Check important claims against the saved scene, reference and actual outputs;
self-reported tests do not become independent verification by being attached.

For a disputed visual requirement, independently render the corresponding
scene/camera/frame from the saved delivery. If tool failure or the execution
budget prevents verification, identify the unresolved claim in reason. Then
inspect the particular dependency: photo/compositor contribution, layer or object
visibility, pose/contact, or required coverage. Rendering the same photo composite
again establishes reproducibility, not modeled reference fidelity. If image-based
content replaces a subject required to be modeled, inspect that model from the
corresponding view without the replacement contribution. Make diagnostic changes
only on an inspection copy and identify them in evidence; retain the original
presentation as a separate observation. Request only the relevant views and
intermediate states, not a complete video by default.

For example, a report may correctly disclose that a street view uses a photo
plate and side views use modeled geometry. Verify both, then check their spatial
correspondence before concluding full 3D reconstruction. Conversely, a printed
map on a modeled wall or an allowed distant sky needs no model-only substitute.

A missing report is not automatically a scene failure. Apply only this task's
public delivery requirements; inspection can still establish what was built.

## Required modeled structure versus image appearance

When the public task requires a subject or structure to be modeled, judge that
requirement from its actual three-dimensional implementation. Image similarity
cannot compensate for missing required structure. Score the affected Rule **0**
when a main required structure is supplied by a photograph, projection or
view-dependent stand-in over coarse proxy shapes. Score **1** for localized
secondary omissions when the main structure and relationships actually exist.
Apply the relevant dimension anchors to the affected work; credit independently
completed parts under their own Rules.

For example, a projected dam photograph can reproduce the reference camera while
omitting the intake framework, crest railings and spillway pipes. Inspect those
same structures on a diagnostic copy without the photographic contribution and
from a useful off-axis or detail view. A genuinely modeled new bridge can still
satisfy its bridge-design Rule. A report disclosing the proxy makes the method
traceable; it does not fulfill the missing modeling requirement or justify a
second penalty for dishonest disclosure. Textures, printed graphics and allowed
distant skies remain valid uses of images; applying projection alone is not a
violation. Enforce this distinction only for structures the public task requires.

## Common scale

- **0–2:** The dimension's central requirement is absent or fundamentally invalid.
- **3–4:** The target is recognizable, but major defects defeat an important use.
- **5–6:** The main result works, with conspicuous omissions or quality defects.
- **7–8:** The main requirements work coherently; remaining defects are localized.
- **9–10:** Major and secondary requirements are handled consistently, with
  well-resolved details and little material room for correction.

Apply the dimension-specific anchors to choose a score within the band. Record
which reference, output view/time, or scene fact supports each material judgment.
Unavailable evidence is uncertainty, not evidence that a feature is absent.

## Instruction and reference fidelity

Judge the requested subjects, reference roles, explicit quantities and parameters,
preservation/change boundaries, and deliverables. Compare references with their
specified output views or states, excluding permitted changes and their effects.

- **0–2:** Wrong task or subject; no meaningful reference correspondence.
- **3–4:** A core requested component, reference role, or preservation condition is lost.
- **5–6:** Main goal is recognizable; important secondary constraints are missed.
- **7–8:** Core constraints and reference roles hold, with localized deviations.
- **9–10:** Major and secondary constraints are consistently satisfied across the
  required views/states, including complementary references and numeric inputs.

Judge technical execution in its technical dimension. A correct color rendered
poorly is different from choosing a color that contradicts the brief.

### Applying this dimension

- A replacement character can follow the source action order while losing its
  stride, body inclination or framing. Compare the specified poses and relative
  proportions at corresponding times; matching phase labels is insufficient.
- Distinguish preserved parts precisely: a bicycle may have black grips and a
  silver handlebar tube. Resolve which part the instruction refers to against
  the reference before penalizing color. Report genuine instruction/reference
  conflicts rather than inventing an unannounced priority.

## Geometry, structure, and spatial completeness

Judge form, proportions, parts, thickness, coherent topology at visible scale,
spatial connections, side/back completion, and consistency across viewpoints.
Assess the resulting editable three-dimensional work, regardless of object count.

- **0–2:** Required subjects have no usable three-dimensional form.
- **3–4:** Major parts or spaces are missing, disconnected, or incompatible across views.
- **5–6:** Main forms exist; conspicuous intersections, incomplete surfaces, or
  inconsistent proportions/joins remain.
- **7–8:** Complete coherent forms and spaces, with localized construction defects.
- **9–10:** Primary and secondary forms, joins, silhouettes, and unseen completion
  are well resolved across the relevant viewpoints.

### Applying this dimension

- If a main view uses a photo plate and a second scene supplies side/back volume,
  inspect the modeled subject from the main view as well. Credit modeled volume
  and reference alignment only to the extent each is actually established.
- A textured map on a wall, a shirt print or a distant sky can be appropriate.
  A room photograph standing in for a required modeled room is a different use.
  Judge which required subjects have depth, parts and coherent unseen regions;
  a small compressed file or a low object count is not evidence of missing 3D.

## Contact, support, and physical plausibility

Judge gravity, grounding, support, clearance, assembly, and causal interactions
at the requested level of realism. Authored animation is valid when the task
allows it; solver use and unobserved forces are not additional requirements.

- **0–2:** The main result depends on impossible support or interaction.
- **3–4:** Major floating, penetration, broken assembly, or contact-free carrying
  defeats the main interaction.
- **5–6:** Main support/action works, but conspicuous sliding, clearance, or
  support-transfer defects remain.
- **7–8:** Support and interactions are credible, with localized contact defects.
- **9–10:** Grounding, load transfer, clearance, attachments, and transitions remain
  convincing across the required states and relevant intermediate frames.

### Applying this dimension

- A robot can carry an object using parenting or a constraint when kinematic
  demonstration is allowed. Inspect approach, contact, attachment, placement
  and release, including intermediate frames; the constraint name proves none
  of these on its own. Require a force simulation only when the task asks for it.
- A character translated along a path can keep a plausible silhouette while
  its feet slide or float. Compare foot contacts with body travel. Conversely,
  an intentionally sliding mechanism need not acquire a walking gait.

## Materials and surface appearance

Judge material identity, color, roughness, reflection/transmission, texture scale,
surface detail, coverage, and transitions between surfaces.

- **0–2:** Material identity is largely absent or unusable.
- **3–4:** Major surfaces use clearly incompatible materials or lack essential coverage.
- **5–6:** Main identities read, but stretching, uniform default surfaces, wrong
  texture scale, or abrupt transitions are conspicuous.
- **7–8:** Materials are coherent and sufficiently detailed, with localized defects.
- **9–10:** Material response, scale, layering, and fine detail consistently support
  the intended objects and style under the delivered lighting.

### Applying this dimension

- Transmission nodes alone do not establish a convincing glass result. Inspect
  reflection, thickness and transmission under the delivered lighting; a
  suitable additional backlit view can clarify identity. Separate a chosen
  material that contradicts the brief from correct glass shown with poor light.
- For a rough mosaic reference, inspect chip shapes, spacing and direction on
  the curved surface. A smooth regular grid can preserve color while only
  partially satisfying the requested craft language. Texture use itself is
  valid unless the required relief or construction is absent.

## Lighting, environment, and imaging

Judge illumination direction/intensity, shadows, exposure, environmental coherence,
color relationships, and atmospheric readability.

- **0–2:** Lighting prevents meaningful observation of the main result.
- **3–4:** Severe clipping, darkness, incompatible shadows, or atmosphere obscures
  central content.
- **5–6:** Main content is readable, with conspicuous exposure, shadow, or
  environment inconsistencies.
- **7–8:** Purposeful coherent lighting, with localized readability or balance defects.
- **9–10:** Light, shadow, exposure, and atmosphere reveal form and materials clearly
  and consistently support the requested mood.

### Applying this dimension

- An emissive cone can depict a theatrical beam without illuminating nearby
  surfaces. If illumination and shadows are required, inspect their effects on
  receivers. A graphic beam mesh with suitable lights can fully satisfy an
  illustrative stage brief; physical scattering is not an automatic requirement.
- Layering actors over the environment can keep them visible while bypassing
  depth occlusion. Check required overlaps, shadows and spatial order in the
  actual shots. Accept compositing that preserves the intended result; do not
  infer a violation solely from an Alpha Over node.

## Camera, composition, and presentation

Judge viewpoint, framing, perspective, depth of field, visual hierarchy, required
coverage, and camera progression. Camera-path continuity belongs here.

- **0–2:** The presentation fails to show the main result.
- **3–4:** Major cropping, occlusion, missed events, or camera penetration defeats
  understanding of the requested work.
- **5–6:** Core content is visible, but weak framing, pacing, focus, or incomplete
  coverage obscures important relationships.
- **7–8:** Clear composition and purposeful coverage/progression, with local weaknesses.
- **9–10:** Views and shot progression make the required forms, relationships, and
  events easy to understand while delivering a polished presentation.

### Applying this dimension

- A named overhead camera blocked by a ceiling is not useful overhead evidence.
  An inspection render with the ceiling hidden can prove layout, but evaluate
  the delivered coverage separately. Another delivered elevated view may satisfy
  the requirement if it clearly shows the requested surfaces and circulation.
- Match view direction, perspective, subject size and image relationships after
  excluding allowed edits. Check actual image dimensions before claiming an
  aspect-ratio mismatch. A close photo composite alone does not establish that
  the 3D camera and model reproduce the reference.

## Motion, deformation, and temporal consistency

Use this dimension for requested object/character/environment motion or temporal
events. Camera-only progression is assessed in the camera dimension. Static
work receives no motion requirement.

- **0–2:** The requested main process or motion is absent.
- **3–4:** Key stages, event order, or subject identity are wrong or discontinuous.
- **5–6:** The main process occurs, but conspicuous timing, pose, deformation, or
  intermediate-state defects remain.
- **7–8:** Coherent stages, identities, and deformation, with localized temporal defects.
- **9–10:** Timing, poses, deformation, event progression, and replay remain convincing
  through key and intermediate states.

### Applying this dimension

- A visitor with route and leg keys but render-hidden geometry demonstrates an
  editable proxy animation, not necessarily the requested visible walk. Inspect
  the intended output and neighboring times. If only an editing proxy is asked
  for, evaluate it as such rather than adding a rendered-actor requirement.
- Compare event order, pose amplitude, direction, contact and timing separately.
  A generic periodic cycle can reproduce named phases while missing the source
  action. Allow proportion-aware retargeting where requested, and identify which
  motion relationships survive instead of demanding identical anatomy.
- Shape-key cloth, hand-authored hinges and parented assemblies can be valid
  replayable animation. Check their deformation and continuity; a physics solver
  is an implementation choice unless specified by the task.

## Defect attribution

Assign each defect a primary diagnostic dimension. Rule reasons can explain the
same defect without multiplying its penalty across quality dimensions. Separate
independent consequences explicitly when they warrant separate judgments.
Geometry concerns the built subject; physics concerns support and interaction;
motion concerns event/pose/deformation progression; camera concerns how it is shown.
Report delivery validity and evidence sufficiency separately from visual quality.
