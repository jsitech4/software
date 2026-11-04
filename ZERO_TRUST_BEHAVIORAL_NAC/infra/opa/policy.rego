package ztbnac.authz

default decision := {"allow": false, "action": "restrict", "reason": "default_deny"}

decision := {"allow": false, "action": "revoke", "reason": "session_not_active"} if {
  input.session.state == "revoked"
}

decision := {"allow": false, "action": "challenge", "reason": "step_up_mfa_required"} if {
  input.risk.band == "challenge"
}

decision := {"allow": true, "action": "allow", "reason": "least_privilege_authorized"} if {
  input.session.state == "enrolled-allowed"
  input.session.auth_strength >= 2
  input.risk.band == "low"
  input.consent.active
  input.user.role in {"participant", "researcher", "admin"}
  input.resource == "/protected/documents"
}

