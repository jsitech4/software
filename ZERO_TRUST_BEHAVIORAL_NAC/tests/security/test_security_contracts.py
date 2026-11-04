from pathlib import Path


def test_upstream_has_no_host_port():
    compose = Path("compose.yaml").read_text()
    segment = compose.split("  protected-resource:", 1)[1].split("  authz-adapter:", 1)[
        0
    ]
    assert "ports:" not in segment


def test_envoy_fails_closed():
    assert "failure_mode_allow: false" in Path("infra/envoy/envoy.yaml").read_text()


def test_authz_does_not_trust_roles():
    source = Path("services/api/app/authz_adapter.py").read_text()
    assert (
        'headers.get("x-forwarded-user")' not in source
        and 'headers.get("x-forwarded-role")' not in source
    )


def test_sensitive_capture_exclusions_are_present():
    source = Path("apps/participant-web/src/collector.ts").read_text()
    assert "type!=='password'" in source and "one-time-code" in source


def test_gateway_uses_cookie_not_browser_supplied_session_header():
    caddy = Path("infra/caddy/Caddyfile").read_text()
    envoy = Path("infra/envoy/envoy.yaml").read_text()
    assert "header_up -X-Session-ID" in caddy
    assert "{exact: cookie}" in envoy


def test_cookie_state_changes_require_csrf_validation():
    source = Path("services/api/app/main.py").read_text()
    assert "def require_csrf" in source
    assert source.count("Depends(require_csrf)") >= 3


def test_gateway_persists_decision_and_enforcement_evidence():
    source = Path("services/api/app/main.py").read_text()
    assert "AuthorizationDecision(" in source
    assert "EnforcementAction(" in source
    assert 'pep="envoy-ext-authz"' in source


def test_admin_operational_routes_require_server_side_admin_role():
    source = Path("services/api/app/main.py").read_text()
    assert "def require_admin" in source
    assert '"administrator MFA required"' in source
    for route in ("/api/v1/admin/overview", "/api/v1/admin/sessions", "/api/v1/admin/audit"):
        assert route in source


def test_admin_assets_are_scoped_to_the_admin_route():
    vite_config = Path("apps/admin-web/vite.config.ts").read_text()
    assert "base:'/admin/'" in vite_config


def test_bff_emits_realm_roles_for_server_side_rbac():
    realm = Path("infra/keycloak/realm.json").read_text()
    assert "oidc-usermodel-realm-role-mapper" in realm
    assert '"claim.name":"realm_access.roles"' in realm


def test_validated_identity_role_claim_is_synchronized_server_side():
    source = Path("services/api/app/main.py").read_text()
    assert "def role_from_claims" in source
    assert "elif user.role != role:" in source
    assert 'event_type="identity_role_synchronized"' in source


def test_admin_revoke_action_uses_csrf_protected_server_endpoint():
    source = Path("apps/admin-web/src/main.tsx").read_text()
    assert "/api/v1/sessions/${session.id}/revoke" in source
    assert '"x-csrf-token": csrf()' in source
    assert "administrator_dashboard_revoke" in source


def test_inactive_session_gateway_denial_is_persisted():
    source = Path("services/api/app/main.py").read_text()
    assert 'reason="session_not_active"' in source
    assert '"action": "revoke"' in source
    assert "session_found" in source
