"""Autonomous repair of memory ordering bugs using GenMC verification."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

from ..llm import call_llm, extract_json
from ..passes.genmc import run_genmc_docker as _run_genmc_docker
from ..prompts import ORDERING_REPAIR, ORDERING_REPAIR_RETRY
from ..utils.docker import ensure_docker_image
from ..utils.logging import log as _log
from . import GENMC_IMAGE
from .schemas import RepairResult


def repair_file(source_path: Path, max_rounds: int = 3, memory_model: str = "rc11") -> RepairResult:
    """Attempt to automatically repair ordering bugs in a C file.

    1. Run GenMC on original -> confirm bug
    2. LLM reads code + error -> predicts fix
    3. Apply fix, run GenMC -> check if fixed
    4. If still buggy, feed error back to LLM and retry
    """
    source = source_path.read_text(encoding="utf-8")
    ext = source_path.suffix.lower()
    start = time.time()

    _log(f"=== Repairing {source_path.name} ===", "INFO")
    _log("  Checking original for bugs...", "INFO")
    orig_report = _run_genmc_docker(source, ext, memory_model, GENMC_IMAGE, timeout=120)

    if not orig_report.found_bug:
        _log("  No bug found in original -- nothing to repair.", "OK")
        return RepairResult(
            file=source_path.name,
            original_has_bug=False,
            repaired=False,
            rounds=0,
            wall_time_s=time.time() - start,
        )

    _log(f"  Bug confirmed: {orig_report.bug_type.value}", "ERR")
    bug_report = orig_report.sanitizer_output
    current_source = source
    previous_fix = None

    for round_num in range(1, max_rounds + 1):
        _log(f"  Round {round_num}/{max_rounds}: asking LLM for fix...", "INFO")

        try:
            if round_num == 1:
                prompt = ORDERING_REPAIR.format(
                    source_code=current_source,
                    bug_report=bug_report,
                )
            else:
                prompt = ORDERING_REPAIR_RETRY.format(
                    source_code=source,
                    previous_fix=previous_fix,
                    bug_report=bug_report,
                )
            response = call_llm(prompt, timeout=900)
            data = extract_json(response)
        except Exception as e:
            _log(f"  LLM call failed: {e}", "ERR")
            continue

        fixed_source = data.get("fixed_source", "")
        fixes = data.get("fixes", [])

        if not fixed_source:
            _log("  LLM returned no fixed_source", "WARN")
            continue

        previous_fix = fixed_source

        for fix in fixes:
            _log(
                f"    L{fix.get('line', '?')}: {fix.get('old_ordering', '?')} "
                f"-> {fix.get('new_ordering', '?')} ({fix.get('operation', '')})",
                "INFO",
            )

        _log("  Verifying fix with GenMC...", "INFO")
        fix_report = _run_genmc_docker(fixed_source, ext, memory_model, GENMC_IMAGE, timeout=120)

        if not fix_report.found_bug:
            _log(f"  REPAIRED in round {round_num}!", "OK")
            return RepairResult(
                file=source_path.name,
                original_has_bug=True,
                repaired=True,
                rounds=round_num,
                fixes=fixes,
                fixed_source=fixed_source,
                original_bug_report=orig_report.sanitizer_output,
                final_genmc_output=fix_report.sanitizer_output,
                wall_time_s=time.time() - start,
            )

        _log(f"  Fix insufficient: GenMC still finds {fix_report.bug_type.value}", "WARN")
        bug_report = fix_report.sanitizer_output

    _log(f"  Failed to repair after {max_rounds} rounds", "ERR")
    return RepairResult(
        file=source_path.name,
        original_has_bug=True,
        repaired=False,
        rounds=max_rounds,
        original_bug_report=orig_report.sanitizer_output,
        wall_time_s=time.time() - start,
    )


def repair_directory(bench_dir: Path, output_dir: Path, max_rounds: int = 3, memory_model: str = "rc11") -> dict:
    """Repair all buggy .c files in a directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    c_files = sorted(bench_dir.glob("*.c"))
    _log(f"Found {len(c_files)} files in {bench_dir}")

    results = {}
    total_buggy = 0
    total_repaired = 0

    for src in c_files:
        result = repair_file(src, max_rounds, memory_model)
        results[src.name] = asdict(result)

        if result.original_has_bug:
            total_buggy += 1
            if result.repaired:
                total_repaired += 1
                fixed_path = output_dir / f"{src.stem}_fixed.c"
                with open(fixed_path, "w", encoding="utf-8") as f:
                    f.write(result.fixed_source)
                _log(f"  Saved fixed source to {fixed_path}", "OK")

    results_file = output_dir / "repair_results.json"
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 60)
    print("AUTONOMOUS REPAIR RESULTS")
    print("=" * 60)
    print(f"{'File':<25} {'Bug?':>6} {'Fixed?':>7} {'Rounds':>7}")
    print("-" * 60)
    for name, r in sorted(results.items()):
        bug = "YES" if r["original_has_bug"] else "no"
        fixed = "YES" if r["repaired"] else ("FAIL" if r["original_has_bug"] else "-")
        rounds = str(r["rounds"]) if r["original_has_bug"] else "-"
        print(f"{name:<25} {bug:>6} {fixed:>7} {rounds:>7}")
    print("-" * 60)
    print(f"Total: {total_repaired}/{total_buggy} bugs repaired")
    print("=" * 60 + "\n")

    _log(f"Saved results to {results_file}", "OK")
    return results
