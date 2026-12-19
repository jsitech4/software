import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))

from app.models import OidcAttempt
from app.oidc import authorization_url, create_attempt
from app.settings import Settings


def test_authorization_url_uses_state_nonce_and_s256_pkce():
    cfg = Settings(
        public_origin="http://localhost", keycloak_public_url="http://localhost/idp"
    )
    attempt = OidcAttempt(
        state="state",
        nonce="nonce",
        code_verifier="a" * 64,
        return_path="/",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )
    query = parse_qs(urlparse(authorization_url(attempt, cfg)).query)
    assert query["state"] == ["state"]
    assert query["nonce"] == ["nonce"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["code_challenge"][0] != attempt.code_verifier


def test_step_up_authorization_url_forces_a_fresh_login():
    cfg = Settings(
        public_origin="http://localhost", keycloak_public_url="http://localhost/idp"
    )
    attempt = OidcAttempt(
        state="state",
        nonce="nonce",
        code_verifier="a" * 64,
        return_path="/",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )

    query = parse_qs(urlparse(authorization_url(attempt, cfg, step_up=True)).query)
    assert query["prompt"] == ["login"]
    assert query["max_age"] == ["0"]


def test_oidc_attempt_rejects_an_external_or_protocol_relative_return_path():
    from fastapi import HTTPException
    from unittest.mock import Mock

    cfg = Settings()
    db = Mock()
    for path in ("https://example.invalid", "//example.invalid"):
        try:
            create_attempt(db, cfg, path)
        except HTTPException as error:
            assert error.status_code == 400
            assert error.detail == "invalid return path"
        else:
            raise AssertionError("unsafe OIDC return path was accepted")
    db.add.assert_not_called()


def test_controlled_research_first_access_can_allow_a_30_minute_oidc_attempt():
    assert Settings(oidc_attempt_minutes=30).oidc_attempt_minutes == 30
    with pytest.raises(ValueError):
        Settings(oidc_attempt_minutes=31)
