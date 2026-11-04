# Missing results and limitations register

## Completed and evidenced within scope

The repository contains evidence for a convergent three-phase feeder model, OpenDSS numerical cross-checking, normal/LG/LL/LLG/LLL simulations, an event-level simulated dataset, held-out NN/SVM/hybrid evaluation, sensitivity results, timing/resource observations, automated tests, and a clean-package diagnostic.

## Missing or unverified results

| Area | What is not evidenced | Consequence | Recommended next step |
|---|---|---|---|
| Physical validation | No laboratory, hardware-in-the-loop, utility, or field waveform validation | No real-feeder accuracy or deployment claim | Define an external validation protocol and collect independent waveforms |
| Protection behaviour | No relay coordination, breaker action, trip time, CT/VT error, or protection-selectivity study | Not a relay setting or protection-grade dependability study | Model and test the protection chain |
| Temporal behaviour | No evidenced fault-inception-angle/time-series transient study matching the original scope wording | Cannot claim transient timing robustness | Add time-domain scenarios and document sampling/window rules |
| High-resistance faults | Sensitivity only 0.182 in the recorded 1–10 ohm band | Faults may be missed in difficult conditions | Enrich training and evaluate threshold/calibration changes |
| Fault location/noise robustness | Detection varies by bus and noise band | Generalisation is uncertain | Expand operating conditions and use an independent external test set |
| Fault-type discrimination | SVM/hybrid confusion remains; representative LL/LLG cases can be labelled LLL by hybrid | Type label should not be used as a sole protection decision | Improve features/models and evaluate cost-sensitive errors |
| Hardware performance | Timing/memory are development-environment observations only | No embedded or real-time guarantee | Benchmark target hardware under load |
| Statistical scope | Reported held-out set is from the same simulated study | Results may not generalise to other feeders | Test multiple topologies, grounding schemes, and independent seeds/datasets |
| Academic edits | Original Chapters 1–3 PDF is not editable and has not been changed | Revised wording is not yet part of the submitted thesis | Apply approved tracked edits to the editable source |
| Client acceptance | A local clean-package diagnostic passed, but client UAT is not executed | Release is technically packaged but user-site acceptance is pending | Complete `CLIENT_UAT_CHECKLIST.md` on the client system |

## Scope statement for the thesis

Use this statement in the limitations section: “The results establish reproducible simulated performance of the proposed Python/OpenDSS workflow. They do not establish protection-grade operation, real-time hardware performance, or generalisation to field distribution feeders without external validation.”

## Results that should not be fabricated

Do not invent fault-inception-time plots, field measurements, relay trip curves, equipment ratings, sampling frequency, external accuracy, or supervisor approval. Add such material only after it is generated, traceable, and reviewed.
