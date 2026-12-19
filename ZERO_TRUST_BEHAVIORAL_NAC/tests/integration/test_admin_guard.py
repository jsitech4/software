import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    "user, strength, detail",
    [
        (None, 2, "admin role required"),
        (SimpleNamespace(role="participant"), 2, "admin role required"),
        (SimpleNamespace(role="admin"), 1, "administrator MFA required"),
    ],
)
def test_admin_guard_requires_admin_role_and_mfa_strength(user, strength, detail):
    from app.main import require_admin

    actor = SimpleNamespace(user_id="test-user", auth_strength=strength)
    db = Mock(get=Mock(return_value=user))
    with pytest.raises(HTTPException, match=detail) as error:
        require_admin(actor, db)
    assert error.value.status_code == 403


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_admin_guard_returns_a_server_side_admin_with_mfa():
    from app.main import require_admin

    user = SimpleNamespace(role="admin")
    actor = SimpleNamespace(user_id="test-user", auth_strength=2)
    assert require_admin(actor, Mock(get=Mock(return_value=user))) is user
