#!/usr/bin/env python3
"""Run bucket evaluation with per-benchmark pass selection.

This script is the curated entrypoint for the benchmark-validation suite.
Instead of forcing the same pass family onto every file, it picks passes
per benchmark from the sidecar truth metadata plus lightweight source
feature checks so that:

- weak-memory litmus tests run memory-model passes only
- deadlock programs run schedule-based passes only
- data-race programs avoid irrelevant model checking
- clean files are routed by source shape (atomics vs pthread sync)

Outputs mirror the standard evaluator JSON format so the existing
aggregation pipeline still works.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from interleavesynth.evaluator import evaluate_benchmark
from interleavesynth.config import load_config
from interleavesynth.schemas import BugType, EvaluationResult


BUG_FAMILY_PASSES: dict[BugType, list[str]] = {
    BugType.DATA_RACE: ["tsan", "probabilistic"],
    BugType.ATOMICITY_VIOLATION: ["tsan", "controlled", "probabilistic"],
    BugType.ORDER_VIOLATION: ["tsan", "controlled", "probabilistic"],
    BugType.ASSERTION_VIOLATION: ["tsan", "controlled", "probabilistic"],
    BugType.DEADLOCK: ["controlled", "probabilistic"],
    BugType.WEAK_MEMORY: ["genmc", "nidhugg"],
    BugType.UNINITIALIZED_READ: ["tsan", "probabilistic"],
    BugType.THREAD_LEAK: ["tsan"],
    BugType.UNKNOWN: ["tsan", "controlled", "probabilistic"],
}

THREAD_TOKENS = (
    "pthread_create",
    "pthread_join",
)
SYNC_TOKENS = (
    "pthread_mutex_",
    "pthread_cond_",
    "pthread_rwlock_",
    "pthread_barrier_",
    "pthread_spin_",
)
ATOMIC_TOKENS = (
    "_Atomic",
    "atomic_",
    "memory_order_",
    "<stdatomic.h>",
)


@dataclass(frozen=True)
class BenchmarkPlan:
    benchmark: str
    bucket: str
    bug_types: list[str]
    passes: list[str]
    rationale: str


PRIMARY_FAMILY_TYPES = {
    BugType.DATA_RACE,
    BugType.ATOMICITY_VIOLATION,
    BugType.ORDER_VIOLATION,
    BugType.ASSERTION_VIOLATION,
    BugType.DEADLOCK,
    BugType.WEAK_MEMORY,
}


def _load_truth_bug_types(source: Path) -> list[BugType]:
    truth_path = source.with_suffix(".truth.json")
    if not truth_path.exists():
        return []
    try:
        data = json.loads(truth_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    bug_types: list[BugType] = []
    for raw in data.get("known_bug_types", []):
        try:
            bug_types.append(BugType(raw))
        except ValueError:
            continue
    return bug_types


def _resolve_source_path(source: Path) -> Path:
    """Follow bucket-a pointer files on platforms where symlinks became text files."""
    text = source.read_text(encoding="utf-8", errors="replace").strip()
    if "\n" not in text and text.endswith((".c", ".cc", ".cpp", ".go")):
        candidate = (source.parent / text).resolve()
        if candidate.exists():
            return candidate
    return source


def _detect_source_features(source: Path) -> tuple[bool, bool]:
    text = _resolve_source_path(source).read_text(encoding="utf-8", errors="replace")
    has_atomics = any(token in text for token in ATOMIC_TOKENS)
    has_threading = any(token in text for token in THREAD_TOKENS)
    has_sync = any(token in text for token in SYNC_TOKENS)
    return has_atomics, (has_threading or has_sync)


def _ordered_unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def build_plan(source: Path, bucket: str) -> BenchmarkPlan:
    truth_bugs = _load_truth_bug_types(source)
    has_atomics, has_sync = _detect_source_features(source)
    routable_bugs = [bt for bt in truth_bugs if bt in PRIMARY_FAMILY_TYPES]

    if routable_bugs:
        routed: list[str] = []
        for bug in routable_bugs:
            routed.extend(BUG_FAMILY_PASSES.get(bug, BUG_FAMILY_PASSES[BugType.UNKNOWN]))
        passes = _ordered_unique(routed)
        rationale = "truth-driven"
    else:
        if has_atomics:
            passes = ["genmc", "nidhugg"]
            rationale = "source-shaped-atomics"
        elif has_sync:
            passes = ["tsan", "controlled", "probabilistic"]
            rationale = "source-shaped-threaded"
        else:
            passes = ["tsan"]
            rationale = "source-shaped-fallback"

    # If a file is truth-labeled weak-memory, do not mix in schedule passes just
    # because it happens to use pthread_create to spawn threads.
    if routable_bugs and all(bt == BugType.WEAK_MEMORY for bt in routable_bugs):
        passes = ["genmc", "nidhugg"]
        rationale = "truth-driven-weak-memory"

    return BenchmarkPlan(
        benchmark=source.name,
        bucket=bucket.upper(),
        bug_types=[bt.value for bt in truth_bugs],
        passes=passes,
        rationale=rationale,
    )


def _bucket_sources(bucket_dir: Path) -> list[Path]:
    return sorted(bucket_dir.glob("*.c"))


def run_bucket(
    bucket: str,
    benchmark_dir: Path,
    output_dir: Path,
    rounds: int,
    schedules: int,
    num_runs: int,
    skip_llm: bool,
    skip_baselines: bool,
    limit: int | None,
    dry_run: bool,
) -> tuple[list[EvaluationResult], list[BenchmarkPlan]]:
    sources = _bucket_sources(benchmark_dir)
    if limit is not None:
        sources = sources[:limit]

    plans = [build_plan(source, bucket) for source in sources]
    results: list[EvaluationResult] = []

    if dry_run:
        return results, plans

    output_dir.mkdir(parents=True, exist_ok=True)

    for plan, source in zip(plans, sources, strict=True):
        exec_source = _resolve_source_path(source)
        print(
            f"[CURATED] {bucket.upper()} {source.name}: "
            f"bug_types={plan.bug_types or ['clean']} passes={plan.passes} ({plan.rationale})"
        )
        result = evaluate_benchmark(
            exec_source,
            max_rounds=rounds,
            num_schedules=schedules,
            num_runs=num_runs,
            skip_llm=skip_llm,
            skip_baselines=skip_baselines,
            passes=plan.passes,
        )
        result.benchmark = source.name
        result.known_bug_types = _load_truth_bug_types(source)
        _validate_result_or_raise(result, plan, skip_llm=skip_llm, skip_baselines=skip_baselines)
        results.append(result)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    payload = [r.model_dump() for r in results]
    (output_dir / f"evaluation_{timestamp}.json").write_text(
        json.dumps(payload, indent=2, default=str),
        encoding="utf-8",
    )
    (output_dir / f"evaluation_{timestamp}_meta.json").write_text(
        json.dumps(
            {
                "timestamp": timestamp,
                "bucket": bucket.upper(),
                "benchmark_dir": str(benchmark_dir),
                "rounds": rounds,
                "schedules": schedules,
                "num_runs": num_runs,
                "skip_llm": skip_llm,
                "skip_baselines": skip_baselines,
                "plans": [asdict(plan) for plan in plans],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return results, plans


def _matching_experiments(result: EvaluationResult, strategy: str) -> list:
    return [exp for exp in result.experiments if exp.strategy == strategy]


def _validate_result_or_raise(
    result: EvaluationResult,
    plan: BenchmarkPlan,
    skip_llm: bool,
    skip_baselines: bool,
) -> None:
    cfg = load_config()

    expected_llm = {
        "tsan": "llm_guided",
        "controlled": "llm_controlled",
        "probabilistic": "probabilistic",
        "genmc": "llm_genmc",
        "nidhugg": "llm_nidhugg",
    }

    if not result.experiments:
        raise RuntimeError(f"{plan.benchmark}: produced no experiment results")

    for pass_name in plan.passes:
        if not skip_llm:
            strat = expected_llm[pass_name]
            matches = _matching_experiments(result, strat)
            if not matches:
                raise RuntimeError(f"{plan.benchmark}: missing LLM result for pass {pass_name}")
            if any(exp.total_schedules <= 0 for exp in matches):
                raise RuntimeError(f"{plan.benchmark}: LLM pass {pass_name} produced zero schedules")

        if skip_baselines:
            continue

        if pass_name == "tsan":
            if "stress" in cfg.baselines.enabled:
                matches = _matching_experiments(result, "stress")
                if not matches or any(exp.total_schedules <= 0 for exp in matches):
                    raise RuntimeError(f"{plan.benchmark}: stress baseline missing/empty")
            if "random_delay" in cfg.baselines.enabled:
                matches = _matching_experiments(result, "random")
                if not matches or any(exp.total_schedules <= 0 for exp in matches):
                    raise RuntimeError(f"{plan.benchmark}: random-delay baseline missing/empty")
            if "pct" in cfg.baselines.enabled:
                matches = _matching_experiments(result, "pct")
                if not matches or any(exp.total_schedules <= 0 for exp in matches):
                    raise RuntimeError(f"{plan.benchmark}: pct baseline missing/empty")
        elif pass_name == "controlled" and "random_controlled" in cfg.baselines.enabled:
            matches = _matching_experiments(result, "random_controlled")
            if not matches or any(exp.total_schedules <= 0 for exp in matches):
                raise RuntimeError(f"{plan.benchmark}: random-controlled baseline missing/empty")
        elif pass_name == "probabilistic" and "random_probabilistic" in cfg.baselines.enabled:
            matches = _matching_experiments(result, "random_probabilistic")
            if not matches or any(exp.total_schedules <= 0 for exp in matches):
                raise RuntimeError(f"{plan.benchmark}: random-probabilistic baseline missing/empty")
        elif pass_name == "genmc" and "genmc_blind" in cfg.baselines.enabled:
            matches = _matching_experiments(result, "genmc_blind")
            if not matches or any(exp.total_schedules <= 0 for exp in matches):
                raise RuntimeError(f"{plan.benchmark}: genmc blind baseline missing/empty")
        elif pass_name == "nidhugg" and "nidhugg_blind" in cfg.baselines.enabled:
            matches = _matching_experiments(result, "nidhugg_blind")
            if not matches or any(exp.total_schedules <= 0 for exp in matches):
                raise RuntimeError(f"{plan.benchmark}: nidhugg blind baseline missing/empty")


def _preflight_docker_or_raise(plans_by_bucket: dict[str, list[BenchmarkPlan]]) -> None:
    cfg = load_config()

    needed_passes = {
        pass_name
        for plans in plans_by_bucket.values()
        for plan in plans
        for pass_name in plan.passes
    }

    needed_images: dict[str, str] = {}
    if needed_passes & {"tsan", "controlled", "probabilistic"}:
        needed_images["gcc/toolchain"] = cfg.docker.gcc_image
    if "genmc" in needed_passes:
        needed_images["genmc"] = cfg.docker.genmc_image
    if "nidhugg" in needed_passes:
        needed_images["nidhugg"] = cfg.docker.nidhugg_image

    try:
        subprocess.run(
            ["docker", "info", "--format", "{{json .ServerVersion}}"],
            check=True,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except FileNotFoundError as e:
        raise RuntimeError("docker CLI is not installed or not on PATH") from e
    except subprocess.CalledProcessError as e:
        detail = e.stderr.strip() or e.stdout.strip()
        raise RuntimeError(f"docker daemon is unavailable: {detail}") from e

    for label, image in needed_images.items():
        inspect = subprocess.run(
            ["docker", "image", "inspect", image],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if inspect.returncode != 0:
            raise RuntimeError(
                f"required Docker image missing for {label}: {image}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Curated per-benchmark bucket evaluation runner")
    parser.add_argument("buckets", nargs="*", choices=["a", "b", "c"], help="Buckets to run (default: a b c)")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--schedules", type=int, default=5)
    parser.add_argument("--num-runs", type=int, default=3)
    parser.add_argument("--skip-llm", action="store_true")
    parser.add_argument("--skip-baselines", action="store_true")
    parser.add_argument("--limit", type=int, default=None, help="Only run the first N files per bucket")
    parser.add_argument("--out-base", default="results/bucket-eval", help="Base output directory")
    parser.add_argument("--dry-run", action="store_true", help="Print per-file pass routing without executing")
    parser.add_argument("--skip-preflight", action="store_true", help="Skip Docker/image preflight checks")
    parser.add_argument("--benchmark-dir", default=None, help="Override benchmark directory (only valid when running a single bucket)")
    args = parser.parse_args()

    buckets = args.buckets or ["a", "b", "c"]
    if args.benchmark_dir and len(buckets) != 1:
        print("[ERROR] --benchmark-dir requires exactly one bucket to be specified", file=sys.stderr)
        return 1

    out_base = PROJECT_ROOT / args.out_base
    all_plans: dict[str, list[dict]] = {}
    plans_by_bucket: dict[str, list[BenchmarkPlan]] = {}

    for bucket in buckets:
        benchmark_dir = Path(args.benchmark_dir) if args.benchmark_dir else PROJECT_ROOT / "benchmark-validation" / f"bucket-{bucket}"
        if not benchmark_dir.exists():
            print(f"[ERROR] Missing bucket directory: {benchmark_dir}", file=sys.stderr)
            return 1
        sources = _bucket_sources(benchmark_dir)
        if args.limit is not None:
            sources = sources[:args.limit]
        plans_by_bucket[bucket.upper()] = [build_plan(source, bucket) for source in sources]

    if not args.dry_run and not args.skip_preflight:
        _preflight_docker_or_raise(plans_by_bucket)

    for bucket in buckets:
        benchmark_dir = Path(args.benchmark_dir) if args.benchmark_dir else PROJECT_ROOT / "benchmark-validation" / f"bucket-{bucket}"
        output_dir = out_base / f"bucket-{bucket}"
        _, plans = run_bucket(
            bucket=bucket,
            benchmark_dir=benchmark_dir,
            output_dir=output_dir,
            rounds=args.rounds,
            schedules=args.schedules,
            num_runs=args.num_runs,
            skip_llm=args.skip_llm,
            skip_baselines=args.skip_baselines,
            limit=args.limit,
            dry_run=args.dry_run,
        )
        all_plans[bucket.upper()] = [asdict(plan) for plan in plans]

    if args.dry_run:
        print(json.dumps(all_plans, indent=2))
    elif set(buckets) == {"a", "b", "c"}:
        agg_cmd = [
            sys.executable,
            str(SCRIPT_DIR / "aggregate_results.py"),
            "--results-dir",
            str(out_base),
            "--manifest",
            str(PROJECT_ROOT / "benchmark-validation" / "benchmark_manifest.json"),
            "-o",
            str(out_base / "protocol_tables.md"),
        ]
        print("[CURATED] Aggregating protocol tables...")
        subprocess.run(agg_cmd, check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
