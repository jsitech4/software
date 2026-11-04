# API

OpenAPI is available at `/docs` only on a trusted internal/development API route. Primary contracts currently implemented: health, OIDC login/callback/step-up/logout/session, policy evaluation, authenticated behaviour submission, session lookup/revocation, and internal-only gateway authorization. Behaviour submissions use the opaque HttpOnly `zt_session` cookie and are bound server-side; user and role claims from browsers are never accepted.

The BFF uses Authorization Code + PKCE and server-persisted one-time state/nonce/verifier records. The callback validates issuer, audience, JWKS signature, expiry, nonce, and subject/session continuity for step-up. Passwords and OTPs are entered only on the Keycloak page. Local callback URL: `http://localhost/api/v1/auth/callback`.

Cookie-authenticated state-changing routes require an `X-CSRF-Token` value matching the readable `zt_csrf` companion cookie. The session cookie itself is HttpOnly, Secure outside local development, and SameSite Lax.

