# CHAPTER FOUR
# RESULTS AND DISCUSSION

## 4.1 Introduction

This chapter reports only results that are reproducible from the project repository. The evaluated system is a simulated, unbalanced 400 V, 50 Hz, three-phase radial distribution feeder solved in Python and independently cross-checked with OpenDSS. It supports normal operation and LG, LL, LLG, and LLL fault scenarios at the main, process, and utility buses. No field installation, relay trip-time study, or utility-data validation is claimed.

## 4.2 Objective I: Network formulation and numerical verification

The implemented feeder is a grounded-wye source feeding the `main` bus and downstream `process` and `utility` buses. The configuration uses phase order ABC, mutual phase impedances, and unbalanced phase-to-neutral loads. A backward/forward sweep was used, with branch-current accumulation

`I_ij = I_load,j + sum(I_jk)`

and voltage update

`V_j = V_i - Z_ij I_ij`.

The solved eight-iteration case met the configured acceptance checks: maximum KCL residual `2.8422e-14 A`, maximum KVL residual `0 V`, voltage-update residual `6.9361e-09 V`, and power-balance residual `6.1808e-10 %`. The same case was checked against OpenDSS. The largest reported differences were 0.00565% current magnitude, 0.00532 degrees current angle, 0.00644% voltage magnitude, 0.00535 degrees voltage angle, and 0.00668% losses. These figures support the numerical consistency of the implemented network model; they do not validate a physical feeder.

**Table 4.1. Objective I solver and OpenDSS verification**

| Check | Result | Interpretation |
|---|---:|---|
| Solver iterations | 8 | Converged |
| Maximum KCL residual | 2.8422e-14 A | Accepted |
| Maximum KVL residual | 0 V | Accepted |
| Power-balance residual | 6.1808e-10 % | Accepted |
| Largest OpenDSS voltage-magnitude difference | 0.00644 % | Close implementation agreement |
| Largest OpenDSS loss difference | 0.00668 % | Close implementation agreement |

Source evidence: `results/objective_i/verification.json`; method and parameters: `config/network.yaml` and `docs/mathematical_model.md`.

## 4.3 Objective II: Dataset construction and baseline classification

The development dataset contains 576 labelled events: 288 Normal records and 72 records for each of LG, LL, LLG, and LLL. Event-level splitting produced 403 training, 86 validation, and 87 test events, avoiding sample-window leakage between partitions. The feature schema has 29 inputs: voltage/current magnitude summaries, current unbalance, sequence-related quantities, and operating/fault descriptors available from the simulator.

Preliminary development results were Neural Network (NN) F1 = 0.9136, SVM macro-F1 = 0.8201, and hybrid macro-F1 = 0.8192. They are retained as development evidence only, not as the final performance claim, because the final held-out evaluation used a larger independent event set.

Source evidence: `datasets/processed/objective_ii_dataset.csv`, `docs/objective_ii.md`, and `results/objective_ii/`.

## 4.4 Objective III: Python/OpenDSS simulation of faults

Fault scenarios were generated and simulated through the Python/OpenDSS workflow. LG applies a phase-to-ground fault, LL a phase-to-phase fault, LLG two phases to ground, and LLL two phase-to-phase connections (AB and BC) to model a three-phase fault. The normal case and all four acceptance fault types solved successfully.

**Table 4.2. Representative network response at 0.1 ohm fault resistance**

| Scenario | Maximum source current (A) | Minimum process-bus voltage (V) | Solver status |
|---|---:|---:|---|
| Normal | 320.410 | 220.375 | Solved |
| LG | 1,657.009 | 140.632 | Solved |
| LL | 2,080.222 | 124.696 | Solved |
| LLG | 1,826.502 | 214.005 | Solved |
| LLL | 6,453.951 | 200.552 | Solved |

The elevated fault currents and voltage depressions show a physically plausible distinction from normal operation in this model. The LLL result produces the greatest source-current excursion. Voltage behaviour varies by fault connection and monitoring bus, so source current and local voltage should be interpreted jointly rather than as a universal severity ranking.

Source evidence: `results/objective_iii/`, `faults/scenario_generator.py`, `simulation/engine.py`, and `docs/objective_iii.md`.

## 4.5 Objective IV: Final held-out evaluation design

Final evaluation used 960 event records: 480 Normal records and 120 records for each fault class. The event-level split was 672 training, 144 validation, and 144 held-out test events. The saved models were replayed independently on the held-out set and reproduced the stored confusion matrices. The NN operates first as a Normal/Fault detector; the SVM and hybrid produce fault-type classifications after fault detection.

This design means that the reported test metrics are event-held-out results from the same simulated study, not independent field-test results.

## 4.6 Normal/Fault neural-network results

The final NN detector recorded 49 true positives, 72 true negatives, zero false positives, and 23 false negatives on the 144 held-out events. Accuracy was 0.8403, precision 1.0000, recall 0.6806, F1 0.8099, and specificity 1.0000.

**Table 4.3. NN held-out Normal/Fault confusion matrix**

| Actual / predicted | Normal | Fault |
|---|---:|---:|
| Normal | 72 | 0 |
| Fault | 23 | 49 |

Zero false positives are favourable for avoiding normal-operation alarms in this test set. However, the 23 false negatives make recall the important operational limitation: some simulated faults were classified as normal.

The current-threshold comparator, using a learned threshold of 400.027147 A, achieved accuracy 0.7500, precision 0.8333, recall 0.6250, and F1 0.7143. The NN therefore improved held-out F1 by about 0.0956 over that comparator.

## 4.7 Fault-type classification and hybrid results

For faulted events, the SVM achieved accuracy 0.7778 and macro-F1 0.7835. The hybrid five-class result (Normal, LG, LL, LLG, LLL) achieved accuracy 0.8264, macro-precision 0.9208, macro-recall 0.7222, and macro-F1 0.7895.

**Table 4.4. Final held-out classifier summary**

| Method | Task | Accuracy | Macro-F1 / F1 |
|---|---|---:|---:|
| Current threshold | Normal/Fault | 0.7500 | 0.7143 F1 |
| NN | Normal/Fault | 0.8403 | 0.8099 F1 |
| SVM | Fault type | 0.7778 | 0.7835 macro-F1 |
| Hybrid | Five class | 0.8264 | 0.7895 macro-F1 |

The hybrid classifier was consistently correct for Normal cases in the held-out matrix, but some LG, LL, LLG, and LLL events were confused with Normal or other fault classes. In representative Objective III demonstrations, LL and LLG conditions were also labelled LLL by the hybrid while the NN correctly indicated Fault. This is evidence of a fault-type discrimination limitation, not proof that the underlying simulation is wrong.

## 4.8 Repeatability, timing, and resource results

Across repeat runs, mean detection F1 was 0.8456 (standard deviation 0.0380), hybrid accuracy was 0.8356 (standard deviation 0.0106), and hybrid macro-F1 was 0.7947 (standard deviation 0.0062). Measured mean times were 0.0461 ms for feature computation, 0.9244 ms for NN inference, 0.8000 ms for SVM inference, and 0.9722 ms for hybrid inference. Training times were 1,376.625 ms for the NN and 134.226 ms for the SVM in the recorded environment.

The NN artifact was 61,354 bytes, the SVM artifact was 51,680 bytes, and the reported process-memory observations were 1,149,874 bytes and 563,703 bytes respectively. These are development-machine measurements and should not be generalized to embedded hardware without a fresh benchmark.

## 4.9 Sensitivity analysis

Detection sensitivity declined as fault resistance increased: 1.000 for resistance at or below 0.1 ohm, 0.731 for 0.1–1 ohm, and 0.182 for 1–10 ohm. Fault-bus results were 0.400 at `main`, 0.759 at `process`, and 0.739 at `utility`. Noise-band results were 0.714, 0.667, and 0.583 for the recorded increasing noise bands.

These results identify high-resistance faults, some bus locations, and noise as key areas for improvement. They must not be presented as a protection-grade dependability study because relay coordination, fault-clearing times, and field measurement error were outside this implementation.

## 4.10 Figures and tables for insertion

Insert the verified repository figures listed in `FIGURES_AND_TABLES_INDEX.md`, especially the recursive voltage profile, Objective III normal/fault voltage-current plots, final NN/SVM/hybrid confusion matrices, timing comparison, and sensitivity plots. Each caption should state that the data are simulated and identify the relevant result directory. Do not recreate illustrative plots with invented values.

## 4.11 Chapter conclusion

The evidence demonstrates a convergent Python feeder model, close numerical agreement with OpenDSS for the verification case, successful simulation of all scoped fault types, and held-out simulated-data performance above the specified current-threshold comparator. The strongest limitations are missed faults in the NN detector, reduced high-resistance sensitivity, imperfect fault-type recognition, and absence of physical or utility-data validation. These limits frame the conclusions in Chapter Five.
