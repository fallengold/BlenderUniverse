# BlenderUniverse

<p align="center">
  <strong>A Comprehensive Benchmark for Code-Based 3D Creation and Editing</strong>
</p>

<p align="center">
  <a href="https://fallengold.github.io/BlenderUniverse/"><strong>Project Page</strong></a> &middot;
  <a href="https://huggingface.co/datasets/FALLENGOLD/BlenderUniverse"><strong>Dataset (Hugging Face)</strong></a> &middot;
  <a href="https://github.com/fallengold/blender-driver"><strong>Blender Driver</strong></a> &middot;
  Paper (Coming Soon)
</p>

<p align="center">
  <a href="https://fallengold.github.io/BlenderUniverse/">
    <img src="docs/assets/teaser.webp" alt="Representative tasks in BlenderUniverse" width="100%" />
  </a>
</p>

Execution, trajectory capture, and independent evaluation framework for **BlenderUniverse** (254 verifiable 3D & 4D tasks, 2,031 task-specific rules). It manages task scheduling, isolated workspaces, delivery handoff, and rubric-based artifact evaluation across four agent runners (`hermes`, `codex`, `cc`, `openclaw`) in both headless Blender CLI and managed Blender MCP/Desktop modes.

Browse interactive 4D videos, 3D deliverables, and rule-by-rule evaluation verdicts on the [**BlenderUniverse Project Page**](https://fallengold.github.io/BlenderUniverse/).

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
| `scripts/` | Dataset download/restoration (`prepare_dataset.py`), runtime installation, wheel checks |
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

Download the dataset from Hugging Face ([`FALLENGOLD/BlenderUniverse`](https://huggingface.co/datasets/FALLENGOLD/BlenderUniverse)) into the sibling directory expected by `configs/*.yaml` (or update `benchmark:` in your config YAML):

```text
workspace/
├── BlenderUniverse/
└── BlenderUniverse-v1-public/
```

```bash
# 1. Download dataset snapshot into ../BlenderUniverse-v1-public
uv run --with huggingface_hub python scripts/prepare_dataset.py --download --download-only

# 2. Audit shipped vs. externally restorable resources across all 254 tasks
python3 scripts/prepare_dataset.py --check

# 3. Restore anonymous / direct external assets (Bilibili, HTTP, PDF, Minecraft)
python3 scripts/prepare_dataset.py \
  --providers bilibili,http_file,http_pdf_page,hf_dataset_row,minecraft_assets

# 4. Optional: restore BlenderKit Royalty-Free scenes with your own API key
export BLENDERKIT_API_KEY=...
python3 scripts/prepare_dataset.py --providers blenderkit --blender-bin /opt/blender/blender
```

See the dataset `README.md` and `tasks_manifest.tsv` for full restoration options (`--providers`, `BLENDERKIT_API_KEY`, `HF_TOKEN`, `--local-source`).

### 3. Configure model endpoints and credentials

Edit `model.id` and `base_url` (and `evaluation.evaluator.model`) in `configs/blender-universe.yaml`. Standard configs reference environment variable names only; export keys in your shell before running:

```bash
export MODEL_API_KEY=...
export EVALUATOR_MODEL_API_KEY=...
```

### 4. Validate and run

```bash
make validate
make validate-benchmarks

# Single ready task (Hermes default; production + independent evaluation)
./blender-universe run --config configs/blender-universe.yaml --jobs 1 ../BlenderUniverse-v1-public/tasks/ig-IG05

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

## Citation

```bibtex
@misc{guo2026blenderuniverse,
  title        = {{BlenderUniverse}: A Comprehensive Benchmark for Code-Based {3D} Creation and Editing},
  author       = {Guo, Zilin and Zhang, Tianrui and Rong, Yi and Zhou, Siyu and Liu, Yichen and
                  Liu, Xinhang and Wu, Zehuan and Lu, Lewei and Tang, Chi-Keung and Xu, Dan},
  year         = {2026},
  howpublished = {\url{https://fallengold.github.io/BlenderUniverse/}}
}
```

## License

Code is released under the [MIT License](LICENSE). Original benchmark specifications and rubrics in the [dataset repository](https://huggingface.co/datasets/FALLENGOLD/BlenderUniverse) are released under CC BY 4.0.
