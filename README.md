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

> **Prompt language note:** Benchmark task briefs (`instruction.md` / `task.md`) and rule criteria (`evaluator.json`) in the dataset are preserved in their original **Chinese** wording as evaluated in the paper to guarantee exact reproducibility. English translations of representative tasks and rule verdicts are available on the [Project Page](https://fallengold.github.io/BlenderUniverse/).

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

## Quickstart (Native Linux)

### Requirements

- **OS & Display:** **Linux** (x86_64 recommended) for the default `blender-driver` MCP/Desktop mode and Docker execution, including `Xvfb`, X11 `XTEST`, and the Blender graphics libraries listed in the [Blender Driver system requirements](https://github.com/fallengold/blender-driver#system-requirements-linux). On macOS and Windows, use a remote Linux host or a Linux container with required graphics support.
- **Tooling:** `git`, `make`, Python 3.11–3.13, and [`uv`](https://docs.astral.sh/uv/). If your system `python3` is outside 3.11–3.13, install one with `uv python install 3.12` and pass `PYTHON="$(uv python find 3.12)"` to `make install`.
- **Blender:** Compatible Linux Blender binary installed locally (e.g., `/opt/blender/blender`; Blender 5.2 recommended).
- **Optional fonts:** CJK/Latin fonts (`Source Han Sans SC`, `Source Han Serif SC`, `DejaVu Sans`, `DejaVu Sans Mono`) for deterministic text rendering.

### 1. Clone and install

```bash
git clone --recursive https://github.com/fallengold/BlenderUniverse.git
cd BlenderUniverse
make install
```

Optional Linux agent Python environment (`/opt/agent-env`) and packaged skills:

```bash
sudo make install-agent-runtime \
  UV="$(command -v uv)" \
  PYTHON="$(command -v python3)"
```

### 2. Download the dataset

Download the public benchmark snapshot from Hugging Face ([`FALLENGOLD/BlenderUniverse`](https://huggingface.co/datasets/FALLENGOLD/BlenderUniverse)) into the sibling directory expected by `configs/*.yaml` (110 `ready` tasks are runnable immediately after download):

```text
workspace/
├── BlenderUniverse/
└── BlenderUniverse-v1-public/
```

```bash
# Download dataset snapshot into ../BlenderUniverse-v1-public
uv run --with huggingface_hub python scripts/prepare_dataset.py --download --download-only
```

### 3. Configure model endpoints and credentials

Edit both `model.{id,base_url,api_mode}` and `evaluation.evaluator.model.{id,base_url,api_mode}` in `configs/blender-universe.yaml` to match your model endpoints. Standard configs reference environment variable names only; export keys before running:

```bash
export MODEL_API_KEY="YOUR_PRODUCER_API_KEY"
export EVALUATOR_MODEL_API_KEY="YOUR_EVALUATOR_API_KEY"
```

### 4. Validate and run a ready task

```bash
make validate
make validate-benchmarks

# Single ready task (Hermes default; production + independent evaluation)
./blender-universe run \
  --config configs/blender-universe.yaml \
  --jobs 1 \
  ../BlenderUniverse-v1-public/tasks/ig-IG05

# Batch manifest with concurrency (one task path per line in tasks.txt)
./blender-universe run \
  --config configs/blender-universe.yaml \
  --tasks-file tasks.txt \
  --jobs 4

# Switch runner via overlay
./blender-universe run \
  --config configs/agent.yaml \
  --overlay configs/runners/codex.yaml \
  --jobs 1 \
  ../BlenderUniverse-v1-public/tasks/ig-IG05
```

### 5. Optional: restore additional external assets

Non-redistributed third-party assets (Bilibili, HTTP/PDF, BlenderKit, gated DL3DV) are listed in `../BlenderUniverse-v1-public/prepare_manifest.json` and restored on demand:

```bash
# Audit external resource manifest entries (exits 1 while restorable files remain missing)
python3 scripts/prepare_dataset.py --check

# Restore anonymous / direct external assets (skips gated HF_TOKEN entries)
uv run --with pillow --with pymupdf --with imageio-ffmpeg \
  python scripts/prepare_dataset.py \
  --skip-gated \
  --providers bilibili,http_file,http_pdf_page,hf_dataset_row,minecraft_assets

# Optional: restore BlenderKit Royalty-Free scenes with your own API key
export BLENDERKIT_API_KEY="YOUR_BLENDERKIT_API_KEY"
python3 scripts/prepare_dataset.py \
  --providers blenderkit \
  --blender-bin /opt/blender/blender
```

See the [dataset card on Hugging Face](https://huggingface.co/datasets/FALLENGOLD/BlenderUniverse) and `tasks_manifest.tsv` for gated DL3DV (`HF_TOKEN`) and manual download (`--local-source`) instructions.

Available CLI commands:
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

Evaluate existing deliveries from a JSONL manifest (`{"task": "/abs/path/to/tasks/ig-IG05", "submission": "/abs/path/to/submission.blend"}`):

```bash
./blender-universe evaluate \
  --config configs/blender-universe.yaml \
  --inputs deliveries.jsonl \
  --output-dir /tmp/eval-results \
  --jobs 4
```

## Optional Container & Harbor 1.4 Execution

The shared runtime image extends `blender-driver` and adds bundled fonts, `blender-universe`, `hermes-agent`, `/opt/agent-env`, and packaged skills. Build context is the repository root (pass your host UID/GID so container output mounts stay writable):

```bash
docker build \
  --build-arg DRIVER_UID="$(id -u)" \
  --build-arg DRIVER_GID="$(id -g)" \
  -t blender-driver:latest \
  externals/blender-driver

docker build -f docker/Dockerfile -t blender-universe:latest .
```

The container build is verified on Linux `x86_64`. Optional paired build args `BLENDER_URL`+`BLENDER_SHA256` on `BlenderUniverse` bake Blender into `/opt/blender` instead of bind-mounting `BLENDER_DIR` at runtime.

Run a single Harbor 1.4 source-format task across two isolated containers (the Producer receives public task metadata and inputs; the Verifier receives the submitted `.blend` and private evaluation dataset, each with its own writable output directory). See [docs/HARBOR_AND_EVALUATION.md](docs/HARBOR_AND_EVALUATION.md) for the container-absolute paths required inside `producer.yaml` and `verifier.yaml`:

```bash
OUT_DIR="$(mktemp -d /tmp/blender-universe.XXXXXX)"

IMAGE=blender-universe:latest \
BLENDER_DIR=/path/to/linux-blender \
PRODUCER_CONFIG=/path/to/producer.yaml \
VERIFIER_CONFIG=/path/to/verifier.yaml \
SHM_SIZE=2g \
docker/run-harbor-task.sh ../BlenderUniverse-v1-public/tasks/ig-IG05 "$OUT_DIR"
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
