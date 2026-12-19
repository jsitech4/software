# Development

Prerequisites: Windows 11 + WSL2/Docker Desktop or Linux, Python 3.12+ (3.12 is the container baseline), Node 20+, Docker Compose v2. Recommended: 4 CPU cores, 16 GB RAM, 80 GB free disk.

```powershell
Copy-Item .env.example .env
# Set random local-only secrets in .env; never commit it.
./scripts/bootstrap-dev.ps1
./scripts/verify-all.ps1
./scripts/start-dev.ps1
```

The script does not seed accounts or participant data. Configure Keycloak roles and real TOTP enrollment through its administration UI. Use `./scripts/stop-dev.ps1` to stop without removing volumes. Backup and restore helpers use the PostgreSQL container identity, so do not export database credentials to the host. Run either with `-DryRun` first. `restore.ps1` recreates only an explicitly isolated restore database and refuses the live primary database.

Keycloak is deliberately published only through Caddy at `http://localhost/idp/`; therefore local `KEYCLOAK_PUBLIC_HOSTNAME` must be `http://localhost/idp`.

## Troubleshooting

`docker compose config` must succeed before starting. The `protected-resource` service intentionally has no `ports:` mapping; access it only via Caddy → Envoy. Docker Desktop must be started manually on Windows.

