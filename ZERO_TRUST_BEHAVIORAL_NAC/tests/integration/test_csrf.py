import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    "headers, cookies",
    [
        ({}, {}),
        ({"x-csrf-token": "present"}, {}),
        ({}, {"zt_csrf": "present"}),
        ({"x-csrf-token": "wrong"}, {"zt_csrf": "expected"}),
    ],
)
def test_cookie_state_change_rejects_missing_or_mismatched_csrf(headers, cookies):
    from app.main import require_csrf

    request = SimpleNamespace(headers=headers, cookies=cookies)
    with pytest.raises(HTTPException, match="CSRF validation failed") as error:
        require_csrf(request)
    assert error.value.status_code == 403


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_cookie_state_change_accepts_matching_csrf_double_submit_token():
    from app.main import require_csrf

    request = SimpleNamespace(
        headers={"x-csrf-token": "same-value"},
        cookies={"zt_csrf": "same-value"},
    )
    assert require_csrf(request) is None
