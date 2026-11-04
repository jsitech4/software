# Test plan

The automated suite covers policy allow/deny/challenge/revoke/insufficient evidence, risk smoothing, exact numeric schema, duplicate/window validation, session-split leakage, deterministic ML fitting, sensitive-input exclusion, forged-header rejection intent, Envoy fail-closed configuration, and no protected upstream port. Before study release, execute and capture evidence for these additional cases: OIDC good/bad login; state/nonce/PKCE failure; TOTP enrollment and challenge; consent decline/withdraw; each task type; focus loss; clock inversion; replay; mismatched session; admin RBAC; policy audit; stale model; missing model; direct bypass; restriction; reauthentication; revoke-next-request; offline/reconnect; pagination; export eligibility; database migration; restart persistence; backup dry run; restore drill; dependency scan; rate-limit; CSP; TLS; and protected-request latency.

Pass means observed server/gateway evidence matches the stated deny/allow outcome. Store CI/local outputs under `artifacts/test-reports/`; do not replace these with narrative claims.

