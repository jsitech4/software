import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))

from app.models import OidcAttempt
from app.oidc import authorization_url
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
