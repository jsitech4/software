# Project defence technical guide

## One-minute technical summary

This project implements a simulated, unbalanced three-phase 400 V distribution feeder in Python and OpenDSS, generates normal and LG/LL/LLG/LLL conditions, extracts 29 features, and evaluates NN, SVM, and hybrid classifiers. The feeder solver converged in eight iterations and closely matched the OpenDSS verification case. On the final 144-event held-out test set, the NN detector achieved F1 0.8099 versus 0.7143 for the current-threshold comparator. The work is a reproducible simulation study, not a field-protection deployment.

## Demonstration flow

1. Show the network topology in `config/network.yaml` and explain the source -> main -> process/utility radial path.
2. Show Objective I verification values from `results/objective_i/verification.json` and explain KCL/KVL/power-balance checks.
3. Demonstrate a normal case and one of each fault type using the commands in the mathematical appendix.
4. Explain the two-stage decision: NN detects Normal/Fault; SVM/hybrid distinguishes fault type.
5. Show the held-out metrics and confusion matrices from `results/objective_iv/final_seed_20261104/`.
6. End with limitations: high-resistance faults, missed faults, fault-type confusion, and no field validation.

## Likely questions and accurate answers

**Why Python and OpenDSS?** Python implements the data and ML workflow; OpenDSS provides an independent electrical-simulation/cross-checking engine. Their agreement here is numerical evidence, not physical validation.

**How was leakage avoided?** Train/validation/test splitting was performed at event level. The held-out replay reproduced stored outputs and did not use label fields as features.

**What are the final detector results?** The NN had accuracy 0.8403, precision 1.0000, recall 0.6806, F1 0.8099, and specificity 1.0000 on 144 held-out events. The zero false positives do not cancel the important 23 false negatives.

**How does it compare with a simple baseline?** The stated current-threshold baseline had F1 0.7143, below the NN F1 of 0.8099 on the final held-out simulated test.

**Can this trip a real relay now?** No. There is no relay coordination, clearing-time, CT/VT error, cybersecurity, hardware, or field-data validation claim.

**What conditions are difficult?** High-resistance faults were particularly weak: sensitivity was 0.182 in the recorded 1–10 ohm band. Fault-bus and noise sensitivity also varied.

**Why are some fault types confused?** Fault signatures overlap under changing location, resistance, load, and noise. The hybrid’s mistakes are documented rather than hidden; this motivates broader training and external validation.

**What verifies the power-flow model?** Residual checks plus an OpenDSS comparison. The maximum recorded OpenDSS voltage-magnitude difference was 0.00644% for the verification case.

## Commands to demonstrate

Use the commands in `MATHEMATICAL_APPENDIX.md`. State before running them that they write local results. For a rapid visible demonstration, run `cmd.exe /c run_demo.bat`; for full reproduction, run `cmd.exe /c run_full_experiment.bat`.

## Presentation cautions

Say “simulated,” “held-out event test,” and “OpenDSS cross-check” consistently. Do not say “field proven,” “relay-ready,” “real-time protection,” or “100% fault detection.” If asked about Chapters One to Three, explain that the proposed Python/OpenDSS wording is awaiting supervisor approval and the original PDF has not been altered.
