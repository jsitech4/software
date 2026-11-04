# Traceability

| Objective | Implementation | Validation |
|---|---|---|
| Consent and privacy | `collector.ts`, consent model | security/schema tests |
| Behavioral models | `app/ml.py` | `test_ml.py` |
| Deterministic risk policy | `app/domain.py`, Rego | `test_domain.py`, Rego tests |
| Real PEP path | Envoy + adapter + API | config/security tests; local HTTP 403 gateway decision and persisted enforcement evidence |
| Session revoke | `main.py`, admin dashboard | synthetic administrator browser revoke followed by persisted next-request Envoy denial |
| Admin operations | admin API routes + `apps/admin-web` | RBAC/static security contracts; locally browser-verified synthetic admin MFA dashboard access |
| Research protocol | `research/protocols` | documented human process |

