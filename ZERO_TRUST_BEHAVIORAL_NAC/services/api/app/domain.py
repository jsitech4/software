"""Pure domain logic: policy is deterministic and independently testable."""

from dataclasses import dataclass
from enum import StrEnum


class SessionState(StrEnum):
    UNAUTHENTICATED = "unauthenticated"
    AUTHENTICATED_UNENROLLED = "authenticated-unenrolled"
    ENROLLED_ALLOWED = "enrolled-allowed"
    CHALLENGE_REQUIRED = "challenge-required"
    RESTRICTED = "restricted"
    REVOKED = "revoked"
    EXPIRED = "expired"
    OBSERVATION_INSUFFICIENT = "observation-insufficient"


class RiskBand(StrEnum):
    LOW = "low"
    CHALLENGE = "challenge"
    RESTRICT = "restrict"
    REVOKE = "revoke"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


@dataclass(frozen=True)
class PolicyInput:
    session_state: str
    role: str
    resource: str
    auth_strength: int
    risk_band: str
    consent_active: bool
    enrolled: bool


@dataclass(frozen=True)
class PolicyDecision:
    allow: bool
    action: str
    reason: str


RESOURCE_ROLES = {
    "/protected/documents": {"participant", "researcher", "admin"},
    "/protected/records": {"researcher", "admin"},
    "/protected/admin": {"admin"},
}


def decide_policy(i: PolicyInput) -> PolicyDecision:
    """Fail closed; a challenge is never equivalent to authorization."""
    # Envoy preserves the browser path, which may end in a conventional trailing
    # slash. Authorize the canonical resource, not a formatting variation.
    resource = i.resource.rstrip("/") or "/"
    if i.session_state in {SessionState.REVOKED, SessionState.EXPIRED}:
        return PolicyDecision(False, "revoke", "session_not_active")
    if resource not in RESOURCE_ROLES or i.role not in RESOURCE_ROLES[resource]:
        return PolicyDecision(False, "restrict", "role_not_authorized")
    if not i.consent_active:
        return PolicyDecision(False, "restrict", "active_consent_required")
    if i.risk_band == RiskBand.REVOKE:
        return PolicyDecision(False, "revoke", "extreme_correlated_risk")
    if i.risk_band == RiskBand.RESTRICT:
        return PolicyDecision(False, "restrict", "high_behavioral_risk")
    if i.risk_band == RiskBand.CHALLENGE or i.auth_strength < 2:
        return PolicyDecision(False, "challenge", "step_up_mfa_required")
    if not i.enrolled or i.risk_band == RiskBand.INSUFFICIENT_EVIDENCE:
        return PolicyDecision(
            False, "restrict", "enrollment_or_observation_insufficient"
        )
    if i.session_state != SessionState.ENROLLED_ALLOWED:
        return PolicyDecision(False, "restrict", "session_state_not_allowed")
    return PolicyDecision(True, "allow", "least_privilege_authorized")


def state_after_risk(
    current_state: str, risk_band: str, enrolled: bool
) -> SessionState:
    """Map fresh server-side risk evidence to an explicit session state.

    A revoked or expired session is terminal. Missing evidence remains distinct
    from a normal low-risk session, and only enrolled low-risk sessions become
    eligible for ordinary protected-resource policy evaluation.
    """
    if current_state in {SessionState.REVOKED, SessionState.EXPIRED}:
        return SessionState(current_state)
    if risk_band == RiskBand.REVOKE:
        return SessionState.REVOKED
    if risk_band == RiskBand.RESTRICT:
        return SessionState.RESTRICTED
    if risk_band == RiskBand.CHALLENGE:
        return SessionState.CHALLENGE_REQUIRED
    if risk_band == RiskBand.INSUFFICIENT_EVIDENCE:
        return SessionState.OBSERVATION_INSUFFICIENT
    return (
        SessionState.ENROLLED_ALLOWED
        if enrolled
        else SessionState.AUTHENTICATED_UNENROLLED
    )


def smooth_risk(previous: float | None, evidence: float, quality: float) -> float:
    """Quality-weighted EMA. Missing evidence is handled by policy, not made low risk."""
    if quality <= 0:
        return previous if previous is not None else 0.5
    alpha = min(0.7, max(0.1, quality))
    return evidence if previous is None else alpha * evidence + (1 - alpha) * previous
