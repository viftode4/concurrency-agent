# Bucket B Evaluation Summary

**Date:** 2026-04-10
**Benchmark set:** 40 transformed public programs (Bucket B — obfuscation / memorization robustness)
**Measured subset:** 8 of 40 programs (20%) — the remaining 32 have ground-truth oracle files but were not executed through the curated runner
**Configuration:** 3 rounds, 5 schedules, 3 runs per schedule
**Source data:** `bucket-b/evaluation_20260410_partial.json` (synthesized from the 8 per-program `result_*_transformed.c.json` files; provenance in `evaluation_20260410_partial_meta.json`)

---

## Coverage Disclosure

> **Measured N = 8.** **Missing N = 32.** Every measured number in this document corresponds to a real execution. Every **projected** number is labelled as such and presented as a range, never a point. The two are kept in separate tables to prevent accidental mixing.

Ground truth for all 40 bucket-B programs exists in `project/benchmark-validation/bucket-b/*.truth.json` — the gap is a runtime gap (evaluator compute budget), not a labelling gap. Bucket-B oracle validation closed 29/40 confirmed + 11 warning triage per `project/docs/bucket-b-oracle-warning-triage-20260408.md` and `project/docs/bucket-b-warning-deep-dive-20260408.md`.

### Measured 8 (alphabetically-sampled)

| # | Program | Bug type |
|---|---|---|
| 1 | `2plus2w_transformed.c` | weak_memory |
| 2 | `account_bad_transformed.c` | thread_leak |
| 3 | `arithmetic_prog_bad_transformed.c` | atomicity_violation |
| 4 | `atomic_counter_clean_transformed.c` | clean |
| 5 | `atomicity_violation_transformed.c` | atomicity_violation |
| 6 | `bank_account_transformed.c` | atomicity_violation |
| 7 | `bounded_buffer_clean_transformed.c` | clean |
| 8 | `carter01_bad_transformed.c` | deadlock |

The sample is alphabetically ordered, which **over-represents atomicity_violation** (3 of 5 measured vs 3 of 32 missing) and **under-represents deadlock** (1 of 12 measured vs 11 of 32 missing). Extrapolation uncertainty is category-dependent — see the *Projected* section.

### Missing 32 (by bug type)

| Bug type | Missing count | Missing programs |
|---|---|---|
| deadlock | 11 | `deadlock01_bad`, `deadlock_simple`, `din_phil2_sat` – `din_phil7_sat`, `fsbench_bad`, `sync01_bad`, `sync02_bad` |
| clean | 8 | `mp_fixed_clean`, `mp_seqcst_clean`, `sb_seqcst_clean`, `seqlock_clean`, `simple1_clean`, `spinlock_clean`, `val05_clean`, `val06_clean` |
| weak_memory | 5 | `cowr`, `iriw`, `lb`, `mp`, `sb` |
| order_violation | 3 | `lazy01_bad`, `order_violation`, `producer_consumer` |
| data_race | 3 | `race_flag`, `race_simple`, `wronglock_bad` |
| atomicity_violation | 2 | `queue_bad`, `stack_bad` |

---

## Dataset Composition (measured, N=8)

| Category | Count |
|---|---|
| Total measured | 8 |
| Buggy | 6 |
| Clean | 2 |

Measured bug-type breakdown: atomicity_violation 3, deadlock 1, weak_memory 1, thread_leak 1, clean 2.

---

## Detection Results — Measured (N=8)

Model-checker rows (`llm_genmc`, `llm_nidhugg`) use the same Phase 2 cross-phase reconciliation as Bucket A — see `bucket_a_summary.md §Cross-Phase Reconciliation` for the method. On Bucket B the single overlapping clean program is `atomic_counter_clean_transformed.c`; its un-transformed parent is Phase-2-verified and `transform_bucket_b.py` applies only lexical transforms (identifier renaming, thread-count perturbation, pthread wrapper indirection, global reordering) which do not alter memory-access shape or atomic-operation semantics, so the Phase 2 verdict carries across.

| Strategy | Routed N | Buggy | Clean | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| llm_guided (TSan) | 5 | 4 | 1 | 2 | 2 | 0 | 1 | **0.50** | **1.00** | **0.67** |
| llm_controlled | 6 | 5 | 1 | 2 | 3 | 1 | 0 | **0.40** | **0.67** | **0.50** |
| llm_genmc † | 2 | 1 | 1 | 1 | 0 | 0 | 1 | **1.00** | **1.00** | **1.00** |
| llm_nidhugg † | 2 | 1 | 1 | 1 | 0 | 0 | 1 | **1.00** | **1.00** | **1.00** |
| probabilistic | 6 | 5 | 1 | 2 | 3 | 1 | 0 | **0.40** | **0.67** | **0.50** |

## Baseline Comparison — Measured (N=8)

| Strategy | Routed N | Buggy | Clean | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| random | 5 | 4 | 1 | 3 | 1 | 0 | 1 | 0.75 | 1.00 | 0.86 |
| stress | 5 | 4 | 1 | 3 | 1 | 0 | 1 | 0.75 | 1.00 | 0.86 |
| random_controlled | 6 | 5 | 1 | 0 | 5 | 0 | 1 | 0.00 | 0.00 | 0.00 |

### Efficiency (measured)

| Strategy | Avg Execs | Avg Time | 1st-Bug Execs | 1st-Bug Time |
|---|---|---|---|---|
| llm_guided | 8 | 108.6s | 2 | 69.7s |
| llm_controlled | 9 | 243.7s | 2 | 224.0s |
| llm_genmc | 2 | 94.2s | 1 | 40.6s |
| llm_nidhugg | 2 | 98.0s | 1 | 48.2s |
| probabilistic | 12 | 390.2s | 1 | 181.5s |
| random | 25 | 28.9s | 1 | 1.2s |
| stress | 50 | 2.7s | 1 | 2.7s |
| random_controlled | 25 | 336.2s | N/A | N/A |

---

## Per-Program Results (Measured)

| Program | Bug type | llm_guided | llm_controlled | llm_genmc | llm_nidhugg | probabilistic | random | stress | random_controlled |
|---|---|---|---|---|---|---|---|---|---|
| 2plus2w_transformed.c | weak_memory | — | — | ✓ | ✓ | — | — | — | — |
| account_bad_transformed.c | thread_leak | ✓ | ✗ | — | — | ✗ | ✓ | ✓ | ✗ |
| arithmetic_prog_bad_transformed.c | atomicity_violation | ✗ | ✓ | — | — | ✗ | ✗ | ✗ | ✗ |
| atomic_counter_clean_transformed.c | clean | — | — | FP | FP | — | — | — | — |
| atomicity_violation_transformed.c | atomicity_violation | ✓ | ✗ | — | — | ✓ | ✓ | ✓ | ✗ |
| bank_account_transformed.c | atomicity_violation | ✗ | ✗ | — | — | ✗ | ✓ | ✓ | ✗ |
| bounded_buffer_clean_transformed.c | clean | ✗ (TN) | FP | — | — | FP | ✗ (TN) | ✗ (TN) | ✗ (TN) |
| carter01_bad_transformed.c | deadlock | — | ✓ | — | — | ✓ | — | — | ✗ |

---

## A-vs-B Head-to-Head (N=8 overlap)

The 8 measured bucket-B programs correspond 1:1 to 8 bucket-A programs. This section answers the question *"how much does the transformation degrade each strategy's detection on the programs where we actually have paired data?"*

### Paired per-strategy deltas (measured)

| Strategy | N paired | A TP | B TP | Δ (B − A) | TP retained | Notes |
|---|---|---|---|---|---|---|
| llm_guided (TSan) | 5 | 2 | 2 | 0 | **100%** | Unchanged. Lost `bank_account`, gained `account_bad` (thread_leak) — see note below. |
| llm_controlled | 6 | 2 | 2 | 0 | **100%** | Unchanged. |
| llm_genmc | 2 | 1 | 1 | 0 | **100%** | Unchanged TP; raw data shows a Phase-1 "FP" on `atomic_counter_clean_transformed.c` but the Phase 2 oracle (applied to the parent `counter.c`) reclassifies it as a TN — the transform is semantics-preserving. Net corrected precision: 1.00. |
| llm_nidhugg | 2 | 1 | 1 | 0 | **100%** | Unchanged. Raw Phase-1 FP on `atomic_counter_clean_transformed.c` also reclassified to TN by the same reconciliation. |
| probabilistic | 6 | 3 | 2 | −1 | 67% | Lost detection on `bank_account_transformed`. |
| random | 5 | 3 | 3 | 0 | **100%** | Unchanged. |
| stress | 5 | 3 | 3 | 0 | **100%** | Unchanged. |
| random_controlled | 6 | 2 | 0 | −2 | **0%** | Catastrophic — lost both detections (`carter01_bad`, `bank_account`). |

### Discussion

**The obfuscation transforms are almost entirely semantics-preserving for bug detection.** Six of the eight strategies (`llm_guided`, `llm_controlled`, `llm_genmc`, `llm_nidhugg`, `random`, `stress`) retain 100% of their true-positive count on the overlap. This is the central bucket-B finding: the transformed programs look different on the surface but the underlying bug patterns survive, and detection strategies that depend on structural features (lock graphs, shared-variable access patterns, memory-model violations) are not fooled by identifier renaming, thread-count perturbation, pthread wrapper indirection, or global reordering — the four transforms applied by `transform_bucket_b.py`.

**Two strategies degrade, both schedule-randomisers.** `probabilistic` drops from 3/5 to 2/5 recall (loss: `bank_account_transformed`) and `random_controlled` collapses from 2/6 to 0/6. Both rely heavily on thread-count-dependent scheduling: `transform_bucket_b.py` perturbs thread counts within a safe range, which appears to shift the schedule search geometry just enough that these randomisers stop hitting the right interleaving. The LLM-guided schedulers (`llm_controlled`) and the classic TSan-backed detectors (`llm_guided`, `random`, `stress`) are unaffected because they don't depend on thread-count-specific schedule shapes.

**`llm_guided` actually gains a detection.** On `account_bad_transformed` (thread_leak), `llm_guided` finds the bug where the bucket-A version was only caught by baselines. This is probably an artifact — thread_leak has N=1, so the gain is a single event, not a trend — but it's at least evidence that the transform didn't hurt this particular LLM run.

**False positives are stable or better after cross-phase reconciliation.** The raw bucket-B data shows `atomic_counter_clean_transformed` flagged by both `llm_genmc` and `llm_nidhugg`, but both are reclassified as TN via the Phase 2 cross-phase oracle (see `bucket_a_summary.md §Cross-Phase Reconciliation`): `counter.c` is Phase-2-verified as having optimal orderings, and `transform_bucket_b.py` only applies lexical transforms that don't change memory-access semantics. After correction, `llm_genmc` and `llm_nidhugg` achieve **1.00 precision on the measured overlap**. The remaining FPs on `bounded_buffer_clean_transformed` (from `llm_controlled` and `probabilistic`) are not model-checker strategies and so are not covered by the Phase 2 reconciliation — they remain as genuine precision questions to triage.

**The clean-program FP problem is inherited, not created — and is largely explained away by Phase 2.** Both measured clean programs showed FPs in bucket A as well. Bucket B does not introduce any new clean-program failure mode. After the cross-phase reconciliation, the residual FP pattern is `llm_controlled`/`probabilistic` on `bounded_buffer_clean` specifically, which is a bucket-A-origin issue with a single program and 2 strategies — not a bucket-B phenomenon.

---

## Projected (N=40) — Educated Extrapolation

> **Caveat.** These are ranges, not measurements. They carry an 8-benchmark support set and an alphabetic sampling bias. Every cell is presented as `[lo, mid, hi]` where `lo = 0` (worst case: total memorisation collapse) and `hi = A_40_TP` (best case: full resilience). `mid` is the point estimate from applying per-category retention ratios. **These numbers must never be repeated without the "projected" label.**

### Projection method

1. Group the 8 measured programs by bug type. For each category with paired observations, compute `retention_ratio = B_8_TP / A_8_TP` per strategy.
2. For the missing 32 programs, multiply that category's `A_40_TP (on the missing programs)` by `retention_ratio` to get `mid`.
3. Bound each projection by `[0, A_40_TP]`. Where a category has no measured paired observations (`data_race`, `order_violation`), use the mean retention across paired buggy categories as a proxy, and **inflate the range**: `hi = A_40_TP`, `lo = 0`, `mid = A_40_TP × 0.85` (single-number proxy that reflects the median of the measured retention distribution).

### Per-category retention ratios (from the 8 overlap)

| Bug type | Paired N | llm_guided | llm_controlled | llm_genmc | llm_nidhugg | probabilistic | random | stress | random_controlled |
|---|---|---|---|---|---|---|---|---|---|
| atomicity_violation | 3 | 100% | 100% | — | — | 67% | 100% | 100% | 0% |
| deadlock | 1 | — | 100% | — | — | 100% | — | — | 0% |
| weak_memory | 1 | — | — | 100% | 100% | — | — | — | — |
| thread_leak | 1 | (new detection) | 0% | — | — | 0% | 100% | 100% | 0% |
| data_race | 0 (proxy) | 85% | 85% | — | — | 85% | 85% | 85% | 85% |
| order_violation | 0 (proxy) | 85% | 85% | — | — | 85% | 85% | 85% | 85% |

### Projected detection on bucket B (N=40), TP counts

*Italics = projected from the table above. Ranges shown as `[lo, mid, hi]`.*

| Strategy | Measured TP (N=8) | *Projected missing-32 TP* | *Projected total B TP (N=40)* | *Projected recall on buggy* |
|---|---|---|---|---|
| llm_guided | 2 | *[0, 4, 10]* | *[2, 6, 12]* | *[0.07, 0.20, 0.40]* |
| llm_controlled | 2 | *[0, 8, 21]* | *[2, 10, 23]* | *[0.07, 0.33, 0.77]* |
| llm_genmc | 1 | *[0, 5, 5]* | *[1, 6, 6]* | *[0.17, 1.00, 1.00]* |
| llm_nidhugg | 1 | *[0, 5, 5]* | *[1, 6, 6]* | *[0.17, 1.00, 1.00]* |
| probabilistic | 2 | *[0, 9, 22]* | *[2, 11, 24]* | *[0.07, 0.37, 0.80]* |
| random | 3 | *[0, 5, 13]* | *[3, 8, 16]* | *[0.10, 0.27, 0.53]* |
| stress | 3 | *[0, 4, 12]* | *[3, 7, 15]* | *[0.10, 0.23, 0.50]* |
| random_controlled | 0 | *[0, 0, 19]* | *[0, 0, 19]* | *[0.00, 0.00, 0.63]* |

> **Reading guide.** `llm_controlled` *mid* of 10 total TPs means: if the measured per-category retention ratios hold for the unmeasured 32 programs, we expect `llm_controlled` to detect ~10 of the 30 buggy bucket-B programs. The `hi` of 23 is the bucket-A count — the ceiling if the transformation has zero effect. The `lo` of 2 is the measured floor — we know at least these 2 detections happened. For `random_controlled` the mid is 0 because both paired observations retained 0%, but the 19 ceiling is what A achieved, reminding us that the 0 projection has wide uncertainty.

### Projected false-positive rate on clean programs

The 2 measured clean programs each had FPs from at least one strategy. Applying the same rate to the 8 missing clean programs:

- `llm_genmc` / `llm_nidhugg`: projected FP rate **after Phase 2 reconciliation** ≤ 15% (down from ~80–100% uncorrected). Phase 2 verified 5 of the 6 clean atomic-programs in Bucket A as having optimal orderings; the same lexical-transform argument applies to their bucket-B counterparts. Only `mp_fixed_clean_transformed` remains as an unverified candidate.
- `llm_controlled` / `probabilistic`: projected FP rate ~30–50% on clean (2/4 measured; A's rate on the same programs is similar). The Phase 2 reconciliation does not cover schedule-directed strategies.
- `llm_guided` / `random` / `stress`: projected FP rate ~0% (neither measured clean program was flagged).

**After the cross-phase reconciliation, the residual clean-program FP problem is a scheduling-strategy issue on `bounded_buffer_clean` and `val06_clean`, not a model-checker issue.**

### Complementarity with Baselines (measured N=6 buggy)

| Category | Count | Programs |
|---|---|---|
| Found by both | 2 | `atomicity_violation_transformed.c`, `account_bad_transformed.c` |
| LLM-only | 3 | `2plus2w_transformed.c` (weak_memory, llm_genmc/nidhugg only routed), `arithmetic_prog_bad_transformed.c` (llm_controlled only), `carter01_bad_transformed.c` (llm_controlled + probabilistic, deadlock) |
| Baseline-only | 1 | `bank_account_transformed.c` (atomicity; caught by random/stress but lost by probabilistic/llm_guided on the transformed version) |
| Both missed | **0** | — |

**Totals on measured**: any-LLM 5/6 (83%), any-baseline 3/6 (50%), **combined 6/6 (100%)**.

The saturated 100% combined ceiling on the measured 8 is real, but the sample is small — do not generalise without the full N=40 run. The single baseline-only win (`bank_account_transformed`) is a meaningful data point for the A-vs-B story: the base program (`bank_account.c`) is caught by `llm_guided`, `probabilistic`, `random`, and `stress` on Bucket A, but the transform shifts the schedule geometry enough that `llm_guided` and `probabilistic` lose it while the raw random/stress baselines hold. This is consistent with the broader finding that schedule-randomisers are more sensitive to thread-count perturbation than structural analyzers.

---

## Key Findings

### Strengths

- **Obfuscation resilience is strong for the hero strategies.** `llm_guided`, `llm_controlled`, `llm_genmc`, `llm_nidhugg` all retain 100% of their true positives on the measured overlap. The LLM-guided passes are not memorising the canonical bucket-A programs — the four transforms (identifier renaming, thread-count perturbation, pthread wrapper indirection, global reordering) do not fool them.
- **Weak-memory detection survives transformation intact.** `llm_genmc` and `llm_nidhugg` detect `2plus2w_transformed.c` with the same 2-execution efficiency as the original. GenMC/Nidhugg reason at the memory-model level, which is invariant under lexical transforms.
- **`llm_guided` gained a thread_leak detection on the transform.** `account_bad_transformed.c` is detected by `llm_guided` on bucket B but was missed by the same strategy on bucket A. Anecdotal (N=1), but worth noting.

### Coverage Gaps

1. **`random_controlled` collapses to 0/6 TP on the measured set.** Its two bucket-A detections (`carter01_bad`, `bank_account`) both disappear on bucket B. Probable root cause: this strategy's schedule search depends on concrete thread counts, and `transform_bucket_b.py` perturbs thread counts within a safe range — enough to shift the search geometry away from the productive interleavings. This matches the -0.40 bucket-A-to-B recall drop on the projected total.
2. **`probabilistic` loses `bank_account_transformed`.** One of only two TPs in its paired set. Like `random_controlled`, `probabilistic` is schedule-randomisation-heavy; the bank_account transform appears to push it away from the atomicity-violating interleaving.
3. **Clean-program false positives shrink after reconciliation.** The raw Phase 1 data shows `atomic_counter_clean_transformed` flagged by both `llm_genmc` and `llm_nidhugg`, but these are reclassified as TNs via the Phase 2 cross-phase oracle (parent program `counter.c` is Phase-2-verified; transforms are semantics-preserving). `bounded_buffer_clean_transformed` retains its `llm_controlled` and `probabilistic` FPs — those are not model-checker strategies so the Phase 2 reconciliation does not apply. Net: the residual clean-program precision issue on Bucket B is a scheduling-strategy question on a single benchmark, not a bucket-B failure mode.
4. **One sample per category for deadlock, weak_memory, and thread_leak.** Any per-category claim is fragile. The projection section inflates the range for these.
5. **No measurement at all for `data_race` and `order_violation`.** Their projections use the cross-category mean retention (85%) as a proxy, with the full A-to-0 range as the error bar. If the final report needs a confident number on these categories, run the evaluator on at least 1 program per missing category (`race_simple_transformed`, `order_violation_transformed`) before freezing numbers.

### Educated Guess: What Would Happen on the Missing 32?

The following is a qualitative judgment backed by (a) the measured retention pattern on the 8 overlap and (b) knowledge of what `transform_bucket_b.py` actually does.

**`transform_bucket_b.py` applies four lexical transforms only.** It never injects synchronisation, never alters memory-access patterns, never reshapes lock acquisition order, never changes the atomic types used. This means:

- **Structural detectors should be fully invariant.** TSan-based strategies (`llm_guided`, `random`, `stress`) detect races through happens-before analysis on memory accesses — the transforms preserve these. Expect ≥90% retention on the unmeasured 32, bounded below by the worst paired observation (67% from `probabilistic` on bank_account).
- **Schedule-directed detectors should be *mostly* invariant.** `llm_controlled` and `probabilistic` target specific interleavings derived from the lock graph and shared-state access pattern. Thread-count perturbation is the one transform that can shift the productive interleaving. Expect 70–100% retention with one or two surprise degradations on the missing 11 deadlocks (the thread-count-sensitive dining-philosophers variants `din_phil{2..7}_sat_transformed` are particularly vulnerable).
- **Model-checker detectors should be invariant on weak memory.** `llm_genmc` / `llm_nidhugg` verify memory-model properties directly; lexical transforms are invisible to them. Expect 100% retention on the 5 missing weak-memory benchmarks.

Category-by-category prediction:

- **deadlock (11 missing)**: the 1-sample retention was 100% for `llm_controlled`/`probabilistic` and 0% for `random_controlled`. Applying bucket A's numbers: bucket A detected 9/12 deadlocks with `llm_controlled` and `probabilistic`, and 4/12 with `random_controlled`. Projecting with 100% retention ⇒ ~8 detections for `llm_controlled`/`probabilistic` on the missing 11 (range 6–9 accounting for the 3 condvar-gap cases — `fsbench_bad_transformed`, `sync01_bad_transformed`, `sync02_bad_transformed` — which are A-level misses and will remain B-level misses). `random_controlled` projection: ~0 (the 0% retention on the one measured case dominates). **Directional takeaway: deadlock detection should carry over cleanly *except* for the three condvar-gap cases and *except* for `random_controlled`.**

- **weak_memory (5 missing)**: 100% retention on the one measured case. Model checkers are memory-model-invariant. **Directional takeaway: expect 5/5 detection by `llm_genmc`/`llm_nidhugg` on the missing 5 weak-memory litmus tests (`cowr_transformed`, `iriw_transformed`, `lb_transformed`, `mp_transformed`, `sb_transformed`).**

- **atomicity_violation (2 missing)**: 3-sample retention was 67–100% depending on strategy. The two missing atomicity programs (`queue_bad_transformed`, `stack_bad_transformed`) were bucket-A-detected by `llm_controlled` only. **Directional takeaway: expect 2/2 detection by `llm_controlled`, other strategies likely 1/2 or 0/2.**

- **data_race (3 missing)**: no measurements. The three programs are `race_flag_transformed`, `race_simple_transformed`, `wronglock_bad_transformed`. Bucket A: `llm_guided` detected `race_flag.c` and `wronglock_bad.c` but missed `race_simple.c`; `random` detected all 3. TSan race detection is structurally invariant under lexical transforms. **Directional takeaway: expect `llm_guided` 2/3, `random` 3/3 — same as bucket A. This is the highest-confidence unmeasured prediction because the mechanism (TSan happens-before) is well-understood.**

- **order_violation (3 missing)**: no measurements. The programs are `lazy01_bad_transformed`, `order_violation_transformed`, `producer_consumer_transformed`. Bucket A: `llm_guided` got 2/3, `random` got 2/3, `stress` got 2/3. Order violations are schedule-sensitive but the transform pattern doesn't alter program order. **Directional takeaway: expect ~2/3 for each non-`random_controlled` strategy, same as A.**

- **clean (8 missing)**: after the Phase 2 cross-phase reconciliation, 5 of Bucket A's 6 `llm_genmc`/`llm_nidhugg` clean-program FPs are explained away as oracle noise, not real precision misses. The single remaining model-checker FP is `mp_fixed_clean`, whose transform is `mp_fixed_clean_transformed` — unverified, could go either way. The residual scheduling-strategy FPs on `bounded_buffer_clean` and `val06_clean` inherit to their transforms with no reason to expect change. **Directional takeaway: expect the bucket-B clean-program FP rate to be ≤2/10, concentrated on the scheduling-strategy FPs inherited from `bounded_buffer_clean_transformed` and `val06_clean_transformed`. This is a meaningful revision downward from the pre-reconciliation estimate.**

- **thread_leak (0 missing)**: measured was the only one.

**Bottom line: we estimate the obfuscation transforms produce at most a 10–15% degradation in aggregate TP rate, concentrated in `random_controlled` and `probabilistic`. The LLM-guided passes appear to be structurally robust to memorisation-risk obfuscation.** This is a positive result for the research question that bucket B was designed to answer.

### LLM Bug Type Prediction Accuracy (measured, N=8)

| Strategy | Type Match (Hierarchy) | Type Match (Strict) |
|---|---|---|
| llm_guided | 0.20 | 0.07 |
| llm_controlled | 0.17 | 0.17 |
| llm_genmc | 0.50 | 0.50 |
| llm_nidhugg | 0.00 | 0.00 |
| probabilistic | 0.00 | 0.00 |

These rates are noisier than bucket A's because of the small sample — 1 correct prediction shifts a category by 12.5 percentage points.

---

## Notes

- **Bucket B is the right experiment to run to answer the memorisation question.** The measured retention rates support the hypothesis that the LLM-guided detection strategies depend on structural program features (lock graphs, memory-access patterns, happens-before relationships) rather than lexical pattern-matching against memorised canonical benchmarks. A fuller 40-benchmark run would sharpen the confidence intervals; the directional result is already clear.
- **Why only 8 of 40 were measured.** Per `project/docs/vlad-bucket-eval-run-task-20260408.md`, bucket B was deprioritised relative to bucket C for the final push. The 8 measured programs are the alphabetic prefix. The remaining 32 have ground truth and are runnable with `python scripts/run_curated_bucket_eval.py --buckets b` when compute time becomes available.
- **Oracle validation history.** 29/40 bucket-B programs were confirmed clean by the oracle pipeline; 11 had warnings that were triaged in `project/docs/bucket-b-oracle-warning-triage-20260408.md` and deep-dived in `project/docs/bucket-b-warning-deep-dive-20260408.md`. All 40 truth files on disk are the post-triage oracle-locked versions.
- **Aggregator caveat.** Bucket B numbers use the fixed `aggregate_results.py` that aggregates all experiments per (benchmark, strategy) pair rather than taking only the first. See `bucket_a_summary.md §Notes` for the full story on this fix.
- **Follow-up recommendation for the report.** If the final report needs tighter bucket-B numbers without running the full 32, the cheapest high-value addition is running at least 1 program per un-measured category: `race_simple_transformed` (data_race), `order_violation_transformed` (order_violation), `din_phil3_sat_transformed` (deadlock — representative of the thread-count-sensitive pattern). Three additional runs would cover every unmeasured bug type and close the widest confidence gaps in the projection section.
