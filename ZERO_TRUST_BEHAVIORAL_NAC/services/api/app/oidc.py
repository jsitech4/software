"""OIDC Authorization Code + PKCE helpers. No password or OTP reaches this API."""
import base64
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
from urllib.parse import urlencode
import httpx
import jwt
from fastapi import HTTPException
from sqlalchemy.orm import Session as DbSession
from .models import OidcAttempt
from .settings import Settings


def now() -> datetime:
    return datetime.now(timezone.utc)


def issuer(cfg: Settings) -> str:
    return f"{cfg.keycloak_public_url}/realms/{cfg.keycloak_realm}"


def create_attempt(db: DbSession, cfg: Settings, return_path: str, step_up_for: str | None = None) -> OidcAttempt:
    if not return_path.startswith("/") or return_path.startswith("//"):
        raise HTTPException(400, "invalid return path")
    attempt = OidcAttempt(
        state=secrets.token_urlsafe(32), nonce=secrets.token_urlsafe(32),
        code_verifier=secrets.token_urlsafe(64), return_path=return_path,
        step_up_for_session_id=step_up_for,
        expires_at=now() + timedelta(minutes=cfg.oidc_attempt_minutes),
    )
    db.add(attempt)
    db.commit()
    return attempt


def authorization_url(attempt: OidcAttempt, cfg: Settings, step_up: bool = False) -> str:
    challenge = base64.urlsafe_b64encode(sha256(attempt.code_verifier.encode()).digest()).rstrip(b"=").decode()
    query = {"client_id": cfg.keycloak_client_id, "response_type": "code", "scope": "openid", "redirect_uri": f"{cfg.public_origin}/api/v1/auth/callback", "state": attempt.state, "nonce": attempt.nonce, "code_challenge": challenge, "code_challenge_method": "S256"}
    if step_up:
        query.update({"prompt": "login", "max_age": "0"})
    return f"{issuer(cfg)}/protocol/openid-connect/auth?{urlencode(query)}"


async def redeem_code(code: str, attempt: OidcAttempt, cfg: Settings) -> dict:
    endpoint = f"{cfg.keycloak_internal_url}/realms/{cfg.keycloak_realm}/protocol/openid-connect/token"
    data = {"grant_type": "authorization_code", "client_id": cfg.keycloak_client_id, "code": code, "redirect_uri": f"{cfg.public_origin}/api/v1/auth/callback", "code_verifier": attempt.code_verifier}
    async with httpx.AsyncClient(timeout=8) as client:
        response = await client.post(endpoint, data=data)
    if response.status_code != 200:
        raise HTTPException(401, "identity-provider token exchange failed")
    payload = response.json()
    if not isinstance(payload.get("id_token"), str):
        raise HTTPException(401, "identity-provider response missing ID token")
    return payload


async def validate_id_token(token: str, nonce: str, cfg: Settings) -> dict:
    jwks_url = f"{cfg.keycloak_internal_url}/realms/{cfg.keycloak_realm}/protocol/openid-connect/certs"
    try:
        header = jwt.get_unverified_header(token)
        async with httpx.AsyncClient(timeout=8) as client:
            jwks = (await client.get(jwks_url)).json()["keys"]
        key_data = next(k for k in jwks if k.get("kid") == header.get("kid"))
        key = jwt.algorithms.RSAAlgorithm.from_jwk(key_data)
        claims = jwt.decode(token, key=key, algorithms=[header.get("alg", "RS256")], audience=cfg.keycloak_client_id, issuer=issuer(cfg), options={"require": ["exp", "iat", "sub", "nonce"]})
    except (jwt.PyJWTError, httpx.HTTPError, KeyError, StopIteration, ValueError) as exc:
        raise HTTPException(401, "invalid identity-provider token") from exc
    if not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise HTTPException(401, "OIDC nonce validation failed")
    return claims
