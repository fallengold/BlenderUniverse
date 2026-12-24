# Workspace, Relative Resources, And Artifacts

## Directory Convention

```text
input/   orchestrator-staged task inputs
work/    intermediate source, scripts, caches, previews and reports
output/  declared deliverables and conventional Score location
trace/   Driver connection, Audit, source copies, observations and logs
```

These are cooperative ownership conventions, not same-principal write ACLs.
Arbitrary Blender Python can modify Workspace files. A Score may be any valid
Workspace regular file consumed by the external evaluation Workflow; `output/score.json` is a
skill convention, not an API path restriction.

File-backed code paths are Workspace-relative regular UTF-8 files. Driver
copies admitted source into trace and retains its byte count, but that is not an
adversarial immutable store. Record deliverable path, bytes,
representation, dependencies, and generating scene revision separately.

## Safe Blender Relative Resources

`WORKSPACE_ROOT` is the fixed Run Workspace. Use `workspace_path("work/...")`,
`workspace_path("input/...")`, and `workspace_path("output/...")` for
operational inputs, intermediate files, Append sources, and explicit Save As
targets. The helper returns an absolute `Path` and rejects Workspace escape.

Blender `//` is relative to the Current Document, not to `WORKSPACE_ROOT` or
the process working directory. Use it only for an external dependency intended
to move with an already-saved retained document. For example, after saving the
authoritative document as `output/scene.blend`, `//cache/liquid` means
`output/cache/liquid`. Never use `//work/...` to locate a transient package: a
restored call may make the Current Document `/dev/shm/.../execute-N.blend`, and
the same string would resolve inside checkpoint storage.

Under ADR 0020, document transactions mirror safe top-level roots already owned
by Blender Main into private checkpoint scope without rewriting RNA paths. The
mirror cannot discover `//` strings constructed only inside user Python.

For an invalid relative path already present at call admission, checkpoint
preflight fails before user code. If the current execution introduces an
invalid path, post-exec validation runs after code and returns a rolled-back
Blender Main; Workspace/cache/process/network side effects may already exist.
Invalid cases include parent/current/absolute-style/empty interior segments,
reserved/private roots, checkpoint-internal resolution, conflicting sources for
one root, or private-state collisions. Do not revive the obsolete rule that
every `//` path must be packed or made absolute.

The mirror does not copy, pack, hash, freeze, or roll back resource contents.
External files can change during code or frame evaluation. Inventory exact
paths and byte counts when dependency identity is a claim.

Implicit Point Cache uses the filename-scoped sibling
`blendcache_<blend-stem>` and is not established by `bpy.utils.blend_paths()` or
an empty `PointCache.filepath`. Preserve document filename and sibling identity;
other cache backends follow their own documented path rules.

## Delivery Identity

Keep saved `.blend`, export, fresh-import result, target-runtime result, render
sequence, and Score as separate artifacts. The Controller saves the MCP
Producer scene to `output/submission.blend` and selects a saved submission for
evaluation. CLI Producers save their delivery explicitly. MCP Evaluation loads
the selected file in a fresh Blender process. `trace/submission.json` records
the Producer scene; `trace/evaluation-scene.json` records the loaded Evaluator
scene. Inspect claimed outputs to establish current, useful content.
