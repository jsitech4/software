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


def test_edge_declares_baseline_browser_security_headers():
    caddy = Path("infra/caddy/Caddyfile").read_text()
    for header in (
        'X-Content-Type-Options "nosniff"',
        'Referrer-Policy "no-referrer"',
        'Permissions-Policy "camera=(), microphone=(), geolocation=()"',
        'X-Frame-Options "DENY"',
        "Content-Security-Policy",
    ):
        assert header in caddy


def test_production_caddy_replaces_local_ephemeral_cert_storage():
    production = Path("compose.production.yaml").read_text()
    production_caddy = Path("infra/caddy/Caddy.productionfile").read_text()
    verify_script = Path("scripts/verify-all.ps1").read_text()
    assert "tmpfs: !override" in production
    assert "- /tmp" in production
    assert "- caddy-data:/data" in production
    assert "- caddy-config:/config" in production
    assert 'COOKIE_SECURE: "true"' in production
    assert 'PUBLIC_HOSTNAME: ${PUBLIC_HOSTNAME:?set the production DNS hostname}' in production
    assert 'PUBLIC_ORIGIN: https://${PUBLIC_HOSTNAME:?set the production DNS hostname}' in production
    assert 'KEYCLOAK_PUBLIC_URL: https://${PUBLIC_HOSTNAME:?set the production DNS hostname}/idp' in production
    assert 'KC_HOSTNAME: https://${PUBLIC_HOSTNAME:?set the production DNS hostname}/idp' in production
    assert "command: [start, --import-realm, --http-relative-path=/idp]" in production
    assert 'KC_HTTP_ENABLED: "true"' in production
    assert "KC_PROXY_HEADERS: xforwarded" in production
    assert "KC_DB: postgres" in production
    assert "KC_DB_URL: jdbc:postgresql://postgres:5432/${POSTGRES_DB:-ztbnac}" in production
    assert 'Permissions-Policy "camera=(), microphone=(), geolocation=()"' in production_caddy
    production_idp = production_caddy.split("handle /idp/*", 1)[1].split("handle /admin/*", 1)[0]
    assert "header_down Content-Security-Policy" in production_idp
    assert "script-src 'self' 'unsafe-inline'" in production_idp
    assert 'header_down X-Frame-Options "SAMEORIGIN"' in production_idp
    assert "-f compose.yaml -f compose.production.yaml config" in verify_script
    assert "caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile" in verify_script


def test_verification_includes_pinned_python_vulnerability_audit():
    requirements = Path("services/api/requirements.txt").read_text()
    verify_script = Path("scripts/verify-all.ps1").read_text()
    assert "pip-audit==2.10.1" in requirements
    assert "-m pip_audit -r services/api/requirements.txt" in verify_script


def test_production_preflight_rejects_placeholders_without_exposing_values():
    preflight = Path("scripts/preflight-production.ps1").read_text()
    assert "A production preflight requires a public DNS hostname" in preflight
    assert "unset or placeholder value" in preflight
    assert "docker compose -f compose.yaml -f compose.production.yaml config --quiet" in preflight
    assert "caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile" in preflight


def test_production_keycloak_script_requires_explicit_apply_and_validates_origins():
    script = Path("scripts/configure-keycloak-production.ps1").read_text()
    assert "[switch]$Apply" in script
    assert "if (-not $Apply)" in script
    assert "participant-bff" in script
    assert 'https://$PublicHostname' in script
    assert "redirectUris" in script and "webOrigins" in script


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


def test_behavior_submission_is_redis_rate_limited_per_server_session():
    source = Path("services/api/app/main.py").read_text()
    limiter = Path("services/api/app/rate_limit.py").read_text()
    assert "Depends(enforce_behavior_window_rate_limit)" in source
    assert "RedisSlidingWindowRateLimiter" in source
    assert "ZREMRANGEBYSCORE" in limiter
    assert '"Retry-After"' in source


def test_logout_revokes_the_server_session_and_clears_both_browser_cookies():
    source = Path("services/api/app/main.py").read_text()
    portal = Path("apps/participant-web/src/main.tsx").read_text()
    logout_route = source.split('@app.post("/api/v1/auth/logout")', 1)[1]
    assert 'actor.revoked_reason = "user_logout"' in logout_route
    assert 'response.delete_cookie("zt_session", path="/")' in logout_route
    assert 'response.delete_cookie("zt_csrf", path="/")' in logout_route
    assert "'/api/v1/auth/logout'" in portal
    assert 'x-csrf-token' in portal


def test_model_promotion_requires_server_evaluated_session_split():
    source = Path("services/api/app/main.py").read_text()
    assert '"/api/v1/models/{model_id}/evaluate"' in source
    assert "session_grouped_split" in source
    assert '"server-side session-grouped evaluation required before promotion"' in source
    promotion = source.split('@app.post("/api/v1/models/{model_id}/promote")', 1)[1]
    assert "require_admin(actor, db)" in promotion


def test_behavior_risk_changes_create_auditable_server_session_transition():
    source = Path("services/api/app/main.py").read_text()
    assert "state_after_risk" in source
    assert 'event_type="risk_session_transition"' in source
    assert 'actor.revoked_reason = "extreme_correlated_risk"' in source


def test_challenge_state_is_returned_to_the_portal_with_a_real_step_up_route():
    source = Path("services/api/app/main.py").read_text()
    portal = Path("apps/participant-web/src/main.tsx").read_text()
    assert '"session_state": actor.state' in source
    assert "result.session_state === 'challenge-required'" in portal
    assert 'href="/api/v1/auth/step-up"' in portal


def test_research_export_requires_mfa_admin_and_excludes_feature_vectors():
    source = Path("services/api/app/main.py").read_text()
    exporter = Path("services/api/app/exports.py").read_text()
    export_route = source.split('@app.post("/api/v1/reports/export"', 1)[1]
    assert "require_admin(actor, db)" in export_route
    assert "ConsentRecord.export_eligible.is_(True)" in export_route
    assert "BehaviorWindow.synthetic.is_(False)" in export_route
    assert "feature vectors never export" in exporter
    assert 'HTTPException(503, "export storage unavailable")' in export_route


def test_admin_reports_and_audit_filters_remain_mfa_protected_and_aggregate_only():
    source = Path("services/api/app/main.py").read_text()
    assert '"/api/v1/admin/reports/overview"' in source
    report = source.split('@app.get("/api/v1/admin/reports/overview")', 1)[1]
    assert "require_admin(actor, db)" in report
    assert "Aggregate operational evidence only" in report
    audit = source.split('@app.get("/api/v1/admin/audit")', 1)[1]
    assert "from_time" in audit and "to_time" in audit
    assert "audit times must include a timezone" in audit


def test_backup_and_restore_use_only_the_postgres_container_identity():
    backup = Path("scripts/backup.ps1").read_text()
    restore = Path("scripts/restore.ps1").read_text()
    assert 'sh -c \'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"\'' in backup
    assert 'dropdb -U "$POSTGRES_USER" --if-exists "$1"' in restore
    assert 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"' in restore
    assert "Refusing to restore into the live primary database" in restore


def test_performance_smoke_exercises_the_gateway_with_a_forged_opaque_cookie():
    script = Path("scripts/performance-smoke.ps1").read_text()
    assert "MaxP95Milliseconds" in script
    assert "Cookie: zt_session=00000000-0000-0000-0000-000000000000" in script
    assert "ExpectedStatus 403" in script
    assert "not a capacity or production load certification" in script
