# Architecture

```mermaid
sequenceDiagram
Browser->>Keycloak: OIDC Authorization Code + PKCE
Keycloak->>API: validated ID/token claims
Browser->>API: numeric consented window + server session
Browser->>Caddy: protected request
Caddy->>Envoy: proxy only
Envoy->>AuthzAdapter: ext_authz each request
AuthzAdapter->>API: internal current-state check
API->>AuthzAdapter: policy decision
AuthzAdapter->>Envoy: 200 allow / 403 or 503 deny
Envoy->>ProtectedResource: only if allowed
```

Policy Administration is the authenticated API/admin process; Policy Engine is deterministic policy logic (and the companion Rego policy); Envoy is the PEP. The protected resource has only a private Docker network and no host port.

State flow: unauthenticated → authenticated-unenrolled → enrolled-allowed; evidence may transition to challenge-required, restricted, or revoked. Expiry and revocation always deny. Browser telemetry is forgeable and is never treated as a cryptographic identity assertion.

