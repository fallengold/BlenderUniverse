---
name: tool-contract-workspace
description: Use terminal, file, vision, and process tools in a supplied workspace with schema-correct arguments, consistent relative paths, exact returned handles, and verified error recovery. Apply when executing a workspace task or correcting repeated tool-call mistakes.
---

# Tool Contracts and Workspace Paths

Use the currently exposed tool definitions and the supplied runtime instructions
as the execution contract. Tool availability and parameter names may differ
between environments.

## Call Only Declared Parameters

For each tool call, use parameters declared by that tool's schema, with the
required fields, types, and allowed values. Use documented defaults only when
the parameter is optional. Explicitly provide required fields even when their
description mentions a default.

Do not invent parameters or borrow them from another tool. A dispatcher may
ignore unknown fields and still return success; that does not make those fields
supported or effective.

For `write_file`, when the schema declares `path` and `content`, pass those
fields. Add another field only if the current schema declares it and the task
requires it. Do not add `timeout`, `content_type`, `mode`, `replace_all`,
`overwrite`, comments, or dummy fields to this tool merely because their names
seem useful. A timeout declared by `terminal` belongs to the terminal call;
replacement options declared by `patch` belong to the patch call. JSON comments
and explanatory keys are not tool arguments.

```json
{"path": "scripts/build.py", "content": "from pathlib import Path\n"}
```

## Keep One Path Base

Establish the initial working directory from the runtime instructions or one
terminal check. In a managed rollout that starts at the Run Workspace root,
keep that directory and normally omit `terminal.workdir`.

Prefer workspace-relative paths for commands, file operations, and local image
inspection: `scripts/build.py`, `output/submission.blend`, `output/preview.png`.
Keep scripts, renders, caches, logs, and deliverables under the supplied
workspace. Ensure required directories exist before use; a file tool's documented
automatic parent-directory creation can satisfy this requirement.

Avoid repeatedly copying a long absolute workspace prefix. If an API requires
an absolute path, derive it in code, for example
`Path("output/submission.blend").resolve()`. Absolute paths to supplied external
resources or installed executables remain valid when needed. Follow explicit
task paths and the tool's own path-resolution contract.

Terminal `cd` can change subsequent command paths without changing the process
cwd used by another tool. Prefer invoking a script by its relative path while
remaining at the workspace root. If a different cwd is necessary, account for
each tool's base and restore the terminal cwd before continuing shared file or
image work. Blender `//` paths are relative to the saved `.blend`, not the shell.

## Select a Compatible Render Backend

Prefer Cycles. Inspect the current Blender build, device, and available render
backends, then confirm compatibility with a small render. For an NVIDIA GPU,
check OptiX first and use it when supported; otherwise select CUDA. On Windows
and macOS, choose a backend supported by the actual hardware and Blender build.
Use an available Cycles CPU device when GPU rendering is unavailable.

Set the compute backend on the Cycles addon preferences, refresh its devices,
and enable the intended device. Apply device selection in each rendering
process, save the scene's render settings, and record the actual engine,
backend, device, and any fallback reason in the delivery evidence.

For MCP `render`, prefer `format="jpeg"` for ordinary render previews. Use PNG
when transparency, fine text, line drawings, masks, or pixel-accurate comparison
is required. Follow explicitly requested deliverable formats.

## Reuse Handles and Check Outcomes

Copy process/session IDs exactly from tool results. Do not reconstruct them,
shorten them, or apply filesystem path rules to opaque handles.

Use the supplied executable environment. In managed CLI Blender rollouts,
`blender` is on PATH; ordinary `python` uses agent-env, while `blender --python`
runs Blender's embedded Python for `bpy`. Their packages are separate. Avoid
script names such as `inspect.py` that shadow standard-library modules.

Inspect the tool result, lint, and relevant logs before relying on generated
files. A write can succeed while lint fails; Blender can print a Python
traceback despite a zero exit code. Missing output may mean its producer failed,
not that its path needs a guessed replacement.

Use ordinary ASCII digits and operators in executable expressions. A malformed
literal in an `if False` branch still prevents Python parsing. Correct the
actual cause, rerun the affected operation, and verify its outputs. Preserve and
report unresolved task limitations; a successful tool call alone is not proof
that the requested artifact is correct.
