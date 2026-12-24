# Recovery And Revert

Use response execution state and the after-frame together.

| Condition | Meaning | Response |
| --- | --- | --- |
| Preflight rejection, `applied_count: 0` | No input crossed the boundary. | Correct payload; do not undo. |
| Success, visibly wrong Blender result | Delivery is known and complete. | Observe, send one deliberate Undo, observe again. |
| Partial | Some input was delivered; the exact semantic result may vary. | Inspect pixels and execution index before any repair. |
| Missing response / unknown delivery | Input may have crossed the boundary. | Observe first; never send blind Undo or repeat. |
| HTTP 409 stale frame | Window identity or geometry changed during the batch. | Use returned execution metadata, rescreenshot, and re-ground. |
| Uniform managed windows only | No usable visual observation exists. | Stop acting and surface the Driver error. |

The server releases held keys/buttons after partial or cancelled batches when it
can do so safely. Do not add speculative modifier releases to the next turn.

## UI Recovery Order

1. Observe and identify current window, mode, selection, active modal, and any
   visible partial edit.
2. Prefer Escape for a transient popup/modal that should be cancelled.
3. Use Undo only for a confirmed completed Blender mutation, one step at a time.
4. Repeat the intended operation only after the previous delivery is known.
5. If input integrity cannot be restored or the Environment is terminally
   failed, stop the rollout; lifecycle recovery belongs to the orchestrator.

Never use reload, factory reset, a second Blender process, or container restart
as an in-place recovery. The Controller assigns each stage its disposable
Environment and owns transitions to a new Blender process.
