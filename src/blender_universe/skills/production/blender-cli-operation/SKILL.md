---
name: blender-cli-operation
description: Operate Blender headlessly through the terminal CLI (blender -b --python) when no Blender MCP/Desktop service is supplied. Covers script-driven construction, deterministic rebuilds, headless render observation, log-driven recovery, and Workspace-relative artifact semantics. Use whenever the runtime exposes a shell and image-viewing capability but no live Blender service; this skill does not define Blender craft quality, solver truth, or evaluation scores.
---

# Blender CLI Operation

This is the headless execution adapter for runs that have no Blender MCP
service and no Desktop environment. You drive Blender as a plain CLI process:
write Python (`bpy`) scripts, run them with `blender -b --python`, and read
results from stdout, exit codes, log files, and rendered PNGs. There is no
persistent Blender server between runs.

## Route Capabilities

| Need | Capability |
| --- | --- |
| Deterministic scene construction | write a `bpy` script, then run Blender headlessly on it |
| General scene/object inventory | script prints objects, materials, collections, dimensions to stdout; run headless and read it |
| Camera-truth render | run Blender headlessly to render a frame to a PNG |
| Spatial/raycast question | script computes world-space math with `bpy` / `mathutils`, prints the answer |
| Visual inspection | render one or more PNGs headlessly, then view each PNG |
| Retained frame sequence | loop frames in one script, or render the timeline |

## Execution Model

- Each headless Blender run is an independent process. State persists only
  through files: the `.blend` you load/save and the Python sources you write.
  There is no namespace, no server-side revision, no `restore_after_execution`.
- Start each script from explicit files and inputs. Producers and authorized
  repair stages load or rebuild the scene, make the intended change, and save
  the result before exit (`bpy.ops.wm.save_mainfile(filepath=...)`).
- Evaluators open the Controller-selected submission, inspect it, and render
  evidence to separate files. Preserve the submitted document and resources.
- Save render results to PNG files for inspection.

## Workspace And Artifacts

- Stay inside the Run Workspace. Use Workspace-relative paths; do not derive
  the root from `bpy.data.filepath`, `__file__`, or an absolute path you guessed.
- Separated concerns: sources in `work/*.py`, the document in `output/*.blend`,
  renders in `output/*.png`, logs in `work/*.log`.
- Write scripts to files using the shell/file-writing capability instead of
  inlining long Python on the command line.

## Observation And Recovery

- Always check the exit code and stderr of the headless Blender run. On
  non-zero exit, read the tail of the log or stderr before changing anything;
  do not blind-retry.
- Capture long-run output to a log file under `work/` for later inspection,
  then read the log with the shell/read-file capability.
- **Poll long-running work conservatively, with a growing interval.** A render,
  encode, simulation, or bake can run for minutes; do not probe it in a tight
  loop. Wait before the first check, then space checks out with a dynamic
  backoff (roughly double the wait each round, up to a few minutes) and poll
  only as often as the work can meaningfully change.
- **Make every check informative.** Avoid back-to-back identical probes; between
  checks either wait longer or change what you ask (a different log tail length,
  a different progress metric, a frame count) so each observation tells you
  something new.
- After a construction or render step, view the PNG to verify actual pixels
  before claiming the artifact.
- If a run crashes or times out, the `.blend` on disk is the last saved state.
  Producers resume construction from it; Evaluators restart inspection from
  the selected submission. Partial in-memory edits are lost.

## Boundaries

- No GUI or Desktop. You cannot move a mouse, click, or capture a live viewport;
  express every change through `bpy`, and observe through rendered PNGs.
- Headless Blender is non-interactive: emit inspection values with `print()`
  and read them from stdout.
- The Controller owns submission, scoring, and termination; these are not your
  tools.
- Load a domain skill (for example `$blender-procedural-modeling`,
  `$blender-materials-lookdev`, `$blender-physics-simulation`) for craft
  decisions; this skill only covers how to drive Blender headlessly.
