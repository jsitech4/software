# Held Out Candidate Evaluation Summary

**Evaluation date:** 30 November 2026  
**Environment:** Local loopback-only research environment  
**Scope:** Pseudonymous participants P01 to P05

## Purpose

This record documents the server-side, session-grouped evaluation completed for
the candidate behavioural-authentication models. It records what the held-out
data can support and the limits that apply to interpretation. It does not
activate a model or grant access to a protected resource.

## Candidate coverage

Fifteen candidate models were evaluated: one robust-distance candidate, one
Isolation Forest candidate, and one one-class SVM candidate for each of the five
participants. Every candidate retained the deterministic split created during
training. Each split contained five training sessions, one validation session,
and one test session. There was one approved, genuine window in each session.

| Candidate type | Evaluated candidates | Train sessions per candidate | Validation sessions per candidate | Test sessions per candidate |
|---|---:|---:|---:|---:|
| Robust distance | 5 | 5 | 1 | 1 |
| Isolation Forest | 5 | 5 | 1 | 1 |
| One-class SVM | 5 | 5 | 1 | 1 |

The server confirmed that all fifteen candidates have the
`evaluated_session_grouped` status. No model is active.

## Interpretation

The held-out evaluation produced anomaly-score distributions and coverage for
genuine participant sessions. Each distribution currently contains one
validation window and one test window for a participant. These results confirm
that the models can be fitted and scored with session-separated data, but they
do not establish comparative detection performance. Raw anomaly scores from
different model families are not calibrated probabilities and should not be
ranked against each other as though they shared one scale.

The dataset contains no approved, labelled impostor attempts. Consequently, it
cannot support false-acceptance rate, false-rejection rate, equal-error rate,
ROC, precision, recall, or an assertion that one candidate detects impostors
better than another. The server records this limitation for every evaluated
candidate.

## Decision

No candidate is promoted at this stage. Promotion would make a candidate affect
protected-resource authorization, which is not justified by the current
genuine-only, one-window-per-held-out-session evidence. The next empirical step
requires an approved evaluation protocol with sufficient additional held-out
data and, where impostor metrics are required, a separately approved supervised
sandbox exercise using designated demo accounts. Actual participant passwords,
TOTP values, and private activity must never be requested or used.
