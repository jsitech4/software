import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))
from app.domain import PolicyInput, RiskBand, SessionState, decide_policy, smooth_risk


def base(**changes):
    value = dict(
        session_state=SessionState.ENROLLED_ALLOWED,
        role="participant",
        resource="/protected/documents",
        auth_strength=2,
        risk_band=RiskBand.LOW,
        consent_active=True,
        enrolled=True,
    )
    value.update(changes)
    return PolicyInput(**value)


def test_low_risk_authorized():
    assert decide_policy(base()).allow


def test_default_role_denied():
    assert not decide_policy(
        base(role="participant", resource="/protected/admin")
    ).allow


def test_challenge_never_allows():
    assert decide_policy(base(risk_band=RiskBand.CHALLENGE)).action == "challenge"


def test_revoked_wins_over_other_evidence():
    assert decide_policy(base(session_state=SessionState.REVOKED)).action == "revoke"


def test_missing_evidence_is_not_low_risk():
    assert not decide_policy(base(risk_band=RiskBand.INSUFFICIENT_EVIDENCE)).allow


def test_trailing_slash_uses_same_resource_policy():
    decision = decide_policy(
        base(
            resource="/protected/documents/",
            risk_band=RiskBand.INSUFFICIENT_EVIDENCE,
        )
    )
    assert decision.reason == "enrollment_or_observation_insufficient"


def test_smoothing_is_bounded():
    assert 0 <= smooth_risk(0.1, 0.9, 0.5) <= 1
