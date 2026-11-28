# ConcurrencyAgent — LLM-Guided Concurrency Bug Detection and Autonomous Repair

An autonomous system that detects, analyzes, and repairs concurrency bugs in C/C++ programs using a large language model (LLM) as a semantic reasoning engine.

Unlike random stress testing or brute-force schedule exploration, ConcurrencyAgent reads the source code and reasons about *which* interleavings are dangerous before executing anything.

---

## System Overview

The system operates in three phases:

```
┌──────────────────────────────────────────────────────────────┐
│  Phase 1 — InterleaveSynth: Bug Detection                    │
│                                                              │
│   Source Code ──► LLM (one call)                            │
│                       │              │                       │
│                  delay hints    thread schedule              │
│                       │              │                       │
│               TSan binary   LD_PRELOAD scheduler             │
│                       │              │                       │
│               data races    deadlocks / order violations     │
│                       └──────┬───────┘                       │
│                         bug report ──► LLM feedback ──► ...  │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│  Phase 2 — Ordering Analysis                                 │
│                                                              │
│   Source Code ──► LLM ──► predicted memory orderings        │
│                                    │                         │
│                              GenMC ground truth              │
│                                    │                         │
│                    correct / over-conservative / UNSAFE      │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│  Phase 3 — Autonomous Repair                                 │
│                                                              │
│   GenMC finds bug ──► LLM proposes ordering fix             │
│                                │                             │
│                        apply patch ──► GenMC re-verify      │
│                                │                             │
│                      fixed ✓  or  retry (max 3 rounds)      │
└──────────────────────────────────────────────────────────────┘
```

For a full technical description, see [`docs/architecture.md`](docs/architecture.md).

---

## Status and limitations (read this first)

- This is a research prototype built as a university course project in spring 2026. It is not production software.
- All results below are on **benchmark suites** (SCTBench, Inspect, ConVul CVE models, SV-COMP weak-memory and hand-written litmus tests), not on real-world codebases. On detection, LLM-guided schedules found 36/47 bugs and a random-schedule baseline found 35/47. That is no overall edge; the two find different bugs.
- Whether it finds races in real projects that plain ThreadSanitizer misses has not yet been shown. Real-code evaluation is ongoing.
- The LLM backend needs an API key or a local Claude Code login, and every run costs tokens.
- Known problems on real code (from a 28 Nov 2026 trial on memcached, civetweb and paho.mqtt.c):
  - it analyses one source file with fixed compiler flags, so multi-file projects have to be merged into one file first;
  - about 31% of the random-delay baseline's schedule injections did not compile;
  - the controlled scheduler can hang on real thread pools.
  On those three known races, plain ThreadSanitizer already found each one in 50 of 50 runs, so the trial could not show any edge either way.

## Results

### Phase 1 — Bug Detection (47 benchmarks)

| Suite | Programs | LLM (unified) | Random baseline |
|---|---|---|---|
| SCTBench easy | 14 | **14/14** | 8/14 |
| SCTBench hard | 9 | 5/9 | **9/9** |
| Dining philosophers | 6 | 4/6 | **6/6** |
| Inspect | 8 | **5/8** | 2/8 |
| ConVul CVEs | 10 | 8/10 | **10/10** |
| **Total** | **47** | **36/47 (77%)** | **35/47 (74%)** |

LLM wins on semantic benchmarks (SCTBench easy, Inspect); random wins on brute-force ones (reorder_N, dining philosophers). They are complementary — together they find more than either alone.

### Phase 2 — Ordering Analysis (15 benchmarks)

| Benchmark set | Method | Accuracy | Safety | Unsafe |
|---|---|---|---|---|
| Hand-crafted (10) | LLM one-shot | 100% | 100% | **0%** |
| Hand-crafted (10) | Random | ~31% | ~72% | **~28%** |
| External (5) | LLM one-shot | 75% | 100% | **0%** |
| External (5) | Random | ~30% | ~80% | **~20%** |

The LLM never produces an unsafe ordering prediction across all 15 benchmarks. Random guessing is unsafe 20–28% of the time.

### Phase 3 — Autonomous Repair (5 buggy programs)

| Suite | Buggy files | Repaired | Avg. rounds |
|---|---|---|---|
| Litmus tests | 4 | 4/4 (100%) | 1.25 |
| External | 1 | 1/1 (100%) | 1.0 |
| **Total** | **5** | **5/5 (100%)** | **1.2** |

Bugs fixed: Store Buffering (SB), Message Passing (MP), IRIW, 2+2W, and one external. All verified clean by GenMC after repair.

---

## Project Structure

```
.
├── interleavesynth/           # Core package (all three phases)
│   ├── __main__.py            # `python -m interleavesynth` entry point
│   ├── cli.py                 # CLI parser (run, evaluate, predict, instrument, ordering)
│   ├── orchestrator.py        # Unified feedback loop and pipeline execution
│   ├── llm.py                 # LLM backend (claude-api SDK, claude CLI, gemini)
│   ├── prompts.py             # All LLM prompt templates
│   ├── schemas.py             # Pydantic data models
│   ├── instrumenter.py        # Source-level delay injection
│   ├── runner.py              # Docker execution engine (TSan, controlled, GenMC, Nidhugg)
│   ├── baselines.py           # Stress, random delay, random schedule, PCT baselines
│   ├── evaluator.py           # Benchmark evaluation
│   ├── config.py              # TOML config + Pydantic models
│   ├── passes/
│   │   ├── tsan.py            # TSan pass (LLM delay injection)
│   │   ├── controlled.py      # Controlled scheduler pass
│   │   ├── genmc.py           # GenMC weak memory model checker pass
│   │   └── nidhugg.py         # Nidhugg hardware memory model pass
│   ├── ordering/              # Phases 2+3: memory ordering analysis and repair
│   │   ├── ground_truth.py    # GenMC ground truth generation
│   │   ├── evaluate.py        # LLM ordering predictions
│   │   ├── compare.py         # Comparison and reporting
│   │   └── repair.py          # Autonomous repair loop
│   └── scheduler/
│       └── libscheduler.c     # LD_PRELOAD scheduler (intercepts pthread_*)
│
├── run_all_eval.sh            # Master evaluation script (runs all three phases)
├── run_bucket_eval.sh         # Bucket A/B/C evaluation
├── smoke_test.py              # Quick GenMC + TSan validation (no LLM)
├── webui.py                   # Web UI server
├── interleavesynth.toml       # Default pipeline configuration
│
├── sctbench/
│   ├── eval/                  # 14 SCTBench easy benchmarks
│   ├── eval-hard/             # 9 SCTBench hard benchmarks (up to 20 threads)
│   ├── dining-phil/           # 6 dining philosopher deadlock tests
│   └── inspect/               # 8 Inspect TSan validation benchmarks
├── convul/eval/               # 10 real-world CVEs (Linux kernel, Firefox)
├── litmus/
│   ├── ordering-bench/        # 10 hand-crafted C11 ordering benchmarks (Phase 2)
│   ├── ordering-external/     # 5 external ordering benchmarks (Phase 2)
│   └── eval/                  # Buggy litmus tests for repair (Phase 3)
├── svcomp-wmm/eval/           # SV-COMP weak memory benchmarks
├── benchmarks/                # Simple C/Go test cases for development
├── validation/                # Validation test cases with .truth.json sidecars
├── benchmark-validation/      # Curated buckets A/B/C with manifest + scripts
│   ├── benchmark_manifest.json
│   ├── bucket-a/              # Public canonical (40 programs)
│   ├── bucket-b/              # Public transformed (40 programs)
│   ├── bucket-c/              # Novel synthetic (10 programs)
│   └── scripts/               # Setup, transform, oracle validation, eval harness
├── tests/                     # pytest unit tests
│
├── results/                   # Evaluation result summaries
│   ├── PRESENTATION_NUMBERS.md  # Headline numbers
│   └── bucket-eval/             # Bucket A/B/C summaries + protocol tables
│
└── docs/
    ├── architecture.md        # Full technical architecture guide
    └── benchmark-protocol.md  # Benchmark evaluation protocol
```

---

## Prerequisites

- **Docker** with `--privileged` support (required for TSan on Linux/WSL2)
  - Images used: `gcc:13`, `genmc/genmc:latest`, `nidhugg/nidhugg:latest`
- **Python 3.11+** with `pydantic`
- **LLM backend** (one of):
  - Gemini API key: `export GEMINI_API_KEY=...` (primary, faster)
  - Claude Code CLI: `npm install -g @anthropic-ai/claude-code` (fallback)
- On WSL2: `sysctl -w vm.mmap_rnd_bits=28` (needed for TSan inside Docker)

---

## Quick Start

### Phase 1 — Detect concurrency bugs

```bash
# Analyze a single file
python -m interleavesynth run sctbench/eval/deadlock01_bad.c --mode unified

# Analyze with multiple feedback rounds
python -m interleavesynth run convul/eval/2013-1792.cpp --mode unified --rounds 3

# Evaluate all benchmarks in a directory
python -m interleavesynth evaluate sctbench/eval/ --all --mode unified --rounds 3 --num-runs 5
```

### Phase 2 — Ordering analysis

```bash
# Step 1: Generate GenMC ground truth (run once, takes ~10 min)
python -m interleavesynth ordering ground-truth litmus/ordering-bench/ -o results/ordering-bench

# Step 2: Evaluate LLM predictions
python -m interleavesynth ordering evaluate litmus/ordering-bench/ --mode all --rounds 3 -o results/ordering-bench

# Step 3: Print comparison table
python -m interleavesynth ordering compare litmus/ordering-bench/ -o results/ordering-bench
```

### Phase 3 — Autonomous repair

```bash
# Detect and repair weak memory bugs in a directory
python -m interleavesynth ordering repair litmus/eval/ --rounds 3 -o results/repair
```

### Run everything

```bash
bash run_all_eval.sh
# Results written under results/fresh_haiku/
```

---

## Pipeline Configuration

The default pipeline is defined in `interleavesynth.toml`:

```toml
[pipeline]
passes = ["tsan", "controlled"]   # Active passes for Phase 1

[passes.genmc]
memory_model = "rc11"             # Language-level weak memory model

[passes.nidhugg]
memory_model = "tso"              # Hardware memory model (TSO/PSO/POWER/ARM)
unroll = 5
```

To enable GenMC or Nidhugg as detection passes (in addition to TSan + controlled):

```toml
[pipeline]
passes = ["tsan", "controlled", "genmc", "nidhugg"]
```

---

## LLM Backend

| Variable | Default | Options |
|---|---|---|
| `INTERLEAVESYNTH_BACKEND` | `claude-api` | `claude-api` (SDK / OAuth proxy), `claude` (CLI), `gemini` |
| `INTERLEAVESYNTH_CLAUDE_MODEL` | `claude-haiku-4-5-20251001` | any Claude model |
| `ANTHROPIC_API_KEY` | — | required for `claude-api` backend |
| `GEMINI_API_KEY` | — | required for `gemini` backend |
| `GENMC_IMAGE` | `genmc/genmc:latest` | any GenMC Docker image |

---

## Execution Modes (Phase 1)

| Mode | What it does |
|---|---|
| `tsan` | LLM predicts delay injection points; TSan binary detects data races and UAFs |
| `controlled` | LLM predicts thread execution order; LD_PRELOAD scheduler enforces it deterministically |
| `unified` | Both in one Docker container and one LLM call (default, recommended) |

Baselines run automatically alongside: `stress` (plain TSan), `random_delay`, `random_controlled`.

---

## The Controlled Scheduler

`scheduler/libscheduler.c` is an `LD_PRELOAD` library that makes thread execution fully deterministic:

- Intercepts `pthread_create`, `pthread_mutex_lock/unlock`, `pthread_cond_wait/signal`
- At each synchronization point, blocks all threads on a gate (condition variable)
- Releases threads one at a time in the order specified by the LLM's predicted schedule
- This means the same schedule file always produces the same interleaving, regardless of OS timing

---

## Weak Memory Model Passes

### GenMC (RC11 / IMM)

Used in:
- **Phase 2**: ground truth generation (exhaustive mutation testing of atomic orderings)
- **Phase 3**: repair verification (confirm bug is fixed, no regressions)
- **Phase 1 (opt-in)**: `genmc` pass can be added to the detection pipeline

GenMC systematically explores all executions consistent with the RC11 or IMM memory model using DPOR-based exploration. It catches bugs that only manifest on weakly-ordered hardware or under compiler reordering.

### Nidhugg (TSO / PSO / POWER / ARM)

Used as an opt-in Phase 1 detection pass. Nidhugg covers *hardware* memory models — the actual reordering behaviors of x86 (TSO), SPARC (PSO), and ARM/POWER processors — rather than the C11 language model. Add `"nidhugg"` to `passes` in `interleavesynth.toml` to enable it.

Both tools run inside Docker (`genmc/genmc:latest`, `nidhugg/nidhugg:latest`) with no local installation required.

## Authors

- Vlad George Iftode
- Alexandra Cărutașu
- Vlad Tudor Ștefănescu

## Licence

MIT, see `LICENSE`. The benchmark programs in `sctbench/`, `convul/`, `svcomp-wmm/` and `litmus/` keep their original authors and licences, see `THIRD_PARTY.md`.

