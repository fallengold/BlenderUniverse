# BlenderUniverse

Execution, trajectory capture, and independent evaluation framework for **BlenderUniverse**. It manages task scheduling, isolated workspaces, delivery handoff, and rubric-based artifact evaluation across four agent runners (`hermes`, `codex`, `cc`, `openclaw`) in both headless Blender CLI and managed Blender MCP/Desktop modes.

```text
Harbor Task -> Producer -> Optional Critique / Repair -> Saved .blend -> Independent Evaluator -> Archive
```

Native execution on the host is the default workflow (no Docker required). Optional container packaging and two-container Harbor 1.4 execution are provided under `docker/`.

## Repository Layout

| Path | Role |
| --- | --- |
| `src/blender_universe/` | Controller, runners, providers, evaluators, Blendkit asset module (`blendkit/`), trajectory export, visualizer |
| `externals/blender-driver/` | Git submodule: Linux-only, role-neutral Blender HTTP/Xvfb/XTEST service |
| `externals/hermes-agent/` | Git submodule: Hermes Agent runtime (`v0.18.0` + runtime/compression/Anthropic fixes) |
| `externals/openclaw-adaptation/` | Minimal neutral workspace templates for OpenClaw |
| `configs/` | Base configs (`agent.yaml`, `blender-universe.yaml`), runner overlays, prompts |
| `docker/` | Layered `Dockerfile` extending `blender-driver` and two-container Harbor runner script |
| `docs/` | Architecture, Harbor/evaluation protocol, and trajectory format reference |

## Quickstart (Native)

### 1. Clone and install

```bash
git clone --recursive https://github.com/fallengold/BlenderUniverse.git
cd BlenderUniverse
make install
```

Optional Linux container agent Python environment and packaged skills:

```bash
sudo make install-agent-runtime
```

Requirements:
- Python 3.11–3.13 and [`uv`](https://docs.astral.sh/uv/)
- Blender installed locally (e.g. `/opt/blender/blender`; Blender 5.2 recommended for BlenderUniverse)
- **Linux-only** for `blender-driver` (`blender` MCP / Desktop mode and Docker execution). On macOS and Windows, use a remote Linux host or a Linux container with required graphics support; native CLI-only workflows are only supported where explicitly documented and do not invoke `blender-driver`.
- Optional CJK/Latin fonts (`Source Han Sans SC`, `Source Han Serif SC`, `DejaVu Sans`, `DejaVu Sans Mono`) for deterministic text rendering

### 2. Prepare the dataset

Download or clone `BlenderUniverse-v1-public` as a sibling directory (or update `benchmark:` in your config YAML):

```text
workspace/
├── BlenderUniverse/
└── BlenderUniverse-v1-public/
```

Restore externally prepared task assets if needed:

```bash
python3 ../BlenderUniverse-v1-public/prepare_resources.py --check
```

### 3. Configure credentials

Standard configs reference environment variable names only. Export keys in your shell before running:

```bash
export MODEL_API_KEY=...
export EVALUATOR_MODEL_API_KEY=...
```

### 4. Validate and run

```bash
make validate
make validate-benchmarks

# Single task (Hermes default)
./blender-universe run --config configs/blender-universe.yaml --jobs 1 ../BlenderUniverse-v1-public/tasks/<task-id>

# Batch manifest with concurrency
./blender-universe run --config configs/blender-universe.yaml --tasks-file tasks.txt --jobs 4

# Switch runner via overlay
./blender-universe run --config configs/agent.yaml --overlay configs/runners/codex.yaml --jobs 1 <task-path>
```

Available commands:
- `run` — execute one or more Harbor 1.4 or legacy tasks (supports `--overlay`, `--run-root`, `--tasks-file`, `--resume-batch`)
- `evaluate` — independently evaluate saved `.blend` deliveries without rerunning the Producer
- `validate-task` / `validate-benchmark` / `validate-config` — strict schema and task validation
- `visualize` — launch a loopback web UI to inspect trajectories and rendered outputs (`--host 127.0.0.1 --port 9121`)

### Supported Runners

| Runner | Overlay | Execution Mode |
| --- | --- | --- |
| Hermes | default | In-process Python loop (`externals/hermes-agent`) with MCP and context compaction |
| Codex | `configs/runners/codex.yaml` | Codex CLI subprocess with JSONL trajectory export |
| Claude Code | `configs/runners/cc.yaml` | Claude Code CLI subprocess with transcript export |
| OpenClaw | `configs/runners/openclaw.yaml` | OpenClaw CLI subprocess using neutral workspace templates |

Blendkit asset retrieval lives in `src/blender_universe/blendkit/` with CLI helpers `blendkit-auth`, `blendkit-stack`, and `blendkit-clean`. To enable it on Hermes, overlay `configs/assets.yaml` after setting your local `bk_client` binary and auth file paths.

## Independent Evaluation

Evaluate existing deliveries from a JSONL manifest (`{"task": "...", "submission": "..."}`):

```bash
./blender-universe evaluate \
  --config configs/blender-universe.yaml \
  --inputs deliveries.jsonl \
  --output-dir /tmp/eval-results \
  --jobs 4
```

## Optional Container & Harbor 1.4 Execution

The shared runtime image extends `blender-driver` and adds bundled fonts, `blender-universe`, `hermes-agent`, `/opt/agent-env`, and packaged skills. Build context is the repository root:

```bash
docker build -t blender-driver:latest externals/blender-driver
docker build -f docker/Dockerfile -t blender-universe:latest .
```

The container build is verified on Linux `x86_64`. Optional build args include `DRIVER_UID`/`DRIVER_GID` on `blender-driver` (to match a host UID/GID) and paired `BLENDER_URL`+`BLENDER_SHA256` on `BlenderUniverse` (to bake Blender into `/opt/blender` instead of bind-mounting `BLENDER_DIR` at runtime).

Run a single Harbor 1.4 source-format task across two isolated containers (Producer only mounts `environment/inputs/` and a minimal public `benchmark.yaml`; Verifier only mounts `submission.blend` and `tests/dataset/`). See [docs/HARBOR_AND_EVALUATION.md](docs/HARBOR_AND_EVALUATION.md) for the container-absolute paths required inside `producer.yaml` and `verifier.yaml`:

```bash
IMAGE=blender-universe:latest \
BLENDER_DIR=/path/to/linux-blender \
PRODUCER_CONFIG=/path/to/producer.yaml \
VERIFIER_CONFIG=/path/to/verifier.yaml \
SHM_SIZE=2g \
docker/run-harbor-task.sh ../BlenderUniverse-v1-public/tasks/<task-id> /tmp/harbor-run
```

## Development

```bash
make check   # ruff + ty type checks
make test    # pytest suite
make clean   # remove caches and build artifacts
```

## Documentation

| Document | Contents |
| --- | --- |
| [configs/README.md](configs/README.md) | Complete YAML schema, overlays, runner mappings, and recipes |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Three-repo architecture, lifecycle, runners, compaction, and Docker layering |
| [docs/HARBOR_AND_EVALUATION.md](docs/HARBOR_AND_EVALUATION.md) | Harbor 1.4 source format, public/private isolation, and evaluator protocol |
| [docs/TRAJECTORY_FORMAT.md](docs/TRAJECTORY_FORMAT.md) | Canonical trajectory segment schema, context segmentation, and run archives |

## License

Released under the [MIT License](LICENSE).
