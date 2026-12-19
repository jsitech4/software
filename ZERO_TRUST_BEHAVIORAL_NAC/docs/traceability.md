# Requirements traceability

This matrix maps the authoritative acceptance criteria to implementation,
validation, and factual status. "Local" means evidence from this Docker-based
prototype; it is not a claim of production readiness or research validity.

| Gate | Implementation | Validation / evidence | Current status |
|---|---|---|---|
| AC-01 Build and launch | `compose.yaml`, Alembic migrations, health endpoints | `scripts/verify-all.ps1`; local Compose health checks; migration `0005_export_artifacts` | Locally verified |
| AC-02 OIDC and MFA | `app/oidc.py`, `app/main.py`, Keycloak realm and AMR setup script | PKCE redirect Playwright check; local synthetic OTP login and step-up audit | Partially verified; real-user flow remains external |
| AC-03 Consent and collector | `apps/participant-web/src/collector.ts`, consent/enrollment/window routes | Local synthetic consent, withdrawal, re-consent, and numeric-window tests; sensitive-capture contracts | Locally partially verified; no research collection |
| AC-04 Model registry | `app/ml.py`, model routes, artifact integrity checks | Session-split and evaluation unit tests; MFA-admin promotion guard | Partial; no approved non-synthetic data/model |
| AC-05 Risk states | `app/domain.py`, behavior-window risk handling | Domain/unit tests for low, challenge, restrict, revoke, and insufficient evidence; isolated approved-model scorer-to-session transition checks; audited transition logic | Partial; no empirical scorer result |
| AC-06 Role-separated gateway access | `app/domain.py`, Envoy, adapter, protected resource | Browser and persisted participant role denials; domain role matrix tests | Deny-side locally verified; normal allow requires approved model/data |
| AC-07 No upstream bypass | private `protected-resource` network and Envoy configuration | Security contract; Compose port inspection; anonymous protected denial | Locally verified |
| AC-08 Revoke-next-request | session revoke route, admin dashboard, adapter authorization | Local synthetic administrator revoke followed by persisted Envoy denial | Locally verified |
| AC-09 Risk MFA | Keycloak step-up route, `prompt=login`, `max_age=0`, AMR verification | Local synthetic user completed server-verified step-up | Partial; automatic risk trigger requires approved model/data |
| AC-10 Admin dashboard and audit | admin API routes, `apps/admin-web`, export/report code | MFA synthetic admin dashboard, operational report, zero-row privacy-preserving export | Locally partially verified |
| AC-11 Metrics | split manifest, held-out evaluation and methodology | ML unit tests and `docs/ml-methodology.md` | Partial; no empirical metrics without approved data |
| AC-12 Automated tests | unit/integration/security suites and `tests/e2e` | 84 backend checks; six credential-free live Playwright checks; Ruff | Locally verified within documented scope |
| AC-13 Repeatability and secrets | Compose volumes/health checks, restart/backup scripts, `.env.example` | API restart persistence, isolated restore drill, placeholder preflight, audits | Locally partially verified; no production secret service |
| AC-14 Deployment runbook | production overlay, Caddy production file, preflight and Keycloak helper scripts | merged Compose/Caddy validation with `verify.invalid`; missing hostname rejected | Provided and configuration-validated; no remote deployment |
| AC-15 Traceability | this matrix plus `docs/acceptance-criteria.md` and `docs/IMPLEMENTATION_PROGRESS.md` | Reviewable links from every acceptance gate to code, tests, and limits | Documented |

## Boundaries that remain

- Local demo windows are marked non-research and excluded from training/export.
- No raw typed text, passwords, OTPs, or browser cookies are used as evidence.
- No normal behavioral allow, model performance, real participant, public TLS,
  physical NAC, or production deployment claim is made without the relevant
  approved data, infrastructure, and authorization.

