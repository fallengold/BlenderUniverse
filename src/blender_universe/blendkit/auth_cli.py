from __future__ import annotations

import argparse
import asyncio
import json
import os
import tempfile
import webbrowser
from pathlib import Path
from typing import Any

from .auth import AuthError, AuthStore, create_oauth_attempt
from .client import BlendkitClient, BlendkitClientError


def _client(store: AuthStore, temp_dir: Path) -> BlendkitClient:
    return BlendkitClient(
        os.environ.get("BLENDKIT_CLIENT_URL", "http://127.0.0.1:62485"),
        target_blender_version=os.environ.get("BLENDKIT_TARGET_BLENDER_VERSION", "5.2.0"),
        temp_dir=temp_dir,
        auth_store=store,
    )


def _print(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True))


def _verified_profile(profile: dict[str, Any], expires_at: int) -> dict[str, Any]:
    user = profile.get("user") if isinstance(profile.get("user"), dict) else None
    if user is None or user.get("id") is None:
        raise AuthError(
            "profile_verification_failed",
            "Blendkit login returned no verifiable user profile",
        )
    return {
        "mode": "authenticated",
        "state": "authenticated",
        "profile_verified": True,
        "user_id": user.get("id"),
        "display_name": user.get("fullName") or user.get("name") or "",
        "expires_at": expires_at,
    }


async def _login(args: argparse.Namespace, store: AuthStore) -> None:
    client_url = os.environ.get("BLENDKIT_CLIENT_URL", "http://127.0.0.1:62485")
    attempt = create_oauth_attempt(client_url)
    with tempfile.TemporaryDirectory(prefix="blendkit-auth-") as temporary:
        client = _client(store, Path(temporary))
        try:
            await client.register_oauth_attempt(attempt)
            _print({
                "state": "awaiting_user",
                "authorization_url": attempt.authorization_url,
                "timeout_seconds": args.timeout,
            })
            if not args.no_open:
                webbrowser.open_new_tab(attempt.authorization_url)
            tokens = await client.wait_for_login(timeout=args.timeout)
            store.save(tokens)
            profile = await client.get_user_profile()
            try:
                _print(_verified_profile(profile, tokens.expires_at))
            except AuthError:
                store.clear()
                raise
        finally:
            await client.close()


async def _logout(store: AuthStore) -> None:
    with tempfile.TemporaryDirectory(prefix="blendkit-auth-") as temporary:
        client = _client(store, Path(temporary))
        try:
            await client.logout_oauth()
        finally:
            await client.close()
    _print(store.status())


async def _verify(store: AuthStore) -> None:
    tokens = store.load()
    if tokens is None:
        raise AuthError("authentication_required", "No Blendkit credential is stored")
    with tempfile.TemporaryDirectory(prefix="blendkit-auth-") as temporary:
        client = _client(store, Path(temporary))
        try:
            await client.ensure_auth_current()
            profile = await client.get_user_profile()
            current = store.load()
            _print(_verified_profile(profile, current.expires_at if current else 0))
        finally:
            await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(prog="blendkit-auth")
    subcommands = parser.add_subparsers(dest="command", required=True)
    login = subcommands.add_parser("login", help="Open browser PKCE login")
    login.add_argument("--timeout", type=float, default=180.0)
    login.add_argument("--no-open", action="store_true", help="Print URL without opening browser")
    subcommands.add_parser("status", help="Show normalized local auth status")
    subcommands.add_parser("verify", help="Verify stored credentials with Blendkit")
    subcommands.add_parser("logout", help="Revoke and clear stored tokens")
    args = parser.parse_args()
    store = AuthStore.from_environment()
    try:
        if args.command == "status":
            _print(store.status())
        elif args.command == "login":
            asyncio.run(_login(args, store))
        elif args.command == "verify":
            asyncio.run(_verify(store))
        else:
            asyncio.run(_logout(store))
    except (AuthError, BlendkitClientError) as exc:
        _print({"state": "error", "error_code": exc.code, "error": str(exc)})
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
