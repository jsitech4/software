# Client user acceptance testing checklist — v1.0.0

Run `run_client_diagnostic.bat` first. It creates `results/uat/client_diagnostic_report.json` without collecting personal data.

| ID | Client action | Expected behaviour | Local verification outcome | Client status |
| --- | --- | --- | --- | --- |
| UAT-01 | Start `launch_interface.bat` | Local Streamlit interface opens; topology is visible. | HTTP 200 passed in clean install. | NOT YET EXECUTED |
| UAT-02 | Run NORMAL | Three-phase values and NORMAL ground truth/diagnosis display; exports are created. | Passed. | NOT YET EXECUTED |
| UAT-03 | Run A-G, process bus, 0.1 ohm | Phase-A voltage/current changes; NN detects FAULT; metadata records ground truth and prediction. | Passed; hybrid predicted LG. | NOT YET EXECUTED |
| UAT-04 | Run A-B, process bus, 0.1 ohm | Actual LL snapshot, measurements and model output export. | Passed; saved hybrid predicted LLL. | NOT YET EXECUTED |
| UAT-05 | Run A-B-G, utility bus, 0.1 ohm | Actual LLG snapshot, measurements and model output export. | Passed; saved hybrid predicted LLL. | NOT YET EXECUTED |
| UAT-06 | Run A-B-C, main bus, 0.1 ohm | Actual LLL snapshot, measurements and model output export. | Passed; hybrid predicted LLL. | NOT YET EXECUTED |
| UAT-07 | Change resistance, location, load/source settings | Invalid combinations are rejected; valid choices rerun the actual model. | Covered by simulation/interface tests. | NOT YET EXECUTED |
| UAT-08 | Inspect voltage/current tables and figures | RMS phasor results and exports are visible. | Passed. | NOT YET EXECUTED |
| UAT-09 | Inspect NN/SVM outputs | Ground truth, NN and hybrid output remain separated. | Passed. | NOT YET EXECUTED |
| UAT-10 | Open Objective IV figures | Confusion matrices, metrics and timing figures open. | Included and indexed. | NOT YET EXECUTED |
| UAT-11 | Run `run_full_experiment.bat` | Data/models/results regenerate; tests run. | Passed in isolated workflow. | OPTIONAL / NOT YET EXECUTED |

Individual misclassifications are model outcomes, not installer failures; compare them with `results/objective_iv/final_seed_20261104/` and `docs/final_acceptance_report.md`.
