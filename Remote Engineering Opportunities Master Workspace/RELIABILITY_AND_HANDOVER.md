# Reliability, diagnostics, low bandwidth and handover

Strict read-only applies in every mode. User performs all actions, copies, commands, backups and saves. No background automation. Use SESSION_AND_RECOVERY.md for recovery precedence, SMOKE_TEST.md for acceptance.

## Low-bandwidth / interrupted connection
Say `Use low-bandwidth responses` for minimal text (stage + one safe step + exact input + VERIFY); `Return to normal responses` restores formatting. This is a presentation preference layered over Quick/Guided/Learning, not a new mode, command or relaxation of safeguards. Avoid repeated screenshots and lengthy explanations; use sanitized permitted text descriptions when browser context unavailable. Never ask for screenshots of restricted evaluations or private data. If no reliable view, state unknown and give conditional manual guidance rather than invent controls.

If connection drops or save/submit state is uncertain, STOP, note last confirmed action/date, manually check ordinary status/history after reconnecting. Do not retry payment, submission, signature, irreversible action or duplicate application until verified. For restricted evaluation interruptions, follow official support/proctor instructions independently; do not inspect actual questions or bypass restrictions. Check deadline and session persistence before advising pause. If checkpoint not saved, preserve sanitized copy manually if possible. At START or RECOVER, reconcile saved and newly verified state; no assumption that autosave or submission succeeded.

## Session handover
At END or BACKUP, produce one copyable checkpoint with binding, latest verified evidence/timezone, current activity ID, completed and incomplete steps, uncertain submissions, deadlines, permissions, exact next action and optional mode/low-bandwidth preference. Include relevant dated period evidence, not protected content. Keep previous meaningful evidence or ask user to archive it before replacing. Do not require separate handover file. On replacement chat, read actual saved records and report what could not be recovered. If conflicting state, preserve both and verify. One active chat per platform; archive old manually if desired. Master Control reads shared saved files, never assumes access to other chats.

## Manual backup and version protection
Weekly or before reorganizing (on demand, not scheduled by Codex): END each active chat and save checkpoints. Check for sensitive data and excluded materials; do not copy credentials, private IDs, confidential client/employer material or restricted assessment content. Close editors after saving. In File Explorer copy the sanitized master folder to a private local drive or approved private encrypted backup location with a dated version name (e.g. `REO_v3.4_YYYY-MM-DD`). Do not overwrite prior backup. Avoid public/shared cloud links; comply with applicable document rights. Verify copied root instructions, correct platform folders and latest checkpoint timestamps/content. Test restore to a separate temporary folder, never overwrite live records; compare key files and inspect samples. Keep at least one known-good prior version. No guarantee of cloud availability; do not assume a sync is a backup. Keep a separate known-good copy; never overwrite newer records.

## Workspace diagnostics (user requests CHECK/REVIEW or reports missing files)
1. Confirm selected root is the folder with AGENTS.md, CHAT_DIRECTORY.md, PLATFORM_INDEX.md, README.md, COMMANDS.md and QUICK_START.md. Check each canonical folder against CHAT_DIRECTORY.md, its child AGENTS.md and SESSION_CHECKPOINT.md. Master Control requires 00_Master_Tracker/MASTER_CONTROL.md and SESSION_CHECKPOINT_MASTER.md. Check current version in root AGENTS.md and README.md. A missing or unreadable record is unknown, not blank/zero; do not replace it with an empty template.
2. Use static reference manifest INSTRUCTION_HASHES.sha256 to detect accidental instruction corruption. The manifest excludes editable records, candidate profile, content library, user career documents and itself. Compare only when needed; a customized file may legitimately differ. A hash is an integrity comparison against this release, not proof of authenticity. Never automatically repair files. If a file is missing or different, compare with known-good archive and merge or restore manually, preserve live records. For Windows PowerShell, user may run the following read-only command from actual master folder (open PowerShell there, confirm path with Get-Location). No network, no installation, no writes; output lists missing/mismatched static files. Expected no output if listed files are intact. Codex never runs it:

```powershell
Get-Content -LiteralPath '.\INSTRUCTION_HASHES.sha256' | ForEach-Object {
  $expected, $rel = $_ -split '  ', 2
  if (-not (Test-Path -LiteralPath $rel -PathType Leaf)) { "MISSING: $rel" }
  elseif ((Get-FileHash -LiteralPath $rel -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { "DIFFERENT: $rel" }
}
```

3. If project/chat binding or browser read access fails, check actual app permissions manually; supply platform name once if binding missing. Use sanitized ordinary page context if available. No unsupported database edits, automatic chat creation, task/state-changing shell execution by Codex or permission escalation (the root exception permits only authorized read-only workspace inspection). Run manual smoke tests using synthetic permitted examples. Log unresolved diagnostics in existing checkpoint; do not create duplicate records.

## Additional diagnostics
Use the recovery matrix in STABILIZATION.md and the current INSTRUCTION_HASHES.sha256 manifest. Use PRODUCTION_ACCEPTANCE.md for installed acceptance tests. No automatic repair; human compares and restores from private backup. Compact handover retains evidence and manual saving.
