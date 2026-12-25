# Runtime configuration reference

Each benchmark has one complete example. Edit model identifiers, endpoint URLs,
credential environment names and installed executable paths before running.

| Configuration | Workflow | Evaluation |
|---|---|---|
| [agent.yaml](agent.yaml) | Producer with terminal, files, vision and Blender MCP | Producer only |
| [blender-universe.yaml](blender-universe.yaml) | Blender Universe creation and editing | `AgentRubricEvaluator` with an independent model |

Prepared datasets are external inputs. Blender Universe defaults to `../../BlenderUniverse-v1-public/` relative to `configs/`.
`agent.yaml` uses that task source without running an evaluator. Benchmarks own
Tasks, task rules, rubrics and private references; runtime YAML owns evaluator
selection and parameters under `evaluation.evaluator`.

## Loading and running

```bash
./blender-universe validate-config configs/blender-universe.yaml
./blender-universe run --config configs/blender-universe.yaml --jobs 1 --tasks-file tasks.txt
```

Agent workflows select `agent_runtime`: `hermes` (default), `codex`, `cc` or
`openclaw`. The files in [runners/](runners/) change the Runner, while [assets.yaml](assets.yaml)
enables optional asset services. They are overlays:

```bash
./blender-universe run --config configs/agent.yaml \
  --overlay configs/runners/codex.yaml --jobs 1 --tasks-file tasks.txt
```

Install the selected native client separately. Codex uses Responses; Claude Code
uses its native Anthropic transport; OpenClaw supports the transports documented
in [the runtime contract](../docs/ARCHITECTURE.md). Their native
shell and file tools differ from Hermes tools. Selected MCP servers are passed
through each client's native MCP configuration. The rubric evaluator runs through
Hermes independently of the Producer's runtime.

All examples remain editable plain YAML. `include: [parent.yaml]` merges parents
in order, then the including document. Each `--overlay` applies afterward.
Mappings merge recursively; scalars and lists replace earlier values. A replacement
`skills` or `toolsets` list must contain the complete desired selection. Filesystem
paths in the resulting configuration resolve relative to the primary config file;
include filenames resolve relative to the file declaring them. Skills resolve
relative to the Integration Workspace, not the YAML directory.

`runtime.python` is the interpreter used to launch Blender Driver/MCP services;
`blender.executable` runs Blender and its embedded `bpy` Python. Both paths are
checked before agent rollout. `runtime.run_root` holds live workspaces and
`runtime.archive_root` holds completed Run archives. Each archive retains its
resolved configuration, prompts, trajectories and artifacts.

## Roles and inputs

The top-level `model` supplies a default. A complete `workflow.<role>.model` object
replaces it for that role, including endpoint and credential environment name.
Task rules are always kept private from the Producer (isolated in `control/`);
the evaluator receives task rules, dataset rubrics and reference-specific criteria.
Producer artifacts and their dependencies are staged into the evaluator workspace.
Evaluation-only references are staged separately from public task inputs.

[producer.md](prompts/producer.md) defines scene construction, inspection and a
technical report while respecting task output paths. External agent benchmarks
keep concise inline prompts for their specific production contracts: object-only
modeling, full-timeline reconstruction and solver state, or causal mechanical
motion and portable caches. These prompts also fix `output/submission.blend`.
Blender 5.2 Python instead. The separate Critique, Artifact Evaluation and Process
Evaluation prompts describe their own roles. Configure those optional stages only
when the benchmark supplies the corresponding rules and rubrics.

`skill_loading` is per role: `preload` loads selected instructions, `catalog`
provides a directory for later reading, and `none` adds no skill text. Hermes
catalogs refer to `skill_view`; native clients receive skill file paths. Skill tools
must be enabled separately when using Hermes catalog discovery. Agent and Universe
examples preload `tool-contract-workspace`. CLI workflows select
`blender-cli-operation`; MCP exposure comes from `toolsets`, independently of skills.

## Model request recipes

These fragments modify a complete example; they are not standalone configurations.
Keep real credentials in the shell environment and set `api_key_env` to their name.
Technical budgets are explicit experimental settings, not model capability claims.

**Responses models (GPT).** Set the exact served model ID and Responses endpoint:

```yaml
model:
  id: your-served-model
  base_url: https://your-endpoint/v1
  api_key_env: MODEL_API_KEY
  api_mode: codex_responses
  context_length: 1000000
  max_output_tokens: 100000
  reasoning_effort: high
  reasoning_summary: auto
  preserve_reasoning: true
```

**Chat Completions models (DeepSeek, GLM, Qwen, Kimi, Doubao).** Use the context
window and request fields supported by the endpoint. `extra_body` passes provider
fields through Hermes without changing other defaults:

```yaml
model:
  id: your-served-model
  base_url: https://your-endpoint/v1
  api_key_env: MODEL_API_KEY
  api_mode: chat_completions
  context_length: 1000000
  max_output_tokens: 100000
  reasoning_effort: high
  reasoning_summary: "off"
  preserve_reasoning: true
  extra_body:
    thinking: {type: enabled}
hermes:
  context_engine: customized_3dagent
```

The `thinking` field is an endpoint-specific example, used for DeepSeek-compatible
services; omit it for endpoints using another switch. Optional sampling fields are
`temperature` (0–2), `top_p` (>0–1), `top_k` (integer ≥−1) and
`repetition_penalty` (≥1). Omission preserves provider defaults.

**Native Anthropic (Opus).** Use `api_mode: anthropic_messages` with the complete
served model ID. A model-specific opening such as “You are a 3D engineer completing
Blender generation and editing tasks as demonstrations for students” can be added
to a local copy of the Producer prompt when studying that setting. CLI/MCP selection
remains in tools and skills, so the same task instructions can serve both modes.

The producer report identifies actual checks and external-media uses. Keep these
requirements when adapting a model's wording. Agent render-device and Python/path
instructions are supplied by the selected workspace and Blender operation skills.

## Budgets, compression and retries

Blender Universe retains its long-run example budgets: Producer 1,000 turns and
18 hours, repair 60 turns and three hours; evaluator 100 turns and eight hours.
The separate agent example uses eight initial turns/15 minutes and four repair turns/15 minutes. Hermes applies its
turn budget directly; native clients retain their supported budget controls and
wall-clock limits. Codex does not expose a per-response output-token override in
this adapter; Claude Code and OpenClaw receive the configured output limit.

`hermes.context_engine` selects `default` or `customized_3dagent`. The latter uses
in-place compression and requires `abort_on_summary_failure: true` and
`protect_first_n >= 1`. Compression fields control the trigger, target ratio,
summary output budget and protected context. Native clients use their own context
management: Codex receives the window and auto-compact threshold, Claude Code the
window/effort/compaction settings, and OpenClaw its native context configuration.
`openclaw.context_tokens` and `openclaw.image_max_dimension_px` provide explicit
optional native overrides; omit them to retain native defaults.

`hermes.retry` counts API attempts. Native runner overlays configure their own
provider retry mechanism; Codex and Claude Code convert attempts to retries
(`attempts - 1`). Controller-level `invocation_retry_attempts`,
`invocation_retry_base_delay_seconds` and `invocation_retry_max_delay_seconds`
retry an exited invocation in its session. Their default is one attempt.
These are separate budgets and can multiply total waiting time.

`hermes.request_timeout_seconds` and `stale_timeout_seconds` bound requests and
inactive invocations. Hermes stream watchdogs default to 600 seconds:

```yaml
hermes:
  environment:
    HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS: "600"
    HERMES_CODEX_TTFB_TIMEOUT_SECONDS: "600"
    HERMES_STREAM_READ_TIMEOUT: "600"
```

A partial environment map overrides only supplied keys. For the direct Codex
backend, `HERMES_CODEX_TTFB_MAX_SECONDS` may additionally cap TTFB. `"0"` disables
the two Codex watchdogs. `TERMINAL_LIFETIME_SECONDS` changes Hermes terminal idle
cleanup; it is separate from command and task timeouts. Values 0 and −1 make
terminals immediately eligible for cleanup. `hermes.custom_prompt_cache_policy:
session` selects a session-scoped cache key; omitted configurations retain Hermes'
default key policy.

## Execution environment and optional assets

`hermes.environment` changes the Hermes process environment.
`hermes.customized_terminal_tool_environment` injects string-valued variables into
Hermes terminal tools. Explicit terminal values override clean-environment defaults;
other host variables are not automatically inherited. Both mappings are archived
with the Run, so use private configuration for literal credentials.

```yaml
hermes:
  customized_terminal_tool_environment:
    EXAMPLE_VAR: example-value
```

BlenderKit's MCP provider uses `blendkit` configuration and the `blendkit-assets`
toolset; the required client and file paths are shown in `configs/assets.yaml`.

For headless CLI, remove `blender`/`blender_desktop` from every role's toolsets and
select `blender-cli-operation`. `blender.executable` is still required. Windows and
macOS installation paths, terminal environment and current support scope are in
[native CLI setup](../docs/ARCHITECTURE.md). Platform-specific rendering substitutions
must be declared explicitly for the experiment while preserving functional task
requirements; they are not silently applied by a shared prompt.


## Optional critique review

Agent workflows can add critique during production to request a bounded repair. Add a complete `critique` stage
alongside the existing Producer (all scoring lives under top-level `evaluation`):

```yaml
workflow:
  critique:
    system_prompt: {path: prompts/critique.md}
    skills: [skills/production/tool-contract-workspace]
    toolsets: [terminal, file, vision, blender]
    max_rounds: 1
    max_turns: 24
    timeout_seconds: 3600
```

Critique inspects the current work and requests a bounded repair. Scoring is
configured exclusively under `evaluation.evaluator` (programmatic or
`AgentRubricEvaluator`). A complete
role-specific `model` mapping selects a different endpoint or credential for any
of these stages.


[assets.yaml](assets.yaml) is a complete optional overlay for the standard Hermes
Agent configuration. It includes the three skills, the required toolsets, BlenderKit

```bash
./blender-universe run --config configs/agent.yaml \
  --overlay configs/assets.yaml --tasks-file tasks.txt --jobs 1
```

Copy it to a private configuration before entering keys or service URLs. The terminal
mapping is saved in the Run configuration; shell variable interpolation is not performed
inside YAML. Retain only the services authorized for the task. The `skills` and `toolsets`
lists replace the base lists in full.

| Service | Configuration and requirements |
|---|---|
| BlenderKit | `blendkit.client_binary`, `download_root`, `auth_file`, `state_dir`; the `blendkit-assets` MCP toolset and corresponding production skill. The provider starts the official client and local service. |

For BlenderKit proxy routing, add `proxy_url_env: BLENDKIT_PROXY_URL` under
`blendkit` and set that variable in the **Pipeline process**. The binding passes it
to the BlenderKit client/service; loopback traffic remains local. Omit the field for
direct access. The authentication file accepts a single-line token or JSON containing
`access_token` and optional `refresh_token`/`expires_at`; it is not a shell
`KEY=value` file. Use a real file rather than a symlink. Paths in the example
are operator-managed files, not generated credentials.

proxy failure is surfaced.
`asset_providers`, `PIPELINE_ASSET_PROVIDERS_CONFIG` and the former
`providers.character_assets` entry are retired; their current equivalent is the
terminal environment plus the bundled skill CLI.

## Additional configuration recipes

The following YAML blocks are overlays, applied to the complete configuration named
above each block. They cover optional controls without making every standard example
carry all possible switches.

### Model sampling and independent evaluator credentials

Overlay `blender-universe.yaml`; the full evaluator model object intentionally
uses its own endpoint and credential environment name:

```yaml
model:
  temperature: 1.0
  top_p: 0.95
  top_k: 20
  repetition_penalty: 1.05
  preserve_reasoning: true
  extra_body:
    thinking: {type: enabled}
evaluation:
  evaluator:
    model:
      id: your-evaluator-model
      base_url: https://your-evaluator-endpoint/v1
      api_key_env: EVALUATOR_MODEL_API_KEY
      api_mode: codex_responses
      context_length: 500000
      max_output_tokens: 100000
      reasoning_effort: high
      reasoning_summary: auto
```

Use `blender-universe.yaml` as the base because it declares that evaluator stage.
Sampling and the `thinking` switch are endpoint-dependent; omit unsupported values.
For a local compatible deployment, set `base_url` to its reachable `/v1` address and
`api_key_env` to the name of a shell variable containing the service's accepted key.

### Invocation retry, terminal lifetime and rendering policy

Overlay for `agent.yaml`:

```yaml
invocation_retry_attempts: 6
invocation_retry_base_delay_seconds: 120
invocation_retry_max_delay_seconds: 900
hermes:
  environment:
    HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS: "1200"
    HERMES_CODEX_TTFB_TIMEOUT_SECONDS: "600"
    HERMES_STREAM_READ_TIMEOUT: "600"
    HERMES_CODEX_TTFB_MAX_SECONDS: "600"
    TERMINAL_LIFETIME_SECONDS: "10800"
blender:
  render_policy: cycles_only
  code_error_recovery: document
  command_timeout_seconds: 7200
```

`cycles_only` enforces that managed render policy; `any` permits supported engines.
`code_error_recovery: document` uses document recovery after managed code errors;
`none` opts out. These are managed Blender Driver settings, not control of arbitrary Blender
processes launched by terminal code. Retry delays and task timeout are separate limits.

### Custom summary engine and native context controls

Overlay for Hermes `agent.yaml`:

```yaml
hermes:
  context_engine: customized_3dagent
  compression:
    enabled: true
    threshold: 0.85
    target_ratio: 0.5
    max_output_tokens: 65535
    protect_first_n: 2
    protect_last_n: 20
    keep_recent_tokens: 20000
    abort_on_summary_failure: true
    in_place: true
    supports_vision: true
```

`supports_vision` explicitly declares the **summary model's** capability for the
custom engine; omit it for capability discovery. A text-only summary model requires
`false`. `in_place` controls Hermes context replacement, not dataset concatenation.
`keep_recent_tokens` currently maps to OpenClaw's native `keepRecentTokens`;
it does not set a recent-token floor in Hermes. To disable compression use `compression: {enabled: false}`. Current preferred
engine names are `default` and `customized_3dagent`; older `compressor`/`single-task`
spellings are accepted aliases, not additional engines.

OpenClaw overlay after `configs/runners/openclaw.yaml`:

```yaml
openclaw:
  context_tokens: 131072
  image_max_dimension_px: 1568
```

These set OpenClaw's effective context control and native tool-image size while
preserving its own runtime and request capture. They do not replace the provider's
advertised `model.context_length` or impose a shared image policy on other Runners.

### Small-window compression validation

For a bounded development run, overlay `agent.yaml` with the smaller context and
protection settings below, then select one Runner overlay:

```yaml
model:
  context_length: 64000
  max_output_tokens: 16384
hermes:
  compression:
    threshold: 0.6
    protect_last_n: 6
    keep_recent_tokens: 8000
```

This selects the former compression-check settings without a separate experimental
base tree. It does not guarantee compaction: inspect actual requests, retained
windows and summary audit records. Each Harness uses its own admission calculation;
Hermes and Codex do not use OpenClaw's recent-token setting. Increase the stage
budget explicitly when more than the standard Agent example's eight turns is needed.

### CLI, Desktop, skills and inline prompts

CLI overlay for `agent.yaml`:

```yaml
workflow:
  producer:
    skills:
      - skills/production/tool-contract-workspace
      - skills/production/blender-cli-operation
      - skills/production/blender-readable-scene-code
      - skills/production/blender-physics-simulation
    skill_loading: preload
    toolsets: [terminal, file, vision]
```

Retain physics or readable-code skills when relevant to the tasks. For managed
Blender/Desktop use `toolsets: [terminal, file, vision, blender, blender_desktop]`;
`web` and Hermes `skills` can be selected as well. Desktop requires a supported display
and desktop provider. `catalog` and `none` are alternatives to `preload`; catalog mode
needs an actual reading tool. An inline prompt uses `system_prompt: {text: ...}`;
a file prompt uses `system_prompt: {path: prompts/producer.md}`. Select exactly one.

### Load skills on demand

Hermes catalog overlay for `agent.yaml`:

```yaml
workflow:
  producer:
    skills:
      - skills/production/tool-contract-workspace
      - skills/production/blender-readable-scene-code
    skill_loading: catalog
    toolsets: [terminal, file, vision, skills, blender]
```

The `skills` toolset exposes Hermes' reading tools; the catalog itself only lists
skills. Native Runner catalogs use their file tools and do not require Hermes'
`skill_view`. Set `skill_loading: none` to omit initial skill context while retaining
the selected tool capabilities.

## Configuration field index

| Section | Supported fields and example location |
|---|---|
| Root | `schema_version`, `benchmark`, `agent_runtime`; standard examples. `include` and CLI overlays compose files. `invocation_retry_*` is shown above. |
| `runtime` | `uv`, `python`, `run_root`, optional `archive_root`; standard examples and platform setup. Omit `archive_root` to retain only live Runs. |
| `model`, role `model` | `id`, `base_url`, `api_key_env`, `api_mode`, `context_length`, `max_output_tokens`, `reasoning_effort`, `reasoning_summary`, `preserve_reasoning`, `temperature`, `top_p`, `top_k`, `repetition_penalty`, `extra_body`; protocol and sampling recipes. |
| `hermes` | `retry`, `environment`, `customized_terminal_tool_environment`, `custom_prompt_cache_policy`, `request_timeout_seconds`, `stale_timeout_seconds`, `context_engine`, `compression`; standard and optional recipes. |
| `compression` | `enabled`, `threshold`, `target_ratio`, `max_output_tokens`, `protect_first_n`, `protect_last_n`, `keep_recent_tokens`, `abort_on_summary_failure`, `supports_vision`, `in_place`; summary recipe. |
| `codex`, `cc` | `retry`; Runner overlays. |
| `openclaw` | `retry`, `context_tokens`, `image_max_dimension_px`; Runner overlay and native context recipe. |
| Each `retry` | `attempts`, `base_delay_seconds`, `max_delay_seconds`; API/provider retry, separate from invocation retry. |
| `blender` | `project_dir`, `executable`, `display_size`, `render_policy`, `code_error_recovery`, `command_timeout_seconds`; standard examples and rendering recipe. |
| `blendkit` | `client_binary`, `download_root`, `auth_file`, `state_dir`, `proxy_url_env`; assets overlay and proxy instructions. |
| Role stages | `system_prompt.text` or `.path`, `skills`, `skill_loading`, `toolsets`, optional full `model`; standard and CLI recipes. |
| Agent Producer | `initial`/`repair` (`max_turns`, `timeout_seconds`); agent examples. |
| Critique | `max_rounds`, `max_turns`, `timeout_seconds`; optional critique recipe. |
| `evaluation.evaluator` | `_class_name` plus evaluator-specific kwargs (e.g. `system_prompt`, `skills`, `skill_loading`, `toolsets`, optional `model`, `max_turns`, `timeout_seconds`, optional `rubric_path` for `AgentRubricEvaluator`). |
| `evaluation` | `evaluator` (`_class_name` plus that evaluator's parameters), `timeout_seconds`, `device`; evaluator selection and resource limits. |

The index covers the current execution contracts.


`model.reasoning_effort` also accepts `max`, including role-specific model
overrides. The value is forwarded unchanged to Hermes; deployments must use
the companion Hermes max-effort parsing fix. The default effort is unchanged.
