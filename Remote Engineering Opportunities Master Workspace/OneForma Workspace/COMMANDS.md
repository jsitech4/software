# Keyword protocol

Case-insensitive conversational shortcuts, not built-in Codex or shell commands. Match longest complete keyword/prefix first (e.g. NEW TASK). Optional text provides context; natural-language instructions still work.

| Keyword | Action |
|---|---|
| `START` | Read local instructions and inspect the authorized landing page; identify current stage and immediate action. |
| `CHECK` | Inspect latest authorized ordinary page and report issues. |
| `NEXT` | Give the next verified manual step. |
| `DONE` | Verify the preceding action using new evidence, then proceed. |
| `CONTINUE` | Continue the verified workflow. |
| `EXPLAIN` | Explain a field, rule or technical topic. |
| `INPUT` | Give exact truthful permitted text and field location; classify the field first. |
| `COMMAND` | Give permitted diagnostic or setup commands, shell, directory, prerequisites, effects and expected result. |
| `ERROR` | Explain sanitized error output and possible causes. |
| `FIX` | Give a diagnostic sequence and verification steps, within current permissions. |
| `VERIFY` | Explain how to validate the result; never invent results. |
| `REVIEW` | Check completeness, risks and outstanding requirements. |
| `STATUS` | Report verified status, not assumptions. |
| `PAUSE` | Provide a copyable session checkpoint for manual saving; check deadline and persistence. |
| `RESUME` | Read the user-saved checkpoint, recheck current page and continue. |
| `SUBMIT` | Review readiness and exact manual submit action; do not submit. |
| `NEW TASK` | Start a separate record/thread for a new opportunity or project. |
| `SUMMARY` | Summarize confirmed progress, unresolved items and lessons. |
| `SEARCH` | Recommend exact search terms and compare visible opportunities. |
| `PROFILE` | Draft truthful permitted profile fields and identify missing facts. |
| `APPLY` | Guide ordinary application fields and manual submission. |
| `ASSESSMENT` | Classify assessment from permitted metadata, review rules and prepare outside evaluation. |
| `FORM` | Distinguish ordinary factual forms from evaluative forms before reading or helping. |
| `PREPARE` | Create independent study materials based on public topics. |
| `MOCK` | Run independent practice questions, not actual assessment prompts. |
| `INTERVIEW` | Prepare and rehearse outside the live interview; no live coaching unless expressly authorized. |
| `OFFER` | Explain offer terms, gaps and questions before acceptance. |
| `CONTRACT` | Explain scope, obligations, rates and permitted tools; no signing. |
| `WORK` | Guide project activities only within documented AI and confidentiality permissions. |
| `EARNINGS` | Explain verified earnings, units, fees and payout status; no transactions. |
| `SUPPORT` | Draft a truthful support message without protected content. |
| `PROPOSAL` | Draft a truthful ordinary freelance proposal if permitted; check submission costs and scope. |
| `QUOTE` | Help estimate scope, hours, milestones and pricing; label assumptions. |
| `MILESTONE` | Review deliverables, acceptance criteria and funded status; user controls submission. |
| `QUALIFY` | Review eligibility and public qualification requirements; independent tests by default. |

Example: `START` → `SEARCH STM32` → `APPLY` → `INPUT` → `DONE` → `PAUSE` → `RESUME`. For a restricted evaluation use `PREPARE` and `MOCK` before launch, then detach Codex and complete independently.
