---
name: blender-evaluation
description: Evaluate Blender artifacts or observable execution under a supplied benchmark Rubric using fresh visual and structural evidence. Use for Blender assets, scenes, materials, rigs, simulations, animation, renders, or process evidence. The Rubric owns scoring policy; this skill owns observation and evidence quality.
---

# Blender Evaluation

Treat the supplied Rubric as the sole source for dimensions, score semantics,
weights, aggregation, thresholds, and acceptance policy. This skill supplies
reusable observation methods. Scripts report facts and never decide a score.

## Evaluate

1. Read the task, Task Rules, Rubric, declared deliverables, and required output
   contract. Use exactly the evaluation dimensions and decision policy supplied
   by the Rubric; do not invent defaults for omitted policy.
2. Follow the caller's declared `live_submission` or `retained_artifact` observation
   mode. Choose a mode when the caller leaves it unspecified. The Pipeline Artifact
   Evaluation uses `retained_artifact`: inspect its selected file, including when
   the Controller has loaded it into a fresh MCP environment. Bind live checks to
   the submitted revision in that environment and retained checks to their input.
3. Inspect the intended final output first. Choose further observations from
   likely failure modes, not a fixed camera list. Add views or structural probes
   when one camera cannot establish form, joins, occlusion, UV retention,
   deformation, contact, or temporal behavior.
4. Load specialized guidance only when the task exercises it. For physical or
   stateful work, read
   [simulation-evaluation.md](references/simulation-evaluation.md). For volume,
   optical, compositor, NPR, or VFX claims, read
   [render-effects-evaluation.md](references/render-effects-evaluation.md). For
   armatures, deformation, retargeting, contact, or authored motion, read
   [animation-rigging-evaluation.md](references/animation-rigging-evaluation.md).
5. Gather scene facts and frame samples appropriate to the claims. Read
   [mechanical-checks.md](references/mechanical-checks.md) before running the
   bundled inspector or writing a bounded check. Treat every result as evidence
   with provenance and limitations, never as a grade.
6. Stop gathering evidence once every applicable Rubric dimension and Task Rule
   has decisive fresh evidence or an explicit uncertainty. Additional evidence
   must address an unresolved material risk rather than increase coverage for
   its own sake. Form the required judgment before exploring optional questions;
   retain unresolved non-blocking questions as limitations.
7. Score only under the supplied Rubric. Attribute each defect to the narrowest
   applicable dimension; do not count the same defect again merely because it
   has downstream effects. Distinguish independent defects that share a cause.
8. Produce the required evidence-grounded assessment using
   [evaluation-workflow.md](references/evaluation-workflow.md). Separate artifact
   quality from process quality and respect the output contract supplied by the
   caller.

## Integrity Rules

- Inspect actual pixels and evaluated scene state; filenames, datablock names,
  node counts, and successful tool calls are not proof of quality.
- Do not reward complexity, action count, polygon count, or node count by
  themselves. Judge whether they improve the requested outcome.
- Accept alternate valid construction methods. Check observable invariants and
  task requirements instead of matching a reference topology or operator list.
- Never infer private reasoning. Process scoring may use only retained actions,
  audit events, evidence, and declared decisions available to the Evaluation
  Agent.
- Preserve submitted content. Temporary views, frame changes, and
  instrumentation must be audited and must not become part of the submission.
- Use only observation paths whose rollback behavior is understood. Desktop
  actions and destructive preview renders can contaminate the submitted
  revision. An ordinary render may restore selected camera and output settings
  without restoring every handler, simulation, or external cache side effect.
- State uncertainty when evidence is missing, expensive, ambiguous, or sampled.
  Missing proof can lower confidence or affect a Rubric judgment; it does not
  license invented facts.

## Evolve The Skill

After evaluation, distinguish a submission failure from an evaluation-system
failure. Change this skill only when a lesson is reusable across plausible
tasks. Keep task-specific prompts, expected object names, dimensions,
coordinates, answers, and all scoring policy in benchmark records and Rubrics,
not here.

Promote a new observation rule, reference, or script only when it has a clear
evidence source, states its applicability and limitations, and survives a later
task without receiving that task's answer.

## Boundaries

This skill does not add an MCP tool, lifecycle state, score endpoint, benchmark
policy, or fixed Rubric to Blender Driver. The Workflow controls lifecycle;
the Evaluation Agent forms judgments under the Benchmark Rubric.

The bundled inspector reports general facts, not semantic-bone, foot-sliding,
joint-axis, narrow-phase contact, active material wiring, or fresh-import
judgments. Add bounded scene-specific facts when required and state that they
are new evidence rather than existing inspector coverage.
