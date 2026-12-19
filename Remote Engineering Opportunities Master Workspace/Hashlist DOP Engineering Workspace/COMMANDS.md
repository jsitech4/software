# Codex keyword reference — v1.1

These are custom conversational shortcuts defined in `AGENTS.md`, not built-in Codex commands. Type them in the Codex conversation, not the Hashlist search box or a terminal. Case does not matter. You remain responsible for every click, keystroke, file edit, command and submission.

| Keyword | Required behaviour | Response focus |
|---|---|---|
| `START` | Read the root instructions and keyword guide; inspect the current authorized page, identify the selected brief or dashboard, recover relevant existing records, and provide the first actionable step. Do not reset an existing task. | Current stage, visible evidence, applicable rules, first action and expected result. |
| `CHECK` | Inspect the latest authorized screen or output and compare it with the current stage and requirements. Identify missing or inconsistent items without modifying anything. | Observed state, findings, corrections to investigate and next action. |
| `NEXT` | Identify the next smallest actionable step using current evidence. Explain the location, permitted input, prerequisites, expected result and verification. | One actionable step, where, what, why and success check. |
| `DONE` | Inspect the latest evidence to determine whether the previous step actually succeeded. Advance only when verified; otherwise explain the unresolved issue. | Previous action, verified or unverified outcome, updated progress and next step. |
| `CONTINUE` | Continue the current thread from its last verified state. Inspect the current page and reconcile changes before giving the next step. | Current phase, outstanding work and next step. |
| `EXPLAIN` | Explain the current page, field, concept or result. If a topic is appended, focus on that topic. Distinguish platform facts from general engineering knowledge. | Meaning, purpose, relevant requirements, implications and next action if needed. |
| `INPUT` | Identify the exact field and provide copyable permitted administrative text, setting or menu choice. For independently authored submission content, explain required format and completeness criteria; do not supply prohibited content. | Field location, permitted input or authoring requirements, rationale and verification. |
| `COMMAND` | Provide exact permitted inspection, diagnostic or documented build command syntax, shell, working directory, prerequisites, effect and expected output. Never execute a user-run task command or generate prohibited deliverables; the root exception permits only workspace instruction/record inspection. | Shell, directory, command block, expected output, checks and cautions. |
| `ERROR` | Inspect the actual error or request sanitized output if unavailable. Explain the message, likely causes and ordered diagnostic steps. | Exact observed error, likely causes, diagnostics, success criterion. |
| `FIX` | Explain a systematic investigation and permitted remediation procedure based on the actual issue. Do not perform changes or author prohibited solutions. | Root-cause hypothesis, manual steps, relevant references and retest. |
| `VERIFY` | Explain how to validate the current work using the actual brief and visible tools. Interpret observed results; do not claim success without evidence. | Required checks, observed results, pass/fail/unverified status and next action. |
| `REVIEW` | Audit the current task stage and completeness against the specific brief. Identify gaps in evidence, rules, verification or review status. | Completed items, missing items, blockers and ordered next actions. |
| `STATUS` | Report current task, stage, verified progress, blockers, deadline if known and next action from actual records and screen evidence. | Compact status table; unknowns explicitly marked. |
| `PAUSE` | Check actual save state, reservation/expiry rules and active jobs; produce a copyable checkpoint for the user to save manually. Do not close anything or claim saving occurred. | Checkpoint, unsaved-work warning if needed, running jobs and exact resume action. |
| `RESUME` | Read the latest available checkpoint and task record; inspect current page and compare to last verified state. Flag stale or conflicting information before continuing. | Recovered task and stage, changes since checkpoint, blockers, next action. |
| `SUBMIT` | Review readiness against current brief, including originality, rights, actual verification, evaluation and declarations. Explain the actual submission control; never click it or accept declarations. | Ready/not ready/unverified, evidence, outstanding items and manual submission steps. |
| `NEW TASK` | Review available or user-selected briefs; keep the previous task record intact, use this bound platform chat and a unique record folder. Explain the next selection action. | Brief comparison or selected brief, prerequisites, separate record location and first step. |
| `SUMMARY` | Summarize verified activities, relevant lessons, open issues and next action. Provide a copyable record update if useful, without writing it to disk. | Concise factual summary, evidence and next action. |

## Typical session

1. `START` — at the beginning of a new workspace session; inspect the dashboard or current task.
2. `INPUT` or `COMMAND` — when a field or terminal action needs an exact permitted input.
3. `DONE` — after personally completing the last action; Codex checks the visible evidence.
4. `NEXT` or `CONTINUE` — advance once the previous requirement is verified.
5. `ERROR` or `FIX` — when you encounter a problem.
6. `VERIFY` and `REVIEW` — check the actual work and remaining requirements.
7. `PAUSE` — generate a checkpoint; save it manually before closing.
8. `RESUME` — recover the last checkpoint in the appropriate task thread.
9. `SUBMIT` — readiness review before you personally submit.
10. `SUMMARY` — record lessons and outcomes; `NEW TASK` begins a separate brief.

## Examples with context

- `START NUCLEO-H503RB`
- `EXPLAIN Verify result`
- `INPUT current administrative field`
- `COMMAND inspect compiler version`
- `ERROR build log` (provide the sanitized log if screen access is unavailable)
- `STATUS Task_001`
- `RESUME Task_001`
- `NEW TASK Arduino UNO Q`

## Response convention

Codex identifies the current stage and observed evidence, then returns the requested action or explanation. Where an action is needed, expect its location, permitted copyable input, prerequisites, expected result and a success check. For original-work fields it explains the requirements rather than writing prohibited submission content. A shortcut never grants access, changes tool permissions or overrides current Hashlist rules. If the page cannot be read, provide a screenshot or authorized text. If a command would conflict with the brief, Codex should explain the restriction and give permitted learning or diagnostic guidance instead.
