# Code Execution And Recovery

## Choose Source And State

Prefer Workspace-relative file-backed source for substantial deterministic
construction. Driver executes it with `__name__ ==
"__blender_driver_exec__"`; call the entry point unconditionally rather than
using an `if __name__ == "__main__"` guard.

Fresh execution is the default. Use a named namespace only when at least two
later committed calls reuse helpers or immutable parameters. A
namespace is Python-global continuity, not scene recovery, durable source,
artifact version, or quality.

Every execution namespace contains the Driver-provided `WORKSPACE_ROOT: Path`
and the containment-checking
`workspace_path(relative_or_absolute) -> Path`. Use them instead of deriving
the Workspace from `bpy.data.filepath`, `__file__`, `cwd`, or a Blender `//`
path.

Named namespaces are available only to committed calls. Compile or
checkpoint-creation failure does not consume an existing namespace. An error
reached by `exec` resets the used namespace. Document reload resets all
namespaces because retained RNA references point at the old Blender Main.

## Interpret Results

Always combine tool error category, `executed`, `scene_effect`, revision,
recovery, and namespace fields:

| Result | Scene meaning | Required response |
| --- | --- | --- |
| `executed=false`, `scene_effect=none` | user code did not enter `exec` | fix source/precondition; do not repair imagined partial state |
| `executed=true`, `committed` | scene change persisted; revision advances | observe changed claims before continuing |
| failure, `rolled_back` | catchable failure restored Blender Main; revision unchanged | observe; rebuild required helpers because all namespaces reset |
| success, `restored` | explicitly isolated code changes discarded | consume scalar/file evidence; inspect external side effects |
| failure, `partial_possible` | recovery disabled; partial scene mutation possible; revision advances | observe and classify; never blind retry |
| restore failure/runtime loss | document integrity unavailable; service failed | stop mutation; Controller retains evidence and stops the service |

`scene_effect=none` can also accompany a failure before Runtime execution; do
not infer the exact cause from this field alone.

## Transaction Boundary

Every admitted code call is treated as potentially mutating. The Provider sends
the explicit `restore_after_execution` value, or uses the Workflow stage default
when the argument is omitted. The service does not derive this behavior from an
agent role.

Rollback/restoration covers `.blend`-serializable Blender Main only. It does
not restore Workspace files, external caches, imported-module/native state,
preferences, subprocesses, network effects, crash, OOM, or hang. Keep custom
inspection bounded and write evidence only to declared paths.

After rollback, `active_file_is_checkpoint=true` means ordinary Save still
targets private recovery state. Save an accepted document explicitly into the
Workspace.
