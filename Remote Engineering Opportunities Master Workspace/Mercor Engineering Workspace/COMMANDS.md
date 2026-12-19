# Keyword quick reference

| Keyword | Required behaviour |
|---|---|
| `START` | Read root instructions; identify the current authorized page and mode. Recover existing checkpoint; never reset it. Give first manual action. |
| `CHECK` | Inspect authorized current non-restricted screen or record; identify missing information, inconsistencies and next action. |
| `NEXT` | Give the next smallest manual step, exact control, permitted input and success check. |
| `DONE` | Check latest permitted evidence; update status only if confirmed; provide next step. |
| `CONTINUE` | Reconcile current state and checkpoint, then resume without repeating completed actions. |
| `EXPLAIN` | Explain a permitted field, instruction, process or general technical topic; distinguish facts from assumptions. |
| `INPUT` | Provide exact copyable truthful content for ordinary application fields, or other explicitly authorized AI-assisted work. For restricted evaluations, do not read or answer prompts; direct me to complete independently. |
| `COMMAND` | Give permitted diagnostic/setup command, shell, directory, prerequisites, effects and expected result; never execute user-run task commands. The root exception permits only workspace instruction/record inspection. |
| `ERROR` | Diagnose sanitized technical symptoms without inspecting restricted evaluation content; explain ordered checks and support route. |
| `FIX` | Provide manual remediation and retest procedure; do not modify files or solve restricted assessment tasks. |
| `VERIFY` | Check permitted evidence against requirements, without inventing success or reviewing restricted answers. |
| `REVIEW` | Check ordinary application completeness, eligibility, contract or administrative readiness; no live assessment draft review. |
| `STATUS` | Report confirmed stage, counts, blockers, deadlines and next action; label stale or unknown facts. |
| `PAUSE` | Check applicable timers/save rules from allowed information; give a non-sensitive checkpoint for manual saving. Never promise a timed assessment can pause. |
| `RESUME` | Read last manually saved checkpoint; reconcile latest allowed evidence; do not recreate or request restricted content. |
| `SUBMIT` | For ordinary applications, review readiness and explain manual submission. For restricted tests, give only a general independent checklist before the test, never assess answers or view live content. |
| `NEW TASK` | Create a proposed separate record/thread for a new opportunity or authorized contract activity; preserve previous records. |
| `SUMMARY` | Summarize confirmed outcomes, non-sensitive lessons, and next action; offer text for manual record keeping. |
| `SEARCH` | Give relevant job search terms and compare authorized listings against confirmed skills, location, device, availability and eligibility. |
| `PROFILE` | Review ordinary profile fields and propose accurate, copyable descriptions; flag unsupported claims. |
| `APPLY` | Inspect ordinary application steps; provide field-by-field exact truthful content and explain how to submit manually. |
| `ASSESSMENT` | Identify assessment from its dashboard metadata only; check format, instructions, prerequisites, attempt/timer rules; prepare before launch. Do not open or inspect live restricted questions. |
| `FORM` | Classify ordinary factual form versus scored/evaluative form; give exact content only for allowed fields, or prepare with unrelated examples before the restricted test. |
| `PREPARE` | Create a targeted study plan, original practice exercises, explanations and model answers for practice only, not actual assessment questions. |
| `MOCK` | Run an independent mock interview or practice form; ask one practice question at a time, give feedback after my response, and explain improvements. |
| `INTERVIEW` | Prepare before official interview; explain equipment, permissions and scheduling. Stop assistance with content when live evaluation begins. |
| `OFFER` | Explain offer terms, rate, scope, hours, deadline, location eligibility and unresolved issues; do not accept. |
| `CONTRACT` | Explain agreements, amendments, work trials and onboarding prerequisites; flag unclear clauses and questions for Mercor; do not sign. |
| `WORK` | Identify authorized project workflow and its rules first; provide exact permitted assistance only within written project scope and data restrictions. |
| `EARNINGS` | Explain displayed earnings, approved time, payout settings and calculations; never handle credentials or initiate transactions. |
| `SUPPORT` | Draft a concise support request with sanitized technical facts and expected versus actual behavior; I send it manually. |

## Example sequences
- `START` → `SEARCH STM32` → `APPLY` → `INPUT availability` → `DONE` → `REVIEW` → `SUBMIT` (ordinary application only).
- `ASSESSMENT General Assessment` → `PREPARE` → `MOCK` (independent practice only) → manually start/continue official form without Codex → return to dashboard → `STATUS`.
- `INTERVIEW Domain Expert Interview` → `PREPARE embedded systems` → `MOCK` → close/detach assistant from live test → complete independently → `STATUS`.
- `OFFER` → `CONTRACT` → `REVIEW` → decide and sign manually.
- `PAUSE` → manually save checkpoint → `RESUME` next session. Do not pause a timed assessment unless the platform explicitly allows it.
- `ERROR camera permission` → `FIX` (outside assessment content) → `CHECK`.
