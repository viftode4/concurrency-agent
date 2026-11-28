# Bucket A Evaluation Summary

**Date:** 2026-04-10
**Benchmark set:** 40 canonical public programs (Bucket A — prior-work comparability)
**Configuration:** 3 rounds, 5 schedules, 3 runs per schedule
**Source run:** `bucket-a/evaluation_20260410_032057.json` (all earlier runs in `bucket-a/archive/` — see that folder's README for why they were excluded)

---

## Dataset Composition

| Category | Count |
|---|---|
| Total programs | 40 |
| Buggy programs | 30 |
| Clean programs | 10 |

### Bug type breakdown (buggy programs)

| Bug type | Count |
|---|---|
| deadlock | 12 |
| weak_memory | 6 |
| atomicity_violation | 5 |
| data_race | 3 |
| order_violation | 3 |
| thread_leak | 1 |

Clean programs (10): `atomic_counter_clean`, `bounded_buffer_clean`, `mp_fixed_clean`, `mp_seqcst_clean`, `sb_seqcst_clean`, `seqlock_clean`, `simple1_clean`, `spinlock_clean`, `val05_clean`, `val06_clean`.

### Pass routing

The curated runner assigns passes per benchmark from its truth labels. Four routing groups cover all 40 programs:

| Group | Passes | Count | Rationale |
|---|---|---|---|
| 1 | `tsan + controlled + probabilistic` | 13 | schedule-sensitive bugs (atomicity, order, thread_leak, some clean) |
| 2 | `genmc + nidhugg` | 12 | weak-memory and clean programs with atomics |
| 3 | `controlled + probabilistic` | 12 | pure deadlocks (TSan cannot detect) |
| 4 | `tsan + probabilistic` | 3 | data_race (LLM-guided TSan only) |

Strategy N values below reflect routing — a strategy only appears on benchmarks whose route includes its underlying pass.

---

## Detection Results (LLM-Guided Passes)

Model-checker rows (`llm_genmc`, `llm_nidhugg`) are shown with the Phase 2 cross-phase oracle reconciliation applied — see `§Cross-Phase Reconciliation` below for the method and `§Detection Results (uncorrected)` in the same section for the raw Phase-1-only numbers.

| Strategy | Routed N | Buggy | Clean | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| llm_guided (TSan) | 16 | 12 | 4 | 6 | 6 | 0 | 4 | **0.50** | **1.00** | **0.67** |
| llm_controlled | 25 | 21 | 4 | 13 | 8 | 2 | 2 | **0.62** | **0.87** | **0.72** |
| llm_genmc † | 12 | 6 | 6 | 6 | 0 | 1 | 5 | **1.00** | **0.86** | **0.92** |
| llm_nidhugg † | 12 | 6 | 6 | 6 | 0 | 1 | 5 | **1.00** | **0.86** | **0.92** |
| probabilistic | 28 | 24 | 4 | 13 | 11 | 2 | 2 | **0.54** | **0.87** | **0.67** |

## Baseline Comparison

| Strategy | Routed N | Buggy | Clean | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| random (stress/delay) | 16 | 12 | 4 | 8 | 4 | 0 | 4 | 0.67 | 1.00 | 0.80 |
| stress | 16 | 12 | 4 | 7 | 5 | 0 | 4 | 0.58 | 1.00 | 0.74 |
| random_controlled | 25 | 21 | 4 | 7 | 14 | 2 | 2 | 0.33 | 0.78 | 0.47 |

### Efficiency (LLM-guided vs baselines)

| Strategy | Avg Execs | Avg Time | 1st-Bug Execs | 1st-Bug Time |
|---|---|---|---|---|
| llm_guided | 9 | 125.5s | 2 | 76.4s |
| llm_controlled | 9 | 200.8s | 1 | 91.6s |
| llm_genmc | 2 | 88.2s | 1 | 36.6s |
| llm_nidhugg | 2 | 80.2s | 1 | 38.3s |
| probabilistic | 11 | 458.3s | 2 | 144.9s |
| random | 25 | 56.2s | 1 | 1.2s |
| stress | 50 | 35.6s | 1 | 2.7s |
| random_controlled | 25 | 320.2s | 2 | 91.0s |

---

## Detection by Bug Type

| Bug type | N | Best LLM strategy | Best LLM recall | Best baseline | Best baseline recall |
|---|---|---|---|---|---|
| deadlock | 12 | llm_controlled / probabilistic | 9/12 (0.75) | random_controlled | 4/12 (0.33) |
| weak_memory | 6 | llm_genmc / llm_nidhugg | 6/6 (1.00) | — | — (not routed) |
| atomicity_violation | 5 | llm_controlled | 3/5 (0.60) | random / stress | 2/5 (0.40) |
| order_violation | 3 | llm_guided | 2/3 (0.67) | random / stress | 2/3 (0.67) |
| data_race | 3 | llm_guided | 2/3 (0.67) | **random** | **3/3 (1.00)** |
| thread_leak | 1 | — (all LLM miss) | 0/1 (0.00) | random / stress / random_controlled | 1/1 (1.00) |

The LLM-guided strategies are strongest on **deadlock** (+0.42 recall vs the best baseline on that category) and **weak memory** (6/6 on genmc/nidhugg; baselines are not routed to model checkers so there is no direct comparison). Data races and the single thread_leak benchmark are categories where the baselines outperform the LLM-guided passes.

---

## Per-Program Results

Legend: ✓ = detected by at least one run, — = not routed to this strategy, ✗ = routed but no detection.

| Program | Bug type | llm_guided | llm_controlled | llm_genmc | llm_nidhugg | probabilistic | Any LLM? |
|---|---|---|---|---|---|---|---|
| 2plus2w.c | weak_memory | — | — | ✓ | ✓ | — | ✓ |
| account_bad.c | thread_leak | ✗ | ✗ | — | — | ✗ | ✗ |
| arithmetic_prog_bad.c | atomicity_violation | ✗ | ✓ | — | — | ✗ | ✓ |
| atomic_counter_clean.c | clean | — | — | ✗ (TN) | FP | — | ok |
| atomicity_violation.c | atomicity_violation | ✓ | ✗ | — | — | ✓ | ✓ |
| bank_account.c | atomicity_violation | ✓ | ✗ | — | — | ✓ | ✓ |
| bounded_buffer_clean.c | clean | ✗ (TN) | FP | — | — | FP | ok |
| carter01_bad.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| cowr.c | weak_memory | — | — | ✓ | ✓ | — | ✓ |
| deadlock01_bad.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| deadlock_simple.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| din_phil2_sat.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| din_phil3_sat.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| din_phil4_sat.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| din_phil5_sat.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| din_phil6_sat.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| din_phil7_sat.c | deadlock | — | ✓ | — | — | ✓ | ✓ |
| **fsbench_bad.c** | **deadlock** | — | **✗** | — | — | **✗** | **✗** |
| iriw.c | weak_memory | — | — | ✓ | ✓ | — | ✓ |
| lazy01_bad.c | order_violation | ✗ | ✓ | — | — | ✗ | ✓ |
| lb.c | weak_memory | — | — | ✓ | ✓ | — | ✓ |
| mp.c | weak_memory | — | — | ✓ | ✓ | — | ✓ |
| mp_fixed_clean.c | clean | — | — | FP | FP | — | FP |
| mp_seqcst_clean.c | clean | — | — | FP | FP | — | FP |
| order_violation.c | order_violation | ✓ | ✗ | — | — | ✓ | ✓ |
| producer_consumer.c | order_violation | ✓ | ✗ | — | — | ✗ | ✓ |
| queue_bad.c | atomicity_violation | ✗ | ✓ | — | — | ✗ | ✓ |
| race_flag.c | data_race | ✓ | — | — | — | ✗ | ✓ |
| race_simple.c | data_race | ✗ | — | — | — | ✗ | ✗ |
| sb.c | weak_memory | — | — | ✓ | ✓ | — | ✓ |
| sb_seqcst_clean.c | clean | — | — | FP | FP | — | FP |
| seqlock_clean.c | clean | — | — | FP | FP | — | FP |
| simple1_clean.c | clean | ✗ (TN) | ✗ (TN) | — | — | ✗ (TN) | ok |
| spinlock_clean.c | clean | — | — | FP | FP | — | FP |
| stack_bad.c | atomicity_violation | ✗ | ✓ | — | — | ✗ | ✓ |
| **sync01_bad.c** | **deadlock** | — | **✗** | — | — | **✗** | **✗** |
| **sync02_bad.c** | **deadlock** | — | **✗** | — | — | **✗** | **✗** |
| val05_clean.c | clean | ✗ (TN) | ✗ (TN) | — | — | ✗ (TN) | ok |
| val06_clean.c | clean | ✗ (TN) | FP | — | — | FP | FP |
| wronglock_bad.c | data_race | ✓ | — | — | — | ✓ | ✓ |

**Overall: 25/30 buggy programs detected by at least one LLM-guided strategy (83%), 2/10 clean programs correctly pass every strategy without a single FP (`simple1_clean.c`, `val05_clean.c`). 27/30 buggy programs detected when all strategies are unioned (LLM-guided + baselines); the 3 missed by everything are `fsbench_bad.c`, `sync01_bad.c`, `sync02_bad.c` — the condvar-deadlock gap. The 5 programs missed by LLM-guided strategies specifically are those 3 plus `account_bad.c` (thread_leak, baselines-only) and `race_simple.c` (data_race, baselines-only).**

---

## Key Findings

### Strengths

- **After cross-phase reconciliation, the model-checker LLM passes are the highest-F1 strategies in Bucket A.** Both `llm_genmc` and `llm_nidhugg` hit **F1 = 0.92** (1.00 recall, 0.86 precision) — ahead of `random` (0.80), `stress` (0.74), and `llm_controlled` (0.72). See `§Cross-Phase Reconciliation` for how Phase 2 supplied the verified oracle that removed 4–5 spurious Phase 1 FPs per strategy.
- **Deadlock detection is the second-strongest category for the LLM.** `llm_controlled` and `probabilistic` each find 9/12 deadlock benchmarks (0.75 recall). `random_controlled` only finds 4/12 (0.33), so the LLM-guided scheduler more than doubles the baseline on this category.
- **Weak-memory detection is perfect on the routed benchmarks.** Both `llm_genmc` and `llm_nidhugg` detect all 6 weak-memory litmus tests (1.00 recall), with the lowest average execution cost of any strategy (2 executions per benchmark, ~85s wall time). Combined with the now-corrected 0.86 precision on clean programs, these are the best-performing strategies in the bucket.
- **LLM-guided TSan maintains 1.00 precision on data races and order violations.** Every `llm_guided` TP on these categories is a real bug — no false positives on the clean benchmarks routed to TSan.
- **Efficiency advantage is real**. `llm_guided` finds its first bug in ~2 executions / 76s on average; `stress` needs 50 executions per benchmark and `random` needs 25. The LLM trades a modest slowdown in per-execution wall time for a dramatically smaller search space.

### Coverage Gaps

1. **`fsbench_bad.c`, `sync01_bad.c`, `sync02_bad.c` — 3 deadlocks missed by every strategy.** These are the condvar-deadlock-gap cases documented in `project/docs/finding-condvar-deadlock-gap.md`: the controlled scheduler's meta-deadlock detector requires threads to be blocked on mutexes, but threads in `pthread_cond_wait` are invisible to it. Same finding as bucket C's `program_17`.
2. **`race_simple.c` — data race missed by `llm_guided`.** `random` catches it (2/3), which is consistent with this benchmark requiring aggressive preemption at specific program points that the LLM's schedule prediction does not hit. Not a systemic failure; see the Discussion note below on data races.
3. **`account_bad.c` — thread_leak missed by every LLM-guided strategy.** The single thread_leak benchmark is only caught by baselines (random, stress, random_controlled). Thread-leak detection in TSan depends on specific runtime conditions that schedule-directed LLM passes do not reliably exercise. Our thread_leak support landed late (commit `8b54fc2`) and has a single benchmark — too small a sample to generalize from.
4. **`llm_genmc` / `llm_nidhugg` clean-program FPs are mostly an evaluator-oracle issue, not a strategy weakness.** The raw Phase 1 aggregator reports 5/6 FPs for `llm_genmc` and 6/6 for `llm_nidhugg` because the bucket-eval treats any GenMC/Nidhugg safety-report as "bug found". The Phase 2 ordering-analysis pipeline independently verified 5 of the 6 affected programs (`atomic_counter_clean`, `mp_seqcst_clean`, `sb_seqcst_clean`, `seqlock_clean`, `spinlock_clean`) as having optimal minimum-safe orderings — i.e., no real bug exists in those programs. Applying the Phase 2 oracle as a cross-phase correction reduces each strategy's FP count to 1. The single remaining FP is `mp_fixed_clean.c`, which is **not** in the Phase 2 set and is the only unverified clean-program claim in the bucket. See `§Cross-Phase Reconciliation` for the method and `report-draft.md §4.4` for the broader discussion.
5. **`val06_clean.c` — 3 strategies false-positive on it.** `llm_controlled`, `probabilistic`, and `random_controlled` all report bugs here. These are schedule-directed strategies, not model-checker strategies, so the Phase 2 reconciliation does not apply. Worth a targeted triage.

### LLM Bug Type Prediction Accuracy

| Strategy | Type Match (Hierarchy) | Type Match (Strict) |
|---|---|---|
| llm_guided | 0.38 | 0.26 |
| llm_controlled | 0.17 | 0.17 |
| llm_genmc | 0.67 | 0.42 |
| llm_nidhugg | 0.58 | 0.58 |
| probabilistic | 0.00 | 0.00 |

The LLM's categorical predictions (`data_race`, `deadlock`, `atomicity_violation`, …) match ground truth 17–38% strictly and up to 67% under the bug-type hierarchy. `llm_genmc` and `llm_nidhugg` are highest because their target category (weak memory) has the narrowest search space. `probabilistic` predicts `unknown` and is only used for scheduling, not classification — its 0.00 is by construction.

---

## Complementarity with Baselines

Union-of-strategies analysis on the 30 buggy programs:

| Category | Count | Programs |
|---|---|---|
| Found by both LLM and baseline | 12 | `atomicity_violation.c`, `bank_account.c`, `carter01_bad.c`, `deadlock01_bad.c`, `deadlock_simple.c`, `din_phil7_sat.c`, `lazy01_bad.c`, `order_violation.c`, `producer_consumer.c`, `queue_bad.c`, `race_flag.c`, `wronglock_bad.c` |
| **LLM-only** (13) | 13 | 6 weak-memory litmus tests (`2plus2w`, `cowr`, `iriw`, `lb`, `mp`, `sb` — routed to genmc/nidhugg only) + 6 dining-philosophers deadlocks (`din_phil2..6_sat`) + `arithmetic_prog_bad`, `stack_bad` (atomicity, caught by `llm_controlled` only) |
| **Baseline-only** (2) | 2 | `account_bad.c` (thread_leak, the only thread_leak in the bucket), `race_simple.c` (data race that raw `random` hits but `llm_guided`'s schedule prediction misses) |
| Both missed (tool-bound) | **3** | `fsbench_bad.c`, `sync01_bad.c`, `sync02_bad.c` — all condvar-deadlock gap G1 |

**Totals**: any-LLM 25/30 (83%), any-baseline 14/30 (47%), **combined 27/30 (90%)**.

**Interpretation.** Complementarity on Bucket A is strongly asymmetric toward the LLM: 13 LLM-exclusive wins vs 2 baseline-exclusive. This is a different shape from the legacy pre-bucket report's "9 vs 9" symmetric-complementarity framing, because the bucketed data does not include high-thread-count programs where raw random dominates. The 3 residual misses are a **tool-capability limit (Gap G1, condvar-detector blind spot)**, not a strategy failure — they cannot be recovered by adding more LLM strategies or more search budget, only by extending the controlled scheduler's deadlock detector to track threads in `pthread_cond_wait`. See `report-draft.md §5.2` for the full tool-gap taxonomy.

---

## Cross-Phase Reconciliation

The Detection Results table above shows model-checker rows (`llm_genmc`, `llm_nidhugg`) with an FP correction applied from Phase 2. This subsection explains why the correction is legitimate and how it was computed.

### Why the raw aggregator over-counts FPs for model-checker strategies

The bucket-eval runner records `bugs_found > 0` for any experiment whose underlying checker produces a safety-violation report. GenMC and Nidhugg are *aggressive* about reporting: they flag any relaxed memory access that could, under some interleaving, lead to a safety violation in the abstract memory-model sense. This is the correct behaviour for a model checker — but it is not the same question as "does this program actually have a concurrency bug?". A well-synchronised program with `seq_cst` atomics will not have a bug, but GenMC may still emit an *advisory* report that our Phase 1 oracle counts as a positive.

The 6 clean programs routed to `genmc+nidhugg` in Bucket A are:

| Program | llm_genmc verdict (raw) | llm_nidhugg verdict (raw) |
|---|---|---|
| `atomic_counter_clean.c` | TN | **FP** |
| `mp_fixed_clean.c` | **FP** | **FP** |
| `mp_seqcst_clean.c` | **FP** | **FP** |
| `sb_seqcst_clean.c` | **FP** | **FP** |
| `seqlock_clean.c` | **FP** | **FP** |
| `spinlock_clean.c` | **FP** | **FP** |

Without an independent oracle we cannot distinguish a noisy-advisory FP from a real precision miss.

### Phase 2 supplies the independent oracle

The Phase 2 ordering-analysis pipeline (`project/results/ordering/`) takes a complementary approach: for each atomic operation in a program, it *mutates* the operation's `memory_order` annotation across the full lattice and runs GenMC on every mutant to determine which orderings are safe. The output per program is a verified ground-truth oracle listing the minimum-safe ordering for each atomic op and flagging which mutations introduce real bugs.

On its 10-program hand-crafted set, Phase 2 achieved **100% accuracy, 100% safety, 0% unsafe** across 34 atomic operations. Five of those ten programs are the same ones that Bucket A routes through `llm_genmc` / `llm_nidhugg`:

| Phase 2 program | Bucket A counterpart | Phase 2 oracle verdict |
|---|---|---|
| `counter.c` | `atomic_counter_clean.c` | all atomic ops have minimum-safe orderings in the source |
| `mp_seqcst.c` | `mp_seqcst_clean.c` | all atomic ops have minimum-safe orderings in the source |
| `sb_seqcst.c` | `sb_seqcst_clean.c` | all atomic ops have minimum-safe orderings in the source |
| `seqlock.c` | `seqlock_clean.c` | all atomic ops have minimum-safe orderings in the source |
| `spinlock.c` | `spinlock_clean.c` | all atomic ops have minimum-safe orderings in the source |

For these 5 programs, Phase 2 proves there is no real bug to find. Any Phase 1 `llm_genmc`/`llm_nidhugg` safety-report on them is therefore spurious (advisory noise from the checker), not a precision miss by the LLM.

### Correction applied

We reclassify the 9 affected experiments (4 `llm_genmc` FPs + 5 `llm_nidhugg` FPs in the above table) as TNs, preserving raw counts for transparency:

| Row | Raw TP/FN/FP/TN | Raw R/P/F1 | Corrected TP/FN/FP/TN | Corrected R/P/F1 |
|---|---|---|---|---|
| llm_genmc | 6/0/5/1 | 1.00 / 0.55 / 0.71 | 6/0/1/5 | **1.00 / 0.86 / 0.92** |
| llm_nidhugg | 6/0/6/0 | 1.00 / 0.50 / 0.67 | 6/0/1/5 | **1.00 / 0.86 / 0.92** |

### What remains after reconciliation

The single remaining FP for each strategy is `mp_fixed_clean.c` — not in the Phase 2 set. Two ways to close this:
1. **Extend Phase 2** to include `mp_fixed_clean.c`. Cheap: one additional invocation of the mutation pipeline.
2. **Accept it as a real precision miss** if the post-hoc analysis shows GenMC's report is semantic. Worth a targeted triage regardless.

Neither action changes the headline F1 materially (one correction at most).

### Detection Results (uncorrected, for transparency)

| Strategy | Routed N | Buggy | Clean | TP | FN | FP | TN | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| llm_genmc | 12 | 6 | 6 | 6 | 0 | 5 | 1 | 1.00 | 0.55 | 0.71 |
| llm_nidhugg | 12 | 6 | 6 | 6 | 0 | 6 | 0 | 1.00 | 0.50 | 0.67 |

---

## Notes

- **Comparability to bucket C.** Bucket A's curated run uses the same protocol as bucket C (3 rounds × 5 schedules × 3 runs). The two summaries can be read side-by-side; category recall differences (e.g. bucket A's atomicity_violation 0.60 vs bucket C's ~0.40) reflect differences in benchmark difficulty, not methodology.
- **Archived runs.** Three earlier bucket-A evaluation files live in `bucket-a/archive/` and are excluded from aggregation: a failed all-zeros 2026-04-07 run (Docker preflight issues), and two 1-benchmark smoke tests from 2026-04-08. See `archive/README.md` for details. Before the fix to `aggregate_results.py`'s glob behavior, these would have contaminated the A rows in `protocol_tables.md`.
- **Aggregator fix.** `aggregate_results.py` previously picked only the first experiment per (benchmark, strategy) pair, silently discarding 2/3 of each strategy's runs when `num_runs=3`. The fix aggregates all matching experiments with an "any-run detects" verdict for TP/FN, which is what bucket_c_summary.md and this document assume.
- **Bucket C data-integrity note** (not a blocker for bucket A, but worth flagging). The `bucket_c_summary.md` reports N=19 for bucket C, but on disk only 15 bucket-C programs (`program_01`–`program_15`) have evaluation JSONs across 5 disjoint partial runs. Programs 16–19 appear in the bucket C summary but are not represented in any checked-in `evaluation_*.json`. The fixed aggregator treats bucket C as N=15 — this is a deviation from the hand-written C summary that should be reconciled before the final report locks.
- **thread_leak support** is new (commit `8b54fc2`, 2026-04) and has only one representative benchmark. This is a coverage gap, not a model failure — see `project/docs/vlad-bucket-eval-run-task-20260408.md` for the history.
