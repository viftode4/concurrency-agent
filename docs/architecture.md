# ConcurrencyAgent — System Architecture

This document explains how the system works in plain language, component by component. It is aimed at readers who want to understand the design without reading the source code.

---

## The Core Problem

### Why is concurrency testing hard?

When you run a program with two threads, the operating system decides which thread gets CPU time at any given moment. That decision changes every run — sometimes thread A runs first, sometimes thread B. Most of the time, the program works fine. But there may be one specific ordering — one out of millions of possibilities — where thread A reads a variable at exactly the wrong moment while thread B is writing it. That is a **data race**.

The space of possible orderings grows factorially. A program with *N* threads each taking *M* steps has roughly *(NM)! / (M!)^N* possible interleavings. For even modest programs this is astronomically large.

Existing tools deal with this in two ways:
- **Stress testing** (e.g. plain ThreadSanitizer): run the program many times and hope the OS scheduler eventually produces the dangerous ordering. Works for common races, misses rare ones.
- **Systematic exploration** (e.g. DPOR, PCT): enumerate interleavings more cleverly, but still blind to program semantics — they cannot reason about *which* orderings are actually dangerous.

### The second problem: weak memory models

Modern CPUs do not execute instructions in the order you write them. Processors like x86 (TSO), ARM, and POWER buffer writes and reorder reads to improve performance. The C11 standard lets programmers annotate atomic operations with **memory orderings** that control how strongly the CPU must guarantee visibility:

| Ordering | Meaning |
|---|---|
| `relaxed` | No ordering guarantees beyond atomicity |
| `acquire` | This load sees all writes that happened before a matching `release` |
| `release` | All previous writes are visible to a thread that does a matching `acquire` |
| `acq_rel` | Both acquire and release semantics |
| `seq_cst` | Total global order of all atomic operations (strongest, slowest) |

Using `seq_cst` everywhere is safe but wastes performance. Using `relaxed` where `acquire`/`release` is needed can produce bugs that only appear on ARM hardware, or that a model checker like GenMC can prove. Choosing the minimum safe ordering is non-trivial formal reasoning.

---

## Phase 1 — InterleaveSynth: LLM-Guided Bug Detection

### High-level idea

Instead of randomly picking interleavings, we ask an LLM to **read the source code** and tell us which interleaving is dangerous. The LLM can see shared variables, lock/unlock patterns, and flag-based synchronization — the semantic content that tells you *where* a race window might open.

### What the LLM produces

In a single call (`prompts.py:UNIFIED_INITIAL_PREDICTION`), the LLM produces two things simultaneously:

**1. Delay hints** — where to inject `usleep` or `sched_yield` into the source code to widen race windows:
```json
{
  "thread_id": "writer_thread",
  "line_number": 42,
  "delay_us": 500,
  "reasoning": "Inserting here forces the reader thread to see the partial write"
}
```

**2. A deterministic thread schedule** — the exact order threads should run at each synchronization point:
```json
[
  {"thread": "reader", "action": "mutex_lock"},
  {"thread": "writer", "action": "mutex_lock"},
  ...
]
```

### Dual-mode execution

Both predictions run inside a single Docker container (`gcc:13`) in two parallel modes:

#### TSan mode
The source is compiled with `-fsanitize=thread` (ThreadSanitizer). The delay hints are injected as `usleep()` calls at the predicted lines before compilation. TSan instruments every memory access with shadow calls (`__tsan_read`, `__tsan_write`) that maintain vector clocks at runtime. When it detects two unsynchronized concurrent accesses to the same location, it reports a data race with a full stack trace.

#### Controlled scheduler mode
A plain binary is compiled (no TSan) and loaded with `LD_PRELOAD=libscheduler.so`. The scheduler library (`scheduler/libscheduler.c`) intercepts all pthread synchronization calls:
- `pthread_create` — assigns thread IDs, registers threads with the scheduler
- `pthread_mutex_lock/unlock` — becomes a gate: thread blocks until scheduler releases it
- `pthread_cond_wait/signal` — same gate mechanism

At each gate, the scheduler checks its schedule file (the LLM's predicted thread order) and only releases the next thread specified. This makes execution **fully deterministic** — the same schedule always produces the same interleaving regardless of OS timing.

TSan catches **data races and use-after-free**. The controlled scheduler catches **deadlocks, assertion failures, and order violations** that don't show up in TSan because they require a specific execution path, not just a specific memory access order.

### Multi-round feedback

If no bug is found, the tool formats the execution result (sanitizer output or "no bug found") and sends it back to the LLM with the original source code (`prompts.py:REFINEMENT_PREDICTION`). The LLM refines its prediction. This repeats for up to *R* rounds (default 3).

The feedback loop is orchestrated by `orchestrator.py:run_feedback_loop()`. (`feedback.py` exists only as a deprecated backward-compat shim.)

### Baselines

For comparison, `baselines.py` implements:
- **Stress**: run the unmodified program under TSan 50 times, relying on OS nondeterminism
- **Random delay**: pick random lines to inject delays, ignore LLM analysis
- **Random controlled**: shuffle the thread schedule randomly instead of using LLM predictions
- **PCT**: priority-based randomized scheduler with probabilistic guarantees

### Config-driven pipeline

`orchestrator.py` loads `interleavesynth.toml` and runs the selected passes in sequence via `run_feedback_loop()`. The default passes are `tsan` and `controlled` (unified mode). You can add `genmc` or `nidhugg` to the pass list to enable weak memory model checking as a detection step.

---

## Phase 2 — Ordering Analysis

### The question

Can an LLM, given a C source file, correctly identify the **minimum safe memory ordering** for each atomic operation?

This is interesting because:
- Getting it right requires formal reasoning about the happens-before relation
- Getting it wrong in the "too weak" direction silently introduces bugs
- Getting it wrong in the "too strong" direction is safe but wasteful

### Ground truth: exhaustive GenMC mutation testing

For each benchmark file, `python -m interleavesynth ordering ground-truth` does the following:

1. Parse all atomic operations from the source (regex-based, `interleavesynth/ordering/atoms.py:find_atomic_ops()`)
2. For each atomic operation, enumerate all valid weakenings (e.g. `seq_cst → acquire → relaxed` for a load)
3. For each weakened variant, run GenMC exhaustively under RC11
4. Record whether the weakening causes any execution to be erroneous
5. The **minimum safe ordering** is the weakest ordering for which GenMC reports no bugs

This requires ~10–50 GenMC invocations per benchmark. The results are saved as `*.ground_truth.json`.

### LLM evaluation

`python -m interleavesynth ordering evaluate --mode oneshot` sends each source file to the LLM with a prompt (`prompts.py:ORDERING_PREDICTION`) asking it to predict the minimum safe ordering for each atomic operation.

Each prediction is scored:
- **correct**: exactly matches the ground truth minimum
- **over-conservative**: stronger than necessary, but still safe
- **unsafe**: weaker than the ground truth minimum — GenMC finds a bug under the predicted ordering

### Feedback mode

`--mode feedback` adds a correction loop: after the initial prediction, the LLM is shown which predictions were wrong and what GenMC found. It revises and re-submits. This continues until all predictions are safe or the round budget is exhausted.

### Key finding

The LLM exhibits a consistent **safety bias**: it never predicts an ordering weaker than what is safe. Across all 15 benchmarks (10 hand-crafted + 5 external), the unsafe rate is 0%. Random ordering selection produces unsafe predictions 20–28% of the time. This asymmetry is practically significant: LLM over-conservatism costs performance, random under-conservatism introduces correctness bugs.

---

## Phase 3 — Autonomous Repair

### The repair loop

Given a C source file that GenMC reports as buggy, `python -m interleavesynth ordering repair` does:

1. **Confirm the bug**: run GenMC on the original source, extract the error report
2. **LLM proposes a fix**: send source + GenMC report to LLM (`prompts.py:ORDERING_REPAIR`). The LLM responds with a list of `(line, old_ordering, new_ordering)` substitutions that strengthen atomic orderings
3. **Apply the patch**: substitute the orderings in the source
4. **Verify**: run GenMC on the patched source
5. If GenMC reports clean: **success**, save the fixed source
6. If GenMC still reports a bug: send the new error back to the LLM (`prompts.py:ORDERING_REPAIR_RETRY`) and repeat for up to *R* rounds

### What bugs it fixes

The repair pipeline targets **weak memory ordering bugs**: cases where atomic operations use orderings that are too weak to prevent concurrent reads from observing stale values. The canonical examples are litmus tests:

- **Store Buffering (SB)**: two threads write then read each other's flag; without proper ordering, both can read the old value
- **Message Passing (MP)**: thread A writes data then sets a flag; thread B spins on the flag then reads data; without release/acquire, thread B may see the flag set but the data unwritten
- **IRIW**: two threads read two values written by two other threads; seq_cst ensures they agree on the order
- **2+2W**: similar to SB but with two writes each

### Why this works

GenMC provides a precise error report that identifies the specific execution trace and the pair of conflicting accesses. This gives the LLM enough context to pinpoint which atomic operation's ordering is insufficient and what it should be strengthened to.

---

## Weak Memory Model Passes

### GenMC — language-level model checker

GenMC systematically explores all executions consistent with the **RC11** or **IMM** memory model. These are formal models of the C11 standard's memory semantics. GenMC uses a DPOR (dynamic partial-order reduction) variant to avoid exploring equivalent execution orders redundantly.

Used in this project:
- Phase 2: ground truth oracle (exhaustive)
- Phase 3: repair verifier (confirms bug is gone, no new bugs introduced)
- Phase 1 (opt-in): `genmc` pass adds model checking to the detection pipeline

Run via Docker: `genmc/genmc:latest`. No local installation required.

### Nidhugg — hardware memory model checker

Nidhugg covers **hardware** memory models: TSO (x86), PSO (SPARC), POWER, and ARM. These are the actual reordering behaviors of real CPUs, which are sometimes weaker than what the C11 model permits. A program correct under RC11 may still fail on ARM hardware.

Nidhugg uses stateless model checking with DPOR to enumerate all interleavings under the selected hardware model. It accepts C source with C11 atomics.

Used in this project as an opt-in Phase 1 detection pass. Add `"nidhugg"` to the `passes` list in `interleavesynth.toml`:
```toml
[pipeline]
passes = ["tsan", "controlled", "nidhugg"]

[passes.nidhugg]
memory_model = "tso"   # or "pso", "power", "arm"
unroll = 5
```

Run via Docker: `nidhugg/nidhugg:latest`.

---

## Data Flow Summary

```
Source file (.c / .cpp)
        │
        ├─► [Phase 1] interleavesynth
        │       │
        │       ├─► LLM ──► unified prediction (delays + schedule)
        │       │       │
        │       │       ├─► Docker(gcc:13 + TSan) ──► race reports
        │       │       ├─► Docker(gcc:13 + libscheduler) ──► deadlock / assertion reports
        │       │       └─► [opt-in] Docker(genmc) / Docker(nidhugg) ──► weak memory reports
        │       │
        │       └─► feedback loop (up to R rounds)
        │
        ├─► [Phase 2] interleavesynth ordering ground-truth
        │       │
        │       ├─► parse atomic ops ──► generate mutations
        │       └─► Docker(genmc) × N mutations ──► ground_truth.json
        │
        ├─► [Phase 2] interleavesynth ordering evaluate
        │       │
        │       └─► LLM ──► ordering predictions ──► score vs ground truth
        │
        └─► [Phase 3] interleavesynth ordering repair
                │
                ├─► Docker(genmc) ──► confirm bug
                ├─► LLM ──► ordering fix
                ├─► apply patch ──► Docker(genmc) ──► verify
                └─► iterate up to R rounds
```

---

## Key Files Reference

| File | Role |
|---|---|
| `interleavesynth/llm.py` | LLM backend: `claude-api` SDK (default), `claude` CLI, `gemini` |
| `interleavesynth/prompts.py` | All prompt templates (initial, refinement, ordering, repair) |
| `interleavesynth/schemas.py` | Pydantic data models for predictions, bug reports, results |
| `interleavesynth/orchestrator.py` | Unified feedback loop and pipeline execution |
| `interleavesynth/runner.py` | Docker execution: TSan, controlled scheduler, GenMC, Nidhugg |
| `interleavesynth/passes/genmc.py` | GenMC pass: RC11/IMM model checking |
| `interleavesynth/passes/nidhugg.py` | Nidhugg pass: TSO/PSO/POWER/ARM model checking |
| `interleavesynth/scheduler/libscheduler.c` | LD_PRELOAD scheduler library |
| `interleavesynth/ordering/` | Phases 2+3: ordering analysis, repair pipeline |
| `run_all_eval.sh` | Master script: runs all three phases end-to-end |
| `interleavesynth.toml` | Pipeline configuration |
