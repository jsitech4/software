# Local demo guide

This project runs entirely on your computer through Docker. It is a local
prototype: it does not need a cloud account, domain name, or paid service.

## What is running

Open the project at `http://localhost/`. Docker runs these parts on your
computer:

| Part | What it does |
|---|---|
| Participant Portal | Shows consent, local enrollment, and the approved practice task. |
| Keycloak | Handles sign-in and MFA/OTP; the application never receives a password or OTP. |
| API | Stores consent, sessions, audit evidence, and local test results. |
| Redis | Protects behavior-window intake with a short per-session rate limit. |
| Caddy + Envoy | The security gateway. Protected content is denied unless the server authorizes the session. |
| Admin Dashboard | Shows pseudonymous, aggregate operational evidence for an MFA administrator. |
| PostgreSQL | Stores the local prototype's database state. |

Only Caddy is reachable from your browser. The database, Redis, API, Envoy,
and protected-resource service are not exposed as host ports.

## A safe project demonstration

1. Confirm the stack is running:

   ```powershell
   docker compose ps
   ```

   API, PostgreSQL, Redis, and Keycloak should show `healthy`.

2. Visit `http://localhost/` to show the participant portal. Explain that it
   collects only aggregate interaction measurements in the approved task; it
   does not store typed text, passwords, OTPs, key codes, screenshots, or raw
   pointer paths.

3. Visit `http://localhost/protected/documents/` without a valid authorized
   session. It should be denied. This demonstrates fail-closed gateway
   behavior.

4. Visit `http://localhost/admin/` without an administrator session. It should
   show no operational data. This demonstrates role and MFA protection.

5. If you use the local synthetic accounts, use only non-sensitive practice
   sentences. Local demo observations are explicitly excluded from model
   training and research export.

6. When finished, use **Sign out** in the participant portal and close private
   windows. To stop the local stack while keeping its local volumes:

   ```powershell
   ./scripts/stop-dev.ps1
   ```

## What the project proves locally

The local stack demonstrates consent controls, MFA-backed roles, rate limiting,
fail-closed gateway decisions, revocation, audit evidence, aggregate admin
reporting, backup/restore workflow, and security configuration checks.

It does **not** prove behavioral-model accuracy, allow collection from real
participants, or act as a public production network-access-control system.

## Optional future work

The production scripts are kept for a future deployment. Ignore them while
working locally. A real deployment needs a public hostname, real secrets,
approved data governance, and an external security review.
