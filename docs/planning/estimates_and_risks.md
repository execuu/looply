# Effort estimate and delivery risk review

December 12, 2026. These PERT inputs are AI-assisted planning assumptions for remaining release work on one candidate, in person-hours. They exclude elapsed waiting for participants, the instructor or builds. They do not represent the members’ personal estimates or historical hours. The optimistic case assumes complete inputs and clean checks. The pessimistic case allows one evidence or archive correction.

| Task | O / M / P (h) | Toolkit result (h) |
| --- | --- | --- |
| Reconcile the manuscript | 0.5 / 1 / 2 | Expected duration: 1.08; standard deviation: 0.25. |
| Regenerate release evidence | 0.25 / 0.5 / 1.5 | Expected duration: 0.62; standard deviation: 0.21. |
| Validate submission archives | 0.25 / 0.75 / 2 | Expected duration: 0.88; standard deviation: 0.29. |

The three unrounded expectations sum to 2.58 person-hours. No comparable member time log was supplied. A Git commit timestamp establishes when work was recorded but cannot establish active person-hours. Variance therefore remains unmeasured.

## Risk review

Likelihood and impact use 1–5 scales. R1–R4 retain the earlier manuscript ratings. R5 retains its delivery-risk rating and incorporates the tag conflict. These are software project delivery risks.

| ID | Risk | Toolkit score | Observation | Response |
| --- | --- | --- | --- | --- |
| R1 | Native build delay | Risk score: 20 out of 25. | APK build and emulator launch recorded | Retain artifact and rerun on final code |
| R2 | UAT scheduling | Risk score: 16 out of 25. | Dane has no participant records yet | Schedule three participants and preserve observed outcomes |
| R3 | Classroom host unavailable | Risk score: 15 out of 25. | Offline demo cycle passes while classroom HTTPS acceptance is open | Rehearse access and reconnect on target LAN |
| R4 | Missing historical LT material | Risk score: 16 out of 25. | Earlier manuscript reports missing midterm and LT5–7 originals | Disclose provenance and retain current measurements |
| R5 | Tag and deadline conflict | Risk score: 15 out of 25. | Existing tags share b0091e5 and written exception is absent | Keep tags intact and obtain written decision |

To reproduce, run `python tools/pm_toolkit.py pert O M P` for each row of pert.csv and `python tools/pm_toolkit.py risk L I` for each row of risks.csv. The project toolkit accepts numeric arguments.
