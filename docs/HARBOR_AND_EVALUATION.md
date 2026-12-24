# Harbor 1.4 Format and Independent Evaluation

## Support Scope

`blender-universe` natively reads **Harbor 1.4 source-format** task directories (and legacy `task.json` directories) and supports isolated two-container execution via `docker/run-harbor-task.sh`.

Current scope boundary:
- **Supported**: direct native execution (`blender-universe run` / `evaluate`), benchmark validation (`validate-benchmark`), and two-container Docker isolation using the shared `blender-universe` image.
- **Not bundled per task**: `BlenderUniverse-v1-public` ships source-stage directories without pre-built per-task OCI images or `tests/test.sh` wrappers. If integrating with an external Harbor CLI runner that requires `tests/test.sh` or pinned `docker_image` references, generate thin wrapper scripts calling `blender-universe evaluate` rather than duplicating rubric logic.

## Harbor 1.4 Directory Layout

```text
tasks/<task_id>/
├── task.toml                       # schema_version = "1.4", minimal [metadata] (no rules)
├── instruction.md                  # Rendered public Producer prompt
├── environment/
│   └── inputs/                     # Agent-visible public inputs only
│       ├── task.md                 # Public task instructions
│       ├── public-context.json     # Strict {id, instructions, resources}
│       └── resources/...           # Initial .blend scenes, reference images, assets
└── tests/                          # Verifier-only; never exposed to Producer
    └── dataset/
        ├── benchmark.yaml
        ├── tasks/<task_id>/task.json      # Private RubricTaskSpec (capabilities, rules)
        ├── evaluation/<task_id>/evaluator.json
        └── rubrics/
```

Validation invariants enforced by `load_task()` and `validate-benchmark`:
- `task.toml` must declare `schema_version = "1.4"` and `metadata.source_task_id`.
- `environment/inputs/public-context.json` is validated strictly (`extra="forbid"`) and cross-checked against `task.md`.
- Directories containing both `task.toml` and `task.json` are rejected.
- OCI-only Harbor directories (missing `environment/inputs/` with pinned `docker_image`) fail explicitly so callers materialize them externally first.

## Public / Private Isolation

- **Native execution** enforces workspace-level isolation: `allocate_run_workspace()` copies only `environment/inputs/` into the Producer workspace (`input/task/`). It never reads or copies `tests/`, `rubrics/`, or `evaluation/`. Because a native agent runs with host user permissions, native mode is documented as trusted local execution.
- **Container execution** (`docker/run-harbor-task.sh`) enforces OS-level mount isolation across two separate containers:
  1. Producer container mounts only `environment/inputs/:ro`, `instruction.md:ro`, `task.toml:ro`, a minimal public `benchmark.yaml` (`/config/public-benchmark.yaml:ro`), and a writable run directory.
  2. Verifier container mounts only `output/submission.blend:ro` and `tests/dataset/:ro`, and runs `blender-universe evaluate`.
  - Pass separate `PRODUCER_CONFIG` (without an `evaluation:` block) and `VERIFIER_CONFIG` (with `evaluation:`).
  - Use container-absolute paths inside both YAMLs: `runtime.python: /opt/blender-driver/.venv/bin/python`, `blender.project_dir: /opt/blender-driver`, `blender.executable: /opt/blender/blender`, `system_prompt.path: /opt/blender-universe/configs/prompts/{producer,artifact-evaluator}.md`, Producer `benchmark: /config/public-benchmark.yaml`, and Verifier `benchmark: /tests/dataset/benchmark.yaml`.
  - `docker/run-harbor-task.sh` defaults to `SHM_SIZE=2g` (for Blender Driver checkpoints under `/dev/shm`), and supports optional `GPUS` and `DOCKER_NETWORK` overrides. Build `blender-driver` with `--build-arg DRIVER_UID=$(id -u) --build-arg DRIVER_GID=$(id -g)` so mounted output directories are writable by the container user.

## Independent Evaluator Protocol

Evaluation is configured strictly under `evaluation.evaluator` (via `_class_name` injection through `ObjectFactory`):
- Production stages live under `workflow` (`producer` and optional `critique`).
- The default evaluator is `blender_universe.evaluators.agent.AgentRubricEvaluator`.
- For each delivery, `prepare_artifact_workspace()` creates a fresh workspace containing `input/task/`, copies of `output/` and `work/`, and (when present) private criteria under `input/evaluation/`.
- Assessment submits structured per-dimension and per-rule scores via the `artifact_assessment` plugin tool, producing `evaluation/artifact/result.json` with `status` (`completed`, `invalid_submission`, or `error`), metrics, evidence, and outcome.
- Legacy `workflow.artifact_evaluation`, `workflow.process_evaluation`, and `include_task_rules` fields are rejected by strict schema validation.

## Adding a Task or Custom Evaluator

- **New task**: create `task.toml` (`schema_version = "1.4"`, `metadata.source_task_id`), `instruction.md`, `environment/inputs/{task.md, public-context.json, resources/}`, and optional private scoring files under `tests/dataset/`.
- **Custom evaluator**: implement the `Evaluator` protocol (`evaluate()` and `summarize()`) under `src/blender_universe/evaluators/` and reference it via `evaluation.evaluator._class_name`.
