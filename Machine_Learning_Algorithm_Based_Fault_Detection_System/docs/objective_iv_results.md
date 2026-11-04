# Objective IV final performance evaluation

## Experiment configuration

The final experiment is versioned as `final_seed_20261104`. It contains 960 genuine OpenDSS RMS-phasor snapshot events: 480 NORMAL, and 120 each LG, LL, LLG, and LLL. Every event has a unique ID and is assigned once only: 672 training, 144 validation, 144 held-out test events.

The final data varies source voltage (0.95-1.05 pu), aggregate loading (0.60-1.35), balanced and unbalanced phase loading, fault location (`main`, `process`, `utility`), fault resistance (0.01-10 ohm), phase combination, and independent measurement noise (0-1%). Fault settings and operating metadata are excluded from the 29 electrical features.

Environment: Windows 11, Python 3.14.3, 34.13 GB physical RAM, NumPy 2.5.4, pandas 3.1.0, scikit-learn 1.9.1, DSS-Python 0.15.7. The final NN has 2,041 trainable parameters; the SVM has 168 support vectors.

## Held-out results

NN detection: TP 49, TN 72, FP 0, FN 23; accuracy 0.8403, precision 1.0000, recall 0.6806, F1 0.8099, specificity 1.0000, false-positive rate 0, false-negative rate 0.3194.

The validation-selected current threshold was 400.027 A. On the identical held-out events it achieved accuracy 0.7500, precision 0.8333, recall 0.6250, F1 0.7143, specificity 0.8750, nine false positives, and 27 missed faults. The NN improves all reported detection scores on this experiment, but its 23 missed faults remain a material limitation.

The fault-only RBF-SVM achieved accuracy 0.7778, macro precision 0.8125, macro recall 0.7778, and macro F1 0.7835. Its per-class F1 values are LG 0.7368, LL 0.8000, LLG 0.6829, and LLL 0.9143.

The strictly sequential five-class NN-SVM system achieved accuracy 0.8264, macro precision 0.9208, macro recall 0.7222, and macro F1 0.7895. Its lower macro recall reflects errors propagated by missed NN fault detections; no ground-truth fault label bypasses the NN.

## Robustness and computation

The hybrid's held-out accuracy was 1.000 for <=0.1 ohm faults, 0.731 for 0.1-1 ohm, and 0.182 for 1-10 ohm. It was 0.400 at the main-bus fault location, 0.759 at process, and 0.739 at utility. Accuracy by increasing measurement-noise band was 0.714, 0.667, and 0.583. These are limitations, not excluded observations.

Measured timing: NN training 1,376.63 ms; SVM training 134.23 ms; feature extraction 0.0461 ms per record; NN inference 0.9244 ms, SVM inference 0.8000 ms, and hybrid inference 0.9722 ms per record. These offline measurements do not demonstrate real-time protection suitability. Saved models are 61,354 B (NN) and 51,680 B (SVM); Python-tracked peak allocation was 1,149,874 B and 563,703 B during NN/SVM training respectively.

Three repeated training seeds produced mean (standard deviation) detection F1 0.8456 (0.0380), hybrid accuracy 0.8356 (0.0106), and hybrid macro F1 0.7947 (0.0062).

## Results and reproduction

Machine-readable evidence, tables, PNG/PDF figures, and the repeatability table are in `results/objective_iv/final_seed_20261104/`. Run:

```powershell
.\.venv\Scripts\python.exe scripts\objective_4.py
.\.venv\Scripts\python.exe -m pytest -q
```

These findings apply to the stated simulation model only. OpenDSS phasor snapshots are not electromagnetic transients, and field validation is required before any operational claim.
