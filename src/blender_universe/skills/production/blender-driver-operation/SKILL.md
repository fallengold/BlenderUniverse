---
name: blender-driver-operation
description: Operate Blender through the Pipeline Provider with correct code recovery, namespace, Workspace, relative-resource, XTEST Desktop, revision, observation, animation-render-job, and Audit semantics. Use when a managed Blender service and its tools are supplied; this skill does not define Blender craft quality, solver truth, or evaluation scores.
---

# Blender Driver Operation

This is the execution adapter for the supplied Blender service. Discover the
live contract and use the Controller-assigned service and Blender Runtime for
the current stage. For CLI-only execution, use `$blender-cli-operation`.
Never launch a second Blender, Driver, or legacy MCP writer inside the active
Environment.

## Route Capabilities

| Need | Capability |
| --- | --- |
| Deterministic scene construction or bounded custom facts | `execute_blender_code` |
| General scene/object inventory | `get_scene_info` |
| Camera truth bound to revision/frame | `render` |
| Camera-space surface/raycast question | `probe` |
| Blender application-state image | `capture_screenshot` |
| Complete Driver-owned frame sequence | `render_animation` |
| UI state or actual mouse/keyboard gesture | Desktop tools after capabilities and a current screenshot |

Prefer an existing public observation when it answers the claim. API admission
does not make every operation evaluation-safe.

## Load Conditional Detail

- Read [code-execution-and-recovery.md](references/code-execution-and-recovery.md)
  before code, named namespaces, rollback recovery, or file-backed execution.
- Read [workspace-and-artifacts.md](references/workspace-and-artifacts.md) before
  saving source, `.blend`, dependencies, exports, caches, or evidence.
- Read [input-patterns.md](references/input-patterns.md),
  [operation-atoms.md](references/operation-atoms.md), and
  [recovery-and-revert.md](references/recovery-and-revert.md) before Desktop
  input or after rejected/partial/unknown delivery.
- Read [observation-freshness.md](references/observation-freshness.md) before
  final pixels, probes, custom inspection, or revision-sensitive evidence.
- Read [animation-render-jobs.md](references/animation-render-jobs.md) before a
  retained sequence, polling, cancellation, or temporal evidence.
- Read [critique-closure.md](references/critique-closure.md) only when the
  orchestrator selects the Driver revision/Audit-bound production-closure
  profile; its validator proves protocol provenance, not artistic quality.

## Execution Boundaries

- The service is role-neutral. Workflow prompts and configured MCP exposure,
  not Driver credentials, shape Producer, Critique, and Evaluation behavior.
- `restore_after_execution=false` retains successful code changes. `true`
  restores the document after successful execution; restored calls cannot use
  a namespace. Omit it to use the Workflow stage default.
- Document recovery does not cover Workspace, cache, module, process, network,
  native-crash, OOM, or hang side effects.
- Desktop uses managed Xvfb with XTEST only. Always observe the current frame
  before coordinate input and treat partial delivery as real state.
- The Controller owns submission, evaluation ordering, and service stop. These
  are not Blender tools.
- Audit and trace artifacts provide operational facts through paths, byte
  counts, revisions, and IDs; the service maintains no content digest.

This skill governs reliable operation and failure interpretation. Load
the task contract (`$tool-contract-workspace`) for domain decisions and
`$blender-evaluation` for frozen-submission judgment.
