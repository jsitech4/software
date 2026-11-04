package ztbnac.authz_test
import data.ztbnac.authz

test_default_deny if { authz.decision.action == "restrict" with input as {} }
test_revoked_denied if { authz.decision.action == "revoke" with input as {"session": {"state": "revoked"}} }

