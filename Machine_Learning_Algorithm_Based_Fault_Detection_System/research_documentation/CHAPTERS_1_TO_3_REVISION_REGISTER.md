# Chapters One to Three revision register

## Purpose and approval status

This register identifies revisions required to align the original report with the implemented Python/OpenDSS work. It does **not** alter `doc/reference/Chap 1-3 Three Phrase Project Report.pdf`. Page numbers refer to that original 89-page PDF. All proposed wording requires supervisor approval before incorporation into an editable dissertation source.

| PDF page | Section | Existing issue | Proposed revision | Approval |
|---:|---|---|---|---|
| 5 | Objectives, item iii | Names MATLAB Simulink 2026, which does not match the implemented platform. | Replace only item iii with: **“Simulate the generated three-phase power distribution network in (i) and the developed algorithms in (ii) using Python and OpenDSS.”** | Pending supervisor |
| 6 | Scope of Study | States that the distribution network will be developed in MATLAB/Simulink. | Replace with: “The investigation uses a simulated three-phase distribution network implemented in Python and cross-checked/simulated with OpenDSS.” Retain the stated components only where they are actually present in the implemented model. | Pending supervisor |
| 6 | Scope of Study | Promises varying fault-inception times and selected non-fault disturbances without completed evidence for time-sequence studies. | Qualify as future/optional scenarios unless results are added; retain demonstrated variations in location, resistance, and loading only when traceable to results. | Pending supervisor |
| 59 | Literature review discussion | Refers to the “present research” as a single-phase power distribution network, conflicting with the three-phase project title and model. | Correct “present research” to “present three-phase distribution-network study.” Preserve the cited authors’ method description if it concerns single-phase work. | Pending supervisor |
| 68 | 3.2 Research Design | Says the three-phase network is modelled in MATLAB/Simulink. | Replace with: “The three-phase power distribution network is modelled and solved in Python, with OpenDSS used for simulation/cross-checking.” | Pending supervisor |
| 70 | 3.3.2 Proposed System Architecture | Attributes simulated voltage/current generation to MATLAB/Simulink. | Replace platform reference with “the Python/OpenDSS simulation workflow”; retain the measurement, preprocessing, and classification architecture only where supported by the repository. | Pending supervisor |
| 71 | 3.4 Materials and Software | Lists MATLAB, Simulink, and Simscape as core project tools. | Replace the applicable rows with Python, NumPy, pandas, scikit-learn, OpenDSS, and dss-python/OpenDSSDirect interface as appropriate. State versions only from environment records. | Pending supervisor |
| 72 | 3.4.1 Simulation Environment | Attributes fault facilities to Simscape Electrical. | Replace with an accurate OpenDSS/Python explanation of fault elements/scenario generation, including LG, LL, LLG, and LLL cases. | Pending supervisor |
| 73 | System/algorithm description | May imply MATLAB-native ML execution. | State that feature processing and NN/SVM evaluation are implemented in Python/scikit-learn. Do not change algorithm claims beyond available evidence. | Pending supervisor |
| 77 | Data Generation | Says records are generated using MATLAB/Simulink at predefined intervals. | Replace with: “Labelled normal and fault scenarios are generated using the Python/OpenDSS workflow and exported for feature processing.” Add exact sampling/window details only after verifying them in code/results. | Pending supervisor |
| 78 | Data Cleaning and Preprocessing | Says MATLAB/Simulink simulations generate the raw records. | Replace platform wording with Python/OpenDSS; preserve the documented cleaning, segmentation, and feature-extraction logic when it matches `docs/objective_ii.md`. | Pending supervisor |
| 85–86 | Evaluation/software tools | Lists MATLAB/Simulink and MATLAB ML tools as the implementation stack. | Replace with the actual Python/OpenDSS stack; link evaluation measures to held-out simulated results and clearly state that no field validation is reported. | Pending supervisor |

## Literature references that should not be silently rewritten

MATLAB/Simulink mentions on PDF pages 54, 57, and similar literature-review passages may accurately describe the cited authors’ studies. They should remain as literature descriptions. Only clarify surrounding prose if it mistakenly represents those external methods as the platform of this project. Citation details should be checked against the bibliography during supervisor review.

## Recommended editorial process

1. Obtain the editable source document from the author/supervisor.
2. Apply approved platform corrections using tracked changes.
3. Reconcile scope statements with the evidence gaps in `MISSING_RESULTS_AND_LIMITATIONS.md`.
4. Check chapter numbering, table numbering, citations, and bibliography after edits.
5. Secure supervisor sign-off before final submission.
