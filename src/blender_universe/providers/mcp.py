from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from blender_universe.contracts.models import RuntimeConfig
from blender_universe.providers.blender_environment import allocate_loopback_port

if TYPE_CHECKING:
    from blender_universe.providers.blender_environment import BlenderEnvironment

BLENDKIT_TARGET_BLENDER_VERSION = "5.2.0"
MCP_TOOLSET_NAMES = frozenset({"blender", "blender_desktop", "blendkit-assets"})


@dataclass(frozen=True)
class McpBinding:
    name: str
    command: str
    capability_toolsets: tuple[str, ...] = ()
    arguments: tuple[str, ...] = ()
    environment: dict[str, str] = field(default_factory=dict)
    timeout_seconds: int = 60
    connect_timeout_seconds: int = 30


def build_mcp_bindings(
    *,
    toolsets: list[str],
    runtime: RuntimeConfig,
    blender_environment: BlenderEnvironment | None,
    restore_after_execution: bool = False,
) -> list[McpBinding]:
    bindings: list[McpBinding] = []
    blender_binding: McpBinding | None = None
    if set(toolsets) & {"blender", "blender_desktop"}:
        if blender_environment is None:
            raise ValueError("Blender toolsets require a running Blender Environment")
        blender_binding = blender_environment.binding(
            toolsets=toolsets,
            restore_after_execution=restore_after_execution,
        )
    blender_added = False
    for name in toolsets:
        if name in {"blender", "blender_desktop"} and not blender_added:
            assert blender_binding is not None
            bindings.append(blender_binding)
            blender_added = True
        elif name == "blendkit-assets":
            bindings.append(_blendkit_binding(runtime))
    return bindings


def preflight_mcp_providers(names: set[str], runtime: RuntimeConfig) -> None:
    if "blendkit-assets" not in names:
        return
    blendkit = runtime.blendkit
    if blendkit is None:
        raise ValueError("blendkit-assets MCP requires blendkit config")
    _require_command(str(blendkit.client_binary), "official Blendkit client binary")
    if not blendkit.auth_file.resolve().is_file():
        raise FileNotFoundError(f"Blendkit auth file is unavailable: {blendkit.auth_file}")
    if blendkit.proxy_url_env and not os.environ.get(blendkit.proxy_url_env):
        raise ValueError(
            f"required Blendkit proxy environment variable is unset: "
            f"{blendkit.proxy_url_env}"
        )
    blendkit.download_root.resolve().mkdir(parents=True, exist_ok=True)
    blendkit.state_dir.resolve().mkdir(parents=True, exist_ok=True)


def _require_command(command: str, label: str) -> None:
    candidate = Path(command)
    if candidate.is_absolute() or "/" in command:
        if not candidate.resolve().is_file():
            raise FileNotFoundError(f"{label} is unavailable: {command}")
    elif shutil.which(command) is None:
        raise FileNotFoundError(f"{label} is unavailable on PATH: {command}")


def _blendkit_binding(runtime: RuntimeConfig) -> McpBinding:
    blendkit = runtime.blendkit
    if blendkit is None:
        raise ValueError("blendkit-assets MCP requires blendkit config")
    client_port = allocate_loopback_port()
    service_port = allocate_loopback_port()
    stack_command = (
        sys.executable,
        "-m",
        "blender_universe.blendkit.stack",
    )
    environment = {
        "BLENDKIT_CLIENT_BIN": str(blendkit.client_binary.resolve()),
        "BLENDKIT_DOWNLOAD_ROOT": str(blendkit.download_root.resolve()),
        "BLENDKIT_AUTH_FILE": str(blendkit.auth_file.resolve()),
        "BLENDKIT_CLIENT_STATE_DIR": str(blendkit.state_dir.resolve()),
        "BLENDKIT_CLIENT_LOG": str((blendkit.state_dir / "client.log").resolve()),
        "BLENDKIT_CLIENT_PORT": str(client_port),
        "BLENDKIT_SERVICE_PORT": str(service_port),
        "BLENDKIT_SERVICE_URL": f"http://127.0.0.1:{service_port}",
        "BLENDKIT_STACK_COMMAND": json.dumps(stack_command),
        "BLENDKIT_PROXY_WHICH": "CUSTOM" if blendkit.proxy_url_env else "NONE",
        "BLENDKIT_TARGET_BLENDER_VERSION": BLENDKIT_TARGET_BLENDER_VERSION,
        "NO_PROXY": "127.0.0.1,localhost",
        "no_proxy": "127.0.0.1,localhost",
    }
    if blendkit.proxy_url_env:
        proxy = os.environ.get(blendkit.proxy_url_env)
        if not proxy:
            raise ValueError(
                f"required Blendkit proxy environment variable is unset: "
                f"{blendkit.proxy_url_env}"
            )
        for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
            environment[name] = proxy
    return McpBinding(
        name="blendkit-assets",
        command=sys.executable,
        capability_toolsets=("blendkit-assets",),
        arguments=("-m", "blender_universe.providers.blendkit_mcp"),
        environment=environment,
        timeout_seconds=900,
        connect_timeout_seconds=60,
    )
