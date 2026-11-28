# Bucket C Evaluation Summary

**Date:** 2026-04-10
**Benchmark set:** 19 novel programs (Bucket C — codex/human/gemini authored)
**Configuration:** 3 rounds, 5 schedules, 3 runs per schedule

---

## Dataset Composition

| Category | Count |
|---|---|
| Total programs | 19 |
| Buggy programs | 15 |
| Clean programs | 4 (programs 09, 15, 18, 19) |

### Bug type breakdown (buggy programs)

| Bug type | Programs | Count |
|---|---|---|
| data_race | 01, 02, 03, 11, 14 | 5 |
| deadlock | 04, 05, 06, 10, 16, 17 | 6 |
| atomicity_violation | 07, 13 | 2 |
| order_violation | 08, 12 | 2 |

---

## Detection Results (LLM-Guided Passes)

| Strategy | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| llm_guided (TSan) | 5 | 4 | 0 | 4 | **0.56** | **1.00** | **0.71** |
| llm_controlled | 4 | 6 | 0 | 4 | **0.40** | **1.00** | **0.57** |
| probabilistic | 7 | 8 | 1 | 3 | **0.47** | **0.88** | **0.61** |

## Baseline Comparison

| Strategy | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| random (stress/delay) | 5 | 4 | 0 | 4 | 0.56 | 1.00 | 0.71 |
| stress | 4 | 5 | 0 | 4 | 0.44 | 1.00 | 0.62 |
| random_controlled | 3 | 7 | 0 | 4 | 0.30 | 1.00 | 0.46 |

### Efficiency (LLM-guided vs baselines)

| Strategy | Avg Execs | Avg Time | 1st-Bug Execs | 1st-Bug Time |
|---|---|---|---|---|
| llm_guided | 7 | 216.2s | 1 | 88.7s |
| llm_controlled | 9 | 452.3s | 2 | 344.5s |
| probabilistic | 10 | 602.5s | 4 | 253.4s |
| random | 23 | 65.2s | 1 | 14.6s |
| stress | 50 | 64.3s | 1 | 19.0s |
| random_controlled | 25 | 333.3s | 2 | 108.3s |

---

## Per-Program Results

| Program | Bug type | llm_guided | llm_controlled | probabilistic | Detected? |
|---|---|---|---|---|---|
| 01 | data_race | ✅ 3 bugs | — | ✅ bugs | ✅ |
| 02 | data_race | ✅ 3 bugs | — | ✅ bugs | ✅ |
| 03 | data_race | ✅ 3 bugs | — | ✅ bugs | ✅ |
| 04 | deadlock | — | ✅ 2 bugs | ❌ 0 | ✅ |
| 05 | deadlock | — | ❌ 0 | ✅ 3 bugs | ✅ |
| 06 | deadlock | — | ✅ 1 bug | ✅ 1 bug | ✅ |
| 07 | atomicity_violation | ❌ 0 | ❌ 0 | ❌ 0 | ❌ |
| 08 | order_violation | ❌ 0 | ❌ 0 | ❌ 0 | ❌ |
| 09 | clean | ✅ correct (0) | ✅ correct (0) | ✅ correct (0) | ✅ TN |
| 10 | deadlock | — | ✅ 1 bug | ✅ 6 bugs | ✅ |
| 11 | data_race | ✅ 3 bugs | — | ✅ bugs | ✅ |
| 12 | order_violation | ❌ 0 | ❌ 0 | ❌ 0 | ❌ |
| 13 | atomicity_violation | ✅ 3 bugs | ❌ 0 | ✅ 10 bugs | ✅ |
| 14 | data_race | ❌ 0 | — | ❌ 0 | ❌ |
| 15 | clean | ✅ correct (0) | ✅ correct (0) | ✅ correct (0) | ✅ TN |
| 16 | deadlock | — | ✅ 2 bugs | ❌ 0 | ✅ |
| 17 | deadlock | — | ❌ 0 | ❌ 0 | ❌ |
| 18 | clean | ✅ correct (0) | ✅ correct (0) | ✅ correct (0) | ✅ TN |
| 19 | clean | ✅ correct (0) | ✅ correct (0) | ✅ correct (0) | ✅ TN |

**Overall: 10/15 buggy programs detected, 4/4 clean programs correctly passed (0 false positives on clean)**

---

## Key Findings

### Strengths
- **Data races**: 4/5 detected by llm_guided TSan (100% precision, 80% recall on this category)
- **Deadlocks**: 5/6 detected across controlled + probabilistic passes
- **No false positives** on clean programs from llm_guided and llm_controlled
- LLM finds bugs in **fewer executions** than baselines (7 avg vs 23–50 for baselines)

### Coverage Gaps

1. **Atomicity violations (07)**: TSan does not report a data race; controlled scheduler does not observe the invariant violation. Both tools lack semantic understanding of atomicity.
2. **Order violations (08, 12)**: Manifest as null-pointer dereferences but crash silently inside Docker on arm64 — segfault is not captured as a TSan report.
3. **Data race (14)**: TSan -O1 optimization gap — compiler eliminates the racy access.
4. **Deadlock (17)**: Condvar missed-wakeup pattern — controlled scheduler's meta-deadlock detector requires threads blocked on mutexes; threads in `pthread_cond_wait` are invisible to it.

### LLM Bug Type Prediction Accuracy
- **llm_guided**: 38% type match (hierarchy), 31% strict
- **llm_controlled**: 29% type match (hierarchy and strict)
- **probabilistic**: 0% (predicts `unknown` — prediction is used for scheduling only, not classification)

---

## Notes
- Bucket A results show all zeros — Bucket A requires a separate full run.
- Program 10 truth file was updated during evaluation (originally labeled clean, corrected to deadlock based on oracle evidence).
- The 690MB `evaluation_20260409_203436.json` file contains a large trace dump from an earlier run and may be prunable.
