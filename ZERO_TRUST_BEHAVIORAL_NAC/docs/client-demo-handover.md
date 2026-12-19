# Client Demonstration Handover

## Purpose and boundary

This package is a clean, local, synthetic demonstration of the zero-trust
behavioural access-control prototype. It lets the client explain the sign-in,
consent, behavioural-observation, candidate-model, and protected-resource
workflow on their own computer.

It is not the approved P01-P05 research environment. Do not import, copy, or
claim access to P01-P05 research records, research model artefacts, research
credentials, or any existing runtime database. The client package generates its
own local secrets and demo credentials on the client's computer.

The client must understand and truthfully describe the system, the test process,
and its limitations during a defence. This prototype is not a production bank
system and must not be exposed directly to the public internet.

## Client computer prerequisites

- Windows with Docker Desktop installed and running.
- A modern browser such as Microsoft Edge.
- Approximately 16 GB RAM and 80 GB free disk space are recommended for a
  comfortable local demonstration.

## First local setup

Open PowerShell in the extracted `ztbnac-client-demo-<version>` folder. Run these
commands in order:

```powershell
./scripts/initialize-sandbox-environment.ps1
./scripts/start-sandbox-environment.ps1
./scripts/provision-sandbox-accounts.ps1
```

The first command creates local-only secrets. The third command writes one-time
demo-account credentials to `sandbox/runtime/initial-credentials.txt` on that
computer only. Do not email, commit, upload, screenshot, or paste that file into
chat. Each demo-account holder changes their password and configures TOTP during
their first sign-in.

The isolated demo portal is then available at:

```text
http://127.0.0.1:8089/
```

Do not use `http://localhost/` for this package: another local project may be
using the default web port.

## Demonstration workflow

1. The client signs in manually with a designated demo account.
2. The client records consent in the portal before behavioural collection.
3. The client performs one non-sensitive typing task and submits one observation
   window.
4. Repeat genuine sessions on the approved schedule before creating a candidate
   model. A candidate remains non-active and does not grant access.
5. If a second real typist participates, document the claimed demo account,
   actual typist, date, task, and ground truth before the session. Keep those
   records in the local sandbox-only label register.

Do not label one person's typing as another person's attempt. A meaningful
impostor test requires a genuinely different typist. Earlier unlabelled practice
windows must not be retrospectively labelled.

## Safe update process

1. Stop and back up the client demonstration environment before an update.
2. Receive a numbered, tested release from the developer with release notes.
3. Verify the supplied checksum and read the change notes before replacing files.
4. Run the release-specific update instructions and the health check.
5. Record the installed version, date, and outcome in the client test log.

Do not overwrite a working client runtime with an unfinished development copy.
Do not publish the portal through router port forwarding. Any future remote demo
must use a separately reviewed private-access configuration.

## What the client may claim

The client may demonstrate a local sandbox prototype with role-aware sign-in,
MFA-capable identity, consent-gated behavioural observation, candidate-model
workflow, and a protected-resource gateway.

The client must not claim a live behavioural denial decision, a confirmed
identity of an alleged impostor, production-bank readiness, or accuracy/FAR/FRR
metrics unless those capabilities have later been implemented, approved, and
evaluated with suitable contemporaneous labelled evidence.
