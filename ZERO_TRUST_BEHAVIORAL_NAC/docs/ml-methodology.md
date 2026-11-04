# ML methodology

Features are fixed in `behavior-v1`: aggregate key hold/interval, pointer velocity/acceleration, direction-change, click duration, wheel magnitude, focus loss, and navigation count. Positive means **IMPOSTOR**. TP detects an impostor; FP is a legitimate false flag; FN accepts an impostor; TN accepts legitimate use. FAR = FN / impostor attempts; FRR = FP / legitimate attempts.

Pipelines use train-only robust scaling and session-disjoint splits. Comparators are robust-distance baseline, Isolation Forest, One-Class SVM, and a supervised Random Forest only when labelled impostor training sessions suffice. Anomaly scores are not probabilities. Candidate models require authorized promotion; the repository reports no empirical performance without real consented data.

The API refuses to treat missing/unapproved models as normal behaviour: it records `insufficient_evidence`. Training creates a candidate only from at least five non-synthetic usable windows for the authenticated participant. Promotion is a separate admin action and requires explicit, strictly ordered challenge/restrict/revoke score thresholds and a validation manifest; no candidate is auto-promoted.

