"""Explicit sampling reaches the HTTP body without changing default requests."""
import json

import httpx
import pytest
import yaml
from openai import OpenAI

from conftest import INTEGRATION_ROOT
from blender_universe.contracts.models import load_runtime_config
from blender_universe.runners.hermes import HermesRunner


@pytest.mark.parametrize('sampling', [{}, {'temperature': 1.0, 'top_p': 0.95, 'top_k': 20}, {'temperature': 0.0, 'top_p': 0.95, 'top_k': 20}, {'temperature': 0.0, 'top_p': 0.95, 'top_k': 20, 'repetition_penalty': 1.05}])
@pytest.mark.parametrize('cache_policy', [None, 'session'])
def test_sampling_reaches_http_body(runtime_config_path, tmp_path, sampling, cache_policy):
    from agent.transports.chat_completions import ChatCompletionsTransport
    from hermes_cli.runtime_provider import _custom_provider_request_overrides

    document = yaml.safe_load(runtime_config_path.read_text())
    document['model'].update(sampling)
    if cache_policy:
        document['hermes']['custom_prompt_cache_policy'] = cache_policy
    runtime_config_path.write_text(yaml.safe_dump(document))
    runtime = load_runtime_config(runtime_config_path)
    home = tmp_path / 'profile'
    HermesRunner(runtime, INTEGRATION_ROOT).prepare_home(
        home=home, workspace_root=tmp_path, system_prompt='Build a scene.',
        toolsets=[], mcp_bindings=[],
    )
    profile = yaml.safe_load((home / 'config.yaml').read_text())
    provider = profile['custom_providers'][0]
    overrides = _custom_provider_request_overrides(provider)
    kwargs = ChatCompletionsTransport().build_kwargs(
        model=runtime.model.id,
        messages=[{'role': 'user', 'content': 'test'}],
        request_overrides=overrides,
    )
    bodies = []
    def respond(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={
            'id': 'test', 'object': 'chat.completion', 'created': 0,
            'model': 'test', 'choices': [],
        })
    with OpenAI(api_key='test', base_url='http://test/v1',
                http_client=httpx.Client(transport=httpx.MockTransport(respond))) as client:
        client.chat.completions.create(**kwargs)
    for name in ('temperature', 'top_p', 'top_k', 'repetition_penalty'):
        if name in sampling:
            assert bodies[0][name] == sampling[name]
        else:
            assert name not in bodies[0]
    assert ('prompt_cache_key' in bodies[0]) == (cache_policy == 'session')
