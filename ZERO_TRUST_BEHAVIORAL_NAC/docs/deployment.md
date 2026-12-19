# Deployment and operations

Local deployment uses `compose.yaml`; production overlays `compose.production.yaml` and requires a public `PUBLIC_HOSTNAME`, strong random secrets, production database credentials, and a production Keycloak realm outside Git. The overlay derives the public origin, Keycloak URL, and Keycloak hostname from that DNS name, forces `LOCAL_DEMO_MODE=false` and `COOKIE_SECURE=true`, and starts Keycloak in production mode using PostgreSQL behind Caddy; do not override these production values. The Caddy Keycloak exception allows the IdP's required inline module map only on `/idp/*`; it does not apply to participant, admin, API, or protected routes.

```bash
docker compose -f compose.yaml -f compose.production.yaml config
docker compose -f compose.yaml -f compose.production.yaml up -d --build
```

Before a deployment, run the non-destructive preflight with the intended DNS
hostname. It checks only configuration structure and placeholder status; it
does not print secret values, resolve DNS, issue TLS certificates, or start
services.

```powershell
./scripts/preflight-production.ps1 -PublicHostname nac.example.org
```

After the production stack is running and the production Keycloak bootstrap
administrator has been configured, update the BFF redirect URI and web origin
without committing the hostname. The command is read-only unless `-Apply` is
present.

```powershell
./scripts/configure-keycloak-production.ps1 -PublicHostname nac.example.org
./scripts/configure-keycloak-production.ps1 -PublicHostname nac.example.org -Apply
```

For a supported Ubuntu LTS server: create a non-root sudo operator with SSH keys, apply updates, install Docker Engine/Compose from official Docker documentation, and firewall only 80/443 plus restricted SSH. Do not expose Docker, PostgreSQL, Redis, Keycloak, the API, the authorization adapter, or Envoy. Point DNS at the server and let Caddy obtain TLS. Apply migrations before serving traffic, then smoke-test login, TOTP, allowed resource, denied resource, revoke-next-request, and protected-upstream bypass from an external host.

Back up PostgreSQL and Caddy/Keycloak state encrypted and off-host; routinely perform a restore drill. Roll back by retaining the previous image/config and restoring only after stopping the affected services. Incident response: revoke sessions, rotate Keycloak/client/internal secrets, preserve audit evidence, assess export eligibility, and notify participants as required by the approved protocol.

No remote server, DNS, firewall, or production deployment is performed by this repository.

