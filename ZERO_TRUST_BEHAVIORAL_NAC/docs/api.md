# API

OpenAPI is available at `/docs` only on a trusted internal/development API route. Primary contracts currently implemented: health, OIDC login/callback/step-up/logout/session, policy evaluation, authenticated behaviour submission, session lookup/revocation, and internal-only gateway authorization. Behaviour submissions use the opaque HttpOnly `zt_session` cookie and are bound server-side; user and role claims from browsers are never accepted.

The BFF uses Authorization Code + PKCE and server-persisted one-time state/nonce/verifier records. The callback validates issuer, audience, JWKS signature, expiry, nonce, and subject/session continuity for step-up. Passwords and OTPs are entered only on the Keycloak page. Local callback URL: `http://localhost/api/v1/auth/callback`.

Cookie-authenticated state-changing routes require an `X-CSRF-Token` value matching the readable `zt_csrf` companion cookie. The session cookie itself is HttpOnly, Secure outside local development, and SameSite Lax.

`POST /api/v1/behavior/windows` is limited by opaque server session using a Redis-backed sliding window. The default permits six attempts per 60 seconds, which accommodates normal 30-second collection while bounding replay and flood attempts. A limited request returns `429` with `Retry-After`; if Redis is unavailable, intake fails closed with `503` rather than accepting unbounded telemetry.

Model candidates are trained only from a deterministic session-grouped train partition. `POST /api/v1/models/{id}/evaluate` is MFA-admin-only and scores the server-recorded validation and test sessions without mixing session identifiers; genuine-only datasets return coverage and anomaly-score distributions rather than invented impostor metrics. `POST /api/v1/models/{id}/promote` rejects a candidate until that server-side evaluation has completed.

When a behaviour submission produces a server-side risk band, the session is transitioned and audited as `observation-insufficient`, `challenge-required`, `restricted`, or `revoked` as appropriate. A revoke writes the server-managed revocation timestamp/reason so the next gateway request fails closed.

`POST /api/v1/reports/export` is MFA-admin-only and creates a downloadable `research_manifest` CSV. It includes only pseudonymous metadata for participant records with active export eligibility and excludes local synthetic windows and behavioural feature vectors. Each export has an auditable job record and SHA-256 integrity check before download.

`GET /api/v1/admin/reports/overview` provides MFA-admin aggregate authorization, risk-band, and audit-event counts. It accepts optional timezone-aware `from_time` and `to_time` parameters. `GET /api/v1/admin/audit` supports the same bounded date filtering plus event-type filtering and pagination.

