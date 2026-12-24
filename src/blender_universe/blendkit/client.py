from __future__ import annotations

import asyncio
import os
import platform
import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from .auth import AuthError, AuthStore, AuthTokens, OAuthAttempt


class BlendkitClientError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class BlendkitClient:
    """Narrow adapter over the official localhost bk_client API."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:62485",
        *,
        target_blender_version: str = "5.2.0",
        addon_version: str = "0.1.0",
        request_timeout: float = 15.0,
        task_timeout: float = 45.0,
        poll_interval: float = 0.25,
        temp_dir: Path | None = None,
        auth_store: AuthStore | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        parsed = httpx.URL(base_url)
        if parsed.scheme != "http" or parsed.host not in {"127.0.0.1", "localhost"}:
            raise ValueError("bk_client must use an HTTP loopback address")
        self.base_url = str(parsed).rstrip("/")
        self.target_blender_version = target_blender_version
        self.addon_version = addon_version
        self.task_timeout = task_timeout
        self.poll_interval = poll_interval
        unresolved_temp_dir = (temp_dir or Path("/tmp/blendkit-search")).expanduser()
        if unresolved_temp_dir.is_symlink():
            raise ValueError("bk_client search cache cannot be a symlink")
        self.temp_dir = unresolved_temp_dir.resolve()
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        if not self.temp_dir.is_dir():
            raise ValueError("bk_client search cache must be a directory")
        self.app_id = os.getpid()
        self.auth_store = auth_store
        self.scene_uuid = str(uuid.uuid4())
        self.platform_version = platform.platform()
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=request_timeout,
            transport=transport,
        )
        self._subscribed = False
        self._report_lock = asyncio.Lock()
        self._reported_tasks: dict[str, dict[str, Any]] = {}
        self._watched_tasks: set[str] = set()
        self._auth_tasks: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._profile_tasks: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._auth_lock = asyncio.Lock()

    async def close(self) -> None:
        if self._subscribed:
            try:
                await self._post("/addons/unsubscribe", {"app_id": self.app_id})
            except BlendkitClientError:
                pass
        await self._http.aclose()

    def _minimal_data(self) -> dict[str, Any]:
        return {
            "app_id": self.app_id,
            "api_key": self.api_key,
            "addon_version": self.addon_version,
            "blender_version": self.target_blender_version,
            "platform_version": self.platform_version,
        }

    @property
    def api_key(self) -> str:
        if self.auth_store is None:
            return ""
        tokens = self.auth_store.load()
        return tokens.access_token if tokens is not None else ""

    @property
    def authenticated(self) -> bool:
        return bool(self.api_key)

    async def _post(self, path: str, payload: dict[str, Any]) -> Any:
        try:
            response = await self._http.post(path, json=payload)
        except httpx.HTTPError as exc:
            raise BlendkitClientError(
                "provider_unavailable", "Blendkit client is unavailable"
            ) from exc
        if response.status_code == 429:
            raise BlendkitClientError("rate_limited", "Blendkit search is rate limited")
        if response.status_code >= 400:
            raise BlendkitClientError(
                "provider_error",
                f"Blendkit client rejected the request with HTTP {response.status_code}",
            )
        try:
            return response.json() if response.content else None
        except ValueError as exc:
            raise BlendkitClientError(
                "provider_protocol", "Blendkit client returned invalid JSON"
            ) from exc

    async def _poll_report(self) -> None:
        async with self._report_lock:
            tasks = await self._post(
                "/report",
                {**self._minimal_data(), "project_name": "blendkit-asset-service"},
            )
            if not isinstance(tasks, list):
                raise BlendkitClientError(
                    "provider_protocol", "Blendkit report was not a task list"
                )
            for task in tasks:
                if not isinstance(task, dict):
                    continue
                task_id = task.get("task_id")
                if isinstance(task_id, str) and task_id in self._watched_tasks:
                    self._reported_tasks[task_id] = task
                if task.get("task_type") == "login" and task.get("status") in {"finished", "error"}:
                    self._auth_tasks.put_nowait(task)
                if task.get("task_type") == "profiles/get_user_profile" and task.get("status") in {
                    "finished",
                    "error",
                }:
                    self._profile_tasks.put_nowait(task)
            self._subscribed = True

    async def ensure_subscribed(self) -> None:
        if not self._subscribed:
            await self._poll_report()

    async def register_oauth_attempt(self, attempt: OAuthAttempt) -> None:
        await self.ensure_subscribed()
        while not self._auth_tasks.empty():
            self._auth_tasks.get_nowait()
        await self._post(
            "/oauth2/verification_data",
            {
                **self._minimal_data(),
                "code_verifier": attempt.verifier,
                "state": attempt.state,
            },
        )

    async def wait_for_login(self, timeout: float = 180.0) -> AuthTokens:
        deadline = asyncio.get_running_loop().time() + timeout
        while asyncio.get_running_loop().time() < deadline:
            try:
                task = self._auth_tasks.get_nowait()
            except asyncio.QueueEmpty:
                await self._poll_report()
                await asyncio.sleep(self.poll_interval)
                continue
            if task.get("status") != "finished" or not isinstance(task.get("result"), dict):
                raise AuthError("oauth_failed", "Blendkit OAuth login failed")
            return AuthTokens.from_oauth_result(task["result"])
        raise AuthError("oauth_timeout", "Blendkit OAuth login timed out")

    async def ensure_auth_current(self) -> None:
        if self.auth_store is None:
            return
        tokens = self.auth_store.load()
        if tokens is None or not tokens.needs_refresh():
            return
        async with self._auth_lock:
            tokens = self.auth_store.load()
            if tokens is None or not tokens.needs_refresh():
                return
            await self.ensure_subscribed()
            await self._post(
                "/refresh_token",
                {**self._minimal_data(), "refresh_token": tokens.refresh_token},
            )
            refreshed = await self.wait_for_login(timeout=self.task_timeout)
            self.auth_store.save(refreshed)

    async def get_user_profile(self) -> dict[str, Any]:
        if not self.authenticated:
            raise AuthError("authentication_required", "Blendkit login is required")
        await self.ensure_subscribed()
        while not self._profile_tasks.empty():
            self._profile_tasks.get_nowait()
        await self._post("/profiles/get_user_profile", self._minimal_data())
        deadline = asyncio.get_running_loop().time() + self.task_timeout
        terminal: dict[str, Any] | None = None
        while asyncio.get_running_loop().time() < deadline:
            try:
                terminal = self._profile_tasks.get_nowait()
                break
            except asyncio.QueueEmpty:
                await self._poll_report()
                await asyncio.sleep(self.poll_interval)
        if terminal is None:
            raise AuthError(
                "profile_verification_failed", "Blendkit profile verification timed out"
            )
        if terminal.get("status") != "finished" or not isinstance(terminal.get("result"), dict):
            raise AuthError("profile_verification_failed", "Blendkit profile verification failed")
        return terminal["result"]

    async def logout_oauth(self) -> None:
        if self.auth_store is None:
            return
        tokens = self.auth_store.load()
        if tokens is None:
            return
        try:
            await self.ensure_subscribed()
            await self._post(
                "/oauth2/logout",
                {**self._minimal_data(), "refresh_token": tokens.refresh_token},
            )
        finally:
            self.auth_store.clear()

    async def wait_for_task(self, task_id: str, timeout: float | None = None) -> dict[str, Any]:
        self._watched_tasks.add(task_id)
        deadline = asyncio.get_running_loop().time() + (timeout or self.task_timeout)
        try:
            while True:
                task = self._reported_tasks.get(task_id)
                if task is not None and task.get("status") in {"finished", "error", "cancelled"}:
                    return task
                if asyncio.get_running_loop().time() >= deadline:
                    raise BlendkitClientError(
                        "provider_timeout", "Blendkit task did not finish in time"
                    )
                await self._poll_report()
                await asyncio.sleep(self.poll_interval)
        finally:
            self._watched_tasks.discard(task_id)
            self._reported_tasks.pop(task_id, None)

    def _search_url_for_expression(self, expression: str, limit: int) -> str:
        parameters = {
            "query": expression,
            "dict_parameters": 1,
            "page_size": limit,
            "addon_version": self.addon_version,
            "blender_version": self.target_blender_version,
            "scene_uuid": self.scene_uuid,
        }
        return f"https://www.blendkit.com/api/v1/search/?{urlencode(parameters)}"

    def _search_url(self, query: str, limit: int) -> str:
        parts = [query, "asset_type:model"]
        if not self.authenticated:
            parts.append("is_free:true")
        parts.extend(("sexualizedContent:False", "order:_score"))
        expression = " ".join(parts)
        return self._search_url_for_expression(expression, limit)

    async def _search_models_url(self, url: str, limit: int) -> list[dict[str, Any]]:
        await self.ensure_subscribed()
        payload = {
            "PREFS": {},
            **self._minimal_data(),
            "asset_type": "model",
            "get_next": False,
            "next": "",
            "page_size": limit,
            "scene_uuid": self.scene_uuid,
            "tempdir": str(self.temp_dir),
            "urlquery": url,
            "is_validator": False,
            "history_id": uuid.uuid4().hex,
        }
        started = await self._post("/assets/search", payload)
        task_id = started.get("task_id") if isinstance(started, dict) else None
        if not isinstance(task_id, str):
            raise BlendkitClientError("provider_protocol", "Search did not return a task ID")
        terminal = await self.wait_for_task(task_id)
        if terminal.get("status") != "finished":
            raise BlendkitClientError("search_failed", "Blendkit search failed")
        result = terminal.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("results"), list):
            raise BlendkitClientError("provider_protocol", "Search result was malformed")
        return [item for item in result["results"] if isinstance(item, dict)]

    async def search_models(self, query: str, limit: int) -> list[dict[str, Any]]:
        await self.ensure_auth_current()
        return await self._search_models_url(self._search_url(query, limit), limit)

    async def refresh_model(self, asset_base_id: str) -> dict[str, Any] | None:
        await self.ensure_auth_current()
        if not re.fullmatch(r"[A-Za-z0-9-]{1,128}", asset_base_id):
            raise BlendkitClientError("provider_protocol", "Asset identity is invalid")
        parts = [f"asset_base_id:{asset_base_id}", "asset_type:model"]
        if not self.authenticated:
            parts.append("is_free:true")
        parts.append("sexualizedContent:False")
        expression = " ".join(parts)
        records = await self._search_models_url(self._search_url_for_expression(expression, 5), 5)
        return next(
            (record for record in records if str(record.get("assetBaseId")) == asset_base_id),
            None,
        )

    async def start_model_download(self, asset: dict[str, Any], staging_dir: Path) -> str:
        await self.ensure_auth_current()
        await self.ensure_subscribed()
        blend_files = [
            item
            for item in asset.get("files", [])
            if isinstance(item, dict) and item.get("fileType") == "blend"
        ]
        if not blend_files:
            raise BlendkitClientError("variant_unavailable", "Asset has no original Blend file")
        payload = {
            "addon_version": self.addon_version,
            "platform_version": self.platform_version,
            "app_id": self.app_id,
            "download_dirs": [str(staging_dir)],
            "resolution": "blend",
            "asset_data": {
                "name": str(asset.get("name") or asset.get("displayName") or "asset"),
                "id": str(asset.get("id", "")),
                "available_resolutions": [],
                "files": blend_files,
                "assetType": "model",
                "resolution": "blend",
            },
            "PREFS": {
                "api_key": self.api_key,
                "api_key_refresh": "",
                "api_key_timeout": 0,
                "scene_id": self.scene_uuid,
                "app_id": self.app_id,
                "unpack_files": False,
                "create_asset_library": False,
                "resolution": "blend",
                "project_subdir": "",
                "global_dir": str(staging_dir),
                "binary_path": "",
                "addon_dir": "",
                "addon_module_name": "",
            },
        }
        started = await self._post("/assets/download", payload)
        task_id = started.get("task_id") if isinstance(started, dict) else None
        if not isinstance(task_id, str):
            raise BlendkitClientError("provider_protocol", "Download did not return a task ID")
        return task_id

    async def cancel_download(self, task_id: str) -> None:
        await self._post("/assets/cancel_download", {"task_id": task_id, "app_id": self.app_id})
