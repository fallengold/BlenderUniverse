from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import Annotated, Any, Literal, Sequence

import yaml
from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator, model_validator

STRICT = ConfigDict(extra="forbid")
DEFAULT_HERMES_ENVIRONMENT = {
    "HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS": "600",
    "HERMES_CODEX_TTFB_TIMEOUT_SECONDS": "600",
    "HERMES_STREAM_READ_TIMEOUT": "600",
}


class RuntimePathsConfig(BaseModel):
    model_config = STRICT
    uv: str = "uv"
    python: Path
    run_root: Path | None = None
    archive_root: Path | None = None


class ModelRuntimeConfig(BaseModel):
    model_config = STRICT
    id: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    api_key_env: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    api_mode: Literal["chat_completions", "codex_responses", "anthropic_messages"] = (
        "chat_completions"
    )
    context_length: int = Field(ge=64_000)
    max_output_tokens: int | None = Field(default=None, gt=0)
    temperature: float | None = Field(default=None, ge=0, le=2)
    top_p: float | None = Field(default=None, gt=0, le=1)
    top_k: int | None = Field(default=None, ge=-1)
    repetition_penalty: float | None = Field(default=None, ge=1)
    reasoning_effort: Literal["none", "low", "medium", "high", "xhigh", "max"] = "high"
    reasoning_summary: Literal["off", "auto"] = "off"
    preserve_reasoning: bool = False
    extra_body: dict[str, Any] = Field(default_factory=dict)


class SystemPromptConfig(BaseModel):
    model_config = STRICT
    text: str | None = Field(default=None, min_length=1)
    path: Path | None = None

    @model_validator(mode="after")
    def validate_source(self) -> SystemPromptConfig:
        if (self.text is None) == (self.path is None):
            raise ValueError("system_prompt requires exactly one of text or path")
        return self


class RetryConfig(BaseModel):
    model_config = STRICT
    attempts: int = Field(ge=1)
    base_delay_seconds: float = Field(gt=0)
    max_delay_seconds: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_delays(self) -> RetryConfig:
        if self.max_delay_seconds < self.base_delay_seconds:
            raise ValueError("retry max_delay_seconds must be >= base_delay_seconds")
        return self


class CompressionConfig(BaseModel):
    model_config = STRICT
    enabled: bool = True
    threshold: float = Field(default=0.50, gt=0, le=1.0)
    target_ratio: float = Field(default=0.20, ge=0.10, le=0.80)
    max_output_tokens: int = Field(default=65535, gt=0)
    protect_first_n: int = Field(default=2, ge=0)
    protect_last_n: int = Field(default=20, ge=1)
    # Floor of recent tokens a compaction keeps verbatim. A floor that nearly
    # matches the post-reserve budget leaves no room for the next tool result.
    keep_recent_tokens: int = Field(default=20000, ge=1)
    abort_on_summary_failure: bool = True
    supports_vision: bool | None = None
    in_place: bool | None = None


class HermesConfig(BaseModel):
    model_config = STRICT
    retry: RetryConfig
    environment: dict[Annotated[str, Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")], str] = (
        Field(default_factory=lambda: DEFAULT_HERMES_ENVIRONMENT.copy())
    )
    customized_terminal_tool_environment: dict[
        Annotated[str, Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")], str
    ] = Field(default_factory=dict)
    custom_prompt_cache_policy: Literal["session"] | None = None
    request_timeout_seconds: float | None = Field(default=None, gt=0)
    stale_timeout_seconds: float | None = Field(default=None, gt=0)
    compression: CompressionConfig = Field(default_factory=CompressionConfig)
    context_engine: Literal["default", "customized_3dagent"] = "default"

    @field_validator("context_engine", mode="before")
    @classmethod
    def normalize_context_engine(cls, value: str) -> str:
        return {"compressor": "default", "single-task": "customized_3dagent"}.get(value, value)

    @model_validator(mode="after")
    def validate_context_engine(self) -> HermesConfig:
        if self.context_engine == "customized_3dagent":
            if self.compression.in_place is False:
                raise ValueError("customized_3dagent requires compression.in_place=true")
            if not self.compression.abort_on_summary_failure:
                raise ValueError(
                    "customized_3dagent requires compression.abort_on_summary_failure=true"
                )
            if self.compression.protect_first_n < 1:
                raise ValueError("customized_3dagent requires compression.protect_first_n>=1")
        return self

    @field_validator("environment")
    @classmethod
    def merge_environment_defaults(cls, value: dict[str, str]) -> dict[str, str]:
        return {**DEFAULT_HERMES_ENVIRONMENT, **value}


class OpenClawConfig(BaseModel):
    """OpenClaw adapter knobs (``agent_runtime: openclaw``).

    ``retry`` mirrors the shared harness retry intent (see ``hermes.retry``) onto
    OpenClaw's embedded provider-retry *session setting* (``retry.provider.*`` in
    ``<state>/agents/<agent>/agent/settings.json``). OpenClaw already retries a
    rate-limited model call internally, but its backoff ceiling defaults to 60s;
    leaking the shared intent onto that budget keeps a throttled call backing off
    instead of failing the whole invocation. It is opt-in so a running batch can
    adopt it at a deliberate point rather than mid-wave.
    """

    model_config = STRICT
    retry: RetryConfig
    # Practical native compaction window; retain the provider context metadata.
    context_tokens: int | None = Field(default=None, gt=0)
    image_max_dimension_px: int | None = Field(default=None, gt=0)


class ClaudeConfig(BaseModel):
    """Claude Code adapter knobs (``agent_runtime: cc``).

    ``retry`` maps the shared retry intent onto cc's own transport retry
    (``CLAUDE_CODE_MAX_RETRIES``). cc counts *retries* while the shared config
    counts *attempts*, so the budget arrives as ``attempts - 1``. cc exposes no
    backoff-shape knob: ``base_delay_seconds`` / ``max_delay_seconds`` keep the
    other harnesses' schedules and cc keeps its internal backoff.
    """

    model_config = STRICT
    retry: RetryConfig


class CodexConfig(BaseModel):
    """Codex adapter knobs (``agent_runtime: codex``).

    ``retry`` maps the shared retry intent onto codex-cli's own provider retry
    knobs (``model_providers.<id>.request_max_retries`` / ``stream_max_retries``).
    Codex retries at the transport layer before it ever exits, so without this
    wiring the pipeline's attempt budget had no effect until Codex had already
    exhausted its defaults. ``attempts`` counts total attempts here and Codex
    counts retries, hence ``attempts - 1``.

    Codex exposes no backoff-shape setting: ``base_delay_seconds`` and
    ``max_delay_seconds`` are replayed onto the other harnesses only, and the
    schedule stays Codex's internal exponential backoff.
    """

    model_config = STRICT
    retry: RetryConfig


class BlenderConfig(BaseModel):
    model_config = STRICT
    project_dir: Path
    executable: Path
    display_size: tuple[int, int]
    render_policy: Literal["any", "cycles_only"] = "any"
    code_error_recovery: Literal["document", "none"] = "document"
    command_timeout_seconds: int = Field(default=900, ge=60)

    @model_validator(mode="after")
    def validate_display_size(self) -> BlenderConfig:
        width, height = self.display_size
        if not 640 <= width <= 7680 or not 480 <= height <= 4320:
            raise ValueError("blender.display_size is outside the supported range")
        return self


class BlendkitConfig(BaseModel):
    model_config = STRICT
    client_binary: Path
    download_root: Path
    auth_file: Path
    state_dir: Path
    proxy_url_env: str | None = Field(default=None, pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")


class InvocationBudget(BaseModel):
    model_config = STRICT
    max_turns: int = Field(gt=0)
    timeout_seconds: int = Field(ge=60)


class RoleStage(BaseModel):
    model_config = STRICT
    system_prompt: SystemPromptConfig
    skills: list[Path] | None = None
    skill_loading: Literal["preload", "none", "catalog"] = "preload"
    toolsets: list[str]
    model: ModelRuntimeConfig | None = None


class ProducerStage(RoleStage):
    initial: InvocationBudget
    repair: InvocationBudget


class CritiqueStage(RoleStage):
    max_rounds: int = Field(ge=1)
    max_turns: int = Field(gt=0)
    timeout_seconds: int = Field(ge=60)


class WorkflowConfig(BaseModel):
    model_config = STRICT
    producer: ProducerStage
    critique: CritiqueStage | None = None


class EvaluationRuntimeConfig(BaseModel):
    model_config = STRICT
    evaluator: dict[str, object] | None = None
    timeout_seconds: int = Field(default=300, ge=1)
    device: Literal["cpu", "cuda"] = "cpu"


class RuntimeConfig(BaseModel):
    model_config = STRICT
    schema_version: Literal[2] = 2
    benchmark: Path
    runtime: RuntimePathsConfig
    model: ModelRuntimeConfig
    hermes: HermesConfig
    openclaw: OpenClawConfig | None = None
    codex: CodexConfig | None = None
    cc: ClaudeConfig | None = None
    blender: BlenderConfig
    blendkit: BlendkitConfig | None = None
    workflow: WorkflowConfig
    evaluation: EvaluationRuntimeConfig | None = None
    agent_runtime: Literal["hermes", "codex", "openclaw", "cc"] = "hermes"
    # Controller-level retry for one harness invocation (provider throttling).
    # Defaults to a single attempt: a plain run must not silently repeat an
    # invocation. Campaigns that cannot afford to lose a task opt in explicitly
    # (see the invocation-retry recipe in ``configs/README.md``).
    invocation_retry_attempts: int = Field(default=1, ge=1)
    invocation_retry_base_delay_seconds: float = Field(default=30.0, gt=0)
    invocation_retry_max_delay_seconds: float = Field(default=300.0, gt=0)

    @model_validator(mode="after")
    def validate_invocation_retry(self) -> RuntimeConfig:
        if (
            self.invocation_retry_max_delay_seconds
            < self.invocation_retry_base_delay_seconds
        ):
            raise ValueError(
                "invocation_retry_max_delay_seconds must be >= "
                "invocation_retry_base_delay_seconds"
            )
        return self

    _config_dir: Path | None = PrivateAttr(default=None)

    @property
    def config_dir(self) -> Path | None:
        return self._config_dir

    def model_for(self, role: str) -> ModelRuntimeConfig:
        stage = getattr(self.workflow, role)
        return self.model if stage is None or stage.model is None else stage.model


def schema_document(name: str) -> dict[str, object]:
    path = files("blender_universe").joinpath(
        "contracts", "schemas", f"{name}.schema.json"
    )
    return json.loads(path.read_text(encoding="utf-8"))


def validate_document(document: object, schema_name: str) -> None:
    validator = Draft202012Validator(schema_document(schema_name))
    errors = sorted(validator.iter_errors(document), key=lambda error: list(error.path))
    if errors:
        detail = "; ".join(error.message for error in errors)
        raise ValueError(f"{schema_name} schema validation failed: {detail}")


def _deep_merge(base: object, overlay: object) -> object:
    """Recursively merge overlay onto base. Scalars and lists are replaced."""
    if isinstance(base, dict) and isinstance(overlay, dict):
        merged = dict(base)
        for key, value in overlay.items():
            merged[key] = _deep_merge(merged[key], value) if key in merged else value
        return merged
    return overlay


def _load_composed_document(path: Path) -> dict:
    """Load a config document, resolving its optional `include` parents first.

    `include` is a loader-level composition directive (not part of the validated
    schema): listed documents are merged in order, then the current document is
    merged on top, so the including file always wins. Paths are relative to the
    including file.
    """
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"runtime config must be a mapping: {path}")
    includes = document.pop("include", None)
    if includes is None:
        return document
    if not isinstance(includes, list) or not all(isinstance(item, str) for item in includes):
        raise ValueError(f"include must be a list of paths: {path}")
    merged: dict = {}
    for item in includes:
        parent = (path.resolve().parent / item).resolve()
        merged = _deep_merge(merged, _load_composed_document(parent))
    return _deep_merge(merged, document)


def load_runtime_config(path: Path, overlays: Sequence[Path] = ()) -> RuntimeConfig:
    document = _load_composed_document(path)
    for overlay in overlays:
        document = _deep_merge(document, _load_composed_document(overlay))
    validate_document(document, "runtime-config")
    runtime = RuntimeConfig.model_validate(document)
    config_root = path.resolve().parent

    def resolve(value: Path) -> Path:
        return value.resolve() if value.is_absolute() else (config_root / value).resolve()

    runtime.runtime.python = resolve(runtime.runtime.python)
    if runtime.runtime.run_root is not None:
        runtime.runtime.run_root = resolve(runtime.runtime.run_root)
    if runtime.runtime.archive_root is not None:
        runtime.runtime.archive_root = resolve(runtime.runtime.archive_root)
    benchmark = resolve(runtime.benchmark)
    runtime.benchmark = benchmark / "benchmark.yaml" if benchmark.is_dir() else benchmark
    runtime.blender.project_dir = resolve(runtime.blender.project_dir)
    runtime.blender.executable = resolve(runtime.blender.executable)
    if runtime.blendkit is not None:
        runtime.blendkit.client_binary = resolve(runtime.blendkit.client_binary)
        runtime.blendkit.download_root = resolve(runtime.blendkit.download_root)
        runtime.blendkit.auth_file = resolve(runtime.blendkit.auth_file)
        runtime.blendkit.state_dir = resolve(runtime.blendkit.state_dir)
    for role in ("producer", "critique"):
        stage = getattr(runtime.workflow, role)
        if stage is None:
            continue
        prompt_path = stage.system_prompt.path
        if prompt_path is not None and not prompt_path.is_absolute():
            stage.system_prompt.path = resolve(prompt_path)
    runtime._config_dir = config_root
    return runtime


def system_prompt_template(source: SystemPromptConfig) -> str:
    if source.text is not None:
        return source.text.strip()
    assert source.path is not None
    return source.path.read_text(encoding="utf-8").strip()


def render_system_prompt(source: SystemPromptConfig) -> str:
    return system_prompt_template(source)
