# Client Demo: Start Here

This package is a clean, local demonstration copy of the Zero-Trust Behavioural
NAC prototype. It does not contain the developer's research participants,
database, passwords, OTP codes, or trained models.

## Before beginning

1. Extract this ZIP to a local folder, for example `Documents`.
2. Install Docker Desktop for Windows and open it.
3. Wait until Docker Desktop reports that its engine is running.
4. Open PowerShell in the extracted package folder.

## One-command first setup

Run:

```powershell
./scripts/setup-client-demo.ps1
```

The first startup downloads container images and builds the local application, so
it can take several minutes. Leave PowerShell open until the script says the
sandbox is ready.

## Local sign-in address

Open this address in Microsoft Edge:

```text
http://127.0.0.1:8089/
```

Click **Sign in securely**. Do not use `http://localhost/`; it may belong to
another application on the computer.

## Initial demo credentials

The setup script creates one-time D01 and D02 demo credentials only on this
computer at:

```text
sandbox/runtime/initial-credentials.txt
```

Open that file locally only when the designated demo-account holder is ready to
sign in. Do not email, upload, screenshot, commit, paste, or send its contents to
anyone. At first sign-in, replace the one-time password and configure TOTP if
prompted. Delete or securely retain the applicable entry only in accordance with
the approved local retention procedure after completion.

## First demonstration session

1. Sign in as D01 manually.
2. Confirm consent in the participant portal.
3. Do not start another enrolment if one already exists and do not create a
   candidate model yet.
4. Complete one non-sensitive typing task for the approved duration.
5. Submit exactly one observation window and sign out.
6. Record the session truthfully in the local sandbox log.

The co-worker test comes later. It requires a genuinely different actual typist;
do not relabel one person's typing as another person's attempt.

## Important limits

- This is a local synthetic sandbox, not the approved P01-P05 research system.
- Candidate models are not active access-control decisions.
- Do not expose this portal to the internet or use router port forwarding.
- Do not share passwords, OTP codes, databases, or runtime folders with the
  developer.

For the detailed process, test-record guidance, limits, and update procedure,
read `docs/client-demo-handover.md`.
