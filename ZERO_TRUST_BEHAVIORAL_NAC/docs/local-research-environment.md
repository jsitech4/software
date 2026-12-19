# Controlled local research environment

## Purpose and boundary

This runbook creates a clean, local-only study environment for the approved
five-participant behavioural-authentication study. It is intentionally separate
from the existing local functional demo. The demo may contain synthetic windows;
they are never copied into, relabelled, or used by the research environment.

The research portal binds only to `http://127.0.0.1:8088`. It is not reachable
from the local network or the public internet. Use it only for supervised study
sessions on the host PC. A remote study requires a separately approved
production deployment; do not expose this stack by changing the binding.

## What the setup creates

- Docker Compose project `ztbnac-research`, with separate PostgreSQL, Redis,
  Keycloak, and model-artifact volumes.
- Keycloak realm `zero-trust-nac-research`, independent of the demo realm.
- New locally stored database, session-signing, and internal-authorisation
  secrets in `research/runtime/.env`. This file is ignored by Git and must not
  be copied into chat, email, reports, or source control.
- Non-demo mode (`LOCAL_DEMO_MODE=false`), which is required for approved
  research collection and candidate training.

## Operator prerequisites

Before initialization, record the approval reference, approved retention
period, authorised study personnel, participant-information-sheet version, and
consent-form version in the institution's approved records. Do not put names,
contact information, signed consent forms, passwords, OTP codes, or raw study
data in this repository.

Use a Windows account protected by a private password and screen lock. Enable
full-disk encryption if it is available under the institution's policy. Keep
Docker Desktop, Windows, and the browser updated. Restrict physical access to
the study computer. These are operator responsibilities; this repository cannot
verify them.

## First computer setup

1. Clone or copy this repository without copying another computer's `.env`,
   `research/runtime/`, Docker volumes, database dumps, browser profiles, or
   Keycloak data.
2. Install Docker Desktop and ensure its Linux engine is running.
3. From the repository root, run the standard repository verification:

   ```powershell
   ./scripts/verify-all.ps1
   ```

4. Confirm the existing demo is stopped if it occupies port 80. It is not
   otherwise modified by the research setup.
5. Initialize the research environment. The script prompts locally for a new
   Keycloak bootstrap-administrator password, generates other secrets without
   printing them, validates Compose configuration, starts isolated services, and
   configures the password/OTP authentication-method references.

   ```powershell
   ./scripts/initialize-research-environment.ps1
   ```

   For an attended setup where a password must not pass through chat or a
   terminal transcript, the script can generate the bootstrap password locally
   and store it only in the ignored runtime file:

   ```powershell
   ./scripts/initialize-research-environment.ps1 -GenerateBootstrapAdminPassword
   ```

   If a documented first initialization fails before any account, consent, or
   study record exists, remove only the verified `ztbnac-research` volumes and
   resume without changing the generated runtime secrets:

   ```powershell
   ./scripts/initialize-research-environment.ps1 -Resume
   ```

6. Wait for PostgreSQL, Redis, the API, and Keycloak to become healthy:

   ```powershell
   docker compose --project-name ztbnac-research --env-file research/runtime/.env -f compose.yaml -f infra/research/compose.research.yaml ps
   curl.exe -sS http://127.0.0.1:8088/api/v1/health/live
   ```

7. Open `http://127.0.0.1:8088/` and verify that the participant portal loads.
   The Keycloak administration page is `http://127.0.0.1:8088/idp/admin/master/console/`.

## Before recruiting or collecting

1. Provision the documented pseudonymous accounts. This creates `P01` through
   `P05` with only the `participant` role and a separate `research-admin` with
   only the `admin` role. It generates one-time credentials privately and
   requires TOTP enrollment on first sign-in.

   ```powershell
   ./scripts/provision-research-accounts.ps1
   ```

   The generated `research/runtime/initial-credentials.txt` file is sensitive.
   Deliver each temporary credential only to its intended account holder by the
   approved secure method; never send it in ordinary email, chat, source
   control, or a report. Do not use the Keycloak bootstrap administrator as a
   study administrator.

   If an **unused** account must restart first access after a password or TOTP
   loss, use the targeted recovery script. It invalidates the selected
   account's password and registered TOTP credential, ends its Keycloak SSO
   sessions, and creates a fresh local-only one-time password. Do not use it
   for an account with consent or collected data without following the approved
   recovery procedure.

   ```powershell
   ./scripts/reset-research-first-access.ps1 -Account research-admin,P01 -ConfirmFirstAccessReset
   ```

2. Confirm every participant and the research administrator changed the
   temporary password and enrolled TOTP before allowing a study session.
   Start each sign-in from a fresh `http://127.0.0.1:8088/` browser tab and
   complete it within 30 minutes. If the portal reports an expired OIDC state,
   close the stale Keycloak/callback tab and start again from the portal; never
   reuse a callback URL.
   If a Chrome private window remains on the landing page instead of following
   the sign-in link, close that private session and use a fresh Microsoft Edge
   InPrivate window with `http://127.0.0.1:8088/api/v1/auth/login`. This was
   verified against the isolated research environment; it is a browser-session
   recovery step, not a change to the study system.
3. Give each participant the approved information sheet and record consent
   through the system before any behavioural window is collected.
4. Conduct one non-data dry run that stops before behaviour submission. Verify
   that consent, authentication, TOTP, logout, and protected-resource denial
   behave as expected. Record only the outcome in the institutional study log.
5. Begin collection only within the approved task, session duration, retention,
   and withdrawal procedures. The application must receive only numeric,
   portal-scoped aggregates; never enter passwords, OTP values, free text, or
   participant identity information into the study task.

## Collection and training readiness

For each participant, collect the approved genuine sessions across multiple
days. The protocol target is six to eight 10-to-15-minute sessions. Candidate
training requires active consent, a completed non-demo enrollment, at least
three distinct sessions, and enough non-synthetic usable windows in the
training-session partition. Do not alter records to meet those thresholds.

When the documented collection conditions are met, sign in as the relevant
consented participant and use **Candidate model training** in the participant
portal. Select one candidate at a time: robust distance, Isolation Forest, or
one-class SVM. Candidate creation uses the existing authenticated, CSRF-protected
endpoint and the server's deterministic session-grouped split. It does not grant
protected access or activate a model. Repeat only the approved comparison plan;
do not create duplicate candidates merely to obtain a different result.

After candidate creation, the MFA-authenticated research administrator must run
the server-side held-out evaluation for each candidate. Promotion is a separate
administrator action and must not occur unless the recorded evaluation and the
approved study decision support it. Genuine-only data may report held-out score
distributions and coverage, but must not be presented as impostor-performance
metrics.

The administrator portal Model registry lists up to 25 models and provides an
**Evaluate candidate** action for each pending candidate. It submits the fixed
split seed required by the candidate's server-recorded training manifest. After
the status becomes **Held-out evaluation completed**, do not promote a model
automatically; first compare the recorded evaluation results under the approved
analysis plan.

For empirical impostor metrics, use only the approved supervised sandbox
exercise with designated demo accounts. Never request, disclose, capture, or
reuse an actual participant password.

## Routine operations and rollback

Start retained study services:

```powershell
./scripts/start-research-environment.ps1
```

Stop services without deleting data:

```powershell
./scripts/stop-research-environment.ps1
```

Do not use `docker compose down -v`, delete `research/runtime/.env`, delete
research volumes, or overwrite the research database without explicit approval
under the institutional retention and incident procedures. For a suspected
security incident, stop collection, preserve the relevant audit evidence,
revoke affected sessions, inform the authorised supervisor or data steward, and
follow the approved incident process.

## Repeating the process on another computer

Repeat **First computer setup** from a clean repository copy. Generate fresh
secrets and a new Keycloak bootstrap password on that computer. Never migrate
the current research database, Docker volumes, secrets, browser profile, or
participant identity mapping merely to reproduce the environment. Any approved
data transfer or restoration must use the institution's separate encrypted
transfer and retention procedure.

## Implementation record

| Date | Action | Result | Operator initials |
| --- | --- | --- | --- |
| 2026-11-17 | Added isolated research Compose overlay, Keycloak realm, initialization/start/stop scripts, and this runbook. | Implementation completed; no research account, consent, participant record, or behavioural data was created. | Codex |
| 2026-11-17 | Validated research Compose configuration and initialized the isolated project. | Initial clean-schema runs exposed historical Alembic metadata/duplicate-column defects and an inherited port-80 mapping; no study data existed, so only verified `ztbnac-research` volumes were removed during repair. | Codex |
| 2026-11-17 | Repaired clean-database migration history and loopback-only Compose override, then reinitialized. | API, PostgreSQL, Redis, and Keycloak are healthy. Caddy is bound only to `127.0.0.1:8088`. Schema is `0005_export_artifacts`; user, behaviour-window, and model-version counts are all zero. Keycloak AMR and realm-role ID-token configuration completed. | Codex |
| 2026-11-17 | Repository verification before research initialization | PowerShell scripts parsed, research Compose overlay validated, and 85 backend tests passed with two third-party `joblib` deprecation warnings. | Codex |
| 2026-11-17 | Provisioned pseudonymous Keycloak identities. | Created `P01` to `P05` with the participant role and `research-admin` with the admin role. Fresh one-time credentials were saved only in the ignored local credential register and were not displayed or distributed. Password replacement and TOTP enrollment remain required before any study session. | Codex |
| 2026-11-17 | Completed the research administrator's first-access setup. | The designated operator confirmed that `research-admin` replaced its temporary password, enrolled TOTP, and reached the administrator interface. No password, TOTP seed/code, email address, cookie, or session detail was recorded. Participant accounts remain unused. | Operator |
| 2026-11-17 | Confirmed readiness of approved participant-facing consent materials. | The operator confirmed that the approved information/consent materials are ready for use. This is not a participant consent record; participant accounts remain unused and no behavioural data has been collected. | Operator |
| 2026-11-17 | Investigated first participant OIDC callback failure. | Aggregate OIDC state evidence showed the participant login state expired before callback during first-access setup; no participant API user, consent, enrolment, or behavioural record was created. The controlled research login allowance was increased from 10 to 30 minutes while retaining server-side, one-time state validation. | Codex |
| 2026-11-17 | Verified the OIDC first-access correction. | The rebuilt research API reports the configured 30-minute allowance and the loopback health endpoint remains live. | Codex |
| 2026-11-17 | Rotated exposed temporary study-account credentials. | The previous local credential register was deleted and all six temporary account passwords were invalidated and replaced in a new ignored local-only register. No credential value was displayed, copied into project documentation, or sent externally. Research data and services were retained. | Codex |
| 2026-11-17 | Reset incomplete first access for `research-admin` and `P01`. | Existing Keycloak SSO sessions were ended, password/TOTP credentials were invalidated, fresh first-password replacement and TOTP enrollment were required, and replacement one-time passwords were written only to the local ignored register. The database, other accounts, and services were retained. | Codex |
| 2026-11-17 | Recompleted `research-admin` first access after reset. | The designated operator confirmed replacement-password and fresh TOTP enrollment completion and successful access to the administrator interface. No authentication secret, contact detail, cookie, or participant data was recorded. | Operator |
| 2026-11-17 | Recovered participant sign-in presentation in Edge InPrivate. | Credential-free browser checks confirmed the local Keycloak form. The operator confirmed that the direct sign-in endpoint opened correctly in a fresh Edge InPrivate session after Chrome private browsing remained on the landing page. No participant credential, consent, or behavioural data was entered. | Operator |
| 2026-11-17 | Completed P01 first access after reset. | The operator confirmed that P01 completed temporary-password replacement and fresh TOTP enrollment and reached the participant portal. No in-app consent, enrollment, or behavioural task was submitted at this checkpoint. | Operator |
| 2026-11-17 | Recorded P01 in-app research consent. | The operator confirmed active consent through the participant portal after the approved participant-information/consent process. No enrollment start or behavioural task was submitted at this checkpoint. | Operator |
| 2026-11-17 | Completed the approved P01 pre-collection dry run. | Authentication, fresh TOTP, active consent, protected-resource denial before enrollment, and logout were confirmed. No enrollment start or behavioural task was submitted. | Operator |
| 2026-11-17 | Completed first access and recorded in-app consent for P01–P05. | Operator confirmed all five participant accounts completed registration and active consent. Aggregate server verification showed five participant profiles, five active participant consents, zero enrollments, and zero behavioural windows. | Operator/Codex |
| 2026-11-17 | Started consent-gated research enrollment for P01–P05. | Aggregate server verification showed five in-progress research enrollments, zero non-research enrollment flags, and zero behavioural windows. | Operator/Codex |
| 2026-11-17 | Completed P01 consented collection session 1. | Operator confirmed one approved session-window submission. Aggregate server verification showed one non-synthetic behavioural window, one enrollment with one usable window, and zero model versions. | Operator/Codex |
| 2026-11-17 | Completed P02 consented collection session 1. | Operator confirmed one approved session-window submission. Aggregate server verification showed two non-synthetic behavioural windows across two enrollments with one usable window each, and zero model versions. | Operator/Codex |
| 2026-11-17 | Completed P03 consented collection session 1. | Operator confirmed one approved session-window submission. Aggregate server verification showed three non-synthetic behavioural windows across three enrollments with one usable window each, and zero model versions. | Operator/Codex |
| 2026-11-17 | Completed P04 consented collection session 1. | Operator confirmed one approved session-window submission. Aggregate server verification showed four non-synthetic behavioural windows across four enrollments with one usable window each, and zero model versions. | Operator/Codex |
| 2026-11-17 | Completed P05 consented collection session 1. | Operator confirmed one approved session-window submission. Aggregate server verification showed five non-synthetic behavioural windows across five in-progress enrollments with one usable window each, and zero model versions. | Operator/Codex |
| 2026-11-23 | Restarted retained research services for Session 2. | All services became healthy at the loopback-only portal. Aggregate baseline was preserved: five non-synthetic windows, five active research enrollments with five usable windows total, and zero model versions. | Codex |
| 2026-11-23 | Completed P01–P05 consented collection session 2. | Operator confirmed one approved session-window submission per participant. Aggregate server verification showed 10 non-synthetic behavioural windows, five enrollments with two usable windows each, and zero model versions. | Operator/Codex |
| 2026-11-24 | Completed P01–P05 consented collection session 3. | Operator confirmed one approved session-window submission per participant. Aggregate server verification showed 15 non-synthetic behavioural windows, five in-progress research enrollments with three usable windows each, and zero model versions. | Operator/Codex |
| 2026-11-25 | Completed P01–P05 consented collection session 4. | Operator confirmed one approved session-window submission per participant. Aggregate server verification showed 20 non-synthetic behavioural windows, five in-progress research enrollments with four usable windows each, and zero model versions. | Operator/Codex |
| 2026-11-26 | Completed P01–P05 consented collection session 5. | Operator confirmed one approved session-window submission per participant. Aggregate server verification showed 25 non-synthetic behavioural windows, five completed research enrollments with five usable windows each, and zero model versions. | Operator/Codex |
| 2026-11-27 | Completed P01–P05 consented collection session 6. | Operator confirmed one approved session-window submission per participant. Aggregate server verification showed 30 non-synthetic behavioural windows, five participants with six usable windows from six distinct collection sessions, five completed research enrollments, and zero model versions. | Operator/Codex |
| 2026-11-28 | Completed P01–P05 consented collection session 7. | Operator confirmed one approved session-window submission per participant. Aggregate server verification showed 35 non-synthetic behavioural windows, five participants with seven usable windows from seven distinct collection sessions, five completed research enrollments, and zero model versions. All five participants meet the documented collection threshold for candidate-model training; training and promotion remain separate, controlled steps. | Operator/Codex |
| 2026-11-28 | Created consented candidate models for P01–P05. | Operator confirmed creation of the approved three candidate types per participant. Aggregate server verification showed 15 candidate model versions: five robust-distance, five Isolation Forest, and five one-class SVM candidates. All five participants have three distinct candidates; zero models are active. Administrator evaluation is required before any promotion decision. | Operator/Codex |
| 2026-11-30 | Completed MFA-administrator held-out evaluation of all candidate models. | Operator confirmed evaluation through the administrator portal. Aggregate server verification showed all 15 candidates evaluated: five robust-distance, five Isolation Forest, and five one-class SVM candidates; all five participants have three evaluated candidates; zero models are active. Genuine-only evaluation provides held-out score distributions and coverage, not impostor-performance metrics. | Operator/Codex |
| 2026-11-30 | Reviewed held-out evaluation coverage and recorded the no-promotion decision. | Each candidate used five training sessions, one genuine validation session, and one genuine test session. All 15 candidates lack labelled impostor metrics; score scales are not comparable across model families. No candidate was promoted or activated. See `docs/held-out-evaluation-summary.md`. | Codex |
| 2026-12-08 | Completed final local implementation and data-boundary verification. | Ruff, 86 backend tests, both web builds, Compose validation, and production Caddyfile validation passed; npm audits reported zero known vulnerabilities. Both local environments returned HTTP 200 health. The research database retained 35 non-synthetic windows across five pseudonymous participants, 15 candidates with stored evaluation summaries, and zero active/promoted models. The separate sandbox retained nine synthetic windows across two sandbox identities, with zero research-eligible windows and zero models. This does not establish behavioural-model accuracy, impostor-detection performance, or production readiness. | Codex |
