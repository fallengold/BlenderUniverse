from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import string
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlparse

OAUTH_CLIENT_ID = "IdFRwa3SGA8eMpzhRVFMg5Ts8sPK93xBjif93x0F"
OAUTH_PORTS = {62485, 65425, 55428, 49452, 35452, 25152, 5152, 1234}
REFRESH_RESERVE_SECONDS = 3 * 24 * 60 * 60


class AuthError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class AuthTokens:
    access_token: str
    refresh_token: str
    expires_at: int

    @classmethod
    def from_oauth_result(cls, result: dict[str, Any]) -> AuthTokens:
        access = result.get("access_token")
        refresh = result.get("refresh_token")
        expires_in = result.get("expires_in")
        if isinstance(expires_in, str) and expires_in.isdigit():
            expires_in = int(expires_in)
        if (
            not isinstance(access, str)
            or not access
            or not isinstance(refresh, str)
            or not refresh
            or isinstance(expires_in, bool)
            or not isinstance(expires_in, int | float)
            or expires_in <= 0
        ):
            raise AuthError("oauth_response_invalid", "Blendkit returned invalid OAuth tokens")
        return cls(
            access_token=access,
            refresh_token=refresh,
            expires_at=int(time.time() + expires_in),
        )

    def needs_refresh(self, now: float | None = None) -> bool:
        if not self.refresh_token or self.expires_at <= 0:
            return False
        current = time.time() if now is None else now
        return current + REFRESH_RESERVE_SECONDS >= self.expires_at


class AuthStore:
    def __init__(self, path: Path) -> None:
        unresolved = path.expanduser()
        if unresolved.is_symlink():
            raise AuthError("auth_store_invalid", "Blendkit auth store cannot be a symlink")
        self.path = unresolved.resolve()

    @classmethod
    def from_environment(cls) -> AuthStore:
        configured = os.environ.get("BLENDKIT_AUTH_FILE")
        if configured:
            return cls(Path(configured))
        config_root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        return cls(config_root / "blendkit-assets" / "auth.json")

    def load(self) -> AuthTokens | None:
        if not self.path.exists():
            return None
        if self.path.is_symlink() or not self.path.is_file():
            raise AuthError("auth_store_invalid", "Blendkit auth store must be a regular file")
        try:
            serialized = self.path.read_text(encoding="utf-8").strip()
            if serialized and not serialized.startswith("{"):
                if not any(character.isspace() for character in serialized):
                    return AuthTokens(serialized, "", 0)
                raise ValueError("manual API key contains whitespace")
            raw = json.loads(serialized)
            access_token = str(raw["access_token"])
            if not access_token:
                raise ValueError("empty access token")
            return AuthTokens(
                access_token=access_token,
                refresh_token=str(raw.get("refresh_token", "")),
                expires_at=int(raw.get("expires_at", 0)),
            )
        except (KeyError, OSError, TypeError, ValueError) as exc:
            raise AuthError("auth_store_invalid", "Blendkit auth store is invalid") from exc

    def save(self, tokens: AuthTokens) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        temporary = self.path.with_name(f".{self.path.name}.{secrets.token_hex(8)}")
        payload = (
            json.dumps(
                {
                    "access_token": tokens.access_token,
                    "refresh_token": tokens.refresh_token,
                    "expires_at": tokens.expires_at,
                },
                sort_keys=True,
                ensure_ascii=True,
            )
            + "\n"
        )
        descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                output.write(payload)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.path)
            os.chmod(self.path, 0o600)
        except Exception:
            try:
                temporary.unlink()
            except OSError:
                pass
            raise

    def clear(self) -> None:
        try:
            if self.path.is_symlink():
                raise AuthError("auth_store_invalid", "Blendkit auth store cannot be a symlink")
            self.path.unlink()
        except FileNotFoundError:
            pass

    def status(self) -> dict[str, Any]:
        tokens = self.load()
        if tokens is None:
            return {
                "mode": "anonymous",
                "state": "anonymous",
                "interaction_required": True,
            }
        return {
            "mode": "authenticated",
            "state": "refresh_required" if tokens.needs_refresh() else "credential_present",
            "interaction_required": False,
            "verification_required": True,
            "expires_at": tokens.expires_at,
        }


@dataclass(frozen=True)
class OAuthAttempt:
    verifier: str
    state: str
    authorization_url: str


def create_oauth_attempt(
    client_url: str, server_url: str = "https://www.blendkit.com"
) -> OAuthAttempt:
    parsed = urlparse(client_url)
    port = parsed.port
    if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1"}:
        raise AuthError("oauth_client_invalid", "OAuth requires a loopback Blendkit client")
    if port not in OAUTH_PORTS:
        raise AuthError("oauth_port_invalid", "Blendkit OAuth requires an official callback port")
    verifier = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(128))
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    )
    state = secrets.token_urlsafe(32)
    redirect_uri = f"http://localhost:{port}/consumer/exchange/"
    system_id = f"{uuid.getnode():015d}"
    query = urlencode({
        "client_id": OAUTH_CLIENT_ID,
        "response_type": "code",
        "state": state,
        "redirect_uri": redirect_uri,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "system_id": system_id,
    })
    return OAuthAttempt(
        verifier=verifier,
        state=state,
        authorization_url=f"{server_url.rstrip('/')}/o/authorize?{query}",
    )
