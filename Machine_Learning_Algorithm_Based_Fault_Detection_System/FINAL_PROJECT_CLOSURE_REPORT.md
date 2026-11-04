# Final Project Closure Report

## Final technical decision

**TECHNICALLY VERIFIED - READY FOR CLIENT AND SUPERVISOR REVIEW**

This decision applies to the implemented three-phase Python/OpenDSS research software, recorded simulated results, current technical manuscript, and rebuilt client package. It does not constitute formal academic approval, client acceptance, field validation, or a claim of real-time protection readiness.

## Original audit findings and closure status

| ID | Classification | Finding | Closure status |
|---|---|---|---|
| D-01 | MAJOR | Three literature-review passages called the present project single-phase. | CLOSED. The statements were corrected to three-phase, the DOCX/PDF regenerated, and pre-correction report copies retained under `FINAL_MENG_RESEARCH_REPORT/pre_prompt12_scope_correction/`. |
| D-02 | MAJOR | DSS-Python failed in a deliberately deep 214-character clean extraction path because the native DLL path was too long. | CLOSED WITH OPERATING CONDITION. Both client installation guides now require a short local path; the ZIP, internal manifest, and SHA256 checksum were rebuilt. A fresh short-path clean install/demo passed. |
| D-03 | BLOCKED | Reference entries remain provisional and have not been independently verified. | OPEN. Authoritative source records and the required citation style are needed; no bibliographic facts were invented. |
| D-04 | APPROVAL REQUIRED | Python/OpenDSS Objective III wording is a Plan B methodology change. | OPEN. Requires supervisor/institutional approval. |
| D-05 | APPROVAL REQUIRED | Certification/declaration signatures and acknowledgements are incomplete. | OPEN. Requires author, supervisor, and institutional action. |
| D-06 | MINOR | Lists of Figures/Tables omit page references. | OPEN. Apply the institution-approved format after template confirmation. |
| D-07 | MINOR | High-resistance sensitivity and fault-type confusion limit practical utility. | OPEN AS A RESEARCH LIMITATION. It is accurately reported and not concealed. |

## Corrections and revalidation

No electrical-solver, fault-model, NN, SVM, dataset, or metric algorithm correction was required in this closure pass. The two prior technically correctable findings were already corrected: report scope wording and Windows extraction-path guidance.

The following current revalidations were performed after those corrections:

| Test or check | Outcome |
|---|---|
| Full project regression: `python -m pytest -q -rA` | PASS - 19 passed in 23.65 s. Includes recursive solver, OpenDSS agreement, scenarios, dataset integrity, NN/SVM/hybrid inference, metrics, and Streamlit control loading. |
| Objective I command: `scripts/objective_1.py --output tmp/prompt13_objective_i` | PASS - acceptance passed. |
| Objective III batch: `scripts/objective_3.py --output tmp/prompt13_objective_iii batch` | PASS - NORMAL plus LG/LL/LLG/LLL at main/process/utility all solved successfully and exported. Classification errors are recorded outcomes, not execution failures. |
| Objective IV saved-model recalculation | PASS - 960-event data set, 144 held-out events, and all stored metrics reproduced. |
| Final report consistency | PASS WITH OPEN APPROVAL ITEMS - PDF has 96 pages, populated Table of Contents, and zero present-study single-phase matches. The author acknowledgement placeholder remains intentionally open. |
| Rebuilt ZIP integrity | PASS - internal manifest matches; outer SHA256 matches `SHA256SUMS.txt`. |
| Fresh client package setup/demo from `C:\p13audit` | PASS - setup, DSS-Python import, normal demo, LG demo, and result exports passed. This was performed on the development computer, not a client computer. |

An initial Objective III batch invocation placed `--output` after the subcommand and was rejected by the CLI parser. It made no project change; the corrected documented option ordering was run immediately afterwards and passed.

## Final Objective I status

**PASS.** The independent three-phase backward/forward sweep and equivalent OpenDSS model passed their acceptance checks. The recorded normal case converged in 8 iterations with maximum KCL residual `2.8422e-14 A`, KVL residual `0 V`, power-balance residual `6.1808e-10 %`, maximum OpenDSS voltage-magnitude difference `0.00644 %`, and total-loss difference `0.00668 %`.

## Final Objective II status

**PASS.** The stored feed-forward `MLPClassifier` provides binary NORMAL/FAULT detection. The stored scaled RBF `SVC` provides LG/LL/LLG/LLL classification. The hybrid implementation first applies the NN and only sends NN-detected faults to the SVM. Persistence and hybrid-inference tests passed.

## Final Objective III status

**PASS.** Python/OpenDSS runs explicit three-phase Normal, LG, LL, LLG, and LLL snapshots. The final batch passed for 13 scenarios. In the fresh client ZIP demo, the normal scenario returned NN `NORMAL` and hybrid `NORMAL`; the process-bus 0.1-ohm LG scenario returned NN `FAULT` and hybrid `LG`, both with `simulation_status: SUCCESS`.

## Final Objective IV status and actual metrics

**PASS.** Final results are event-separated, simulated, and held out. Fresh inference from the saved final artefacts reproduced:

| Task | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| NN Normal/Fault detection | 0.8403 | 1.0000 | 0.6806 | 0.8099 |
| Current-threshold baseline | 0.7500 | 0.8333 | 0.6250 | 0.7143 |
| SVM fault-only macro result | 0.7778 | 0.8125 | 0.7778 | 0.7835 |
| Sequential NN-SVM hybrid macro result | 0.8264 | 0.9208 | 0.7222 | 0.7895 |

The final data set contains 960 unique events with a 672/144/144 train/validation/test split and 29 electrical features. The final NN has 2,041 parameters; the SVM has 168 support vectors. Recorded sequential hybrid inference is 0.9722 ms per sample on the development environment only. These values do not establish hard real-time or field protection performance.

## Final deliverable locations

- Editable report: `FINAL_MENG_RESEARCH_REPORT/COMPLETE_MENG_PROJECT_REPORT.docx`
- Rendered report: `FINAL_MENG_RESEARCH_REPORT/COMPLETE_MENG_PROJECT_REPORT.pdf`
- Final client archive: `Three_Phase_Fault_Detection_v1.0.0_FINAL.zip`
- Release SHA256: `d35720ad5398e2f94b4bc677def05e23cd43df805079719e7a9f1365e3743699`
- Audit package: `FINAL_INDEPENDENT_AUDIT/`

## Academic approvals still required

1. Supervisor/institutional approval of the Plan B Python/OpenDSS Objective III wording and methodology revision.
2. Record-by-record reference and in-text citation verification using authoritative sources.
3. Author completion of acknowledgements, declaration, certification, signatures, and dates.
4. Confirmation and application of the university formatting/citation rules, including List of Figures/Tables page-reference requirements if mandated.
5. Any required laboratory, field, protection-coordination, hardware, client-site, or examiner validation beyond this simulated study.

## Overall readiness

The project is technically closed for **client and supervisor review** when extracted to a short local Windows path. It remains an evidence-bounded steady-state phasor simulation study. Formal academic submission and client acceptance remain blocked by the stated approvals and external validation requirements.
