# Acceptance criteria status

| Gate | Status | Evidence / limitation |
|---|---|---|
| AC-01 build and launch | Locally verified | Compose stack built, migrations through `0004_non_research_enrollment` applied, core services healthy, participant and admin routes served |
| AC-02 OIDC + local synthetic MFA | Partially verified | BFF state/nonce/PKCE redirect and Keycloak discovery verified; a synthetic participant completed TOTP and yielded AMR `otp` / server strength 2. Real-user and risk-triggered step-up remain unverified. |
| AC-03 consented collector | Locally partially verified | consent was recorded, one browser practice window was accepted, raw text was not inspected, and the local-demo record was excluded from model training; broader browser e2e coverage remains pending |
| AC-04 model registry | Partial | deterministic unit fit; no empirical data |
| AC-05 risk states | Partial | policy state logic/unit tests; scorer wiring incomplete |
| AC-06–08 gateway enforcement | Locally partially verified | anonymous protected request denied; prior labelled temporary fixture allowed; an MFA synthetic admin revoked an active synthetic participant from the dashboard; that participant's next browser protected request persisted `deny: session_not_active` with matching Envoy action. Role matrix and normal allow path remain incomplete. |
| AC-09 real risk MFA | Not verified | requires Keycloak flow integration |
| AC-10 dashboard | Locally partially verified | Admin-only overview, pseudonymous participant/session/model views, and paginated audit endpoint are implemented. A synthetic admin with Keycloak OTP/MFA strength 2 loaded the dashboard. Functional policy/edit/export/report workflows remain incomplete. |
| AC-11 metrics | Partial | split guard/definitions present; no data |
| AC-12–13 automated/deployment | Partial | unit/security tests, image build, Compose startup, migration, edge/gateway smoke tests run; e2e/load tests pending |
| AC-14 production runbook | Provided, unverified | no remote authority |
| AC-15 traceability | Partial | `docs/traceability.md` |

