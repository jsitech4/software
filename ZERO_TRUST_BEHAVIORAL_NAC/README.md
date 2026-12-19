# Zero-Trust Network Access Control Using ML-Based Behavioral Authentication

This repository is a research prototype for application-layer, zero-trust access
control. It collects consented, numeric-only, in-portal behavioural aggregates;
evaluates policy and behavioural risk on the server; and protects a demonstration
resource through Envoy external authorization (`ext_authz`).

It is not physical 802.1X or Wi-Fi admission control, and it does not observe
activity outside the participant portal. No real participant data is bundled.
Synthetic fixtures and automated tests must never be reported as participant-study
results or as ML-accuracy evidence.

## Architecture

| Area           | Component                                | Responsibility                                                                      |
| -------------- | ---------------------------------------- | ----------------------------------------------------------------------------------- |
| Public edge    | Caddy                                    | The only public local entry point: `http://localhost`.                              |
| Identity       | Keycloak                                 | OIDC identity provider, realms, administrator accounts, roles, and MFA/TOTP.        |
| Application    | FastAPI                                  | Consent, telemetry validation, risk, model, session, audit, and authorization APIs. |
| Data           | PostgreSQL and Redis                     | Persistent records and transient service state.                                     |
| Enforcement    | Envoy and authorization adapter          | A decision is requested before each protected-resource request.                     |
| Protected demo | Nginx resource                           | Private Docker-network demo resource; no host port is published.                    |
| Clients        | Participant and administrator React apps | Prototype browser interfaces.                                                       |

Protected-resource request flow:

`Browser -> Caddy -> Envoy ext_authz -> authorization adapter -> API decision -> protected resource`

## Repository layout

```text
apps/                 Browser applications and protected demo resource
services/api/         FastAPI API, OIDC BFF, database migrations, tests
infra/caddy/          Public reverse-proxy configuration
infra/envoy/          External authorization configuration
infra/keycloak/       Realm import configuration
infra/opa/            Baseline policy and policy tests
docs/                 Architecture, privacy, deployment, and progress records
scripts/              Windows/PowerShell helper scripts
compose.yaml          Local development topology
step.txt              Continuation handoff for a future Codex session
```

## Prerequisites

- Docker Desktop with its engine running and Docker Compose v2 (Windows), or
  Docker Engine with Compose v2 (Linux).
- A modern browser. A private/incognito window is useful for a clean login test.
- Optional host development tools: Python 3.12+ and Node 20+.

## Client demonstration package

To create a clean local-sandbox handover archive for a client, use
`./scripts/export-client-demo.ps1`. The archive is deliberately whitelisted and
excludes runtime databases, generated secrets, credentials, behavioural labels,
research records, and model artefacts. See
[the client demonstration handover guide](docs/client-demo-handover.md).

Recommended local capacity: 4 CPU cores, 16 GB RAM, and 80 GB free disk.

## Fresh-clone setup on Windows PowerShell

Run commands from the repository root. Never commit the generated `.env` file.

```powershell
Copy-Item .env.example .env
```

Open `.env` in an editor and replace all placeholder secrets. For local-only
session and authorization secrets, this PowerShell-compatible helper generates a
32-byte URL-safe value:

```powershell
function New-LocalSecret {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
        [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    }
    finally {
        $rng.Dispose()
    }
}
```

Generate two different values and place them beside `SESSION_SIGNING_SECRET` and
`INTERNAL_AUTHZ_TOKEN`. Do not paste a secret into chat, a terminal transcript, a
report, or a commit.

Before first startup, set the local Keycloak bootstrap account in `.env`:

```text
KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME=local-admin
KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD=choose-a-private-local-password
KEYCLOAK_PUBLIC_HOSTNAME=http://localhost/idp
KEYCLOAK_PUBLIC_URL=http://localhost/idp
```

For a first run that uses the unmodified development template, the Keycloak
administrator sign-in is deliberately simple:

| Local development default only | Value               |
| ------------------------------ | ------------------- |
| Username                       | `local-admin`       |
| Password                       | `change-before-use` |

These values are public development defaults, not secrets. They must never be
used outside localhost and must be changed immediately after the first sign-in.
For a fresh clone, preferably replace the password in `.env` before starting
Keycloak for the first time.

`KEYCLOAK_CLIENT_ID=participant-bff` identifies the participant application. It
is not the Keycloak administrator username. The client-secret placeholder is not
used to sign in to the Keycloak Administration Console in this public-client setup.

Start and inspect the stack:

```powershell
docker compose config
docker compose up -d --build
docker compose ps
```

For the full local MFA evidence configuration, use the project start helper after
the first build (it waits for Keycloak and configures non-secret password/OTP AMR
references idempotently):

```powershell
./scripts/start-dev.ps1
```

Wait until PostgreSQL, Redis, API, and Keycloak report healthy. Initial builds can
take several minutes while images and dependencies download.

## Local URLs and basic verification

| Purpose                 | URL                                          | Expected result                                 |
| ----------------------- | -------------------------------------------- | ----------------------------------------------- |
| Participant application | `http://localhost/`                          | Participant portal loads.                       |
| Administrator UI        | `http://localhost/admin/`                    | Administrator prototype loads.                  |
| API liveness            | `http://localhost/api/v1/health/live`        | HTTP 200 health response.                       |
| Keycloak admin          | `http://localhost/idp/admin/master/console/` | Keycloak sign-in page.                          |
| Protected resource      | `http://localhost/protected/documents/`      | Denied until a valid authorized session exists. |

Useful read-only diagnostics:

```powershell
docker compose ps
docker compose logs --tail 100 keycloak
curl.exe -sS http://localhost/api/v1/health/live
```

## Browser smoke tests

With the Compose stack running, execute the credential-free Playwright smoke
suite from PowerShell:

```powershell
./scripts/test-e2e.ps1
```

It uses the locally installed Microsoft Edge channel by default and verifies the
public participant portal, anonymous administrator denial, protected-resource
fail-closed behavior, and the BFF's Authorization Code + PKCE redirect. It does
not sign in, collect behavior, require test-account credentials, or create
participant data. Override `PLAYWRIGHT_CHANNEL` only when the named local
browser is intentionally available.

For a plain-language, zero-cost walkthrough of the running local prototype, see
[the local demo guide](docs/local-demo-guide.md).

## Local performance smoke check

With the Compose stack running, measure the API liveness and fail-closed gateway
denial paths without using a participant session:

```powershell
./scripts/performance-smoke.ps1
```

The check uses a forged opaque session identifier and expects denial. It is a
short local regression smoke check, not a production capacity or load result.

## First Keycloak sign-in and password rotation

Rotate the bootstrap administrator password immediately after first local sign-in.
Never send it in chat or store it in a report, screenshot, log, or commit.

1. Open `http://localhost/idp/admin/master/console/`.
2. Sign in using the two `KEYCLOAK_BOOTSTRAP_ADMIN_*` values from local `.env`.
3. Ensure the realm selector says **Master**.
4. Choose **Users**, select the bootstrap administrator (normally `local-admin`),
   then open **Credentials**.
5. Choose **Set password** or **Reset password**.
6. Enter the new private password twice, set **Temporary** to off, and confirm.
7. Update `KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD` in your local `.env` as a private
   operator record. Do not commit `.env`.
8. Sign out and sign in again using the new password to verify the change.

Changing the bootstrap-password environment variable after Keycloak has created
its database does not reset an existing user. The Keycloak console action is the
actual password rotation; the `.env` update prevents operator documentation from
becoming stale.

For an existing older local `.env` that has no bootstrap variables, Compose uses
the development defaults in `compose.yaml`: `local-admin` and `change-before-use`.
Use those only to access an already-created local environment, then rotate the
password and add the bootstrap variables to `.env`.

## Create a synthetic participant test account

Use a synthetic account for functional checks. Do not enter a real participant's
name, email address, or other personal data into a development environment.

1. In Keycloak, switch from the **Master** realm to **Zero-Trust Behavioral NAC
   (Local)** (`zero-trust-nac`).
2. Open **Users** and select **Create new user** / **Add user**.
3. Use `demo-participant` as the username, leave personal-information fields
   blank, leave the account enabled, and create it.
4. Open the new user's **Credentials** tab. Set a private test password twice and
   turn **Temporary** off.
5. Open **Role mapping**, choose **Assign role**, select the realm role
   `participant`, and assign it. The imported realm also has `researcher` and
   `admin` roles; do not assign those to the participant test account.
6. To test MFA later, add the Keycloak required action **Configure OTP** to this
   synthetic account. On its next sign-in, Keycloak will display a QR code for a
   TOTP authenticator application. Complete this only with an authenticator under
   the operator's control, and do not capture the QR code or TOTP values in a
   report or chat.

The test account validates the software integration only. It is not a research
participant, does not supply real study data, and must not be counted in research
analysis. Remove it only when its local test purpose has ended and before any
formal study data collection begins.

## Validate participant BFF login and TOTP enrollment

After the synthetic account has its password, `participant` role, and **Configure
OTP** required action, perform this browser-only local integration check:

1. Open a new private/incognito browser tab and visit `http://localhost/`.
2. Select **Sign in securely**. The browser is redirected to Keycloak through the
   API's Authorization Code with PKCE BFF flow.
3. Sign in as `demo-participant` using its private test password.
4. Keycloak should require **Configure OTP**. Scan the QR code with an
   operator-controlled authenticator app and enter the resulting one-time code.
5. Let Keycloak redirect back to the participant portal.
6. Do not copy the password, QR code, TOTP secret, one-time code, browser cookies,
   or authorization-code URL into chat, screenshots, logs, or a report.

If a clean password-plus-OTP reauthentication is required, close **every** private/
incognito browser window first, then open a new private window. Closing one tab
does not clear the shared private-session cookies while another private window is
still open. A reused Keycloak SSO session can return to the portal immediately.

Expected local integration outcome: the portal reloads after the redirect and the
API creates a server-side participant session. This demonstrates local OIDC/MFA
integration only; it does not validate behavioural-model accuracy, study consent,
or real participant enrollment. After the browser check, inspect only non-secret
service status/audit metadata before recording the result in the implementation
progress document.

The participant portal calls `/api/v1/auth/session` on load and displays the
server-reported role and authentication strength. A value of `2` is expected only
after the token contains an OTP/MFA authentication-method reference; `1` means
the session must not be treated as MFA-elevated.

The consent checkbox is a backend action, not a visual-only control. Selecting it
records the `behavioral-research` scope with export eligibility disabled, then
starts the in-task aggregate collector. **Withdraw consent** calls the withdrawal
endpoint and stops new collection. Do not select consent for a real person without
the approved study procedure and their informed agreement.

For the synthetic test account only, the **Enrollment** control registers a
privacy-limited browser context and starts an enrollment run after active consent.
It sends a synthetic label plus coarse browser/screen/time-zone categories; it
does not send the raw user agent, device serial numbers, IP address, typed text,
or an authenticator secret. A duplicate synthetic browser label is safely treated
as an already-registered device while the consent-gated enrollment request remains
explicit.

The local Compose stack sets `LOCAL_DEMO_MODE=true`. The API—not the browser—then
marks each resulting observation and enrollment run as a **non-research test**.
Such windows are excluded from model training even when they meet the ordinary
quality checks. This label means “exclude this local functional test from study
analysis”; it does not claim that a person’s test keystroke timing was fabricated.
`compose.production.yaml` explicitly sets this mode to `false`; do not collect or
train on real data until ethics, consent, retention, governance, and deployment
approval are in place.

While an enrollment is in progress, each accepted quality-approved window updates
its usable-window counter. Five usable windows completes that enrollment workflow.
In the local demo, the counter demonstrates the workflow only—the data remains
ineligible for model training.

## Validate the administrator dashboard

The administrator dashboard is at `http://localhost/admin/`. It is a separate
application view, protected by the same server-side session and role checks as
the API. It shows pseudonymous operational records only; it does not expose raw
typed content or behavioural feature vectors.

For a local functional check, create a new **synthetic** Keycloak user such as
`demo-admin` in the `zero-trust-nac` realm. Give it a private non-temporary
password, assign only the realm role `admin`, and add the Keycloak **Configure
OTP** required action. Do not reuse the local Keycloak bootstrap administrator as
a study or application administrator account.

1. Close the synthetic participant's private browser window, then open a new
   private window. This avoids Keycloak SSO selecting the participant account.
2. Open `http://localhost/admin/` and select **Sign in securely**.
3. Sign in as the synthetic `demo-admin` account. Complete the Keycloak OTP
   enrollment/challenge and, if required, the profile form with synthetic values
   only. The API requires the server-verified OTP/MFA authentication strength for
   administrator views.
4. The dashboard should load operational counts, pseudonymous participant and
   session rows, the model registry, and recent audit events. A local test record
   is not study data and is not labelled as a real participant result.

If the page says **Administrator role required**, confirm that the user was
assigned the realm role `admin` before its first application login. The backend
intentionally ignores roles supplied by the browser.

The realm definition adds Keycloak's `oidc-amr-mapper` to the participant BFF
client so completed password/OTP authenticators can be represented in the ID
token. The API treats an `otp` or `mfa` AMR value as authentication strength 2.
The mapper is required for server-side MFA enforcement evidence; merely enrolling
an authenticator is not sufficient. See Keycloak's official
[protocol-mapper reference](https://www.keycloak.org/admin-api/protocol-mappers).

The normal `scripts/start-dev.ps1` command runs
`scripts/configure-keycloak-amr.ps1` after Compose starts. That script adds the
Keycloak execution references `pwd` and `otp` to the default browser flow. These
non-secret references are necessary for Keycloak's AMR mapper to report which
completed authentication methods the API may evaluate. Do not replace them by
checking whether an OTP credential merely exists; enrollment alone is not proof
that an OTP was completed during the current login.

## Keycloak routing and troubleshooting

Keycloak is intentionally available through Caddy at `/idp/`, not on a separate
host port. Keep these local values exactly as shown:

```text
KEYCLOAK_PUBLIC_HOSTNAME=http://localhost/idp
KEYCLOAK_PUBLIC_URL=http://localhost/idp
```

After changing either value, recreate Keycloak:

```powershell
docker compose up -d --force-recreate keycloak
docker compose ps keycloak
```

| Symptom                                       | Remedy                                                                                                                                                                                  |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Docker cannot connect                         | Start Docker Desktop and wait for its engine to run.                                                                                                                                    |
| Console is stuck loading                      | Use `Ctrl+Shift+R` and confirm the public hostname includes `/idp`.                                                                                                                     |
| `react/jsx-runtime` browser error             | Run `docker compose up -d --force-recreate caddy`.                                                                                                                                      |
| "Something went wrong" before sign-in         | Recreate Caddy. Keycloak needs its same-origin authentication iframe.                                                                                                                   |
| `Invalid parameter: redirect_uri`             | Use `http://localhost/idp/admin/master/console/`. Keep Keycloak's built-in `security-admin-console` redirect URI as `/admin/master/console/*`; Keycloak applies the `/idp` path itself. |
| Protected resource cannot be reached directly | Expected: it deliberately has no host `ports:` mapping.                                                                                                                                 |

The Caddy configuration permits Keycloak's required inline module map and
same-origin iframe only on `/idp/`; other application routes retain frame denial.

## Operations and checks

Start or rebuild services:

```powershell
docker compose up -d --build
```

Stop while preserving local databases, Keycloak state, and model artifacts:

```powershell
docker compose stop
```

Do not run `docker compose down -v` unless you intend to erase local PostgreSQL,
Keycloak configuration, Redis data, and model artifacts. It is destructive.

Run available project checks after material changes:

```powershell
./scripts/verify-all.ps1
```

### Local administrator revocation check

This check proves that the gateway consults current server-side session state on
every protected request. Use synthetic local accounts only.

1. Sign in as `demo-participant` in a normal browser window and leave
   `http://localhost/protected/documents/` open. It may be denied for insufficient
   enrollment/model evidence; leave its session active for the next step.
2. In a separate private browser window, sign in at `http://localhost/admin/` as
   `demo-admin` with Keycloak OTP/MFA.
3. In **Sessions**, select the current `participant` row, never the current admin
   row, and choose **Revoke**. The dashboard uses the CSRF-protected server API;
   the reason is recorded as `administrator_dashboard_revoke`.
4. Return to the participant's existing protected-resource page and reload it.
   The gateway must deny it. Server audit/evidence should report
   `session_not_active` with a revoked session, and the persisted Envoy action
   should have expected/actual outcome `deny`.

This validates the local synthetic revoke-next-request path. It is not evidence
of real-user collection, model accuracy, or production deployment.

Prior recorded automated result: 16 tests passed with one `joblib` deprecation
warning. Repeat checks after changes. This result is not evidence of production
readiness, real-user usability, or behavioural-model performance.

## Security and research boundaries

- The BFF uses OIDC Authorization Code with PKCE; server-side sessions and CSRF
  checks protect state-changing API routes.
- The browser-facing API disables raw Uvicorn access logs because OIDC callback
  query strings can contain short-lived authorization codes. Security-relevant
  application events are recorded in the database audit trail without tokens.
  OIDC login audit events retain only the non-secret AMR/ACR authentication
  context needed to verify the server-side MFA decision.
- Envoy delegates protected requests to the authorization adapter, which obtains
  a server-side policy/risk decision from the API.
- Behavioural processing is limited to consented numeric aggregates from the
  participant portal. It is not keylogging or device-wide surveillance.
- Without an approved model, behavioural submission returns `insufficient_evidence`.
  Do not interpret that as authentication success or ML accuracy.
- Real participant recruitment, ethics approval, consent governance, retention,
  production DNS/TLS, physical NAC integration, and deployment remain separate
  tasks requiring real authorization and infrastructure.

For report writing, distinguish implemented components from synthetic/automated
test evidence and from claims requiring a real approved study. Consult
`docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PROGRESS.md`, and
`CODEX_FULL_BUILD_PROMPT_ZERO_TRUST_BEHAVIORAL_NAC.md` for supporting detail.

## Production note

`compose.production.yaml` is a deployment overlay, not proof of production
deployment. Before use outside localhost, provide real DNS, TLS, firewall rules,
secret management, backups/restoration tests, monitoring, and approved research
governance. Do not expose PostgreSQL, Redis, Keycloak, API, Envoy, or the
authorization adapter directly to the Internet.
