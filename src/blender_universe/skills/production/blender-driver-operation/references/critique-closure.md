# Critique Closure

Use this optional Driver project-policy profile for production artifacts after
the first complete result. Its fixed three-view minimum is a validated local
closure protocol, not a universal Blender evidence count. Risk-derived workflow
gates may require different or additional views. This profile preserves what
the Producer saw and forces critique to restart after a correction; it does not
turn self-review into an independent quality score.

## Keep A Defect Ledger

Write `work/critique.json` with schema `blender-universe-critique/v1`. Start
from [critique-ledger.example.json](critique-ledger.example.json) and keep it
compact and observable:

- `scene_revision` and `round` identify the candidate being reviewed.
- `observations` preserve public `render` artifacts across rounds. Use a unique
  observation ID for every render; do not overwrite the first complete or
  defect-discovery evidence.
- `exit_view_ids` select at least the final camera and two diagnostic views.
  Every exit view must be valid and rendered in the final round at the final
  scene revision.
- `requirements` translate the prompt into visible pass/fail checks. A pass
  names an exit view and a concrete pixel observation. Set `localized: true`
  and provide a normalized `[x1, y1, x2, y2]` region when localization matters.
- `defects` retain severity, discovery evidence, status, correction revision,
  and verification view. Closing a defect requires a later review round.
- `exit_decision` is `ready` only when every requirement passes and no critical
  or major defect remains open or deferred.

An invalid view is a major defect, not a review round. Repair and rerender it,
then inspect the newly visible subject for additional defects. Closing the view
defect does not close defects that the occlusion previously concealed.

## Restart After Every Correction

1. Render the full required view set through the public `render` tool.
2. Re-evaluate every prompt requirement from those pixels.
3. Re-run critique from silhouette/primary form through construction, material,
   and presentation. Carry unresolved defects forward and add newly visible
   ones.
4. Correct the highest-severity, largest-scale open defect.
5. Increment the review round and rerender every exit view at the new scene
   revision, including views not directly targeted by the correction.
6. Close only the defect supported by before/after evidence, then restart at
   step 2. A correction count is never an exit condition.

If time or token budget expires with an open critical/major defect or an
unverified requirement, preserve the candidate and report `incomplete`. Do not
convert a budget stop into `ready`.

Before finalization, resolve this skill's actual directory through skill
discovery. Set `skill_dir` to that directory and `environment_id` to the
production Environment recorded in Audit, then run from the Run Workspace:

```bash
python "$skill_dir/scripts/validate_critique.py" \
  work/critique.json --audit trace/audit.jsonl \
  --environment-id "$environment_id" \
  --requirement subject-form --requirement material-readability
```

The validator checks structure, revision freshness, round transitions, a full
render set at one scene revision in every round, public-render provenance, and
current artifact path/byte size inside the Workspace. Audit matching and
revision checks are scoped to the selected production Environment. Passing means the closure
protocol was followed, not that the artifact deserves a particular score.

The Controller defines the canonical requirement IDs before production and reruns
the command with that exact set. The Producer may run the same command as a
precheck but cannot define the authoritative set: exact ID equality prevents it
from omitting a difficult requirement. Exit views must also resolve to distinct
audited render operations and artifacts. A single camera object may move between
renders; the Critic, not camera names, verifies that views expose different risks.

## Independent Critic

For every production closure, the Controller must run a pre-submission
Critic turn. Give a separate agent only the literal acceptance requirements,
current public render images, and role-neutral Audit facts. Do not provide the
Producer's summary, self-score, intended fix, or private reasoning. The Critic
proposes defects but does not mutate Blender. Any critical/major finding returns
control to the Producer and starts another ledger round. The Controller should not
record submission until both the validator and Critic accept the candidate.

This is a portable orchestration policy, not a hard-coded Driver acceptance
rule: the generic Driver cannot know a task's visual requirements. It needs no
new Driver role or endpoint. The Critic consumes artifacts; the Workflow decides
whether to resume the Producer, submit, evaluate, or stop the service.
