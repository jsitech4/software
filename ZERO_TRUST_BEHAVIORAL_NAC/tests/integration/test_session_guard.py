import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_session_guard_rejects_a_malformed_cookie_before_database_lookup():
    from app.main import require_actor

    db = Mock()
    with pytest.raises(HTTPException, match="valid session required") as error:
        require_actor(SimpleNamespace(cookies={"zt_session": "not-a-uuid"}), db)
    assert error.value.status_code == 401
    db.get.assert_not_called()


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    "stored_session",
    [
        None,
        SimpleNamespace(revoked_at=datetime.now(timezone.utc), expires_at=datetime.now(timezone.utc) + timedelta(hours=1)),
        SimpleNamespace(revoked_at=None, expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)),
    ],
)
def test_session_guard_rejects_missing_revoked_or_expired_server_session(stored_session):
    from app.main import require_actor

    db = Mock(get=Mock(return_value=stored_session))
    request = SimpleNamespace(cookies={"zt_session": str(uuid4())})
    with pytest.raises(HTTPException, match="active session required") as error:
        require_actor(request, db)
    assert error.value.status_code == 401


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_session_guard_returns_only_an_active_server_session():
    from app.main import require_actor

    stored_session = SimpleNamespace(
        revoked_at=None,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db = Mock(get=Mock(return_value=stored_session))
    request = SimpleNamespace(cookies={"zt_session": str(uuid4())})
    assert require_actor(request, db) is stored_session
