# Acceptance criteria status

| Gate | Status | Evidence / limitation |
|---|---|---|
| AC-01 build and launch | Locally verified | Compose stack built, migrations through `0005_export_artifacts` applied, core services healthy, participant and admin routes served |
| AC-02 OIDC + local synthetic MFA | Partially verified | BFF state/nonce/PKCE redirect and Keycloak discovery verified; a synthetic participant completed TOTP and yielded AMR `otp` / server strength 2, including a fresh locally initiated Keycloak step-up reauthentication. Real-user and automatic risk-triggered step-up remain unverified. |
| AC-03 consented collector | Locally partially verified | consent was recorded, local browser practice windows were accepted, raw text was not inspected, all local-demo records were excluded from model training, and browser withdrawal caused same-session protected denial before consent was re-recorded; broader browser e2e coverage remains pending |
| AC-04 model registry | Partial | deterministic session-grouped candidate fit, held-out scoring, and MFA-admin promotion guard; no empirical data |
| AC-05 risk states | Partial | policy state logic and isolated approved-model scorer wiring tests cover low/challenge/restrict/revoke session transitions; no empirical scorer result or model efficacy claim |
| AC-06–08 gateway enforcement | Locally partially verified | anonymous protected request denied; prior labelled temporary fixture allowed; an MFA synthetic admin revoked an active synthetic participant from the dashboard; that participant's next browser protected request persisted `deny: session_not_active` with matching Envoy action. The current synthetic participant was denied from both administrator and records resources as `role_not_authorized`; automated policy tests cover those routes. The normal allow path remains incomplete. |
| AC-09 real risk MFA | Partially verified | A fresh locally initiated synthetic Keycloak step-up reauthentication completed with password plus OTP. When the authoritative server state becomes `challenge-required`, the portal now directs the session to that step-up route; automatic risk triggering remains unverified because no approved empirical model/data exists. |
| AC-10 dashboard | Locally partially verified | Admin-only overview, pseudonymous participant/session/model views, paginated audit endpoint, and consent-eligible research-manifest export are implemented. A synthetic MFA admin loaded the dashboard and created a verified zero-row local export. Policy editing and richer reports remain incomplete. |
| AC-11 metrics | Partial | split guard/definitions present; no data |
| AC-12–13 automated/deployment | Partial | 84 backend tests, image build, local/production Compose validation, production Caddy validation, Python/npm dependency audits, Compose startup, migration, edge/gateway smoke tests, six credential-free live Playwright smoke tests (including baseline edge headers), authenticated browser rate-limit denial, fail-closed Redis-unavailable intake denial, and API-restart session persistence run; broader authenticated E2E, load tests, and production TLS remain pending |
| AC-14 production runbook | Provided, unverified | no remote authority |
| AC-15 traceability | Documented | `docs/traceability.md` maps every AC-01–AC-15 gate to implementation, validation, and factual limits. |

