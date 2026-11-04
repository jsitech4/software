# CHAPTER FIVE
# CONCLUSIONS AND RECOMMENDATIONS

## 5.1 Introduction

This chapter concludes the project from reproducible repository evidence. The study concerns a simulated three-phase distribution network and machine-learning-based fault detection. Conclusions are deliberately limited to the implemented Python/OpenDSS study.

## 5.2 Summary of the study

The project developed a three-phase radial distribution-feeder model, generated labelled normal and fault scenarios, trained neural-network and SVM classifiers, and simulated the integrated network and algorithms using Python and OpenDSS. The final evaluation used a 960-event simulated dataset with an event-level held-out test partition.

## 5.3 Conclusions by objective

### 5.3.1 Objective I: Develop a three-phase distribution-network model

The implemented 400 V, 50 Hz unbalanced feeder converged in eight iterations. Its maximum KCL residual was `2.8422e-14 A`, KVL residual was `0 V`, and its power-balance residual was `6.1808e-10 %`. Comparison with OpenDSS for the verification case showed maximum voltage-magnitude and loss differences of 0.00644% and 0.00668%. The objective is therefore complete as a numerical modelling and cross-checking exercise.

### 5.3.2 Objective II: Develop machine-learning fault-detection algorithms

A 29-feature, event-labelled dataset was produced and used to develop NN, SVM, and hybrid classifiers. Final held-out evidence shows that the NN Normal/Fault detector achieved F1 0.8099, compared with 0.7143 for the specified current-threshold comparator. The SVM fault-type classifier achieved macro-F1 0.7835, and the five-class hybrid achieved macro-F1 0.7895. The objective is complete within simulated-data scope.

### 5.3.3 Objective III: Simulate the integrated network and algorithms

The required Objective III wording for the revised Chapters One to Three is:

> Simulate the generated three-phase power distribution network in (i) and the developed algorithms in (ii) using Python and OpenDSS.

Normal, LG, LL, LLG, and LLL scenarios solved successfully. Fault currents rose substantially above the normal 320.410 A source-current maximum in the acceptance scenarios, and faulted bus voltages showed scenario-dependent depressions. The objective is complete for the scoped Python/OpenDSS simulation.

### 5.3.4 Objective IV: Evaluate the system

The held-out replay reproduced stored metrics and confusion matrices without label fields being used as features. Repeat-run results and timing/resource measurements were recorded. Objective IV is complete as an offline simulated evaluation, not as operational validation.

## 5.4 Contributions of the study

The project contributes:

1. A configurable unbalanced three-phase radial-feeder model with explicit phase impedance matrices and loads.
2. A reproducible Python/OpenDSS workflow for normal and LG, LL, LLG, and LLL fault scenarios.
3. Event-level splitting and a recorded 29-feature machine-learning pipeline.
4. Stored held-out metrics, confusion matrices, sensitivity tests, timing data, and release acceptance evidence.
5. A transparent record of limitations so that simulated results are not overstated as field deployment results.

## 5.5 Key limitations

The reported evidence is simulation-based. No field waveform data, utility feeder data, laboratory hardware-in-the-loop test, relay coordination assessment, protection-clearing time study, or long-duration real-time test has been completed. Detection deteriorated for high-resistance faults; the NN missed 23 of 72 held-out fault events; and fault-type confusion remains visible in the SVM/hybrid results. The model also does not establish a universal result for every feeder topology, grounding arrangement, sensor placement, or load mix.

## 5.6 Recommendations for future work

1. Validate the pipeline with laboratory and utility-recorded waveforms, with a protocol that prevents train/test leakage across events and installations.
2. Expand high-resistance, distant-bus, switching, load-change, and measurement-noise scenarios, then recalibrate the decision threshold and classifier weights.
3. Add protection-engineering studies: CT/VT error, relay coordination, trip times, communication delay, and cybersecurity constraints.
4. Compare additional interpretable and sequence-aware models while retaining reproducible held-out and external test sets.
5. Conduct hardware/edge benchmarking before any real-time or embedded deployment claim.
6. Obtain supervisor approval before replacing the original Chapters One to Three wording and before submitting these drafted chapters.

## 5.7 Final conclusion

The project successfully demonstrates, in a reproducible simulated environment, that a Python/OpenDSS three-phase feeder model can generate fault data and support machine-learning fault detection. Its results are promising for further development, particularly relative to the stated current-threshold comparator, but they are not sufficient to claim field-ready protection performance. The next defensible step is controlled external validation rather than stronger claims from the present simulation alone.
