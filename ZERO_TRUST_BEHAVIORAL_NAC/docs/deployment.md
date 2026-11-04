# Deployment and operations

Local deployment uses `compose.yaml`; production overlays `compose.production.yaml` and must set `PUBLIC_HOSTNAME`, strong random secrets, production database credentials, and a production Keycloak realm outside Git.

```bash
docker compose -f compose.yaml -f compose.production.yaml config
docker compose -f compose.yaml -f compose.production.yaml up -d --build
```

For a supported Ubuntu LTS server: create a non-root sudo operator with SSH keys, apply updates, install Docker Engine/Compose from official Docker documentation, and firewall only 80/443 plus restricted SSH. Do not expose Docker, PostgreSQL, Redis, Keycloak, the API, the authorization adapter, or Envoy. Point DNS at the server and let Caddy obtain TLS. Apply migrations before serving traffic, then smoke-test login, TOTP, allowed resource, denied resource, revoke-next-request, and protected-upstream bypass from an external host.

Back up PostgreSQL and Caddy/Keycloak state encrypted and off-host; routinely perform a restore drill. Roll back by retaining the previous image/config and restoring only after stopping the affected services. Incident response: revoke sessions, rotate Keycloak/client/internal secrets, preserve audit evidence, assess export eligibility, and notify participants as required by the approved protocol.

No remote server, DNS, firewall, or production deployment is performed by this repository.

