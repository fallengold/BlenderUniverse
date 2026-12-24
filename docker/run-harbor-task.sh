#!/usr/bin/env bash
set -euo pipefail

# Runs one Harbor 1.4 source-format task across two isolated containers using
# the shared blender-universe image:
#   1. Producer container: mounts ONLY environment/inputs (read-only), a minimal
#      public benchmark.yaml (read-only), and a writable run directory.
#      Never mounts tests/, evaluation/, or rubrics/.
#   2. Verifier container: mounts ONLY the produced submission.blend (read-only)
#      and tests/dataset (read-only), then runs `blender-universe evaluate`.
#
# Usage:
#   IMAGE=blender-universe:latest \
#   BLENDER_DIR=/path/to/blender \
#   PRODUCER_CONFIG=/path/to/producer.yaml \
#   VERIFIER_CONFIG=/path/to/verifier.yaml \
#   docker/run-harbor-task.sh /path/to/tasks/<task_id> /path/to/out_dir
#
# Optional env:
#   CONFIG           Legacy fallback for PRODUCER_CONFIG / VERIFIER_CONFIG
#   PUBLIC_BENCHMARK Path to a public-only benchmark.yaml for Producer
#   SHM_SIZE         /dev/shm size for Blender Driver checkpoints (default: 2g)
#   GPUS             Docker --gpus argument (e.g. all)
#   DOCKER_NETWORK   Docker --network argument (e.g. host)

if [[ $# -ne 2 ]]; then
    printf "usage: %s TASK_DIR OUT_DIR\n" "$0" >&2
    exit 2
fi

TASK_DIR="$(realpath "$1")"
OUT_DIR="$(realpath -m "$2")"
IMAGE="${IMAGE:-blender-universe:latest}"
PRODUCER_CONFIG="${PRODUCER_CONFIG:-${CONFIG:?set PRODUCER_CONFIG (or CONFIG) to a runtime YAML file}}"
VERIFIER_CONFIG="${VERIFIER_CONFIG:-${CONFIG:-$PRODUCER_CONFIG}}"
PRODUCER_CONFIG="$(realpath "$PRODUCER_CONFIG")"
VERIFIER_CONFIG="$(realpath "$VERIFIER_CONFIG")"
BLENDER_DIR="${BLENDER_DIR:-}"
PUBLIC_BENCHMARK="${PUBLIC_BENCHMARK:-}"
SHM_SIZE="${SHM_SIZE:-2g}"
GPUS="${GPUS:-}"
DOCKER_NETWORK="${DOCKER_NETWORK:-}"

DOCKER_ARGS=(--shm-size="$SHM_SIZE")

if [[ ! -d "$TASK_DIR/environment/inputs" ]]; then
    printf "missing Harbor public inputs: %s/environment/inputs\n" "$TASK_DIR" >&2
    exit 2
fi
if [[ -n "$BLENDER_DIR" ]]; then
    BLENDER_DIR="$(realpath "$BLENDER_DIR")"
    DOCKER_ARGS+=(-v "$BLENDER_DIR:/opt/blender:ro")
fi
if [[ -n "$GPUS" ]]; then
    DOCKER_ARGS+=(--gpus "$GPUS")
fi
if [[ -n "$DOCKER_NETWORK" ]]; then
    DOCKER_ARGS+=(--network "$DOCKER_NETWORK")
fi

mkdir -p "$OUT_DIR/producer" "$OUT_DIR/verifier"

if [[ -n "$PUBLIC_BENCHMARK" ]]; then
    PUBLIC_BENCHMARK="$(realpath "$PUBLIC_BENCHMARK")"
else
    PUBLIC_BENCHMARK="$OUT_DIR/producer/.public-benchmark.yaml"
    cat > "$PUBLIC_BENCHMARK" <<'YAML'
id: harbor-task
tasks:
  root: .
YAML
fi

printf "[1/2] Producer container (public inputs only)...\n"
docker run --rm \
    "${DOCKER_ARGS[@]}" \
    -v "$PRODUCER_CONFIG:/config/runtime.yaml:ro" \
    -v "$PUBLIC_BENCHMARK:/config/public-benchmark.yaml:ro" \
    -v "$TASK_DIR/environment/inputs:/task/environment/inputs:ro" \
    -v "$TASK_DIR/instruction.md:/task/instruction.md:ro" \
    -v "$TASK_DIR/task.toml:/task/task.toml:ro" \
    -v "$OUT_DIR/producer:/workspace/runs" \
    -e MODEL_API_KEY="${MODEL_API_KEY:-}" \
    "$IMAGE" run --config /config/runtime.yaml --run-root /workspace/runs /task

if [[ ! -d "$TASK_DIR/tests/dataset" ]]; then
    printf "no tests/dataset under %s; skipping verifier stage\n" "$TASK_DIR" >&2
    exit 0
fi

SUBMISSION="$(find "$OUT_DIR/producer" -name submission.blend | head -n 1 || true)"
if [[ -z "$SUBMISSION" ]]; then
    printf "no submission.blend produced under %s/producer\n" "$OUT_DIR" >&2
    exit 1
fi

printf "[2/2] Separate Verifier container (submission + tests/dataset only)...\n"
MANIFEST="$OUT_DIR/verifier/deliveries.jsonl"
TASK_ID="$(basename "$TASK_DIR")"
if [[ ! -d "$TASK_DIR/tests/dataset/tasks/$TASK_ID" ]]; then
    mapfile -t _task_candidates < <(find "$TASK_DIR/tests/dataset/tasks" -mindepth 1 -maxdepth 1 -type d | sort)
    if [[ ${#_task_candidates[@]} -eq 1 ]]; then
        TASK_ID="$(basename "${_task_candidates[0]}")"
    fi
fi
printf "{\"task\":\"/tests/dataset/tasks/%s\",\"submission\":\"/delivery/submission.blend\"}\n" \
    "$TASK_ID" > "$MANIFEST"

docker run --rm \
    "${DOCKER_ARGS[@]}" \
    -v "$VERIFIER_CONFIG:/config/runtime.yaml:ro" \
    -v "$TASK_DIR/tests/dataset:/tests/dataset:ro" \
    -v "$SUBMISSION:/delivery/submission.blend:ro" \
    -v "$OUT_DIR/verifier:/workspace/eval" \
    -e MODEL_API_KEY="${MODEL_API_KEY:-}" \
    -e EVALUATOR_MODEL_API_KEY="${EVALUATOR_MODEL_API_KEY:-}" \
    "$IMAGE" evaluate --config /config/runtime.yaml \
    --inputs /workspace/eval/deliveries.jsonl \
    --output-dir /workspace/eval/results
