# Simulation Evaluation

Use this reference for Rigid Body, Cloth, Soft Body, Mantaflow, Dynamic Paint,
particles/Boids, force fields, Ocean/Wave, Geometry Nodes state, or a composed
destruction effect. Select axes from the task instead of scoring this whole file.

## Orthogonal Axes

| Axis | Question | Evidence |
| --- | --- | --- |
| Backend and ownership | Is the claimed solver/model present, initialized, and owned by the correct object/world? | modifiers, settings pointers, participant graph, owner status |
| Model semantics | Do topology, scale, parameters, equations, forces, and boundary conditions represent the declared behavior? | source geometry, settings, units, controls, analytic or qualitative reference |
| Temporal response | Does state evolve continuously through all required events? | ordered event frames, neighboring frames, trajectories, evaluated geometry/grids |
| Interaction | Do collision, constraints, brushes, fields, flows, effectors, or data transfers actually affect the consumer? | narrow-phase measurements, field-on/off comparison, dependency graph |
| Stability and physical quality | Are values finite, contacts controlled, and intended invariants or settling behavior plausible? | penetration, energy/velocity, strain, volume/population trends, residual motion |
| Cache and replay | Is authoritative state complete, current, portable as claimed, and reproducible under required access order? | owner flags, sidecars, fresh clone, monotonic/random frame comparison |
| Representation | Does material, volume, particle, foam, line, or mesh presentation reveal the simulated state accurately? | diagnostic and final renders, passes, bounds, silhouette, temporal readability |
| Claim integrity | Does the delivery distinguish solver truth, procedural approximation, co-presence, and unsupported coupling? | report language matched to inspected dependencies and evidence |

Do not double-count one root defect across every axis. For example, an absent
Fluid Domain invalidates backend truth and may block the task, but it should not
also become five unrelated aesthetic penalties.

## Domain Evidence

| Domain | High-value facts | Common false proof |
| --- | --- | --- |
| Rigid Body | body/constraint graph, pivots, axes, limits, transforms, velocities, contact and replay | object names, final resting pose, broad bounds overlap |
| Cloth | source topology, pins/sewing/pressure, strain, volume, collision, self-intersection, recovery | one attractive draped frame |
| Soft Body | centered deformation, spring topology, Goal weights, collision, recovery | rigid translation or modifier presence |
| Liquid | Domain/Flow/Effector compatibility, data/mesh/particles caches, surface volume/components, obstacle penetration | `FINISHED`, nonempty mesh, one splash frame |
| Gas/fire | Domain/Flow compatibility, density/fuel/flame/heat grids, adaptive/noise stages, bounds and obstacle response | an emissive volume or rendered Domain box |
| Dynamic Paint | Canvas/Brush roles, surface mode, generated attribute/images, pre-contact baseline, spatial locality, contact timing, propagation/decay | material color change, attribute existence, cache growth, or a uniform saturated field disconnected from Canvas output |
| Particles/Boids | population lifecycle, rule order, trajectories, collisions, targets/fields, seed | densest frame or an emitter inventory |
| Hair Curves | modern Curves data, surface/UV ownership, root distance/direction, guide dependency, shape distributions, taper pixels, motion backend | curve count, guide names, stored length attributes, or one silhouette |
| Force Fields | consumer compatibility, weights, field shape/axis/falloff, on/off response | field object presence |
| Ocean/Wave | spectrum/deformer parameters, temporal continuity, tiling, foam attribute consumption | calling the result collision-aware fluid |
| Geometry Nodes | state variables, Delta Time, update equations, IDs, invariants, FPS and random-access replay | node count, zone presence, visual motion alone |
| Destruction composition | initial continuity, fracture source, release cause, fragment interiors, rigid/debris/gas dependencies | Explode modifier called a fracture solver |

For populations, backend validity, boundedness, and activity are separate
facts. Once the cohort is fully born, normalize stable-ID net displacement,
path length, centroid travel, and occupied extent to a task-relevant
characteristic length and intended event region. A real Boid population that
only jitters in a small cluster receives backend credit but not full emergent-
behavior credit.

For Hair Curves, separate modern-data validity, attachment, grooming quality,
and motion. Check roots against the evaluated surface with both distance and
outgoing-normal direction, then use close root renders to catch visually abrupt
junctions. A control-point penetration sample does not prove continuous segment
clearance or self-collision. Confirm whether retained guides are consumed by a
live dependency or merely correspond to already-baked children.

Measure actual delivered spline or polyline length instead of trusting a
construction-time `length` attribute. Use distributions of path/chord, turning,
lateral offset, guide-group spread, density, and radius taper to support the
visual judgment; none is an aesthetic score by itself. Review close, silhouette,
root, and changed views because a complete silhouette can still hide weak group
shape, abrupt junctions, crossings, and taper that does not read in final pixels.
For authored motion, inspect group/region phase diversity and secondary response
as well as random replay. Measure root drift in world space only for a stationary
owner; otherwise measure attachment relative to the evaluated surface. A shared
transform or displacement field is valid authored animation, but it does not
inherit population-response, simulation, inertia, collision, or settling credit.

## Sampling

Start with the task's required output, then choose frames from events: initial,
first motion, first interaction, maximum response, recovery or transition, and
final hold. Add adjacent frames around discontinuities. Preserve requested order
for replay checks; monotonic sampling can accidentally populate an unbaked cache
and hide random-access failure.

Treat every `frame_set()` as intrusive observation. Sample the Live Submission
inside an evaluation document transaction over an immutable or already-baked external
cache, or sample a retained artifact in a disposable
Blender process and filesystem copy. Returning to the original frame does not
roll back runtime caches, and document rollback does not delete external cache
files written during evaluation.

For generated simulation fields, compare distributions as well as names. A
Dynamic Paint attribute or image needs a neutral pre-contact baseline, localized
Brush-correlated support, and nontrivial temporal change appropriate to its
surface meaning. Uniform all-zero or all-one output across the Canvas is a
decisive negative fact unless that constant state is itself the requested and
causally demonstrated result.

Apply the same locality test to Ocean foam and similar representation fields.
Trace the field to the active material output, then measure percentiles, spatial
bins, temporal change, and relation to the intended surface feature. A zero-field
render proves that the field has pixel influence; a constant-mean render tests
whether spatial variation contributes meaningfully. Broad influence from a
nearly constant field amplified by a narrow ramp is not localized foam.

For repeated procedural surfaces, compare evaluated coordinates, height, and
attributes at exact tile offsets over more than one frame. No finite edge or
hard seam does not rule out obvious periodicity. Score the measured repetition
against camera coverage, characteristic wavelength, and final-pixel visibility.

Normalize measurements to scene scale or an explicit characteristic length.
Report units, coordinate basis, selected elements, frame, and uncertainty. Use
conservation or analytic comparisons only when the declared model supports them.
Measurement support must cover the complete claimed event region or report
excluded and overflow samples. A histogram whose final bin absorbs or omits all
farther values cannot establish a peak location at that boundary.

Treat collision configuration and collision response as separate facts. A
collider is exercised only when a signed or narrow-phase distance enters its
declared envelope and consumer motion or deformation responds. Persistent
positive clearance is decisive negative evidence for a required contact event,
even when the Collision modifier and cache are valid.

For Rigid Body destruction, inspect release Action paths separately from
evaluated transforms. Keyed `rigid_body.kinematic` with unkeyed location and
rotation can still produce real Bullet motion after release, but a frame-authored
release wave is not contact causality. Sample every event frame when practical,
record first/last passive-body penetration and affected-body count, and compare
against the collider's complete closed thickness. Crossing both faces while the
body remains over the collider footprint, or a continuous path through the
slab, is direct tunneling evidence; a body that exits around an edge and later
falls below the slab plane is different. Finite transforms and exact replay make
a demonstrated failure reproducible; they do not make it physically acceptable.

When settling matters, report both a population statistic such as the
late-to-peak mean-speed ratio and the count or maximum speed of residual movers.
A low mean can hide one unstable fragment. Treat a Scene-Time-only debris or
release graph as synchronized unless an inspected impactor, contact, constraint,
or support state drives it.

Keep visible-subject evidence separate from controls. A matched hidden control
can establish causality or demonstrate that collision infrastructure works, but
it cannot prove that the public population made contact. Around a claimed
particle collision, look for approach, a local clearance minimum inside the
declared envelope, and a subsequent direction or velocity response; state the
uncertainty imposed by integer-frame sampling.

Inspect diagnostics for temporal leakage. Static full-history trajectories
visible from the first animation frame reveal future state and can dominate
weak live motion. Give their mechanical evidence appropriate credit, but score
temporal storytelling and representation from the actual particles unless the
trails grow only through the current frame or are confined to a labeled
diagnostic output.

For Cloth Pressure, do not infer inflation from global bounding-box thickness
alone because whole-shell curvature can dominate it. Measure consistently
oriented volume where the shell is closed, or corresponding interior panel-gap
distributions for sewn opposed panels. Prefer a Pressure-on versus Pressure-off
control when material support is required; without one, bound attribution and
score ambiguous local expansion conservatively.

## Claim Boundaries

- Mantaflow is artistic fluid simulation, not engineering CFD.
- Cloth Pressure does not independently simulate its filling.
- Dynamic Paint waves and Wave modifiers are not volumetric liquid.
- Ocean is a spectral surface model, not arbitrary body-fluid interaction.
- Procedural volume appearance is not Mantaflow Gas.
- Co-presence is not coupling. Require a real dependency and observable response.
- Explode or pre-fracture plus Rigid Body is a destruction composition, not
  continuous fracture mechanics.

Apply a blocker only when the public task requires the invalid claim. Otherwise
score the valid demonstrated capability under its truthful class.
