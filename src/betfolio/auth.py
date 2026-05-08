from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from collections.abc import Iterable
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode, urlsplit

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from betfolio.config import Settings
from betfolio.db import Database, row_to_dict
from betfolio.errors import NotFoundError, ValidationError

SESSION_COOKIE_NAME = "betfolio_session"
_PASSWORD_HASHER = PasswordHasher()
_CURRENT_USER_ID: ContextVar[int | None] = ContextVar("betfolio_user_id", default=None)
_SESSION_LAST_SEEN_UPDATE_INTERVAL = timedelta(minutes=5)
_TRUSTED_HTTPS_REDIRECT_HOSTS = {"chatgpt.com", "chat.openai.com"}
_TRUSTED_LOCAL_REDIRECT_HOSTS = {"localhost", "127.0.0.1"}


@dataclass(frozen=True)
class AuthenticatedUser:
    id: int
    email: str
    display_name: str


@dataclass(frozen=True)
class VerifiedAccessToken:
    user: AuthenticatedUser
    scopes: tuple[str, ...]


class AuthError(Exception):
    def __init__(self, message: str, *, error: str = "invalid_token") -> None:
        super().__init__(message)
        self.error = error


class AuthService:
    def __init__(self, db: Database, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def register_user(self, email: str, display_name: str, password: str) -> AuthenticatedUser:
        email_value = self._normalize_email(email)
        display_value = display_name.strip() or email_value.split("@", 1)[0]
        self._validate_password(password)
        with self.db.connect() as conn:
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO users (email, display_name, updated_at)
                    VALUES (?, ?, ?)
                    """,
                    (email_value, display_value, _now()),
                )
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Account could not be created.", ["email"]) from exc
                raise
            if cursor.lastrowid is None:
                raise ValidationError("Account could not be created.", ["email"])
            user_id = int(cursor.lastrowid)
            conn.execute(
                """
                INSERT INTO password_credentials (user_id, password_hash, updated_at)
                VALUES (?, ?, ?)
                """,
                (user_id, hash_password(password), _now()),
            )
        return AuthenticatedUser(user_id, email_value, display_value)

    def authenticate_user(self, email: str, password: str) -> AuthenticatedUser:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT users.*, password_credentials.password_hash
                FROM users
                JOIN password_credentials ON password_credentials.user_id = users.id
                WHERE users.email = ?
                """,
                (self._normalize_email(email),),
            ).fetchone()
        if row is None or not verify_password(str(row["password_hash"]), password):
            raise ValidationError("Email or password is invalid.", ["credentials"])
        return AuthenticatedUser(int(row["id"]), str(row["email"]), str(row["display_name"]))

    def user_by_id(self, user_id: int) -> AuthenticatedUser:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise NotFoundError("User not found.")
        return AuthenticatedUser(int(row["id"]), str(row["email"]), str(row["display_name"]))

    def create_session(self, user_id: int) -> str:
        session_token = secrets.token_urlsafe(48)
        expires_at = _after(seconds=self.settings.session_lifetime_seconds)
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO web_sessions (user_id, session_hash, expires_at)
                VALUES (?, ?, ?)
                """,
                (user_id, _hash_secret(session_token), expires_at),
            )
        return session_token

    def session_user(self, session_token: str | None) -> AuthenticatedUser | None:
        if not session_token:
            return None
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT users.*, web_sessions.id AS session_id, web_sessions.last_seen_at
                FROM web_sessions
                JOIN users ON users.id = web_sessions.user_id
                WHERE web_sessions.session_hash = ?
                  AND web_sessions.revoked_at IS NULL
                  AND web_sessions.expires_at > ?
                """,
                (_hash_secret(session_token), _now()),
            ).fetchone()
            if row is None:
                return None
            self._touch_session_if_stale(conn, row)
        return AuthenticatedUser(int(row["id"]), str(row["email"]), str(row["display_name"]))

    def invalidate_session(self, session_token: str | None) -> None:
        if not session_token:
            return
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE web_sessions SET revoked_at = ? WHERE session_hash = ?",
                (_now(), _hash_secret(session_token)),
            )

    def register_client(self, metadata: dict[str, Any]) -> dict[str, Any]:
        redirect_uris = [
            str(uri).strip()
            for uri in metadata.get("redirect_uris", [])
            if _is_trusted_redirect_uri(str(uri).strip())
        ]
        if not redirect_uris:
            raise ValidationError("OAuth client redirect URI is required.", ["redirect_uris"])
        scope = self._scope_string(metadata.get("scope"))
        client_id = secrets.token_urlsafe(24)
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO oauth_clients (
                    client_id, client_name, redirect_uris, scope, token_endpoint_auth_method
                )
                VALUES (?, ?, ?, ?, 'none')
                """,
                (
                    client_id,
                    str(metadata.get("client_name") or "ChatGPT"),
                    json.dumps(redirect_uris),
                    scope,
                ),
            )
        return {
            "client_id": client_id,
            "client_id_issued_at": int(datetime.now(UTC).timestamp()),
            "client_name": str(metadata.get("client_name") or "ChatGPT"),
            "redirect_uris": redirect_uris,
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
            "scope": scope,
        }

    def validate_authorization_request(self, params: dict[str, str]) -> dict[str, Any]:
        client = self._client(params.get("client_id", ""))
        redirect_uri = params.get("redirect_uri", "")
        if redirect_uri not in json.loads(str(client["redirect_uris"])):
            raise ValidationError("Redirect URI is invalid.", ["redirect_uri"])
        if params.get("response_type") != "code":
            raise ValidationError("Response type is invalid.", ["response_type"])
        if params.get("code_challenge_method") != "S256":
            raise ValidationError("PKCE S256 is required.", ["code_challenge_method"])
        if not params.get("code_challenge"):
            raise ValidationError("PKCE challenge is required.", ["code_challenge"])
        resource = params.get("resource") or self.settings.resource_identifier
        if resource != self.settings.resource_identifier:
            raise ValidationError("OAuth resource is invalid.", ["resource"])
        scope = self._scope_string(
            params.get("scope"),
            allowed_scopes=str(client["scope"]).split(),
        )
        return {
            "client": dict(client),
            "redirect_uri": redirect_uri,
            "scope": scope,
            "resource": resource,
            "state": params.get("state", ""),
            "code_challenge": params.get("code_challenge", ""),
            "code_challenge_method": "S256",
        }

    def create_authorization_code(self, user_id: int, params: dict[str, str]) -> str:
        request_data = self.validate_authorization_request(params)
        code = secrets.token_urlsafe(48)
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO oauth_authorization_codes (
                    code_hash, user_id, client_id, redirect_uri, scope, resource,
                    code_challenge, code_challenge_method, expires_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    _hash_secret(code),
                    user_id,
                    request_data["client"]["client_id"],
                    request_data["redirect_uri"],
                    request_data["scope"],
                    request_data["resource"],
                    request_data["code_challenge"],
                    request_data["code_challenge_method"],
                    _after(seconds=self.settings.authorization_code_lifetime_seconds),
                ),
            )
        return code

    def token_from_authorization_code(
        self,
        code: str,
        client_id: str,
        redirect_uri: str,
        code_verifier: str,
        resource: str,
    ) -> dict[str, Any]:
        if resource != self.settings.resource_identifier:
            raise AuthError("OAuth resource is invalid.", error="invalid_target")
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM oauth_authorization_codes
                WHERE code_hash = ?
                  AND client_id = ?
                  AND redirect_uri = ?
                  AND consumed_at IS NULL
                  AND expires_at > ?
                """,
                (_hash_secret(code), client_id, redirect_uri, _now()),
            ).fetchone()
            if row is None:
                raise AuthError("Authorization code is invalid.", error="invalid_grant")
            if not verify_pkce_s256(code_verifier, str(row["code_challenge"])):
                raise AuthError("PKCE verification failed.", error="invalid_grant")
            conn.execute(
                "UPDATE oauth_authorization_codes SET consumed_at = ? WHERE code_hash = ?",
                (_now(), row["code_hash"]),
            )
            return self._create_token_grant(
                conn,
                user_id=int(row["user_id"]),
                client_id=client_id,
                scope=str(row["scope"]),
                resource=str(row["resource"]),
            )

    def token_from_refresh_token(self, refresh_token: str, client_id: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM oauth_token_grants
                WHERE refresh_token_hash = ?
                  AND client_id = ?
                  AND revoked_at IS NULL
                  AND refresh_expires_at > ?
                """,
                (_hash_secret(refresh_token), client_id, _now()),
            ).fetchone()
            if row is None:
                raise AuthError("Refresh token is invalid.", error="invalid_grant")
            conn.execute(
                "UPDATE oauth_token_grants SET revoked_at = ? WHERE id = ?",
                (_now(), row["id"]),
            )
            return self._create_token_grant(
                conn,
                user_id=int(row["user_id"]),
                client_id=str(row["client_id"]),
                scope=str(row["scope"]),
                resource=str(row["resource"]),
            )

    def verify_access_token(
        self,
        token: str,
        *,
        required_scopes: tuple[str, ...] = ("betfolio.read",),
    ) -> AuthenticatedUser:
        return self.verify_access_token_grant(token, required_scopes=required_scopes).user

    def verify_access_token_grant(
        self,
        token: str,
        *,
        required_scopes: tuple[str, ...] = ("betfolio.read",),
    ) -> VerifiedAccessToken:
        payload = self._decode_access_token(token)
        now = int(datetime.now(UTC).timestamp())
        if payload.get("iss") != self.settings.issuer_url:
            raise AuthError("Token issuer is invalid.")
        if payload.get("aud") != self.settings.resource_identifier:
            raise AuthError("Token audience is invalid.")
        if int(payload.get("exp", 0)) <= now:
            raise AuthError("Token is expired.")
        granted_scopes = set(str(payload.get("scope", "")).split())
        if any(scope not in granted_scopes for scope in required_scopes):
            raise AuthError("Token has insufficient scope.", error="insufficient_scope")
        with self.db.connect() as conn:
            grant = conn.execute(
                """
                SELECT * FROM oauth_token_grants
                WHERE access_jti = ?
                  AND revoked_at IS NULL
                  AND access_expires_at > ?
                """,
                (payload.get("jti"), _now()),
            ).fetchone()
            if grant is None:
                raise AuthError("Token is revoked.")
        return VerifiedAccessToken(
            user=self.user_by_id(int(payload["sub"])),
            scopes=tuple(str(payload.get("scope", "")).split()),
        )

    def revoke_token(self, token: str, client_id: str | None = None) -> None:
        token_hash = _hash_secret(token)
        access_jti = self._access_token_jti(token)
        access_lookup = access_jti or token
        now = _now()
        with self.db.connect() as conn:
            conn.execute(
                """
                UPDATE oauth_token_grants
                SET revoked_at = ?
                WHERE refresh_token_hash = ?
                   OR access_jti = ?
                   OR (? IS NOT NULL AND client_id = ? AND refresh_token_hash = ?)
                """,
                (now, token_hash, access_lookup, client_id, client_id, token_hash),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO oauth_token_revocations (token_hash, client_id, revoked_at)
                VALUES (?, ?, ?)
                """,
                (token_hash, client_id, now),
            )

    def revoke_user_client(self, user_id: int, client_id: str) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                UPDATE oauth_token_grants
                SET revoked_at = ?
                WHERE user_id = ? AND client_id = ? AND revoked_at IS NULL
                """,
                (_now(), user_id, client_id),
            )

    def clients_for_user(self, user_id: int) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT oauth_clients.client_id,
                       oauth_clients.client_name,
                       MAX(oauth_token_grants.created_at) AS connected_at,
                       MAX(oauth_token_grants.revoked_at) AS revoked_at
                FROM oauth_token_grants
                JOIN oauth_clients ON oauth_clients.client_id = oauth_token_grants.client_id
                WHERE oauth_token_grants.user_id = ?
                GROUP BY oauth_clients.client_id, oauth_clients.client_name
                ORDER BY connected_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def _create_token_grant(
        self,
        conn: Any,
        *,
        user_id: int,
        client_id: str,
        scope: str,
        resource: str,
    ) -> dict[str, Any]:
        access_jti = secrets.token_urlsafe(24)
        refresh_token = secrets.token_urlsafe(48)
        access_expires_at = _after(seconds=self.settings.access_token_lifetime_seconds)
        refresh_expires_at = _after(seconds=self.settings.refresh_token_lifetime_seconds)
        access_token = self._encode_access_token(
            {
                "iss": self.settings.issuer_url,
                "sub": str(user_id),
                "aud": resource,
                "client_id": client_id,
                "scope": scope,
                "iat": int(datetime.now(UTC).timestamp()),
                "exp": int(
                    (
                        datetime.now(UTC)
                        + timedelta(seconds=self.settings.access_token_lifetime_seconds)
                    ).timestamp()
                ),
                "jti": access_jti,
            }
        )
        conn.execute(
            """
            INSERT INTO oauth_token_grants (
                user_id, client_id, access_jti, refresh_token_hash, scope, resource,
                access_expires_at, refresh_expires_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                client_id,
                access_jti,
                _hash_secret(refresh_token),
                scope,
                resource,
                access_expires_at,
                refresh_expires_at,
            ),
        )
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": self.settings.access_token_lifetime_seconds,
            "refresh_token": refresh_token,
            "scope": scope,
        }

    def _encode_access_token(self, payload: dict[str, Any]) -> str:
        header = {"alg": "HS256", "typ": "JWT"}
        signing_input = ".".join((_b64_json(header), _b64_json(payload)))
        signature = hmac.digest(
            self.settings.token_secret.encode(),
            signing_input.encode(),
            "sha256",
        )
        return f"{signing_input}.{_b64(signature)}"

    def _decode_access_token(self, token: str) -> dict[str, Any]:
        try:
            header_b64, payload_b64, signature_b64 = token.split(".", 2)
        except ValueError as exc:
            raise AuthError("Access token is malformed.") from exc
        signing_input = f"{header_b64}.{payload_b64}"
        expected = _b64(
            hmac.digest(self.settings.token_secret.encode(), signing_input.encode(), "sha256")
        )
        if not hmac.compare_digest(signature_b64, expected):
            raise AuthError("Access token signature is invalid.")
        return json.loads(_b64_decode(payload_b64))

    def _client(self, client_id: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM oauth_clients WHERE client_id = ?",
                (client_id,),
            ).fetchone()
        client = row_to_dict(row)
        if client is None:
            raise ValidationError("OAuth client is invalid.", ["client_id"])
        return client

    def _scope_string(
        self,
        value: Any,
        *,
        allowed_scopes: Iterable[str] | None = None,
    ) -> str:
        allowed = tuple(allowed_scopes or self.settings.oauth_scopes)
        requested = str(value or " ".join(allowed)).split()
        unsupported = [scope for scope in requested if scope not in allowed]
        if unsupported:
            raise ValidationError("OAuth scope is invalid.", ["scope"])
        scopes = list(dict.fromkeys(requested))
        return " ".join(scopes or allowed)

    def _normalize_email(self, email: str) -> str:
        value = email.strip().lower()
        if "@" not in value:
            raise ValidationError("Email is invalid.", ["email"])
        return value

    def _validate_password(self, password: str) -> None:
        if len(password) < 10:
            raise ValidationError("Password must be at least 10 characters.", ["password"])

    def _access_token_jti(self, token: str) -> str | None:
        try:
            payload = self._decode_access_token(token)
        except (AuthError, json.JSONDecodeError):
            return None
        jti = payload.get("jti")
        return str(jti) if jti else None

    def _touch_session_if_stale(self, conn: Any, row: Any) -> None:
        now = datetime.now(UTC)
        last_seen_at = _parse_datetime(str(row["last_seen_at"]))
        if last_seen_at is not None and now - last_seen_at < _SESSION_LAST_SEEN_UPDATE_INTERVAL:
            return
        conn.execute(
            "UPDATE web_sessions SET last_seen_at = ? WHERE id = ?",
            (now.isoformat(), row["session_id"]),
        )


def hash_password(password: str) -> str:
    return _PASSWORD_HASHER.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def verify_pkce_s256(verifier: str, expected_challenge: str) -> bool:
    challenge = _b64(hashlib.sha256(verifier.encode()).digest())
    return hmac.compare_digest(challenge, expected_challenge)


def current_user_id() -> int | None:
    return _CURRENT_USER_ID.get()


@contextmanager
def user_context(user_id: int | None) -> Any:
    token = _CURRENT_USER_ID.set(user_id)
    try:
        yield
    finally:
        _CURRENT_USER_ID.reset(token)


def authorization_redirect_uri(redirect_uri: str, code: str, state: str = "") -> str:
    params = {"code": code}
    if state:
        params["state"] = state
    return f"{redirect_uri}?{urlencode(params)}"


def _is_trusted_redirect_uri(uri: str) -> bool:
    parsed = urlsplit(uri)
    if parsed.scheme == "https":
        return parsed.hostname in _TRUSTED_HTTPS_REDIRECT_HOSTS
    if parsed.scheme == "http":
        return parsed.hostname in _TRUSTED_LOCAL_REDIRECT_HOSTS
    return False


def _parse_datetime(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _after(*, seconds: int) -> str:
    return (datetime.now(UTC) + timedelta(seconds=seconds)).isoformat()


def _b64_json(value: dict[str, Any]) -> str:
    return _b64(json.dumps(value, separators=(",", ":"), sort_keys=True).encode())


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def _b64_decode(value: str) -> str:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}").decode()
