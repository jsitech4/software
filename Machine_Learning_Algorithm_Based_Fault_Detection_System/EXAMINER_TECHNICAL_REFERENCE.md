# Examiner technical reference — v1.0.0

- **Why Kirchhoff laws?** KCL/KVL give an independent, transparent radial three-phase backward/forward sweep rather than relying only on OpenDSS.
- **Validation:** the solver converged in 8 iterations, with KCL `2.8422e-14 A`, KVL `0 V`, and OpenDSS agreement inside configured limits.
- **Why OpenDSS?** It provides a free, native distribution-system RMS/phasor engine used for the equivalent circuit and explicit fault objects.
- **Faults:** LG is phase-ground, LL phase-phase, LLG two phase-ground paths, and LLL two phase-phase paths forming an ungrounded three-phase short.
- **Why NN then SVM?** The MLP performs NORMAL/FAULT screening; only NN-detected faults are passed to the RBF SVM for LG/LL/LLG/LLL classification.
- **Data integrity:** each record is an OpenDSS event, event IDs are split 70/15/15, and label/scenario fields are excluded from the 29 predictive electrical features.
- **Actual results:** NN F1 `0.8099`; SVM fault-only macro-F1 `0.7835`; sequential hybrid macro-F1 `0.7895`; threshold baseline F1 `0.7143`.
- **Interpretation:** metrics are simulated held-out results, not field or protection-certification results.
- **Limits/extensions:** RMS/phasor snapshots omit electromagnetic transients, arcs and protection timing. Future work requires site data, field validation, transient tools where needed, and approval of the Python/OpenDSS Plan B revision replacing the original MATLAB/Simulink wording.
