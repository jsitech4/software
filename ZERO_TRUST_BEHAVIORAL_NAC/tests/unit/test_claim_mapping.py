import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    ("claims", "expected"),
    [
        ({"amr": ["pwd"]}, 1),
        ({"amr": ["PWD", "OTP"]}, 2),
        ({"amr": ["mfa"]}, 2),
        ({"amr": "otp"}, 1),
    ],
)
def test_auth_strength_uses_only_a_list_of_claimed_authentication_methods(claims, expected):
    from app.main import auth_strength

    assert auth_strength(claims) == expected


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    ("claims", "expected"),
    [
        ({"realm_access": {"roles": ["participant"]}}, "participant"),
        ({"realm_access": {"roles": ["researcher"]}}, "researcher"),
        ({"realm_access": {"roles": ["researcher", "admin"]}}, "admin"),
        ({"realm_access": {"roles": "admin"}}, "participant"),
        ({"realm_access": None}, "participant"),
    ],
)
def test_role_mapping_uses_only_a_list_of_validated_realm_roles(claims, expected):
    from app.main import role_from_claims

    assert role_from_claims(claims) == expected
