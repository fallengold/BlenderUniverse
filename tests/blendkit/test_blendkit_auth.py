from __future__ import annotations

import json
import os
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from blender_universe.blendkit.auth import AuthError, AuthStore, AuthTokens, create_oauth_attempt
from blender_universe.blendkit.client import BlendkitClient


def test_oauth_attempt_uses_pkce_and_official_callback_port() -> None:
    attempt = create_oauth_attempt("http://127.0.0.1:62485")
    parsed = urlparse(attempt.authorization_url)
    query = parse_qs(parsed.query)

    assert len(attempt.verifier) == 128
    assert query["response_type"] == ["code"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["redirect_uri"] == ["http://localhost:62485/consumer/exchange/"]
    assert query["state"] == [attempt.state]
    assert "=" not in query["code_challenge"][0]


def test_oauth_attempt_rejects_non_whitelisted_port() -> None:
    with pytest.raises(AuthError) as exc:
        create_oauth_attempt("http://127.0.0.1:62585")
    assert exc.value.code == "oauth_port_invalid"


def test_auth_store_round_trip_status_and_clear(tmp_path: Path) -> None:
    store = AuthStore(tmp_path / "auth.json")
    tokens = AuthTokens("access", "refresh", int(time.time()) + 30 * 24 * 3600)

    store.save(tokens)

    assert store.load() == tokens
    assert store.status()["state"] == "credential_present"
    if os.name != "nt":
        assert store.path.stat().st_mode & 0o777 == 0o600
    serialized = json.dumps(store.status())
    assert "access" not in serialized
    assert "refresh" not in serialized
    store.clear()
    assert store.status()["state"] == "anonymous"


def test_auth_store_accepts_manual_single_line_api_key(tmp_path: Path) -> None:
    path = tmp_path / "auth.env"
    path.write_text("manual-api-key\n")
    store = AuthStore(path)

    tokens = store.load()

    assert tokens == AuthTokens("manual-api-key", "", 0)
    assert tokens.needs_refresh() is False
    assert store.status()["state"] == "credential_present"


@pytest.mark.asyncio
async def test_client_pkce_login_task_and_profile_verification(tmp_path: Path) -> None:
    verification: dict = {}
    login_ready = False
    profile_ready = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal verification, login_ready, profile_ready
        if request.url.path == "/oauth2/verification_data":
            verification = json.loads(request.content)
            login_ready = True
            return httpx.Response(200)
        if request.url.path == "/profiles/get_user_profile":
            profile_ready = True
            return httpx.Response(200, json={"task_id": "profile-task"})
        if request.url.path == "/report":
            tasks = []
            if login_ready:
                tasks.append(
                    {
                        "task_id": "login-task",
                        "task_type": "login",
                        "status": "finished",
                        "result": {
                            "access_token": "access-v1",
                            "refresh_token": "refresh-v1",
                            "expires_in": 3600,
                        },
                    }
                )
                login_ready = False
            if profile_ready:
                tasks.append(
                    {
                        "task_id": "profile-task",
                        "task_type": "profiles/get_user_profile",
                        "status": "finished",
                        "result": {"user": {"id": 7, "fullName": "Test User"}},
                    }
                )
                profile_ready = False
            return httpx.Response(
                200,
                json=tasks,
                headers={"Blendkit-Client-Version": "1.12.13"},
            )
        if request.url.path == "/addons/unsubscribe":
            return httpx.Response(200)
        return httpx.Response(404)

    store = AuthStore(tmp_path / "auth.json")
    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path / "search",
        auth_store=store,
        poll_interval=0,
    )
    attempt = create_oauth_attempt("http://127.0.0.1:62485")
    try:
        await client.register_oauth_attempt(attempt)
        tokens = await client.wait_for_login(timeout=1)
        store.save(tokens)
        profile = await client.get_user_profile()
    finally:
        await client.close()

    assert verification["code_verifier"] == attempt.verifier
    assert verification["state"] == attempt.state
    assert store.load().access_token == "access-v1"
    assert profile["user"]["id"] == 7


@pytest.mark.asyncio
async def test_client_refresh_rotates_stored_tokens(tmp_path: Path) -> None:
    refresh_requested = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal refresh_requested
        if request.url.path == "/refresh_token":
            payload = json.loads(request.content)
            assert payload["api_key"] == "access-old"
            assert payload["refresh_token"] == "refresh-old"
            refresh_requested = True
            return httpx.Response(200)
        if request.url.path == "/report":
            tasks = []
            if refresh_requested:
                tasks = [
                    {
                        "task_id": "refresh-task",
                        "task_type": "login",
                        "status": "finished",
                        "result": {
                            "access_token": "access-new",
                            "refresh_token": "refresh-new",
                            "expires_in": 3600,
                        },
                    }
                ]
                refresh_requested = False
            return httpx.Response(
                200,
                json=tasks,
                headers={"Blendkit-Client-Version": "1.12.13"},
            )
        if request.url.path == "/addons/unsubscribe":
            return httpx.Response(200)
        return httpx.Response(404)

    store = AuthStore(tmp_path / "auth.json")
    store.save(AuthTokens("access-old", "refresh-old", int(time.time()) + 1))
    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path / "search",
        auth_store=store,
        poll_interval=0,
    )
    try:
        await client.ensure_auth_current()
    finally:
        await client.close()

    assert store.load().access_token == "access-new"
    assert store.load().refresh_token == "refresh-new"
