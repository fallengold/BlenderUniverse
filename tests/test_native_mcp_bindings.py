"""Native runtimes receive the same selected stdio providers as Hermes."""
from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from blender_universe.contracts.benchmarks import load_benchmark
from blender_universe.contracts.models import load_runtime_config
from blender_universe.contracts.tasks import load_task
from blender_universe.providers.mcp import McpBinding
from blender_universe.runners.cc import ClaudeRunner
from blender_universe.runners.codex import CodexRunner, _mcp_overrides
from blender_universe.workspace import allocate_run_workspace


def _bindings():
    return [
        McpBinding(
            name='blender.special', command='/python with spaces',
            arguments=('-m', 'provider', 'quoted "argument"'),
            environment={'SERVICE_URL': 'http://127.0.0.1:8765', 'SPECIAL': 'line\n"two"'},
            connect_timeout_seconds=60, timeout_seconds=900,
        ),
        McpBinding(name='assets', command='python', connect_timeout_seconds=30,
                   timeout_seconds=1200),
    ]


def test_codex_mcp_config_is_native_toml():
    flags = _mcp_overrides(_bindings())
    config = tomllib.loads('\n'.join(flags[1::2]))['mcp_servers']
    assert set(config) == {'blender.special', 'assets'}
    for binding in _bindings():
        server = config[binding.name]
        assert server == {
            'command': binding.command, 'args': list(binding.arguments),
            'env': binding.environment,
            'startup_timeout_sec': binding.connect_timeout_seconds,
            'tool_timeout_sec': binding.timeout_seconds,
        }
    assert _mcp_overrides([]) == []


@pytest.mark.parametrize('runner_type', [CodexRunner, ClaudeRunner])
@pytest.mark.parametrize('with_mcp', [False, True])
def test_native_invocation_receives_selected_mcp_only(
    runtime_config_path, run_spec_path, monkeypatch, tmp_path, runner_type, with_mcp,
):
    from conftest import INTEGRATION_ROOT

    runtime = load_runtime_config(runtime_config_path)
    runtime.model.api_mode = "codex_responses"
    task = load_task(run_spec_path)
    workspace = allocate_run_workspace(
        run_root=runtime.runtime.run_root, task_path=run_spec_path, task=task,
        runtime=runtime, integration_root=INTEGRATION_ROOT,
        benchmark=load_benchmark(runtime.benchmark),
    )
    workspace.system_prompt_path('producer').parent.mkdir(parents=True, exist_ok=True)
    workspace.system_prompt_path('producer').write_text('Create the requested scene.')
    runner = runner_type(runtime, INTEGRATION_ROOT)
    monkeypatch.setattr(runner, '_command_prefix', lambda: ['native-cli'])
    monkeypatch.setattr(runner, '_export_trajectory', lambda **kwargs: None)
    monkeypatch.setattr(ClaudeRunner, '_environment', lambda *args: {})
    home = tmp_path / 'home'
    home.mkdir()
    bindings = _bindings() if with_mcp else []
    runner.prepare_home(
        home=home, workspace_root=workspace.root, system_prompt='scene',
        toolsets=['blender'], mcp_bindings=bindings,
    )
    captured = {}

    class Launched(Exception):
        pass

    def launch(command, **kwargs):
        captured.update(command=command, **kwargs)
        raise Launched

    module = 'codex' if runner_type is CodexRunner else 'cc'
    monkeypatch.setattr(f'blender_universe.runners.{module}.subprocess.Popen', launch)
    with pytest.raises(Launched):
        runner.invoke(
            home=home, workspace=workspace, query='Build a scene', skills=[],
            toolsets=['blender'], mcp_bindings=bindings, max_turns=3,
            log_path=home / 'console.log', role='producer', environment_id='test',
        )
    command = captured['command']
    if runner_type is CodexRunner:
        actual = [arg for arg in command if arg.startswith('mcp_servers=')]
        expected = [value for value in _mcp_overrides(bindings) if value.startswith('mcp_servers=')]
        assert actual == expected
        assert ('mcp_optional_startup_grace_ms=0' in command) == with_mcp
    elif with_mcp:
        config_path = Path(command[command.index('--mcp-config') + 1])
        config = json.loads(config_path.read_text(encoding='utf-8'))
        assert '--strict-mcp-config' in command
        assert config == {'mcpServers': {
            b.name: {'type': 'stdio', 'command': b.command, 'args': list(b.arguments),
                     'env': b.environment}
            for b in bindings
        }}
        assert captured['env']['MCP_TIMEOUT'] == '60000'
        assert captured['env']['MCP_TOOL_TIMEOUT'] == '1200000'
    else:
        assert '--mcp-config' not in command
        assert '--strict-mcp-config' not in command
        assert not (home / 'mcp.json').exists()
        assert captured['env'].get('MCP_TIMEOUT') is None
        assert captured['env'].get('MCP_TOOL_TIMEOUT') is None
