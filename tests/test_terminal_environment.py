"""Config-to-terminal integration for arbitrary operator-supplied variables."""

import shlex
import sys
from pathlib import Path

import pytest
import yaml

import blender_universe
from blender_universe.contracts.models import load_runtime_config
from blender_universe.runners.hermes import HermesRunner


def test_custom_variables_reach_real_terminal_and_cli(runtime_config_path, tmp_path, monkeypatch):
    from hermes_cli.config import _expand_env_vars
    from tools.environments.local import LocalEnvironment

    document = yaml.safe_load(runtime_config_path.read_text())
    document['hermes']['customized_terminal_tool_environment'] = {
        'CUSTOM_DATASET': 'path with spaces',
        # Explicit credentials must survive Hermes' default provider-key filter.
        'OPENAI_API_KEY': 'explicit-terminal-only-fixture',
        'EMPTY_SETTING': '',
    }
    runtime_config_path.write_text(yaml.safe_dump(document))
    monkeypatch.setenv('HOST_ONLY_SECRET', 'must-not-be-inherited')
    runtime = load_runtime_config(runtime_config_path)
    home = tmp_path / 'hermes'
    runner = HermesRunner(runtime, Path(blender_universe.__file__).parent)
    runner.prepare_home(home=home, workspace_root=tmp_path, system_prompt='fixture',
                        toolsets=['terminal'], mcp_bindings=[])
    terminal = _expand_env_vars(yaml.safe_load((home / 'config.yaml').read_text()))['terminal']
    assert terminal['clean_environment'] is True
    probe = tmp_path / 'probe.py'
    probe.write_text('import sys\nsys.path = ' + repr(sys.path) + '\n' + '''
import os
assert os.environ['CUSTOM_DATASET'] == 'path with spaces'
assert os.environ['OPENAI_API_KEY'] == 'explicit-terminal-only-fixture'
assert os.environ['EMPTY_SETTING'] == ''
assert 'HOST_ONLY_SECRET' not in os.environ
assert not any(name.lower() in {'http_proxy', 'https_proxy', 'all_proxy'} for name in os.environ)
print('terminal variables verified')
''')
    environment = LocalEnvironment(cwd=str(tmp_path), timeout=30,
                                   env=terminal['environment'], clean_environment=True)
    try:
        result = environment.execute(shlex.join([sys.executable, str(probe)]))
        assert result['returncode'] == 0, result['output']
    finally:
        environment.cleanup()


@pytest.mark.parametrize('custom', [{'INVALID-NAME': 'x'}, {'VALUE': 123}, {'VALUE': None}])
def test_custom_environment_requires_valid_names_and_strings(runtime_config_path, custom):
    document = yaml.safe_load(runtime_config_path.read_text())
    document['hermes']['customized_terminal_tool_environment'] = custom
    runtime_config_path.write_text(yaml.safe_dump(document))
    with pytest.raises(ValueError):
        load_runtime_config(runtime_config_path)


def test_custom_environment_omitted_defaults_empty(runtime_config_path):
    assert load_runtime_config(runtime_config_path).hermes.customized_terminal_tool_environment == {}


def test_custom_terminal_values_override_defaults(tmp_path):
    from tools.environments.local import _make_run_env
    from blender_universe.runners.hermes import _terminal_environment
    environment = _terminal_environment(tmp_path, tmp_path, tmp_path, tmp_path / 'blender',
                                        LANG='C', CUSTOM_OPTION='enabled')
    terminal = _make_run_env(environment, clean_environment=True)
    assert terminal['LANG'] == 'C'
    assert terminal['CUSTOM_OPTION'] == 'enabled'
