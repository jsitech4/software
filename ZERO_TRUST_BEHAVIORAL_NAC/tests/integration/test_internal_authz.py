import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_internal_authz_guard_rejects_missing_or_forged_gateway_credential(monkeypatch):
    from app import main

    monkeypatch.setattr(main.cfg, "internal_authz_token", "test-internal-gateway-token")

    for supplied in ("", "forged-gateway-token"):
        with pytest.raises(HTTPException, match="internal authentication required") as error:
            main.require_internal(supplied)
        assert error.value.status_code == 401


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_internal_authz_guard_accepts_only_the_configured_gateway_credential(monkeypatch):
    from app import main

    expected = "test-internal-gateway-token"
    monkeypatch.setattr(main.cfg, "internal_authz_token", expected)

    assert main.require_internal(expected) is None
