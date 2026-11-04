# Client handover checklist — v1.0.0

- Release version: `v1.0.0`
- ZIP: `Three_Phase_Fault_Detection_v1.0.0_FINAL.zip`
- SHA-256: verify against the adjacent `SHA256SUMS.txt` supplied with the ZIP.
- Requirements: Windows 10/11, 64-bit Python 3.11+, internet or approved package cache for first setup.
- Local clean-install verification: PASS — setup, Objective I, normal/LG/LL/LLG/LLL simulations, exports, interface startup and 19 tests passed. The exact UAT package diagnostic also passed 9 checks with 0 failures and 0 blocked checks.
- Client diagnostic: run `run_client_diagnostic.bat`; review `results/uat/client_diagnostic_report.json`.
- UAT checklist/form: `CLIENT_UAT_CHECKLIST.md` and `CLIENT_UAT_FORM.md`.
- Research evidence: `RESEARCH_RESULTS_INDEX.md`, `docs/objective_traceability_matrix.md`, `docs/final_acceptance_report.md`.
- Known limits: representative simulation only; RMS/phasor, not transient or field protection; documented ML errors; field validation required.
- Academic approval: Python/OpenDSS Plan B methodology revision requires confirmation separately.
- Outstanding technical defects: none blocking local handover; client-computer UAT remains **NOT YET EXECUTED**.

## Client acceptance

Client name: ______________________________

Client acceptance date: ______________________________

Client signature/approval: ______________________________

Comments or outstanding issues: ______________________________________________
