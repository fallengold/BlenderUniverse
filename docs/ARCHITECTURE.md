# Architecture

## Repository Boundaries

BlenderUniverse is organized around three repositories pinned via HTTPS Git submodules:

- **`blender-universe` (this repository)**: task loading, workspace allocation, runner adapters, optional critique loop, independent evaluator orchestration, trajectory export, run archiving, and visualizer.
- **`externals/blender-driver`**: Linux-only, role-neutral HTTP service managing a single Blender/Xvfb/XTEST process, document checkpoint recovery, and animation render jobs. BlenderUniverse communicates with Driver strictly over CLI/HTTP with zero Python imports.
- **`src/blender_universe/blendkit/`**: independent Blendkit HTTP service, client, cache, authentication, and CLI entrypoints (`blendkit-auth`, `blendkit-stack`, `blendkit-clean`), invoked directly via `sys.executable -m blender_universe.blendkit.stack` with zero dependency on `blender_driver`, runners, providers, or evaluators.
- **`externals/hermes-agent`**: Hermes Agent runtime (`v0.18.0` plus generic recovery, compression, streaming, and Anthropic compatibility fixes), installed as an editable dependency via `pyproject.toml`.

## Execution Lifecycle

1. **Preflight**: validate config YAML, benchmark manifest, task schema, credentials, and evaluator prerequisites.
2. **Workspace Allocation**: create `<run_root>/<task_id>/<run_id>/` with strict separation between public inputs and controller metadata:
   - `input/` — public task prompt (`task.md`) and declared resources only
   - `output/` — Producer deliverables (`submission.blend` and requested renders/files)
   - `work/` — scratch workspace
   - `evaluation/` — independent evaluator workspace and `result.json`
   - `trajectories/` — canonical JSON segment arrays per role
   - `trajectory-media/` — images actually seen by the model
   - `trace/` — Blender Driver audit logs, observations, and process logs
   - `orchestration/` — `run.json`, runner home directories, and archive receipt
3. **Producer Stage**: runs the selected runner (`hermes`, `codex`, `cc`, or `openclaw`) with either headless Blender CLI or managed Blender MCP/Desktop tools.
4. **Optional Critique / Repair Stage**: disabled by default; when enabled under `workflow.critique`, evaluates Producer output and triggers bounded repair rounds inside the same session lineage.
5. **Delivery Selection**: uses `output/submission.blend` when present, or the unique `.blend` under `output/` in CLI mode (MCP mode also supports managed scene capture).
6. **Independent Evaluation**: opens the selected delivery in a fresh workspace (`evaluation/artifact/artifact-evaluation/`), attaches private task criteria from `tests/dataset/` or `benchmark/evaluation/<task_id>/`, and runs the configured evaluator (`AgentRubricEvaluator` by default).
7. **Cleanup & Archiving**: shuts down owned processes and optionally writes a `.tar` archive under `runtime.archive_root`.

## Runners and Platform Support

| Runner | CLI Mode (Linux / macOS / Windows) | MCP / Desktop Mode (Linux Xvfb) | Trajectory Source |
| --- | --- | --- | --- |
| Hermes | Supported | Supported | Hermes `state.db` + plugin observer |
| Codex | Supported | Supported | Codex JSONL rollout |
| Claude Code | Supported | Supported | Claude Code session transcript |
| OpenClaw | Supported | Supported | OpenClaw captured session events |

- **Native CLI mode** skips Xvfb and invokes `blender --background --python` directly; it works across Linux, macOS, and Windows.
- **MCP / Desktop mode** launches `externals/blender-driver` on a managed Xvfb display with XTEST input and document checkpoint recovery.
- **Interactive Codex resume**: to continue a finished Codex run manually, pass the recorded session ID from `orchestration/` with `codex resume`. Note that copying `CODEX_HOME` still appends to the absolute rollout path recorded in its SQLite thread history.

## Context Compaction (Hermes)

Hermes defaults to `context_engine: default`. Setting `hermes.context_engine: customized_3dagent` enables the bundled single-task compaction plugin (`runners/hermes/single_task_compression/`), which summarizes older history while retaining the task prompt and recent turns. Key fields (`threshold`, `target_ratio`, `max_output_tokens`, `protect_first_n`, `protect_last_n`, `keep_recent_tokens`, `abort_on_summary_failure`, `supports_vision`) are documented in [configs/README.md](../configs/README.md).

## Layered Container Architecture

- **`externals/blender-driver/Dockerfile`**: minimal role-neutral base image containing Xvfb, OpenGL/EGL/Vulkan/NVIDIA ICD configs, `uv`, and `blender-driver`.
- **`docker/Dockerfile`**: extends `${DRIVER_IMAGE}` to add bundled CJK/Latin fonts (`Source Han Sans SC`, `Source Han Serif SC`, `DejaVu Sans`, `DejaVu Sans Mono`), optional Blender binary download (`BLENDER_URL` build arg; otherwise mount `/opt/blender:ro` at runtime), `/opt/blender-universe/.venv` (non-editable), `/opt/agent-env`, and packaged skills under `/opt/agent-skills`.
- **`docker/run-harbor-task.sh`**: executes Producer and Verifier in two separate container invocations with disjoint bind mounts using the same image.
