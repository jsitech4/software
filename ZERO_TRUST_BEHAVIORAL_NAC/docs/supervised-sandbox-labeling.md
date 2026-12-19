# Supervised Sandbox Labeling

This procedure applies only to the local synthetic sandbox accounts `D01` and
`D02`. It does not change the research dataset, the P01-P05 candidate models,
or protected-resource authorization.

## Local launch address

The sandbox runs separately from other local projects at
`http://127.0.0.1:8089/`. Start it from the project root with:

```powershell
./scripts/start-sandbox-environment.ps1
```

Do not use `http://localhost/` for the sandbox: that default address belongs to
PFG Cravings on this computer. The start script verifies health and updates the
local sandbox sign-in return address before reporting that the service is ready.

The nine windows collected through 7 December 2026 are practice/setup evidence.
They have no contemporaneous ground-truth record and must not be labelled
retrospectively or used for an impostor-performance claim.

For each future approved supervised sandbox session:

1. Record the claimed account, actual designated demo operator, task, date, and
   planned ground truth before the task begins. Never request or exchange a real
   participant password, OTP code, or private activity.
2. Complete one approved synthetic portal session and submit one window.
3. List the recent synthetic windows locally:

   ```powershell
   ./scripts/record-sandbox-session-label.ps1 -ListRecent
   ```

4. Record the matching window immediately. A genuine record requires the
   claimed account and operator account to match; an impostor record requires
   them to differ.

   ```powershell
   ./scripts/record-sandbox-session-label.ps1 -WindowId <UUID> -ClaimedAccount D01 -OperatorAccount D02 -GroundTruth impostor
   ```

The resulting register is stored only in the ignored
`sandbox/runtime/supervised-session-labels.jsonl` file. It contains
pseudonyms, identifiers, task, timestamps, and ground truth only; it contains
no credentials, OTP values, raw events, or behavioural feature vectors.

Do not use the register to retrain or promote a research model. A separate
sandbox-analysis implementation and an approved analysis plan are required
before producing any supervised performance metric.
