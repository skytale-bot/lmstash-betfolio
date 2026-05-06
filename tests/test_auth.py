from __future__ import annotations

import base64
import hashlib

import pytest
from starlette.testclient import TestClient

from betfolio.auth import AuthError, AuthService
from betfolio.config import Settings
from betfolio.domain import NotFoundError, ValidationError
from tests.helpers import CsrfTestClient


def test_password_hashing_registration_login_sessions_and_logout(db_path):
    auth = AuthService(_bootstrapped_db(db_path), Settings(database_path=db_path))
    user = auth.register_user("User@Example.com", "User", "correct horse password")

    logged_in = auth.authenticate_user("user@example.com", "correct horse password")
    session = auth.create_session(user.id)
    session_user = auth.session_user(session)

    assert logged_in.id == user.id
    assert session_user is not None
    assert session_user.email == "user@example.com"

    auth.invalidate_session(session)

    assert auth.session_user(session) is None
    with pytest.raises(ValidationError):
        auth.register_user("user@example.com", "Other", "correct horse password")


def test_private_web_routes_require_login(web_app):
    client = TestClient(web_app)

    response = client.get("/today", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"].startswith("/login")


def test_web_registration_login_logout_and_connection_parameters(web_app):
    client = CsrfTestClient(web_app, auto_login=False)

    client.register_user("new@example.com", "New User")
    connect = client.get("/chatgpt/connect")
    logout = client.post("/logout", follow_redirects=False)
    private = client.get("/today", follow_redirects=False)

    assert connect.status_code == 200
    assert "new@example.com" in connect.text
    assert "http://127.0.0.1:8000/mcp" in connect.text
    assert logout.status_code == 303
    assert private.status_code == 303


def test_oauth_metadata_dcr_pkce_token_verification_and_revocation(web_app):
    client = CsrfTestClient(web_app)
    auth = web_app.state.betfolio_auth

    protected = client.get("/.well-known/oauth-protected-resource")
    metadata = client.get("/.well-known/oauth-authorization-server")
    registration = client.post(
        "/oauth/register",
        json={
            "client_name": "ChatGPT",
            "redirect_uris": ["https://chat.openai.com/aip/auth/callback"],
            "scope": "betfolio.read betfolio.write",
        },
    )
    client_id = registration.json()["client_id"]
    verifier = "x" * 64
    challenge = _pkce_challenge(verifier)
    authorize = client.get(
        "/oauth/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": "https://chat.openai.com/aip/auth/callback",
            "scope": "betfolio.read betfolio.write",
            "state": "state-1",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "resource": "http://127.0.0.1:8000/mcp",
        },
    )
    consent = client.post(
        "/oauth/authorize",
        data={
            "decision": "approve",
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": "https://chat.openai.com/aip/auth/callback",
            "scope": "betfolio.read betfolio.write",
            "state": "state-1",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "resource": "http://127.0.0.1:8000/mcp",
        },
        follow_redirects=False,
    )
    code = consent.headers["location"].split("code=", 1)[1].split("&", 1)[0]
    token = client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "redirect_uri": "https://chat.openai.com/aip/auth/callback",
            "code": code,
            "code_verifier": verifier,
            "resource": "http://127.0.0.1:8000/mcp",
        },
    ).json()
    user = auth.verify_access_token(token["access_token"])
    account = client.get("/account")
    revoke_client = client.post(
        "/account/revoke",
        data={"client_id": client_id},
        follow_redirects=False,
    )

    with pytest.raises(AuthError):
        auth.verify_access_token(token["access_token"])

    assert account.status_code == 200
    assert client_id in account.text
    assert revoke_client.status_code == 303

    token = _new_oauth_token(client, client_id, verifier, challenge)
    client.post("/oauth/revoke", data={"token": token["refresh_token"], "client_id": client_id})

    assert protected.json()["resource"] == "http://127.0.0.1:8000/mcp"
    assert metadata.json()["code_challenge_methods_supported"] == ["S256"]
    assert registration.status_code == 201
    assert authorize.status_code == 200
    assert user.email == "web@example.com"
    with pytest.raises(AuthError):
        auth.token_from_refresh_token(token["refresh_token"], client_id)


def test_oauth_authorize_csp_allows_validated_redirect_origin(web_app):
    client = CsrfTestClient(web_app)
    registration = client.post(
        "/oauth/register",
        json={
            "client_name": "ChatGPT",
            "redirect_uris": ["https://chatgpt.com/connector/oauth/test"],
            "scope": "betfolio.read betfolio.write",
        },
    )
    authorize = client.get(
        "/oauth/authorize",
        params={
            "response_type": "code",
            "client_id": registration.json()["client_id"],
            "redirect_uri": "https://chatgpt.com/connector/oauth/test",
            "scope": "betfolio.read betfolio.write",
            "state": "state-1",
            "code_challenge": _pkce_challenge("x" * 64),
            "code_challenge_method": "S256",
            "resource": "http://127.0.0.1:8000/mcp",
        },
    )

    assert authorize.status_code == 200
    assert (
        authorize.headers["content-security-policy"]
        == "default-src 'self'; base-uri 'self'; form-action 'self' https://chatgpt.com"
    )


def test_mcp_http_requires_bearer_challenge(web_app):
    response = TestClient(web_app).post("/mcp", content=b"{}", follow_redirects=False)

    assert response.status_code == 401
    assert "resource_metadata" in response.headers["www-authenticate"]


def test_user_scoped_domain_isolation(db_path):
    service = _service_with_two_users(db_path)
    user_a = service["a"]
    user_b = service["b"]

    user_a.create_bet("Private A")

    assert [bet["slug"] for bet in user_a.list_bets()] == ["private-a"]
    assert user_b.list_bets() == []
    with pytest.raises(NotFoundError):
        user_b.update_bet("private-a", name="Stolen")


def test_public_profile_is_owner_scoped(db_path):
    service = _service_with_two_users(db_path)
    user_a = service["a"]
    user_b = service["b"]
    public = service["base"]

    user_a.update_public_profile("alpha", display_name="Alpha", public_enabled=True)
    user_a.create_bet("Shown Bet", visibility="public", audience="founders")
    user_b.create_bet("Hidden Bet", visibility="public", audience="operators")

    profile = public.public_profile("alpha")

    assert profile["sections"]["building"][0]["slug"] == "shown-bet"
    assert "hidden-bet" not in str(profile)


def _bootstrapped_db(db_path):
    from betfolio.db import Database

    db = Database(db_path)
    db.bootstrap()
    return db


def _service_with_two_users(db_path):
    from betfolio.app import create_service

    settings = Settings(database_path=db_path)
    base = create_service(db_path)
    auth = AuthService(base.db, settings)
    a = auth.register_user("a@example.com", "A", "correct horse password")
    b = auth.register_user("b@example.com", "B", "correct horse password")
    return {"base": base, "a": base.with_user(a.id), "b": base.with_user(b.id)}


def _new_oauth_token(
    client: CsrfTestClient,
    client_id: str,
    verifier: str,
    challenge: str,
) -> dict[str, str]:
    consent = client.post(
        "/oauth/authorize",
        data={
            "decision": "approve",
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": "https://chat.openai.com/aip/auth/callback",
            "scope": "betfolio.read betfolio.write",
            "state": "state-2",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "resource": "http://127.0.0.1:8000/mcp",
        },
        follow_redirects=False,
    )
    code = consent.headers["location"].split("code=", 1)[1].split("&", 1)[0]
    return client.post(
        "/oauth/token",
        data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "redirect_uri": "https://chat.openai.com/aip/auth/callback",
            "code": code,
            "code_verifier": verifier,
            "resource": "http://127.0.0.1:8000/mcp",
        },
    ).json()


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")
