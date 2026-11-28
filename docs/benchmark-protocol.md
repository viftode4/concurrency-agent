# Benchmark Protocol for Fair LLM Concurrency Evaluation

This protocol defines how to build and evaluate benchmark sets that reduce LLM memorization and stylistic bias while preserving comparability with prior work.

## Goals

- Compare against public tools on public datasets.
- Measure LLM performance on data it likely has not memorized.
- Avoid giving the detector an advantage from same-model benchmark generation.
- Keep reproducibility and fairness auditable.

## Dataset Design (3 Buckets)

Use three benchmark buckets and always report results per bucket.

### Bucket A: Public Canonical

- Source: publicly used datasets (for example: SCTBench, Inspect, SV-COMP WMM, ConVul).
- Purpose: comparability with other tools/papers.
- Caveat: possible training contamination for LLMs.

### Bucket B: Public Transformed (Semantics-Preserving)

- Start from Bucket A files and apply deterministic transformations that preserve bug behavior.
- Purpose: reduce pattern memorization without changing core bug logic.
- Transform classes:
  - Identifier renaming (all symbols, threads, globals).
  - Structural refactor (split/merge helper functions, reorder independent statements).
  - Constant/thread-count perturbation (safe range only).
  - Lock wrapper indirection (macro/function wrappers around pthread operations).
  - File layout changes (single-file to multi-file and vice versa when build remains equivalent).

### Bucket C: Novel Synthetic + Human-Verified

- New programs generated from templates/grammars/mutations, then reviewed by humans.
- Purpose: evaluate truly unseen behaviors.
- Do not rely on detector model for generation.

## Generator Policy (to avoid model leakage)

If detector is Claude:

- Allowed generator sources:
  - Programmatic generator (preferred).
  - Human-authored templates + scripted mutation.
  - Another model (Gemini) as one sub-source.
- Forbidden as sole source:
  - Detector model generating most of Bucket C.

Use this source mix target for Bucket C:

- 50% programmatic/template-generated.
- 30% human-authored then mutated.
- 20% cross-model LLM-generated (for example Gemini), then heavily transformed.

Cross-model generation is useful but not sufficient on its own because large models may share learned patterns.

## Bug Class Coverage

For each bucket, include both buggy and clean programs.

Minimum recommended counts per bucket:

- Data race: 8 buggy + 4 clean
- Deadlock: 8 buggy + 4 clean
- Atomicity/order violation: 8 buggy + 4 clean
- Weak memory (if used): 6 buggy + 3 clean

Target at least 30% clean programs in each bucket to support false-positive analysis.

## Ground Truth Requirements

Each benchmark must have a sidecar truth file:

- Path: `*.truth.json`
- Required fields:
  - `known_bug_types`: list of expected bug types (empty list for clean).
  - `explanation`: short mechanism-level justification.
  - `origin_bucket`: `A` | `B` | `C`
  - `origin_source`: dataset or generator name
  - `transform_chain`: list of transforms applied (empty for raw public)
  - `oracle_evidence`: summary of tool evidence used for validation

Suggested schema:

```json
{
  "known_bug_types": ["data_race"],
  "explanation": "Unsynchronized read/write on shared counter in two worker threads.",
  "origin_bucket": "B",
  "origin_source": "sctbench/eval/account_bad.c",
  "transform_chain": ["rename_symbols", "thread_count_2_to_4", "split_helper_fn"],
  "oracle_evidence": {
    "tsan": "race report on g_counter in fn_a/fn_b",
    "controlled": "",
    "genmc": ""
  }
}
```

## Oracle Validation Workflow

Before adding a benchmark to official evaluation:

1. Run independent tools (not LLM reasoning) to confirm behavior:
  - `TSan` for race evidence.
  - Controlled scheduler for deadlock/order cases where applicable.
  - `GenMC`/`Nidhugg` for weak-memory claims.
2. Confirm clean programs are clean under the same budget and tool set.
3. Store outcome summary in `oracle_evidence`.
4. Require one human reviewer sign-off for Bucket C and transformed Bucket B entries.

## Split Strategy

Use fixed, versioned splits:

- `dev`: for prompt and system iteration.
- `test_public`: held-out subset of Bucket A.
- `test_transformed`: held-out subset of Bucket B.
- `test_novel`: held-out subset of Bucket C.

Never tune prompts on `test_*` sets.

## Fair Evaluation Budget

All compared strategies must run under equal budget constraints.

Report both:

- Execution-count budget (total program runs).
- Wall-clock budget.

Recommended fairness modes:

- Mode 1: fixed total executions per benchmark.
- Mode 2: fixed wall-clock limit per benchmark.

If both are reported, mark one as primary.

## Required Reporting Table

Report this table for each strategy and each bucket separately:


| Bucket | Strategy | Benchmarks | Buggy | Clean | TP  | FN  | FP  | TN  | Recall | Precision | F1  | FPR | Avg Execs/Benchmark | Avg Time/Benchmark | First-Bug Execs | First-Bug Time |
| ------ | -------- | ---------- | ----- | ----- | --- | --- | --- | --- | ------ | --------- | --- | --- | ------------------- | ------------------ | --------------- | -------------- |


For LLM-guided strategies also report:


| Bucket | Strategy | Type Match (Hierarchy) | Type Match (Strict) | LLM Retries | Schema Failures | Normalization Fixes | Bugs in Prefix | Bugs in Fallback |
| ------ | -------- | ---------------------- | ------------------- | ----------- | --------------- | ------------------- | -------------- | ---------------- |


## Ablations to Detect Hidden LLM Advantage

Run these ablations at least on a subset:

1. Prompt examples on/off.
2. Triage on/off.
3. Controlled fallback `fifo` vs `block`.
4. Public vs transformed vs novel comparison.
5. Detector model swap (Claude vs Gemini) on same test sets.

If performance drops sharply from A to B/C, discuss contamination/memorization risk explicitly.

## Practical Build Plan for This Repo

### Completed

1. **Bucket A (Public Canonical):** 40 programs (30 buggy + 10 clean) copied from `sctbench/`, `litmus/`, `benchmarks/`, `validation/`. Split: 15 dev / 25 test_public.
   - Data race: 8 buggy + 4 clean
   - Deadlock: 8 buggy + 4 clean (dining-phil variants + deadlock01)
   - Atomicity/order violation: 8 buggy + 2 clean
   - Weak memory: 6 buggy + 3 clean
   - Setup script: `benchmark-validation/scripts/setup_bucket_a.py`

2. **Bucket B (Public Transformed):** 40 transformed copies of Bucket A. Transforms applied: identifier renaming, pthread macro wrappers, global reordering, constant perturbation. All assigned to `test_transformed` split.
   - Transformer: `benchmark-validation/scripts/transform_bucket_b.py --seed 2026`

3. **Bucket C (Novel Synthetic):** 10 Gemini-generated programs (3 data_race, 3 deadlock, 1 atomicity, 1 order_violation, 2 clean). Stored in `benchmark-validation/bucket-c/`.

4. **Manifest:** `benchmark-validation/benchmark_manifest.json` with bucket labels and split assignments for A and B.

### Remaining TODO

5. ~~**Oracle validation.**~~ Done — full oracle validation across all 90 programs (3 buckets). Script: `benchmark-validation/scripts/oracle_validate.py`.
   - **TSan** (15 runs/program, `gcc:13` Docker): 19/20 clean programs confirmed clean. Detected data_race, deadlock, atomicity_violation, order_violation across buggy programs. Some SCTBench data_race programs (fsbench_bad, sync01/02_bad) need controlled scheduling to trigger reliably.
   - **Controlled scheduler** (5 runs/program, fifo/random/block policies, `libscheduler.c` LD_PRELOAD): Confirmed deadlocks in dining philosophers, deadlock01_bad, deadlock_simple, carter01_bad. Known limitation: condvar-heavy clean programs (program_10) can trigger false meta-deadlock from 100ms trylock timeout.
   - **GenMC** v0.16.1: Detected safety violations in 4/6 weak-memory programs (2plus2w, iriw, mp, sb) in both Buckets A and B. cowr and lb not flagged (may need specific memory model flags).
   - **Nidhugg** (SC+TSO): No errors found on any weak-memory program — expected since these litmus tests use C11 relaxed atomics which are valid under SC/TSO.
   - **Compile errors**: 6 Bucket B programs fail to compile (transform artifacts: broken renames). Dining philosopher `common.inc` resolved.
   - All `oracle_evidence` fields populated in 90 truth files.

6. **Human review sign-off.** Protocol requires one human reviewer for:
   - All Bucket C entries (Gemini-generated) — verify bug is real and explanation is accurate.
   - All Bucket B entries (transformed) — verify transforms preserved bug semantics.

7. ~~**Update manifest with Bucket C entries.**~~ Done — 10 Bucket C programs added to `benchmark_manifest.json` with `split: "test_novel"`. Bucket B manifest also rebuilt (40 entries).

8. **Bucket C gap fill.** Current Bucket C has 10 programs but protocol recommends minimums per bug class. Consider adding more programs to reach:
   - Data race: 8 buggy + 4 clean (need 5 more buggy + 2 more clean)
   - Deadlock: 8 buggy + 4 clean (need 5 more buggy + 4 more clean)
   - Atomicity/order: 8 buggy + 4 clean (need 6 more buggy + 2 more clean)
   - Use programmatic generators or human-authored templates per generator policy (50% programmatic, 30% human-mutated, 20% cross-model).

9. **Run evaluation.** Execute all compared strategies under equal budget constraints. Report per-bucket results using the required reporting table (see above). For LLM strategies, also report the extended metrics table.

10. **Run ablations.** At minimum on a subset:
    - Prompt examples on/off
    - Triage on/off
    - Controlled fallback fifo vs block
    - Public vs transformed vs novel comparison
    - Detector model swap (Claude vs Gemini) on same test sets

## Claims Discipline

When publishing/reporting:

- Do not claim general superiority from Bucket A alone.
- Use Bucket B/C to support robustness claims.
- Frame conclusions as:
  - "Comparable on canonical public sets"
  - "Maintains/degrades by X on transformed and novel sets"
  - "Performance-cost tradeoff under equalized budgets"

This keeps claims defensible and reduces overstatement risk.