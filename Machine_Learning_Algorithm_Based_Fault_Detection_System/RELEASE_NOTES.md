# Release notes — v1.0.0

Release date: 2026-11-03

This is the first client handover release of **Development of Machine Learning Algorithm-Based Fault Detection in a Three-Phase Power Distribution Network**.

- Implements the four research objectives using Python, DSS-Python/OpenDSS and scikit-learn.
- Includes the independently implemented Kirchhoff backward/forward sweep model, versioned NN/SVM artefacts, representative OpenDSS datasets, reproducible results, setup scripts and Streamlit interface.
- Automated regression: the exact v1.0.0 clean-install suite passed 19 tests in 20.59 s. A clean extracted package completed setup, normal/LG/LL/LLG/LLL simulations, interface startup, and the complete workflow.
- Client UAT support: `run_client_diagnostic.bat` now produces a non-sensitive PASS/FAIL/BLOCKED diagnostic report. It passed all 9 checks in an independently extracted UAT package.
- Academic documentation: `research_documentation` adds evidence-traceable Chapters Four and Five drafts, a page-specific Plan B revision register for the original Chapters One to Three, a figure/table index, reproducibility appendix, defence guide, and a limitations register. Proposed thesis edits require supervisor approval.
- Known evidence limits: simulated RMS/phasor snapshots only; representative parameters; non-zero ML error rate; field validation and academic approval of the Plan B Python/OpenDSS methodology remain required.
