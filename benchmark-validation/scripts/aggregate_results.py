#!/usr/bin/env python3
"""Aggregate per-bucket evaluation results into protocol-mandated tables.

Reads evaluation JSONs from bucket runs and the benchmark manifest,
then produces the two tables required by benchmark-protocol.md:

Table 1: Detection metrics per bucket per strategy
Table 2: LLM-guided metrics per bucket per strategy

Usage:
    python scripts/aggregate_results.py \\
        --results-dir ../../results/bucket-eval \\
        --manifest ../benchmark_manifest.json \\
        -o ../../results/bucket-eval/protocol_tables.md

    python scripts/aggregate_results.py \\
        --results-dir ../../results/bucket-eval \\
        --format csv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add project root to path for interleavesynth imports
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from interleavesynth.schemas import EvaluationResult


def load_eval_results(
    results_dir: Path,
    eval_file_overrides: dict[str, Path] | None = None,
) -> dict[str, list[EvaluationResult]]:
    """Load evaluation results per bucket from bucket-{a,b,c} subdirectories.

    If an eval_file_overrides entry exists for a bucket, that file is loaded
    instead of the directory glob (used to avoid picking up partial / failed
    eval runs that happen to live in the same folder).
    """
    bucket_results: dict[str, list[EvaluationResult]] = {}
    overrides = eval_file_overrides or {}

    for bucket in ("a", "b", "c"):
        bucket_upper = bucket.upper()
        results: list[EvaluationResult] = []

        override = overrides.get(bucket_upper)
        if override is not None:
            if not override.exists():
                print(f"  [ERROR] --eval-file for {bucket_upper} does not exist: {override}", file=sys.stderr)
                sys.exit(2)
            files_to_load = [override]
        else:
            bucket_dir = results_dir / f"bucket-{bucket}"
            if not bucket_dir.exists():
                continue
            files_to_load = [
                p for p in sorted(bucket_dir.glob("evaluation_*.json"))
                if not p.name.endswith("_meta.json")
            ]

        for json_file in files_to_load:
            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    results.extend(EvaluationResult.model_validate(r) for r in data)
                else:
                    results.append(EvaluationResult.model_validate(data))
            except Exception as e:
                print(f"  [WARN] Failed to load {json_file.name}: {e}", file=sys.stderr)

        if results:
            bucket_results[bucket_upper] = results

    return bucket_results


def compute_bucket_detection(results: list[EvaluationResult]) -> dict[str, dict]:
    """Compute detection metrics per strategy for a bucket.

    A benchmark is credited as "detected" by a strategy if **any** experiment
    (run) of that strategy on that benchmark reports ``bugs_found > 0``. This
    matters because curated runs emit one experiment per (strategy, run) pair
    — with ``num_runs=3`` the same strategy appears 3× per benchmark. Taking
    only the first experiment (as the old implementation did) silently lost
    2/3 of the data.

    Efficiency counters are averaged across the matched experiments per
    benchmark, then averaged across benchmarks.
    """
    strategies: dict[str, dict] = {}

    strat_names: set[str] = set()
    for r in results:
        for exp in r.experiments:
            strat_names.add(exp.strategy)

    for strat in sorted(strat_names):
        tp = fn = fp = tn = 0
        per_bench_execs: list[float] = []
        per_bench_time: list[float] = []
        first_bug_execs_sum = 0.0
        first_bug_time_sum = 0.0
        first_bug_count = 0
        n_benchmarks = 0

        for r in results:
            matching = [e for e in r.experiments if e.strategy == strat]
            if not matching:
                continue

            n_benchmarks += 1
            is_buggy = r.is_buggy()
            found_bug = any((e.bugs_found or 0) > 0 for e in matching)

            if is_buggy and found_bug:
                tp += 1
            elif is_buggy and not found_bug:
                fn += 1
            elif not is_buggy and found_bug:
                fp += 1
            else:
                tn += 1

            per_bench_execs.append(
                sum((e.total_executions or 0) for e in matching) / len(matching)
            )
            per_bench_time.append(
                sum((e.wall_time_s or 0.0) for e in matching) / len(matching)
            )

            # First-bug metrics: take the earliest reported across matching runs
            first_execs_candidates = [
                e.schedules_to_first_bug for e in matching
                if e.schedules_to_first_bug is not None
            ]
            first_time_candidates = [
                e.time_to_first_bug_s for e in matching
                if e.time_to_first_bug_s is not None
            ]
            if first_execs_candidates:
                first_bug_execs_sum += min(first_execs_candidates)
                first_bug_count += 1
            if first_time_candidates:
                first_bug_time_sum += min(first_time_candidates)

        buggy = tp + fn
        clean = tn + fp
        recall = tp / buggy if buggy else 0.0
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        fpr = fp / clean if clean else None
        avg_execs = sum(per_bench_execs) / len(per_bench_execs) if per_bench_execs else 0.0
        avg_time = sum(per_bench_time) / len(per_bench_time) if per_bench_time else 0.0
        avg_first_execs = first_bug_execs_sum / first_bug_count if first_bug_count else None
        avg_first_time = first_bug_time_sum / first_bug_count if first_bug_count else None

        strategies[strat] = {
            "benchmarks": n_benchmarks,
            "buggy": buggy,
            "clean": clean,
            "tp": tp, "fn": fn, "fp": fp, "tn": tn,
            "recall": recall,
            "precision": precision,
            "f1": f1,
            "fpr": fpr,
            "avg_execs": avg_execs,
            "avg_time": avg_time,
            "first_bug_execs": avg_first_execs,
            "first_bug_time": avg_first_time,
        }

    return strategies


def compute_bucket_detection_by_bug_type(
    results: list[EvaluationResult],
) -> dict[str, dict[str, dict]]:
    """Like compute_bucket_detection but partitions benchmarks by known bug type.

    Clean benchmarks (``known_bug_types == []``) are grouped under the key
    ``"clean"``. Buggy benchmarks use their first listed bug type as the key.
    Returns ``{bug_type: {strategy: metrics}}``.
    """
    by_type: dict[str, list[EvaluationResult]] = {}
    for r in results:
        if r.known_bug_types:
            bt = r.known_bug_types[0]
            key = getattr(bt, "value", None) or str(bt).split(".")[-1].lower()
        else:
            key = "clean"
        by_type.setdefault(key, []).append(r)
    return {bt: compute_bucket_detection(rs) for bt, rs in sorted(by_type.items())}


def compute_bucket_llm_metrics(results: list[EvaluationResult]) -> dict[str, dict]:
    """Compute LLM-guided extended metrics per strategy for a bucket.

    Folds multiple experiments per (benchmark, strategy) pair — see the note
    on compute_bucket_detection for the rationale. Type-match rates are
    averaged across runs within a benchmark, then across benchmarks. Counts
    (retries, schema failures, norm fixes, prefix/fallback bugs) are summed
    across all runs so higher num_runs settings do not undercount LLM calls.
    """
    strategies: dict[str, dict] = {}

    strat_names: set[str] = set()
    for r in results:
        for exp in r.experiments:
            strat_names.add(exp.strategy)

    baseline_prefixes = ("stress", "random_delay", "random_controlled", "baseline")

    for strat in sorted(strat_names):
        if any(strat.startswith(bp) for bp in baseline_prefixes):
            continue

        n_benchmarks = 0
        type_match_bench_sum = 0.0
        strict_match_bench_sum = 0.0
        retries = 0
        schema_failures = 0
        norm_fixes = 0
        prefix_bugs = 0
        fallback_bugs = 0

        for r in results:
            matching = [e for e in r.experiments if e.strategy == strat]
            if not matching:
                continue
            n_benchmarks += 1
            type_match_bench_sum += sum(e.type_match_rate for e in matching) / len(matching)
            strict_match_bench_sum += sum(e.strict_type_match_rate for e in matching) / len(matching)
            for e in matching:
                retries += e.llm_retry_attempts
                schema_failures += e.llm_schema_failures
                norm_fixes += e.llm_normalization_fixes
                prefix_bugs += e.bugs_in_prefix
                fallback_bugs += e.bugs_in_fallback

        if n_benchmarks == 0:
            continue

        strategies[strat] = {
            "type_match_hierarchy": type_match_bench_sum / n_benchmarks,
            "type_match_strict": strict_match_bench_sum / n_benchmarks,
            "llm_retries": retries,
            "schema_failures": schema_failures,
            "normalization_fixes": norm_fixes,
            "bugs_in_prefix": prefix_bugs,
            "bugs_in_fallback": fallback_bugs,
        }

    return strategies


def format_detection_table(bucket_data: dict[str, dict[str, dict]]) -> str:
    """Format Table 1: Detection metrics per bucket per strategy."""
    header = (
        "| Bucket | Strategy | Benchmarks | Buggy | Clean | TP | FN | FP | TN "
        "| Recall | Precision | F1 | FPR | Avg Execs | Avg Time | 1st-Bug Execs | 1st-Bug Time |"
    )
    sep = "|" + "|".join(["---"] * 16) + "|"
    rows = [header, sep]

    for bucket in sorted(bucket_data):
        for strat, m in sorted(bucket_data[bucket].items()):
            fpr_str = f"{m['fpr']:.2f}" if m['fpr'] is not None else "N/A"
            fbe_str = f"{m['first_bug_execs']:.0f}" if m['first_bug_execs'] is not None else "N/A"
            fbt_str = f"{m['first_bug_time']:.1f}s" if m['first_bug_time'] is not None else "N/A"
            rows.append(
                f"| {bucket} | {strat} | {m['benchmarks']} | {m['buggy']} | {m['clean']} "
                f"| {m['tp']} | {m['fn']} | {m['fp']} | {m['tn']} "
                f"| {m['recall']:.2f} | {m['precision']:.2f} | {m['f1']:.2f} | {fpr_str} "
                f"| {m['avg_execs']:.0f} | {m['avg_time']:.1f}s | {fbe_str} | {fbt_str} |"
            )

    return "\n".join(rows)


def format_llm_table(bucket_data: dict[str, dict[str, dict]]) -> str:
    """Format Table 2: LLM-guided metrics per bucket per strategy."""
    header = (
        "| Bucket | Strategy | Type Match (Hierarchy) | Type Match (Strict) "
        "| LLM Retries | Schema Failures | Norm Fixes | Bugs in Prefix | Bugs in Fallback |"
    )
    sep = "|" + "|".join(["---"] * 9) + "|"
    rows = [header, sep]

    for bucket in sorted(bucket_data):
        for strat, m in sorted(bucket_data[bucket].items()):
            rows.append(
                f"| {bucket} | {strat} "
                f"| {m['type_match_hierarchy']:.2f} | {m['type_match_strict']:.2f} "
                f"| {m['llm_retries']} | {m['schema_failures']} | {m['normalization_fixes']} "
                f"| {m['bugs_in_prefix']} | {m['bugs_in_fallback']} |"
            )

    return "\n".join(rows)


def format_csv_detection(bucket_data: dict[str, dict[str, dict]]) -> str:
    """CSV version of Table 1."""
    lines = [
        "Bucket,Strategy,Benchmarks,Buggy,Clean,TP,FN,FP,TN,"
        "Recall,Precision,F1,FPR,Avg_Execs,Avg_Time_s,First_Bug_Execs,First_Bug_Time_s"
    ]
    for bucket in sorted(bucket_data):
        for strat, m in sorted(bucket_data[bucket].items()):
            fpr = f"{m['fpr']:.4f}" if m['fpr'] is not None else ""
            fbe = f"{m['first_bug_execs']:.0f}" if m['first_bug_execs'] is not None else ""
            fbt = f"{m['first_bug_time']:.2f}" if m['first_bug_time'] is not None else ""
            lines.append(
                f"{bucket},{strat},{m['benchmarks']},{m['buggy']},{m['clean']},"
                f"{m['tp']},{m['fn']},{m['fp']},{m['tn']},"
                f"{m['recall']:.4f},{m['precision']:.4f},{m['f1']:.4f},{fpr},"
                f"{m['avg_execs']:.0f},{m['avg_time']:.2f},{fbe},{fbt}"
            )
    return "\n".join(lines)


def format_per_bug_type_table(
    by_type_data: dict[str, dict[str, dict[str, dict]]],
) -> str:
    """Format the per-bug-type detection table.

    Input shape: ``{bucket: {bug_type: {strategy: metrics}}}``.
    """
    header = (
        "| Bucket | Bug Type | Strategy | N | TP | FN | FP | TN "
        "| Recall | Precision | F1 |"
    )
    sep = "|" + "|".join(["---"] * 11) + "|"
    rows = [header, sep]

    for bucket in sorted(by_type_data):
        for bug_type in sorted(by_type_data[bucket]):
            for strat, m in sorted(by_type_data[bucket][bug_type].items()):
                rows.append(
                    f"| {bucket} | {bug_type} | {strat} | {m['benchmarks']} "
                    f"| {m['tp']} | {m['fn']} | {m['fp']} | {m['tn']} "
                    f"| {m['recall']:.2f} | {m['precision']:.2f} | {m['f1']:.2f} |"
                )

    return "\n".join(rows)


def _parse_eval_file_override(raw: str) -> tuple[str, Path]:
    if "=" not in raw:
        raise argparse.ArgumentTypeError(
            f"--eval-file expects BUCKET=PATH (e.g. a=bucket-a/evaluation_X.json), got: {raw!r}"
        )
    bucket_raw, path_raw = raw.split("=", 1)
    bucket_key = bucket_raw.strip().upper()
    if bucket_key not in {"A", "B", "C"}:
        raise argparse.ArgumentTypeError(
            f"--eval-file bucket must be one of A/B/C, got: {bucket_raw!r}"
        )
    return bucket_key, Path(path_raw.strip())


def main():
    parser = argparse.ArgumentParser(description="Aggregate bucket evaluation results")
    parser.add_argument(
        "--results-dir", type=Path, required=True,
        help="Directory containing bucket-{a,b,c}/ subdirectories with evaluation JSONs"
    )
    parser.add_argument(
        "--manifest", type=Path, default=None,
        help="Path to benchmark_manifest.json (for metadata, optional)"
    )
    parser.add_argument(
        "--eval-file", action="append", default=[], type=_parse_eval_file_override,
        metavar="BUCKET=PATH",
        help=(
            "Override the per-bucket evaluation file (skips the glob). "
            "Repeat for multiple buckets, e.g. "
            "--eval-file a=bucket-a/evaluation_20260410_032057.json "
            "--eval-file b=bucket-b/evaluation_20260410_partial.json"
        ),
    )
    parser.add_argument(
        "--per-bug-type", action="store_true",
        help="Emit an additional table with detection metrics grouped by bug type",
    )
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="Output file path (default: stdout)"
    )
    parser.add_argument(
        "--format", choices=["markdown", "csv", "both"], default="markdown",
        help="Output format (default: markdown)"
    )
    args = parser.parse_args()

    eval_overrides = dict(args.eval_file) if args.eval_file else None

    # Load results
    bucket_results = load_eval_results(args.results_dir, eval_file_overrides=eval_overrides)
    if not bucket_results:
        print("No evaluation results found.", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded results for buckets: {', '.join(sorted(bucket_results))}", file=sys.stderr)
    for b, results in sorted(bucket_results.items()):
        print(f"  Bucket {b}: {len(results)} benchmarks", file=sys.stderr)

    # Compute metrics
    detection_data: dict[str, dict[str, dict]] = {}
    llm_data: dict[str, dict[str, dict]] = {}
    by_bug_type_data: dict[str, dict[str, dict[str, dict]]] = {}

    for bucket, results in sorted(bucket_results.items()):
        detection_data[bucket] = compute_bucket_detection(results)
        llm_data[bucket] = compute_bucket_llm_metrics(results)
        if args.per_bug_type:
            by_bug_type_data[bucket] = compute_bucket_detection_by_bug_type(results)

    # Format output
    sections = []

    if args.format in ("markdown", "both"):
        sections.append("# Benchmark Protocol — Evaluation Results\n")
        sections.append("## Table 1: Detection Metrics (per Bucket, per Strategy)\n")
        sections.append(format_detection_table(detection_data))
        sections.append("\n\n## Table 2: LLM-Guided Metrics (per Bucket, per Strategy)\n")
        sections.append(format_llm_table(llm_data))
        if args.per_bug_type:
            sections.append("\n\n## Table 3: Detection Metrics by Bug Type (per Bucket, per Strategy)\n")
            sections.append(format_per_bug_type_table(by_bug_type_data))
        sections.append("")

    if args.format in ("csv", "both"):
        if args.format == "both":
            sections.append("\n---\n\n## CSV Export (Table 1)\n\n```csv")
        sections.append(format_csv_detection(detection_data))
        if args.format == "both":
            sections.append("```")

    output_text = "\n".join(sections)

    if args.output:
        args.output.write_text(output_text, encoding="utf-8")
        print(f"Written to {args.output}", file=sys.stderr)
    else:
        print(output_text)


if __name__ == "__main__":
    main()
