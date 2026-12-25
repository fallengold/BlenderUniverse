.DEFAULT_GOAL := help

UV ?= uv
PYTHON ?= python3
BLENDER ?= /opt/blender/blender
AGENT_ENV ?= /opt/agent-env
AGENT_SKILLS_DIR ?= /tmp/agent-skills
AGENT_UV_CACHE ?= /var/cache/blender-universe/uv
DRIVER_DIR := externals/blender-driver
BENCHMARK_DIR ?= ../BlenderUniverse-v1-public
HF_DATASET_REPO ?= FALLENGOLD/BlenderUniverse

export UV_PYTHON_DOWNLOADS := never

.PHONY: help install install-agent-runtime 	prepare-dataset validate-benchmarks validate check test clean

help:
	@printf '%s\n' 		'make install               Init submodules and sync BlenderUniverse + Blender Driver environments' 		'make install-agent-runtime Install optional agent Python env and packaged skills (root)' 		'make prepare-dataset       Audit missing external dataset resources in BENCHMARK_DIR' \
		'make validate-benchmarks   Validate BENCHMARK_DIR/benchmark.yaml' 		'make validate              Validate configs/agent.yaml and configs/blender-universe.yaml' 		'make check                 Run lint and type checks' 		'make test                  Run the BlenderUniverse test suite' 		'make clean                 Remove project-owned caches and build artifacts'

install:
	git submodule update --init --recursive
	$(UV) sync --project . --group dev --locked --python "$(PYTHON)"
	$(UV) sync --project "$(DRIVER_DIR)" --all-groups --frozen --python "$(PYTHON)"

install-agent-runtime:
	UV="$(UV)" PYTHON="$(PYTHON)" BLENDER="$(BLENDER)" 	AGENT_ENV="$(AGENT_ENV)" AGENT_SKILLS_DIR="$(AGENT_SKILLS_DIR)" 	AGENT_UV_CACHE="$(AGENT_UV_CACHE)" 	./scripts/install_agent_runtime.sh

prepare-dataset:
	$(PYTHON) scripts/prepare_dataset.py --dataset-root "$(BENCHMARK_DIR)" --repo-id "$(HF_DATASET_REPO)" --check

validate-benchmarks:
	./blender-universe validate-benchmark "$(BENCHMARK_DIR)/benchmark.yaml"

validate:
	./blender-universe validate-config configs/agent.yaml
	./blender-universe validate-config configs/blender-universe.yaml

check:
	$(UV) run --project . --frozen --no-sync ruff check src tests
	$(UV) run --project . --frozen --no-sync ty check 		--extra-search-path externals/hermes-agent 		--exclude src/blender_universe/skills 		src

test:
	$(UV) run --project . --frozen --no-sync pytest -q

clean:
	rm -rf -- .pytest_cache .ruff_cache .ty_cache build dist htmlcov .coverage
	find src -maxdepth 1 -type d -name '*.egg-info' -exec rm -rf -- {} +
	find src tests -type d 		\( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache 		-o -name .ty_cache \) 		-prune -exec rm -rf -- {} +
	find src tests -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete
