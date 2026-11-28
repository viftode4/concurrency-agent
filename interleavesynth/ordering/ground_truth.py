"""GenMC-based ground truth generation for memory ordering benchmarks."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

from ..passes.genmc import run_genmc_docker as _run_genmc_docker
from ..utils.docker import ensure_docker_image
from ..utils.logging import log as _log
from . import GENMC_IMAGE
from .atoms import (
    FENCE_ORDERINGS,
    LOAD_ORDERINGS,
    ORDERING_STRENGTH,
    RMW_ORDERINGS,
    STORE_ORDERINGS,
    find_atomic_ops,
    mutate_ordering,
    _valid_weakenings,
)
from .schemas import BenchmarkGroundTruth, OpGroundTruth


def generate_ground_truth(source_path: Path) -> BenchmarkGroundTruth:
    """Run GenMC on all mutations to build ground truth."""
    source = source_path.read_text(encoding="utf-8")
    ops = find_atomic_ops(source)
    ext = source_path.suffix.lower()

    _log(f"Generating ground truth for {source_path.name}: {len(ops)} atomic ops")

    _log("  Checking original is clean...", "INFO")
    orig_report = _run_genmc_docker(source, ext, "rc11", GENMC_IMAGE, timeout=120)
    original_clean = not orig_report.found_bug
    if not original_clean:
        _log(f"  WARNING: original has bug: {orig_report.sanitizer_output[:200]}", "WARN")

    gt_ops = []
    total_mutations = 0
    total_runs = 1
    start = time.time()

    for op in ops:
        weakenings = _valid_weakenings(op)
        mutations_result = {}

        for weaker in weakenings:
            mutated_source = mutate_ordering(source, op.line, weaker)
            _log(
                f"  Testing line {op.line} ({op.variable} {op.op_kind}): "
                f"{op.current_ordering} -> {weaker}...",
                "INFO",
            )
            report = _run_genmc_docker(mutated_source, ext, "rc11", GENMC_IMAGE, timeout=120)
            total_runs += 1
            total_mutations += 1

            if report.found_bug:
                mutations_result[weaker] = "bug"
                _log(f"    -> BUG ({report.bug_type.value})", "ERR")
            else:
                mutations_result[weaker] = "safe"
                _log("    -> safe", "OK")

        mutations_result[op.current_ordering] = "safe"

        if op.op_kind == "store":
            candidates = STORE_ORDERINGS
        elif op.op_kind == "load":
            candidates = LOAD_ORDERINGS
        elif op.op_kind == "fence":
            candidates = FENCE_ORDERINGS
        else:
            candidates = RMW_ORDERINGS

        minimum = op.current_ordering
        for ordering in candidates:
            if mutations_result.get(ordering) == "safe":
                minimum = ordering
                break
            if ordering == op.current_ordering:
                minimum = op.current_ordering
                break

        gt_ops.append(OpGroundTruth(
            line=op.line,
            op_kind=op.op_kind,
            variable=op.variable,
            current_ordering=op.current_ordering,
            minimum_safe=minimum,
            mutations=mutations_result,
        ))

    elapsed = time.time() - start
    _log(
        f"Ground truth complete: {total_mutations} mutations, "
        f"{total_runs} GenMC runs, {elapsed:.1f}s",
        "OK",
    )
    return BenchmarkGroundTruth(
        file=source_path.name,
        original_clean=original_clean,
        ops=gt_ops,
        total_mutations=total_mutations,
        total_genmc_runs=total_runs,
        generation_time_s=elapsed,
    )


def generate_ground_truth_dir(bench_dir: Path, output_dir: Path) -> dict:
    """Generate ground truth for all .c files in a directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    all_results = {}

    c_files = sorted(bench_dir.glob("*.c"))
    _log(f"Found {len(c_files)} benchmark files in {bench_dir}")

    for src in c_files:
        gt = generate_ground_truth(src)
        result = asdict(gt)
        all_results[src.name] = result

        gt_file = output_dir / f"{src.stem}.ground_truth.json"
        with open(gt_file, "w") as f:
            json.dump(result, f, indent=2)
        _log(f"Saved {gt_file}", "OK")

    combined_file = output_dir / "ground_truth_all.json"
    with open(combined_file, "w") as f:
        json.dump(all_results, f, indent=2)
    _log(f"Saved combined ground truth to {combined_file}", "OK")

    return all_results
