# Final acceptance report — v1.0.0

The detailed evidence is in [docs/final_acceptance_report.md](docs/final_acceptance_report.md). It records the objective statuses, electrical and ML evidence, complete extracted-workflow test, model limitations and required academic approval.

The exact `Three_Phase_Fault_Detection_v1.0.0_FINAL.zip` was independently extracted on 2026-11-03. Its setup created a new local virtual environment, installed package version `1.0.0`, and verified DSS-Python `0.15.7` and scikit-learn `1.9.1`. Objective I passed; normal, LG, LL, LLG and LLL scenarios all solved and exported results; the Streamlit launcher returned HTTP 200; and the package test suite completed with **19 passed in 20.59 s**.

LL and LLG representative scenarios were detected as faults but classified as LLL by the saved SVM stage. This known performance limitation is reported transparently in the detailed report and held-out confusion matrices.

The exact UAT-enabled v1.0.0 package was separately clean-extracted. Its `run_client_diagnostic.bat` produced **9 PASS, 0 FAIL, 0 BLOCKED** for required files, dependencies, configuration, recursive solver, OpenDSS, NN/SVM models, normal/LG inference, and result export. Client-computer UAT remains unexecuted until the client performs and signs the supplied UAT form.
