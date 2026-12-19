# Implementation progress

Implemented: compose topology with private upstream, Envoy fail-closed ext_authz adapter, FastAPI core models/contracts, consented feature collector, basic participant/admin applications, Keycloak realm policy, OPA source/tests, initial Alembic migration, ML primitive/registry safeguards, scripts, research protocol, and documentation.

Final local verification (2026-12-08): Ruff passed; 86 backend unit, integration, and security tests passed with two third-party `joblib` deprecation warnings; both web applications completed TypeScript and production builds; both npm dependency audits reported zero known vulnerabilities; base and production Compose configurations validated; and the production Caddyfile validated successfully. The research and sandbox loopback health endpoints each returned HTTP 200. Aggregate database checks confirmed the research environment contains 35 non-synthetic windows across five pseudonymous participants, 15 candidate model versions, 15 training manifests, 15 stored validation summaries, and 15 `model_session_grouped_evaluated` audit events; no model is active or promoted. The separate sandbox contains nine windows across two sandbox identities, all synthetic, with zero research-eligible windows and zero model versions. This is a local implementation and data-boundary verification, not a claim of behavioural-authentication accuracy, production readiness, or impostor detection performance.

Local runtime evidence (2026-10-29): all Compose images built; PostgreSQL migrations through `0002_oidc_attempts` applied; health checks for API/PostgreSQL/Redis/Keycloak passed; participant and admin applications are served by Caddy; Caddy-to-API health returned 200; Keycloak discovery returned 200; the BFF login endpoint issued a state/nonce/S256-PKCE redirect; anonymous and forged-header protected access returned 403; the protected upstream had no host port; a labelled, temporary non-research fixture accessed the resource through Envoy with 200 using only its session cookie; API revocation then caused the next gateway request to return 403. The fixtures and their audit data were removed after each test.

Additional runtime evidence (2026-10-29): migration `0003_research_operations` created device, enrollment, model lifecycle, authorization/evidence, experiment, export, and retention tables. Temporary non-research API calls successfully recorded consent, privacy-limited device context, a consent-gated enrollment run, and consent withdrawal; all were removed. A valid behavioral window without an approved active model returned `insufficient_evidence`, rather than a low-risk result, and was removed.

Additional runtime evidence (2026-10-30): a synthetic `demo-participant` Keycloak account was created with only the `participant` role, a private non-temporary password, and a TOTP credential. A clean private-browser Authorization Code + PKCE BFF login was completed. The API's non-secret audit metadata recorded `amr=["otp"]`, server-side authentication strength `2`, role `participant`, and session state `authenticated-unenrolled`. The latter is expected because no consent/enrollment was yet created. Keycloak browser-flow AMR execution references were configured as `pwd` and `otp`, verified by Keycloak read-back, and an idempotent local setup script was added. The API access log was disabled because raw OIDC callback query strings can contain short-lived authorization codes; database audit events retain no tokens.

Additional runtime evidence (2026-10-30): the synthetic account recorded active `behavioral-research` consent with export eligibility disabled, registered a privacy-limited `demo-browser-1` device context, and started an enrollment run. Migration `0004_non_research_enrollment` and server-controlled local-demo tagging were then added: local functional observations are excluded from model training and local enrollment is labelled non-research while still tracking usable-window progress. This is a design and build change, not a claimed behavioural-model result.

Verification (2026-10-30): migration `0004_non_research_enrollment` applied to the running local PostgreSQL database; the rebuilt API was healthy and reported local-demo mode enabled. Ruff passed, 17 repository pytest tests passed with one third-party `joblib` deprecation warning, both React applications built, and Compose configuration validated. No practice observation was submitted as part of this verification, and none of these checks establish behavioural-model accuracy or real-study readiness.

Additional runtime evidence (2026-10-30): one non-sensitive local practice-window submission was accepted. The active local non-research enrollment advanced to one usable window; the stored observation was marked excluded from model training; and risk returned `insufficient_evidence` with reason `no_approved_model`. The database contained one behavioural window, all excluded from model training, and zero model-training-eligible windows. This demonstrates a local consented functional workflow and fail-safe risk posture only; it is not research data and supplies no accuracy or efficacy result.

Additional runtime evidence (2026-10-30): an authenticated synthetic participant requested `/protected/documents/` through Caddy, Envoy, and the internal authorization adapter. The gateway returned HTTP 403. A discovered trailing-slash route-normalization defect initially reported `role_not_authorized`; it was corrected with a regression test, the API and adapter were rebuilt, and 18 tests passed (with the same third-party deprecation warning). A subsequent browser reload produced the authoritative decision `restrict: enrollment_or_observation_insufficient`. This proves a local fail-closed PEP path for the current insufficient-evidence state; it does not prove an allow decision, model efficacy, or production readiness.

Additional runtime evidence (2026-10-30): the authorization decision and enforcement-action persistence path was implemented and browser-verified. The latest record is `deny` with reason `enrollment_or_observation_insufficient`, policy version `python-domain-v1`, and non-sensitive evaluated context (participant role, MFA strength 2, active consent, unenrolled status, insufficient evidence). Its expected and actual PEP outcomes both record `deny` for `envoy-ext-authz`. The new administrator API/dashboard exposes only pseudonymous operational metadata and remains unverified with a real administrator account.

Verification (2026-10-30): the expanded suite passed with 20 tests and one third-party `joblib` deprecation warning. Ruff passed, both frontend builds passed, Compose configuration was valid, all administrator routes were registered, and an unauthenticated request to the administrator overview returned HTTP 401. An authorized administrator-browser flow remains a required manual check.

Security hardening (2026-10-30): administrator operational routes now require both the server-side `admin` role and server-verified authentication strength 2 (OTP/MFA). The administrator web application explains either missing condition without displaying operational data. The API, authorization adapter, and administrator application were rebuilt successfully; the 20-test suite remains passing with the existing third-party deprecation warning.

Bug fix (2026-10-30): the `/admin/` application initially rendered a blank page because Vite emitted root-relative asset URLs, which Caddy served from the participant application. The administrator build is now scoped to `/admin/`; rendered HTML was verified to reference `/admin/assets/...`, the administrator container was rebuilt, and a regression contract was added. The suite now has 21 passing tests with the same third-party deprecation warning. Browser validation after this fix remains pending.

Bug fix (2026-10-30): Keycloak confirmed that the synthetic `demo-admin` account had the `admin` realm role and an OTP credential, but participant-BFF ID-token audits showed an empty role claim. The backend consequently and safely assigned the participant default role. The realm definition and idempotent setup script now configure Keycloak's `oidc-usermodel-realm-role-mapper` to emit `realm_access.roles` in the ID token. The mapper was applied to the running realm and read back; 22 tests pass with the existing third-party deprecation warning. A fresh browser login is required to obtain a newly issued ID token and verify the administrator dashboard path.

Bug fix (2026-10-30): after the realm-role mapper was applied, a fresh token correctly contained `admin`, but the backend retained the account's earlier participant role created before the mapper existed. Validated Keycloak role claims now synchronize the stored application role at every login and create an immutable role-synchronization audit event. The API and authorization adapter were rebuilt, the API was healthy, and 23 tests passed with the existing third-party deprecation warning. A fresh administrator login is required to complete browser verification.

Additional runtime evidence (2026-10-30): a fresh synthetic `demo-admin` login completed with OTP and loaded the administrator dashboard. Server-side session records show role `admin` and authentication strength 2; the audit trail recorded the signed role claim, AMR `otp`, and `identity_role_synchronized` from participant to admin. The dashboard displayed pseudonymous participant/session data, local-test labels, and audit events without exposing behavioural features. This validates local synthetic administrator access only; it is not a real administrator, participant, or production authorization result.

Additional runtime evidence (2026-10-30): an MFA-authenticated synthetic administrator used the dashboard's CSRF-protected revoke action on an active synthetic participant session. The server persisted `administrator_dashboard_revoke`. The participant's next browser reload of the protected resource produced a persisted authorization decision `deny: session_not_active` with evidence that the session was revoked, a `gateway_authorization` audit action `revoke`, and matching expected/actual `deny` outcomes for `envoy-ext-authz`. An initial missing audit record for inactive-session denial was discovered and repaired before this final verification; the API/adapter were rebuilt and 25 tests passed with the existing third-party deprecation warning. This is local synthetic enforcement evidence only.

Verification (2026-10-30): `./scripts/verify-all.ps1` completed successfully. Ruff passed; 25 tests passed; the JUnit report was generated at `artifacts/test-reports/pytest.xml`; both React applications built; both npm dependency audits reported zero vulnerabilities; and Docker Compose configuration validated. The only reported warning is a third-party `joblib` deprecation warning related to Python 3.16 compatibility.

Implementation update (2026-11-05): behavior-window intake now uses a Redis-backed, per-server-session sliding-window limit (default: six attempts per 60 seconds). Limited requests return HTTP 429 with `Retry-After`; Redis unavailability returns HTTP 503 rather than accepting unbounded telemetry. Ruff and 29 tests passed, both web applications built, and Compose configuration validated. After rebuilding the API image and starting the full Compose stack, PostgreSQL, Redis, Keycloak, and API were healthy. A non-user in-container live probe accepted six attempts and denied the seventh with a 60-second retry window; no participant session, credential, cookie, or behavioural data was used.

Additional local browser evidence (2026-11-05): a fresh synthetic participant completed MFA login, yielding a server-side participant session with authentication strength 2. One local functional practice window was accepted, advancing the current non-research enrollment from one to two usable windows. It was excluded from training and received `insufficient_evidence` because no approved model exists. A browser request to `/protected/documents/` returned HTTP 403; persisted gateway records reported matching expected/actual Envoy denial with reason `enrollment_or_observation_insufficient`. This is local functional evidence only, not model or participant-study evidence.

Additional local browser evidence (2026-11-05): a fresh synthetic MFA administrator session loaded the RBAC-protected dashboard and revoked the active synthetic participant session. The participant's next protected-resource reload returned HTTP 403. The server persisted `deny: session_not_active`, a `revoke` gateway action, and matching expected/actual Envoy denial. This validates local synthetic revoke-next-request enforcement only.

Additional browser automation evidence (2026-11-05): the new credential-free Playwright smoke suite passed all four cases against the running local stack: public participant rendering, anonymous administrator denial, protected-resource default denial, and BFF Authorization Code + PKCE redirect initiation. It does not sign in or submit telemetry. `scripts/test-e2e.ps1` is the documented runner; the pinned test-package dependency audit reported zero vulnerabilities. Authenticated browser E2E and load coverage remain pending.

Additional local MFA evidence (2026-11-05): a fresh synthetic participant session invoked `/api/v1/auth/step-up`. Keycloak required password-plus-OTP reauthentication through `prompt=login` and `max_age=0`. The callback preserved same-user session continuity, server-side MFA strength 2, and AMR `otp`, and persisted `step_up_completed`. This validates a locally initiated synthetic step-up path; automatic risk-triggered challenge remains unverified.

Model lifecycle hardening (2026-11-05): candidate training now partitions complete non-synthetic sessions deterministically into train, validation, and test groups before fitting, requiring at least three distinct sessions and retaining the split manifest. An MFA administrator can run server-side held-out scoring; genuine-only data returns coverage and anomaly-score distributions rather than fabricated impostor-positive metrics. Candidate promotion requires that evaluation and MFA-admin authorization. Unit/security coverage passed with 33 backend tests, and the four credential-free Playwright tests continued to pass. No research model was trained, evaluated, or promoted because no approved research data exists.

Policy-state hardening (2026-11-05): server-side behavioral risk outcomes now transition and audit the authoritative session as observation-insufficient, challenge-required, restricted, or revoked. Extreme corroborated risk stores a server-side revocation reason so the next gateway request fails closed. The rebuilt API was healthy; 35 backend tests and four credential-free Playwright tests passed. No empirical risk transition is claimed because no approved model or research dataset exists.

Export workflow evidence (2026-11-05): an MFA synthetic administrator used the dashboard to create a research-manifest export. The server checked active export eligibility, excluded local synthetic windows and behavioural feature vectors, produced a zero-row header-only CSV because no account is export-eligible, and verified its integrity hash before download. This is a local functional privacy-control check, not a research-data export.

Dashboard reporting evidence (2026-11-05): an MFA synthetic administrator loaded the new Operational report panel. It displayed aggregate gateway allow/deny, risk-challenge, and audited-event counts with an explicit feature-vector exclusion notice. This is local operational UI evidence only; the counts do not establish research findings, participant behavior, or model efficacy.

Operational hardening (2026-11-05): backup and restore helper scripts now execute database utilities with the PostgreSQL container's own environment, avoiding reliance on host-exported database variables. The non-mutating backup dry run passed and 40 backend tests passed. No backup file was created and no restore was attempted; an actual restore drill remains an explicitly authorized, state-changing operation.

Recovery drill evidence (2026-11-05): an authorized local snapshot (186,100 bytes) was created and restored into a fresh isolated PostgreSQL database, never into the live application database. The restored database applied migration `0005_export_artifacts`; its migration version plus non-sensitive user and audit-event counts matched the live database. The API health endpoint remained HTTP 200. The isolated database and temporary snapshot were then removed. `restore.ps1` now validates an isolated PostgreSQL identifier, refuses the live primary database, rebuilds only the stated isolated target, and verifies the restored schema/count summary.

Local performance smoke evidence (2026-11-05): `scripts/performance-smoke.ps1` sent ten credential-free requests to each of the API liveness and fail-closed protected-resource paths. The protected path used a forged nonexistent opaque session identifier, received the expected HTTP 403 through Caddy, Envoy, the authorization adapter, and the API, and created no participant telemetry. Observed local P95 times were 19.14 ms for liveness and 81.71 ms for the protected denial path, both below the configurable 1500 ms smoke threshold. The script is documented as a short regression check, not capacity, sustained-load, or production-latency certification. Final repository verification passed: Ruff, 41 backend tests (with two third-party `joblib` deprecation warnings), both web builds, Compose validation, and four credential-free Playwright tests.

Authenticated rate-limit evidence (2026-11-05): a fresh local synthetic MFA participant session submitted seven rapid, non-sensitive practice windows. The portal received the server's HTTP 429 result on the seventh request and displayed `Submission rate limited. Try again in 57 seconds.` The Redis limiter held six active rolling-window slots, matching the configured limit. The participant UI was improved to distinguish 429 rate limiting (including `Retry-After`), 503 protective-limiter unavailability, authentication/authorization denial, and other submission failures. The participant-web TypeScript build passed. These local-demo observations remain excluded from research/model training and this check does not establish user behaviour, model performance, or production capacity.

Consent withdrawal evidence (2026-11-05): the local synthetic participant withdrew consent through the browser, producing a server audit event. The same signed-in session then requested the protected resource and received HTTP 403; the persisted decision was `active_consent_required` with matching expected and actual Envoy denial. Consent was re-recorded through the participant UI, the active-consent record was confirmed server-side, and the API remained HTTP 200. This validates local fail-closed withdrawal behavior only; it is not research-data handling or a production consent workflow result.

Role-matrix evidence (2026-11-05): the same local synthetic participant requested both the administrator and records protected routes. Each returned HTTP 403 with persisted `role_not_authorized` decisions and matching expected/actual Envoy denial. The domain policy tests now explicitly cover both participant-ineligible routes. This demonstrates deny-side role enforcement only; the normal allow path still requires approved, non-synthetic evidence and is not claimed here.

Rate-limiter failure-mode evidence (2026-11-05): Redis was deliberately stopped for a brief local synthetic browser check. A participant behavior submission was rejected with the explicit protective-unavailable message; the API's limiter dependency fails closed with HTTP 503 rather than accepting telemetry without an authoritative limiter. Redis was restarted, all services became healthy, and API liveness remained HTTP 200. This is a temporary local resilience check, not an availability or capacity result.

Restart-persistence evidence (2026-11-05): the API service was restarted and regained health. The local synthetic participant refreshed the portal in the same private browser window and remained signed in with active consent recorded. Aggregate server state showed non-revoked, unexpired sessions, and API liveness returned HTTP 200. This validates local session persistence across an API restart only; it does not establish high availability or disaster recovery.

OIDC callback failure evidence (2026-11-05): the credential-free browser suite now requests a callback containing an unknown state and untrusted code. The BFF returned HTTP 401 with `invalid or expired OIDC state` before any token/code exchange. The live Playwright suite has five passing cases. This verifies the unknown-state guard only; nonce, token-signature, and PKCE-verifier failure paths remain separately testable server controls.

Logout evidence (2026-11-05): the participant portal now exposes the existing CSRF-protected logout endpoint. The local synthetic participant used it after the browser checks; the server recorded one logout audit event and one session with the `user_logout` revocation reason, while API liveness remained HTTP 200. This is a local session-cleanup check only.

Edge security evidence (2026-11-05): live local responses for the participant portal, administrator portal, and anonymous protected denial were checked for CSP, `X-Frame-Options: DENY`, no-sniff, no-referrer, and restricted permissions-policy headers. Only Caddy published a host port; the protected upstream had no host mapping. These header checks are now part of the credential-free Playwright suite, which has six passing cases, alongside 22 security-contract checks. This verifies local HTTP edge configuration, not production HTTPS/TLS deployment.

Final local verification (2026-11-05): Ruff passed; 69 backend unit/integration/security tests passed with two third-party `joblib` deprecation warnings; both frontend applications built; local and production-merged Docker Compose configurations validated; Python and npm dependency audits found no known vulnerabilities; and all six credential-free Playwright smoke cases passed against the live stack after rebuilding the API and authorization adapter with the patched dependencies. All 11 Compose services were running, with API, PostgreSQL, Redis, and Keycloak healthy. These results are local engineering evidence, not a production deployment, penetration test, or behavioral-model efficacy result.

Production-compose hardening (2026-11-05): validation found and repaired an invalid Caddy overlay: production persistent `/data` and `/config` volumes conflicted with the local base file's ephemeral `tmpfs` mounts. The production overlay now explicitly replaces that `tmpfs` list with `/tmp` only, preserving named certificate/configuration volumes. Both local and production merged Compose configurations validate, and the standard verification script now checks both. This is configuration validation only; no production stack was started.

Dependency-audit hardening (2026-11-05): a Python advisory scan found known issues in the pinned `PyJWT 2.10.1` and `pytest 8.3.4` packages. Pins were updated to `PyJWT 2.15.0` and `pytest 9.0.3`; the requirements scan then reported no known vulnerabilities. `pip-audit` is pinned and run by the standard verification script. This scan covers the pinned Python requirements at the time of execution; it is not a substitute for ongoing advisory monitoring.

Production-origin hardening (2026-11-05): the production overlay now requires one `PUBLIC_HOSTNAME` and derives Caddy's hostname, the API public origin, Keycloak public URL, and Keycloak hostname from it. It also forces secure cookies and disables local-demo mode. A merged-config check using the non-routable `verify.invalid` placeholder confirmed all derived values are HTTPS and consistent; a config run with the variable absent failed as intended. No production deployment or certificate issuance was attempted.

Production IdP edge hardening (2026-11-05): the production Caddyfile now gives Keycloak the same narrowly scoped CSP/frame-policy exception as local development, allowing its required inline module map only under `/idp/*`. The production Caddyfile validated with `PUBLIC_HOSTNAME=verify.invalid`; participant, admin, API, and protected routes retain the stronger policy. Standard verification now validates this Caddyfile as well as the Compose merge. No public IdP or production TLS endpoint was started.

Production preflight (2026-11-05): `scripts/preflight-production.ps1` now validates a supplied public DNS hostname, production Compose/Caddy configuration, and required secret placeholders without printing secret values or starting services. A local dry preflight correctly stopped because the current `.env` has a placeholder PostgreSQL password. This is the expected production safety gate; it does not change the local running stack.

Production Keycloak preparation (2026-11-05): `scripts/configure-keycloak-production.ps1` prepares the `participant-bff` redirect URI and web origin from a supplied production hostname. It is plan-only by default and requires an explicit `-Apply` switch, a running production stack, and non-placeholder Keycloak bootstrap credentials before it can change the realm. Its default plan mode was tested with a non-routable hostname and made no changes.

Production Keycloak runtime hardening (2026-11-05): the production overlay now replaces Keycloak's local `start-dev` behavior with production startup, PostgreSQL-backed state, HTTP enabled only behind Caddy, and trusted forwarded headers. Merged configuration validation passed with a non-routable hostname placeholder. The local Docker stack was not changed, and no production Keycloak instance was started.

Challenge-to-step-up wiring (2026-11-05): behavior-window responses now return the authoritative server session state. When that state is `challenge-required`, the participant portal visibly explains the requirement and links only to the existing server-backed Keycloak step-up route. The API, authorization adapter, and participant portal were rebuilt; focused backend checks and all six credential-free browser checks passed. No challenge was manufactured from local synthetic observations, so automatic risk-triggered MFA remains empirically unverified.

Behavior-intake validation hardening (2026-11-05): automated coverage now verifies rejection of an unknown/sensitive feature field, a stale measured-at timestamp, and an invalid clock-order flag. These checks execute before normal window processing and create no browser telemetry or local database records. Focus-loss remains an allowed quality signal rather than a fabricated deny decision.

Replay-protection evidence (2026-11-05): an isolated in-memory database test now inserts a behavior window and proves that reusing its event identifier violates the unique constraint. The API converts that database integrity failure into its existing HTTP 409 replay response. No local stack data was changed.

CSRF contract evidence (2026-11-05): direct tests now verify the double-submit CSRF guard rejects missing, header-only, cookie-only, and mismatched token combinations with HTTP 403, while accepting only a matching header/cookie pair. No browser session or local stack data was used.

Session-guard evidence (2026-11-05): direct tests now verify malformed opaque cookies are rejected before database lookup, and missing, revoked, or expired server sessions return HTTP 401. Only a current non-revoked server session is accepted. No local browser session or database record was changed.

OIDC step-up contract evidence (2026-11-05): unit tests now verify step-up authorization requests force `prompt=login` and `max_age=0`, while external and protocol-relative return paths are rejected before an OIDC attempt is stored. No identity-provider call, credential, or browser session was used.

Administrator-guard evidence (2026-11-05): direct tests now prove server authorization rejects a non-admin even with MFA and rejects an admin with insufficient authentication strength. Only a server-side `admin` user paired with strength 2 is accepted. No dashboard session or operational data was used.

Internal gateway-authentication evidence (2026-11-05): direct tests now prove the API endpoint used by the private authorization adapter rejects missing and forged `X-Internal-Authz` credentials with HTTP 401, while accepting only the configured adapter credential. The focused internal/session-guard suite passed seven tests and did not access a browser session, local database, or running service state.

Claim-mapping hardening (2026-11-05): authentication-method and realm-role mapping now accept only the expected list-valued OIDC claim shapes. Malformed AMR data fails to ordinary authentication strength; malformed realm-role data fails to the least-privileged participant role. Valid OTP/MFA and validated `admin`/`researcher` role mappings retain their intended behavior. The rebuilt API is healthy. Full repository verification passed with 80 backend tests, clean Python/npm dependency audits, both frontend builds, and local/production configuration validation. The two `joblib` deprecation warnings are third-party Python-3.16 compatibility warnings.

Risk-scorer wiring evidence (2026-11-05): isolated tests now substitute a trusted model artifact and deterministic scores at each configured threshold. They prove server-side mapping to low, challenge, restrict, and revoke bands, including the authoritative session transitions and the extreme-risk revocation reason. These are mocks-only control-flow tests: they create no model artifact, database record, browser session, participant data, or model-efficacy claim.

Final local regression update (2026-11-05): the repository verification script now passes 84 backend tests, clean Python/npm dependency audits, both frontend builds, and local/production configuration validation. The only warnings are two third-party `joblib` deprecations concerning Python-3.16 compatibility. The prior credential-free live browser smoke result remains six passing tests; this update changed tests and documentation only, not browser/runtime code.

Remaining implementation/verification: validate gateway policy transitions; map Keycloak ACR/LoA to stricter step-up policy state; complete evaluation/export/report APIs and dashboard data views; add session-grouped evaluation/calibration before any model promotion; Playwright/load tests (including an authenticated browser rate-limit exercise); role matrix and failure-mode gateway tests; real consented data collection and study analysis. No real participant login, data collection, or production deployment has been performed. See acceptance criteria for factual status.

Verification update (2026-11-13, Africa/Lagos): `scripts/verify-all.ps1` now
checks every native command's exit status, preventing a Docker failure from being
followed by a misleading success message. Its Compose validation uses
`--no-interpolate`, so resolved private environment values are not written to a
terminal or CI log. The script parses successfully. Ruff, 84 backend
unit/integration/security tests, the Python dependency audit, and both React
production builds passed; the test run emitted two third-party `joblib`
deprecation warnings for Python 3.16 compatibility. Docker Desktop's Linux
engine pipe was intermittently unavailable during this update. A non-runtime
Compose validation succeeded while it was available, but subsequent production
Compose/Caddy validation could not be rerun when the pipe disappeared. Do not
treat the full container verification batch as rerun on this date; rerun
`./scripts/verify-all.ps1` after Docker Desktop is stable.

Runtime/training update (2026-11-13, Africa/Lagos): Docker Desktop and the
complete local Compose stack were started. PostgreSQL, Redis, Keycloak, and the
API reported healthy. Local and production-merged Compose configurations plus
the production Caddyfile validated, and all six credential-free Playwright
checks passed. Aggregate eligibility counts show 14 stored behavior windows
across three sessions, all marked synthetic local-demo data; no non-synthetic
window or model version exists. Model training was therefore not run. The
Keycloak AMR setup script was also corrected and manually verified as idempotent
against Keycloak 26.1: it now leaves the correctly configured role mapper in
place rather than triggering Keycloak's failing redundant update path.

Research-training hardening (2026-11-13, Africa/Lagos): candidate-model
creation now refuses local-demo mode and requires active behavioral-research
consent plus a completed non-demo enrollment before it considers the existing
non-synthetic window/session requirements. Ruff and 85 backend tests passed;
the rebuilt API reported live. No participant telemetry, research model,
evaluation, threshold, or performance result was created.

Research-environment preparation (2026-11-17, Africa/Lagos): a separate,
loopback-only controlled-study overlay and a distinct Keycloak research realm
were added with initialization/start/stop scripts and a repeatable local
research runbook. The setup generates fresh local secrets only when an operator
chooses an administrator password at initialization; it keeps its runtime
configuration outside Git and uses separate Docker project volumes from the
synthetic demo. PowerShell parsing, non-interpolated Compose validation, and
diff whitespace checks passed. The research environment has not been
initialized, no research account or consent has been created, and no
participant telemetry, research model, evaluation, threshold, or performance
result has been created.

Research-environment initialization (2026-11-17, Africa/Lagos): the isolated
`ztbnac-research` project was initialized with newly generated local secrets,
an empty PostgreSQL database, and the `zero-trust-nac-research` Keycloak realm.
The first clean-schema attempt exposed historical Alembic metadata drift and an
inherited port-80 Compose mapping. Both defects were repaired; only the empty,
new research volumes were removed and recreated during this repair. The final
stack is healthy with Caddy bound only to `127.0.0.1:8088`, migration revision
`0005_export_artifacts`, zero users, zero behaviour windows, and zero model
versions. Password/OTP AMR references and the realm-role ID-token mapper were
applied to the research realm. This is infrastructure evidence only: no
participant, consent, behavioural telemetry, research model, evaluation,
threshold, or performance result has been created.

Research identity preparation (2026-11-17, Africa/Lagos): six pseudonymous
Keycloak identities were created in the isolated research realm: `P01` through
`P05` hold only the participant role and `research-admin` holds only the admin
role. One-time passwords were generated into an ignored local-only credential
register and never displayed or transmitted. Every identity still requires a
private replacement password and TOTP enrollment on first sign-in; no API user
profile, consent record, behavioural telemetry, research model, evaluation,
threshold, or performance result has been created.

Research administrator access confirmation (2026-11-17, Africa/Lagos): the
designated operator confirmed that the `research-admin` account completed its
first-password replacement and TOTP enrollment and reached the administrator
interface. No authentication secrets, contact details, browser session data,
participant account use, consent, behavioural telemetry, research model,
evaluation, threshold, or performance result was recorded in project files.

Consent-material readiness confirmation (2026-11-17, Africa/Lagos): the
operator confirmed that the approved participant information and consent
materials are ready for use. This confirmation is not participant consent and
does not represent participant account use, behavioural telemetry, a research
model, evaluation, threshold, or performance result.

Research OIDC first-access correction (2026-11-17, Africa/Lagos): aggregate
OIDC-attempt evidence showed that the first participant's server-side login
state expired before Keycloak returned its callback during password/TOTP setup.
No participant API user, consent, enrollment, or behavioural record was
created. The isolated research environment now uses a 30-minute, still
server-side and single-use OIDC attempt limit; the general configuration rejects
limits over 30 minutes.

Research OIDC correction verification (2026-11-17, Africa/Lagos): the rebuilt
research API reported its configured 30-minute OIDC attempt allowance and the
loopback health endpoint returned live. No participant API user, consent,
enrollment, behavioural telemetry, research model, evaluation, threshold, or
performance result was created during this remediation.

Research credential-exposure response (2026-11-17, Africa/Lagos): after
temporary study-account credentials were disclosed outside the private local
register, the prior register was deleted and all six account passwords were
rotated. A replacement register with six newly generated entries exists only in
the ignored local runtime directory and was not displayed, transmitted, or
recorded in project documentation. The database and running research services
were retained; API and Keycloak health checks remained healthy.

Research first-access reset (2026-11-17, Africa/Lagos): at the operator's
request, only `research-admin` and `P01` were returned to clean Keycloak
first-access state. Their Keycloak SSO sessions, temporary-password state, and
registered TOTP credentials were invalidated; each now requires a newly
generated private one-time password, replacement password, and fresh TOTP
enrollment. The reusable reset script preserves the database, other accounts,
and all research records. Verification confirmed zero registered TOTP
credentials and a pending `CONFIGURE_TOTP` requirement for both accounts; no
credential value was displayed or recorded.

Research administrator re-registration confirmation (2026-11-17,
Africa/Lagos): the designated operator confirmed that `research-admin`
completed new password replacement and fresh TOTP enrollment after the scoped
reset and reached the administrator interface. No authentication secret,
contact detail, cookie, participant account use, consent, behavioural
telemetry, research model, evaluation, threshold, or performance result was
recorded in project files.

Research sign-in presentation verification (2026-11-17, Africa/Lagos): a
credential-free Playwright check against `http://127.0.0.1:8088` confirmed
that the participant landing page renders, the BFF starts the PKCE OIDC flow,
and the redirected Keycloak username/password form is visible. The three
related browser checks passed. This did not submit credentials or create a
participant session, consent, enrollment, telemetry, model, evaluation,
threshold, or performance result.

Research browser-session recovery (2026-11-17, Africa/Lagos): the operator
confirmed that a fresh Edge InPrivate window reached the isolated Keycloak
sign-in form after a Chrome private session remained on the participant
landing page. The runbook now records the direct local sign-in endpoint as the
recovery path. No participant credential, consent, behavioral telemetry,
research model, evaluation, threshold, or performance result was recorded.

Research participant first-access confirmation (2026-11-17, Africa/Lagos):
the operator confirmed that P01 completed fresh password replacement and TOTP
enrollment after the scoped reset and reached the participant portal. No
in-app consent, enrollment, behavioral telemetry, research model, evaluation,
threshold, or performance result was submitted at this checkpoint.

Research P01 consent confirmation (2026-11-17, Africa/Lagos): the operator
confirmed that P01 recorded active in-app research consent after the approved
participant-information and consent process. No enrollment start, behavioral
telemetry, research model, evaluation, threshold, or performance result was
submitted at this checkpoint.

Research P01 pre-collection dry run (2026-11-17, Africa/Lagos): the operator
confirmed fresh authentication/TOTP, active consent, fail-closed protected
resource denial before enrollment, and logout in the P01 browser session. No
enrollment start, behavioral telemetry, research model, evaluation, threshold,
or performance result was submitted during the dry run.

Research participant readiness confirmation (2026-11-17, Africa/Lagos): the
operator confirmed that P01 through P05 completed first access and recorded
in-app consent. Aggregate server verification showed five participant profiles
with five active consents, zero enrollment runs, and zero behavioral windows.
No behavioral telemetry, research model, evaluation, threshold, or performance
result exists at this checkpoint.

Research enrollment-start verification (2026-11-17, Africa/Lagos): the
operator confirmed consent-gated enrollment starts for P01 through P05.
Aggregate server verification showed five in-progress research enrollment runs,
zero non-research enrollment flags, and zero behavioral windows. No research
model, evaluation, threshold, or performance result exists at this checkpoint.

Research P01 collection-session confirmation (2026-11-17, Africa/Lagos): the
operator confirmed P01 submitted one approved session window. Aggregate server
verification showed one non-synthetic behavioral window, one enrollment with
one usable window, and zero model versions. This is a collection checkpoint,
not a training, evaluation, threshold, or behavioral-performance result.

Research P02 collection-session confirmation (2026-11-17, Africa/Lagos): the
operator confirmed P02 submitted one approved session window. Aggregate server
verification showed two non-synthetic behavioral windows across two enrollments
with one usable window each, and zero model versions. This is a collection
checkpoint, not a training, evaluation, threshold, or behavioral-performance
result.

Research P03 collection-session confirmation (2026-11-17, Africa/Lagos): the
operator confirmed P03 submitted one approved session window. Aggregate server
verification showed three non-synthetic behavioral windows across three
enrollments with one usable window each, and zero model versions. This is a
collection checkpoint, not a training, evaluation, threshold, or
behavioral-performance result.

Research P04 collection-session confirmation (2026-11-17, Africa/Lagos): the
operator confirmed P04 submitted one approved session window. Aggregate server
verification showed four non-synthetic behavioral windows across four
enrollments with one usable window each, and zero model versions. This is a
collection checkpoint, not a training, evaluation, threshold, or
behavioral-performance result.

Research P05 collection-session confirmation (2026-11-17, Africa/Lagos): the
operator confirmed P05 submitted one approved session window. Aggregate server
verification showed five non-synthetic behavioral windows across five
in-progress enrollments with one usable window each, and zero model versions.
This completes the first-session baseline only; it is not a training,
evaluation, threshold, or behavioral-performance result.

Research Session 2 readiness (2026-11-23, Africa/Lagos): retained research
services were restarted without deleting data. PostgreSQL, Redis, Keycloak,
and the API became healthy at the loopback-only portal. Aggregate baseline
verification remained five non-synthetic behavioral windows across five active
research enrollments with five usable windows total and zero model versions.

Research Session 2 confirmation (2026-11-23, Africa/Lagos): the operator
confirmed one approved session-window submission for each of P01 through P05.
Aggregate server verification showed 10 non-synthetic behavioral windows, five
in-progress research enrollments with two usable windows each, and zero model
versions. This remains a collection checkpoint, not a training, evaluation,
threshold, or behavioral-performance result.

Research Session 3 confirmation (2026-11-24, Africa/Lagos): the operator
confirmed one approved session-window submission for each of P01 through P05.
Aggregate server verification showed 15 non-synthetic behavioral windows, five
in-progress research enrollments with three usable windows each, and zero model
versions. This remains a collection checkpoint, not a training, evaluation,
threshold, or behavioral-performance result.

Research Session 4 confirmation (2026-11-25, Africa/Lagos): the operator
confirmed one approved session-window submission for each of P01 through P05.
Aggregate server verification showed 20 non-synthetic behavioral windows, five
in-progress research enrollments with four usable windows each, and zero model
versions. This remains a collection checkpoint, not a training, evaluation,
threshold, or behavioral-performance result.

Research Session 5 confirmation (2026-11-26, Africa/Lagos): the operator
confirmed one approved session-window submission for each of P01 through P05.
Aggregate server verification showed 25 non-synthetic behavioral windows, five
completed research enrollments with five usable windows each, and zero model
versions. This remains a collection checkpoint, not a training, evaluation,
threshold, or behavioral-performance result.

Research Session 6 confirmation (2026-11-27, Africa/Lagos): the operator
confirmed one approved session-window submission for each of P01 through P05.
Aggregate server verification showed 30 non-synthetic behavioral windows, five
participants with six usable windows from six distinct collection sessions, five
completed research enrollments, and zero model versions. This remains a
collection checkpoint, not a training, evaluation, threshold, or
behavioral-performance result.

Research Session 7 confirmation and candidate-training readiness (2026-11-28,
Africa/Lagos): the operator confirmed one approved session-window submission
for each of P01 through P05. Aggregate server verification showed 35
non-synthetic behavioral windows, five participants with seven usable windows
from seven distinct collection sessions, five completed research enrollments,
and zero model versions. All five participants meet the collection conditions
for candidate-model training. Training, held-out evaluation, and model promotion
remain separate controlled steps; no behavioral-performance result is implied by
this readiness confirmation.

Participant candidate-training control deployed (2026-11-28, Africa/Lagos):
the participant portal now exposes the existing authenticated, CSRF-protected
candidate-training endpoint with explicit choices for robust distance, Isolation
Forest, and one-class SVM. The control creates a candidate only and states that
it cannot activate protected access. The participant-web TypeScript/Vite build
and the rebuilt local portal completed successfully. No participant model,
evaluation, threshold, or performance result was created by this deployment.

Candidate-model creation confirmation (2026-11-28, Africa/Lagos): the operator
confirmed creation of the approved three candidate types for each participant.
Aggregate server verification showed 15 candidate model versions: five robust
distance, five Isolation Forest, and five one-class SVM candidates. All five
participants have three distinct candidates, and zero models are active.
Administrator-held-out evaluation is required before any promotion decision;
candidate creation alone is not a behavioral-performance result.

Administrator candidate-evaluation control deployed (2026-11-30,
Africa/Lagos): the MFA-administrator dashboard now lists up to 25 model records
and exposes **Evaluate candidate** only for pending candidates. The control
submits the fixed server-required split seed and calls the existing
CSRF-protected held-out evaluation endpoint. It has no promotion action. The
admin-web TypeScript/Vite build and rebuilt local portal completed successfully.
Aggregate verification immediately after deployment showed 15 candidates, zero
evaluated models, and zero active models.

Held-out evaluation confirmation (2026-11-30, Africa/Lagos): the operator
confirmed that the MFA administrator evaluated every candidate through the
administrator portal. Aggregate server verification showed all 15 candidate
models evaluated: five robust-distance, five Isolation Forest, and five
one-class SVM candidates. Each participant has three evaluated candidates, and
zero models are active. With genuine-only held-out sessions, these evaluations
provide score distributions and coverage rather than impostor-performance
metrics; no promotion or behavioral-performance claim was made.

Held-out evaluation review and no-promotion decision (2026-11-30,
Africa/Lagos): every candidate has five training sessions, one genuine
validation session, and one genuine test session. All 15 server records state
that impostor-positive metrics are unavailable. Raw anomaly-score scales are not
comparable between candidate families, and the one-window held-out partitions
cannot support a credible ranking or access-policy threshold. The detailed
coverage record is in `docs/held-out-evaluation-summary.md`. No candidate was
promoted or activated.

