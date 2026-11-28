#!/usr/bin/env python3
"""Create Bucket A (Public Canonical) benchmark set.

Symlinks existing project files into benchmark-validation/bucket-a/
and creates truth files following the benchmark protocol schema.

Usage:
    python scripts/setup_bucket_a.py          # from benchmark-validation/
    python benchmark-validation/scripts/setup_bucket_a.py  # from project/
"""

import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BV_ROOT = SCRIPT_DIR.parent
PROJECT = BV_ROOT.parent
BUCKET_A = BV_ROOT / "bucket-a"

# ─── Benchmark Entries ────────────────────────────────────────────────
# (name_in_bucket, source_relative_to_project, truth_data, split)
# split: "dev" = tuning allowed, "test_public" = held-out evaluation

ENTRIES = [
    # ════════════════════════════════════════════════════════════════
    #  DATA RACE — buggy (8)
    # ════════════════════════════════════════════════════════════════
    ("sync01_bad.c", "sctbench/eval/sync01_bad.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Missing synchronization between threads accessing shared state.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/sync01_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("sync02_bad.c", "sctbench/eval/sync02_bad.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Missing synchronization on shared variable between two threads.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/sync02_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("carter01_bad.c", "sctbench/eval/carter01_bad.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Classic data race from SCT literature; concurrent unprotected access to shared variable.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/carter01_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("fsbench_bad.c", "sctbench/eval/fsbench_bad.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Race on shared state in filesystem benchmark simulation.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/fsbench_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("wronglock_bad.c", "sctbench/eval/wronglock_bad.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Two threads protect the same shared variable (dataValue) with different locks (dataLock vs thisLock).",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/wronglock_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("lazy01_bad.c", "sctbench/eval/lazy01_bad.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Race condition in lazy initialization pattern; concurrent check-and-init without proper synchronization.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/lazy01_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("race_simple.c", "benchmarks/bugs/race_simple.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Unprotected concurrent increment of a shared counter by multiple threads.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/race_simple.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("race_flag.c", "benchmarks/bugs/race_flag.c", {
        "known_bug_types": ["data_race"],
        "explanation": "Flag-based synchronization attempt with unsynchronized shared data access.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/race_flag.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    # ════════════════════════════════════════════════════════════════
    #  DEADLOCK — buggy (8)
    # ════════════════════════════════════════════════════════════════
    ("deadlock01_bad.c", "sctbench/eval/deadlock01_bad.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Classic AB/BA lock ordering: thread1 locks a→b, thread2 locks b→a.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/deadlock01_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("din_phil2_sat.c", "sctbench/dining-phil/din_phil2_sat.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Dining philosophers with 2 philosophers; circular fork acquisition causes deadlock.",
        "origin_bucket": "A",
        "origin_source": "sctbench/dining-phil/din_phil2_sat.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("din_phil3_sat.c", "sctbench/dining-phil/din_phil3_sat.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Dining philosophers with 3 philosophers; circular wait on forks.",
        "origin_bucket": "A",
        "origin_source": "sctbench/dining-phil/din_phil3_sat.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("din_phil4_sat.c", "sctbench/dining-phil/din_phil4_sat.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Dining philosophers with 4 philosophers; circular wait on forks.",
        "origin_bucket": "A",
        "origin_source": "sctbench/dining-phil/din_phil4_sat.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("din_phil5_sat.c", "sctbench/dining-phil/din_phil5_sat.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Dining philosophers with 5 philosophers; circular wait on forks.",
        "origin_bucket": "A",
        "origin_source": "sctbench/dining-phil/din_phil5_sat.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("din_phil6_sat.c", "sctbench/dining-phil/din_phil6_sat.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Dining philosophers with 6 philosophers; circular wait on forks.",
        "origin_bucket": "A",
        "origin_source": "sctbench/dining-phil/din_phil6_sat.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("din_phil7_sat.c", "sctbench/dining-phil/din_phil7_sat.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Dining philosophers with 7 philosophers; circular wait on forks.",
        "origin_bucket": "A",
        "origin_source": "sctbench/dining-phil/din_phil7_sat.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("deadlock_simple.c", "benchmarks/bugs/deadlock_simple.c", {
        "known_bug_types": ["deadlock"],
        "explanation": "Simple two-lock deadlock with reversed acquisition order between threads.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/deadlock_simple.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    # ════════════════════════════════════════════════════════════════
    #  ATOMICITY / ORDER VIOLATION — buggy (8)
    # ════════════════════════════════════════════════════════════════
    ("account_bad.c", "sctbench/eval/account_bad.c", {
        "known_bug_types": ["atomicity_violation"],
        "explanation": "Concurrent deposit/withdraw/check on shared balance; assertion depends on interleaving order of mutex-protected sections.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/account_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("queue_bad.c", "sctbench/eval/queue_bad.c", {
        "known_bug_types": ["atomicity_violation"],
        "explanation": "Concurrent enqueue/dequeue on shared queue without sufficient synchronization between compound operations.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/queue_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("stack_bad.c", "sctbench/eval/stack_bad.c", {
        "known_bug_types": ["atomicity_violation"],
        "explanation": "Concurrent push/pop on shared stack; compound operations are not atomic.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/stack_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("arithmetic_prog_bad.c", "sctbench/eval/arithmetic_prog_bad.c", {
        "known_bug_types": ["atomicity_violation"],
        "explanation": "Concurrent accumulation into shared arithmetic progression state; interleaved updates break expected invariant.",
        "origin_bucket": "A",
        "origin_source": "sctbench/eval/arithmetic_prog_bad.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("atomicity_violation.c", "benchmarks/bugs/atomicity_violation.c", {
        "known_bug_types": ["atomicity_violation"],
        "explanation": "Non-atomic check-and-update on shared state; interleaving between check and update breaks invariant.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/atomicity_violation.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("order_violation.c", "benchmarks/bugs/order_violation.c", {
        "known_bug_types": ["order_violation"],
        "explanation": "Thread operations execute in unexpected order due to missing synchronization; use-before-init pattern.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/order_violation.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("bank_account.c", "benchmarks/bugs/bank_account.c", {
        "known_bug_types": ["atomicity_violation"],
        "explanation": "Concurrent read-modify-write on shared account balance without atomic protection.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/bank_account.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("producer_consumer.c", "benchmarks/bugs/producer_consumer.c", {
        "known_bug_types": ["order_violation"],
        "explanation": "Producer-consumer with missing synchronization; consumer may read before producer writes.",
        "origin_bucket": "A",
        "origin_source": "benchmarks/bugs/producer_consumer.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    # ════════════════════════════════════════════════════════════════
    #  WEAK MEMORY — buggy (6)
    # ════════════════════════════════════════════════════════════════
    ("sb.c", "litmus/eval/sb.c", {
        "known_bug_types": ["weak_memory"],
        "explanation": "Store-buffer litmus test; both threads store then load — relaxed ordering allows both loads to see stale values.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/sb.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "", "controlled": "", "genmc": "pending"}
    }, "dev"),

    ("mp.c", "litmus/eval/mp.c", {
        "known_bug_types": ["weak_memory"],
        "explanation": "Message-passing litmus test; data publication via flag without acquire/release allows consumer to see stale data.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/mp.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "", "controlled": "", "genmc": "pending"}
    }, "dev"),

    ("lb.c", "litmus/eval/lb.c", {
        "known_bug_types": ["weak_memory"],
        "explanation": "Load-buffer litmus test; both threads load then store — relaxed ordering allows causal cycle.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/lb.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "", "controlled": "", "genmc": "pending"}
    }, "dev"),

    ("iriw.c", "litmus/eval/iriw.c", {
        "known_bug_types": ["weak_memory"],
        "explanation": "Independent reads of independent writes; two readers may observe two writers' stores in different orders.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/iriw.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("2plus2w.c", "litmus/eval/2plus2w.c", {
        "known_bug_types": ["weak_memory"],
        "explanation": "Two-plus-two-writes litmus test; write-write coherence violation under relaxed memory.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/2plus2w.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("cowr.c", "litmus/eval/cowr.c", {
        "known_bug_types": ["weak_memory"],
        "explanation": "Coherence-of-write-read litmus test; reader sees own write but misses other thread's earlier write.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/cowr.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    # ════════════════════════════════════════════════════════════════
    #  CLEAN programs (10)
    # ════════════════════════════════════════════════════════════════
    ("val05_clean.c", "validation/val05_clean.c", {
        "known_bug_types": [],
        "explanation": "Correctly synchronized accumulator: each thread computes locally then updates shared state under mutex.",
        "origin_bucket": "A",
        "origin_source": "validation/val05_clean.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("val06_clean.c", "validation/val06_clean.c", {
        "known_bug_types": [],
        "explanation": "Correctly synchronized producer-consumer with mutex and condition variables; bounded buffer with proper wait/signal.",
        "origin_bucket": "A",
        "origin_source": "validation/val06_clean.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "test_public"),

    ("simple1_clean.c", "sctbench/inspect/simple1.c", {
        "known_bug_types": [],
        "explanation": "Two threads increment shared counter under the same mutex; properly synchronized.",
        "origin_bucket": "A",
        "origin_source": "sctbench/inspect/simple1.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("bounded_buffer_clean.c", "sctbench/inspect/boundedBuffer.c", {
        "known_bug_types": [],
        "explanation": "Bounded buffer with mutex and condition variables; correct synchronization for concurrent producers/consumers.",
        "origin_bucket": "A",
        "origin_source": "sctbench/inspect/boundedBuffer.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": ""}
    }, "dev"),

    ("spinlock_clean.c", "litmus/ordering-bench/spinlock.c", {
        "known_bug_types": [],
        "explanation": "Correct spinlock using atomic exchange (acquire) and store (release); shared data properly protected.",
        "origin_bucket": "A",
        "origin_source": "litmus/ordering-bench/spinlock.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("atomic_counter_clean.c", "litmus/ordering-bench/counter.c", {
        "known_bug_types": [],
        "explanation": "Shared counter using atomic fetch_add; inherently race-free at any memory ordering.",
        "origin_bucket": "A",
        "origin_source": "litmus/ordering-bench/counter.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("seqlock_clean.c", "litmus/ordering-bench/seqlock.c", {
        "known_bug_types": [],
        "explanation": "Correct seqlock implementation: writer increments sequence under lock, reader retries on odd/changed sequence.",
        "origin_bucket": "A",
        "origin_source": "litmus/ordering-bench/seqlock.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("mp_fixed_clean.c", "litmus/eval/mp_fixed.c", {
        "known_bug_types": [],
        "explanation": "Fixed message-passing pattern with correct acquire/release fences; consumer guaranteed to see published data.",
        "origin_bucket": "A",
        "origin_source": "litmus/eval/mp_fixed.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("sb_seqcst_clean.c", "litmus/ordering-bench/sb_seqcst.c", {
        "known_bug_types": [],
        "explanation": "Store-buffer pattern with seq_cst ordering; total order prevents both loads from seeing stale values.",
        "origin_bucket": "A",
        "origin_source": "litmus/ordering-bench/sb_seqcst.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": "pending"}
    }, "test_public"),

    ("mp_seqcst_clean.c", "litmus/ordering-bench/mp_seqcst.c", {
        "known_bug_types": [],
        "explanation": "Message-passing pattern with seq_cst ordering; flag and data visibility guaranteed.",
        "origin_bucket": "A",
        "origin_source": "litmus/ordering-bench/mp_seqcst.c",
        "transform_chain": [],
        "oracle_evidence": {"tsan": "pending", "controlled": "", "genmc": "pending"}
    }, "test_public"),
]


def main():
    BUCKET_A.mkdir(parents=True, exist_ok=True)

    # Clean existing entries
    for f in BUCKET_A.iterdir():
        if f.is_symlink() or f.name.endswith(".truth.json"):
            f.unlink()

    created = 0
    skipped = []

    for name, source_rel, truth, _split in ENTRIES:
        src_abs = PROJECT / source_rel
        if not src_abs.exists():
            skipped.append((name, source_rel))
            continue

        # Create relative symlink
        link = BUCKET_A / name
        rel_target = os.path.relpath(src_abs, BUCKET_A)
        link.symlink_to(rel_target)

        # Write truth file
        truth_name = name.rsplit(".", 1)[0] + ".truth.json"
        truth_path = BUCKET_A / truth_name
        truth_path.write_text(json.dumps(truth, indent=2) + "\n")

        created += 1

    # Summary
    buggy = sum(1 for _, _, t, _ in ENTRIES if t["known_bug_types"])
    clean = sum(1 for _, _, t, _ in ENTRIES if not t["known_bug_types"])
    dev = sum(1 for _, _, _, s in ENTRIES if s == "dev")
    test = sum(1 for _, _, _, s in ENTRIES if s == "test_public")

    print(f"Bucket A setup complete:")
    print(f"  Created: {created} entries ({buggy} buggy, {clean} clean)")
    print(f"  Split:   {dev} dev / {test} test_public")
    if skipped:
        print(f"  Skipped (source not found): {len(skipped)}")
        for name, src in skipped:
            print(f"    - {name} <- {src}")

    # Generate manifest entries
    manifest_path = BV_ROOT / "benchmark_manifest.json"
    manifest = {
        "version": "1.0",
        "generated_by": "setup_bucket_a.py",
        "buckets": {
            "A": {
                "description": "Public Canonical — existing public benchmark files",
                "entries": []
            },
            "B": {
                "description": "Public Transformed — semantics-preserving transforms of Bucket A",
                "entries": []
            },
            "C": {
                "description": "Novel Synthetic — new programs, human-verified",
                "entries": []
            }
        }
    }

    for name, source_rel, truth, split in ENTRIES:
        src_abs = PROJECT / source_rel
        if not src_abs.exists():
            continue
        manifest["buckets"]["A"]["entries"].append({
            "file": f"bucket-a/{name}",
            "truth": f"bucket-a/{name.rsplit('.', 1)[0]}.truth.json",
            "origin_source": source_rel,
            "known_bug_types": truth["known_bug_types"],
            "split": split
        })

    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"\n  Manifest written to {manifest_path}")


if __name__ == "__main__":
    main()