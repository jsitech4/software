# Progress tracker

Maintain `Master_Tracker.csv` manually in a text editor or spreadsheet application. Copy the session checkpoint template for each session. Record only verified progress. Start a new Codex conversation for each task and resume using the last checkpoint.

## Session protocol (v1.1)

- `PAUSE`: inspect actual save status, active builds/runs and expiry information. Receive a checkpoint in chat; manually save a copy in this directory or the matching task folder, using a unique filename such as `Task_001_2026-12-03_S01.md`. Dates and IDs in this example are illustrative.
- `RESUME Task_001`: open the same task conversation and relevant Hashlist page; identify the newest saved checkpoint and task record for that ID. Compare current screen against recorded evidence and report changes or unknowns before continuing.
- `STATUS`: distinguish confirmed and unverified progress. Never infer success from a checkpoint alone.
- `SUMMARY`: receive a factual record update for manual storage. Preserve earlier session records rather than overwriting them.

If the checkpoint is absent, reconstruct progress only from available authorized records and screen evidence. If persistence or expiry is unknown, flag it; no keyword automatically saves platform work.
