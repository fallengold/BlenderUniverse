from __future__ import annotations

import asyncio
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from blender_universe.blendkit.auth import AuthStore
from blender_universe.blendkit.client import BlendkitClient


@pytest.mark.asyncio
async def test_search_uses_official_client_task_protocol_and_bounded_query(tmp_path: Path) -> None:
    requests: list[httpx.Request] = []
    report_count = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal report_count
        requests.append(request)
        if request.url.path == "/report":
            report_count += 1
            if report_count == 1:
                return httpx.Response(200, json=[], headers={"Blendkit-Client-Version": "1.12.13"})
            return httpx.Response(
                200,
                headers={"Blendkit-Client-Version": "1.12.13"},
                json=[
                    {
                        "task_id": "search-task",
                        "task_type": "search",
                        "status": "finished",
                        "result": {"results": [{"assetType": "model", "id": "version"}]},
                    }
                ],
            )
        if request.url.path == "/assets/search":
            return httpx.Response(200, json={"task_id": "search-task"})
        return httpx.Response(404)

    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path / "search",
        poll_interval=0,
    )
    try:
        result = await client.search_models("wood chair", 4)
    finally:
        await client.close()

    assert result == [{"assetType": "model", "id": "version"}]
    search_request = next(request for request in requests if request.url.path == "/assets/search")
    payload = json.loads(search_request.content)
    assert payload["asset_type"] == "model"
    assert payload["page_size"] == 4
    query_url = urlparse(payload["urlquery"])
    assert query_url.scheme == "https"
    assert query_url.hostname == "www.blendkit.com"
    expression = parse_qs(query_url.query)["query"][0]
    assert "wood chair" in expression
    assert "asset_type:model" in expression
    assert "is_free:true" in expression
    assert "sexualizedContent:False" in expression


@pytest.mark.asyncio
async def test_refresh_model_uses_controlled_asset_identity_query(tmp_path: Path) -> None:
    report_count = 0
    search_payload: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal report_count, search_payload
        if request.url.path == "/report":
            report_count += 1
            tasks = []
            if report_count > 1:
                tasks = [
                    {
                        "task_id": "refresh-task",
                        "status": "finished",
                        "result": {
                            "results": [
                                {"assetBaseId": "base-123", "id": "version-1"}
                            ]
                        },
                    }
                ]
            return httpx.Response(
                200,
                json=tasks,
                headers={"Blendkit-Client-Version": "1.12.13"},
            )
        if request.url.path == "/assets/search":
            search_payload = json.loads(request.content)
            return httpx.Response(200, json={"task_id": "refresh-task"})
        return httpx.Response(404)

    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path / "search",
        poll_interval=0,
    )
    try:
        refreshed = await client.refresh_model("base-123")
    finally:
        await client.close()

    expression = parse_qs(urlparse(search_payload["urlquery"]).query)["query"][0]
    assert refreshed == {"assetBaseId": "base-123", "id": "version-1"}
    assert expression.startswith("asset_base_id:base-123 asset_type:model")
    assert "is_free:true" in expression


@pytest.mark.asyncio
async def test_refresh_model_rejects_query_token_identity(tmp_path: Path) -> None:
    client = BlendkitClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(500)),
        temp_dir=tmp_path,
    )
    try:
        with pytest.raises(Exception, match="identity"):
            await client.refresh_model("base:123 order:-score")
    finally:
        await client.close()


def test_client_rejects_non_loopback_endpoint() -> None:
    with pytest.raises(ValueError, match="loopback"):
        BlendkitClient("https://www.blendkit.com")


def test_client_rejects_symlink_search_cache(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "search"
    linked.symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="symlink"):
        BlendkitClient(temp_dir=linked)


@pytest.mark.asyncio
async def test_download_payload_disables_unpack_and_passes_only_blend_file(tmp_path: Path) -> None:
    payloads: list[dict] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/report":
            return httpx.Response(200, json=[], headers={"Blendkit-Client-Version": "1.12.13"})
        if request.url.path == "/assets/download":
            payloads.append(json.loads(request.content))
            return httpx.Response(200, json={"task_id": "download-task"})
        return httpx.Response(404)

    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path / "search",
    )
    asset = {
        "id": "version",
        "displayName": "Chair",
        "files": [
            {"fileType": "blend", "downloadUrl": "https://api.example/blend"},
            {"fileType": "zip_file", "downloadUrl": "https://api.example/zip"},
        ],
    }
    try:
        task_id = await client.start_model_download(asset, tmp_path / "staging")
    finally:
        await client.close()

    assert task_id == "download-task"
    assert [item["fileType"] for item in payloads[0]["asset_data"]["files"]] == ["blend"]
    assert payloads[0]["PREFS"]["unpack_files"] is False
    assert payloads[0]["PREFS"]["create_asset_library"] is False
    assert payloads[0]["PREFS"]["api_key"] == ""


def test_authenticated_search_omits_free_filter(tmp_path: Path) -> None:
    auth_file = tmp_path / "auth.key"
    auth_file.write_text("manual-key")
    client = BlendkitClient(
        temp_dir=tmp_path / "search",
        auth_store=AuthStore(auth_file),
    )
    try:
        expression = parse_qs(urlparse(client._search_url("chair", 5)).query)["query"][0]
    finally:
        asyncio.run(client.close())

    assert "asset_type:model" in expression
    assert "is_free:true" not in expression


@pytest.mark.asyncio
async def test_authenticated_download_passes_stored_key_to_official_client(tmp_path: Path) -> None:
    payloads: list[dict] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/report":
            return httpx.Response(
                200,
                json=[],
                headers={"Blendkit-Client-Version": "1.12.13"},
            )
        if request.url.path == "/assets/download":
            payloads.append(json.loads(request.content))
            return httpx.Response(200, json={"task_id": "download-task"})
        return httpx.Response(404)

    auth_file = tmp_path / "auth.key"
    auth_file.write_text("manual-key")
    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path / "search",
        auth_store=AuthStore(auth_file),
    )
    try:
        await client.start_model_download(
            {
                "id": "version",
                "displayName": "Chair",
                "files": [{"fileType": "blend", "downloadUrl": "https://api.example/blend"}],
            },
            tmp_path / "staging",
        )
    finally:
        await client.close()

    assert payloads[0]["PREFS"]["api_key"] == "manual-key"


@pytest.mark.asyncio
async def test_client_does_not_require_a_build_version_header(tmp_path: Path) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[])

    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path,
    )
    try:
        await client.ensure_subscribed()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_cancelled_wait_cleans_local_task_watch_state(tmp_path: Path) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/report":
            return httpx.Response(
                200,
                json=[{"task_id": "remote", "status": "created"}],
                headers={"Blendkit-Client-Version": "1.12.13"},
            )
        return httpx.Response(200)

    client = BlendkitClient(
        transport=httpx.MockTransport(handler),
        temp_dir=tmp_path,
        poll_interval=0.01,
    )
    waiter = asyncio.create_task(client.wait_for_task("remote", timeout=10))
    await asyncio.sleep(0)
    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter

    assert "remote" not in client._watched_tasks
    assert "remote" not in client._reported_tasks
    await client.close()
