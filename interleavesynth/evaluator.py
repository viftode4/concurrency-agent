"""Benchmark evaluation: run all strategies, compare metrics, output tables and JSON."""

from __future__ import annotations

import json
import traceback
from datetime import datetime
from pathlib import Path
from typing import Callable

from .config import Config, load_config
from .passes import get_pass_class
from .ground_truth import load_ground_truth_with_explanation
from .instrumenter import detect_language
from .schemas import BugType, EvaluationResult, ExperimentResult
from .metrics import (
    compute_classification_metrics,
    compute_detection_metrics,
    format_classification_table,
    format_detection_table,
)
from .triage import ROUTING_TABLE
from .utils.logging import log as _log

RANDOM_SEEDS = [42, 123, 456]


def _load_truth_metadata(source_path: Path) -> list[BugType]:
    """Load per-benchmark ground-truth metadata from a sidecar JSON file.

    Looks for a JSON file with the same stem and an extra '.truth.json' suffix,
    e.g. 'deadlock01_bad.c' → 'deadlock01_bad.truth.json'.
    Expected format:
      {
        "known_bug_types": ["deadlock", "data_race"],
        "...": "..."
      }
    """
    truth_file = source_path.with_suffix("")  # strip .c / .go
    truth_file = truth_file.with_name(truth_file.name + ".truth.json")

    if not truth_file.exists():
        return []

    try:
        data = json.loads(truth_file.read_text(encoding="utf-8"))
    except Exception:
        return []

    raw_types = data.get("known_bug_types") or []
    bug_types: list[BugType] = []
    for name in raw_types:
        try:
            bug_types.append(BugType(name))
        except ValueError:
            # Ignore unknown labels to keep evaluation robust.
            continue
    return bug_types


def _bug_type_matches_truth(found: BugType, truth_types: list[BugType]) -> bool:
    """Return whether a detected bug type is compatible with ground truth.

    We treat atomicity violations and data races as compatible labels for
    benchmark-level detection accounting, because TSan commonly reports these
    symptoms as data races even when the benchmark is categorized as atomicity.
    """
    truth = set(truth_types)
    if found in truth:
        return True
    if found == BugType.DATA_RACE and BugType.ATOMICITY_VIOLATION in truth:
        return True
    if found == BugType.ATOMICITY_VIOLATION and BugType.DATA_RACE in truth:
        return True
    return False



def _run_strategy(
    name: str,
    runner_fn: Callable[[], ExperimentResult | list[ExperimentResult]],
    experiments: list[ExperimentResult],
) -> None:
    """Run a strategy, log the result, and append to experiments."""
    _log(f"Running {name}...", "INFO")
    try:
        result = runner_fn()
        if isinstance(result, list):
            experiments.extend(result)
            for r in result:
                _log(
                    f"{r.strategy}: {r.bugs_found} bugs in {r.total_schedules} schedules",
                    "OK" if r.bugs_found > 0 else "WARN",
                )
        else:
            experiments.append(result)
            _log(
                f"{name}: {result.bugs_found} bugs in {result.total_schedules} schedules",
                "OK" if result.bugs_found > 0 else "WARN",
            )
    except Exception as e:
        _log(f"{name} failed: {e}\n{traceback.format_exc()}", "ERR")


def _build_eval_config(
    passes: list[str],
    max_rounds: int = 5,
    num_runs: int = 10,
    num_schedules: int = 10,
) -> Config:
    """Build a Config for evaluation with the specified passes and settings."""
    config = load_config()
    data = config.model_dump()
    data["pipeline"]["passes"] = passes
    data["pipeline"]["max_rounds"] = max_rounds
    data["pipeline"]["stop_on_first_bug"] = False
    data["passes"]["tsan"]["runs_per_round"] = num_runs
    data["passes"]["controlled"]["runs_per_round"] = num_runs
    data["passes"]["probabilistic"]["num_samples"] = num_schedules
    data["baselines"]["random_schedules"] = num_schedules
    return Config.model_validate(data)


def evaluate_benchmark(
    source_path: str | Path,
    max_rounds: int = 5,
    num_schedules: int = 10,
    num_runs: int = 10,
    skip_llm: bool = False,
    skip_baselines: bool = False,
    passes: list[str] | None = None,
    # Legacy skip flags (backward compat)
    skip_delay: bool = False,
    skip_controlled: bool = False,
    skip_unified: bool = False,
    skip_genmc: bool = True,
) -> EvaluationResult:
    """Evaluate a single benchmark with configured passes.

    Each pass runs its LLM-guided mode (unless skip_llm) and its baselines
    (unless skip_baselines). This is the same as running the pipeline but
    with evaluation metrics.

    Args:
        passes: List of pass names to evaluate. If None, uses legacy skip flags
                to determine which passes to run.
    """
    source_path = Path(source_path)
    language = detect_language(source_path)
    _log(f"Evaluating: {source_path.name} ({language.value})")

    experiments: list[ExperimentResult] = []

    # Determine which passes to run
    if passes is not None:
        pass_names = passes
    else:
        # Legacy: build pass list from skip flags
        pass_names = []
        if not skip_delay:
            pass_names.append("tsan")
        if not skip_controlled:
            pass_names.append("controlled")
        if not skip_unified and "tsan" not in pass_names:
            pass_names.append("tsan")
        if not skip_unified and "controlled" not in pass_names:
            pass_names.append("controlled")
        if not skip_genmc:
            pass_names.append("genmc")

    config = _build_eval_config(pass_names, max_rounds, num_runs, num_schedules)

    # Run each pass with LLM + baselines
    for pass_name in pass_names:
        try:
            pass_cls = get_pass_class(pass_name)
        except ValueError as e:
            _log(str(e), "ERR")
            continue

        pass_instance = pass_cls(config)

        if not skip_llm:
            _run_strategy(
                f"LLM-guided {pass_name}",
                lambda p=pass_instance: p.run(source_path, language),
                experiments,
            )

        if not skip_baselines:
            _run_strategy(
                f"{pass_name} baselines",
                lambda p=pass_instance: p.run_baselines(source_path, language),
                experiments,
            )

    # Compute type_match_rate and strict_type_match_rate per experiment
    for exp in experiments:
        matched = [r for r in exp.bug_reports if r.found_bug and r.type_match is not None]
        if matched:
            exp.type_match_rate = sum(1 for r in matched if r.type_match) / len(matched)
        strict = [r for r in exp.bug_reports if r.found_bug and r.strict_type_match is not None]
        if strict:
            exp.strict_type_match_rate = sum(1 for r in strict if r.strict_type_match) / len(strict)

    truth_info = load_ground_truth_with_explanation(source_path)
    result = EvaluationResult(
        benchmark=source_path.name,
        language=language,
        known_bug_types=truth_info.bug_types,
        experiments=experiments,
    )
    _print_comparison(result, explanation=truth_info.explanation)
    return result


def _print_comparison(result: EvaluationResult, explanation: str = "") -> None:
    """Print a comparison table of all strategies."""
    print(f"\n{'=' * 110}")
    print(f"  Benchmark: {result.benchmark} ({result.language.value})")
    if explanation:
        print(f"  Ground truth: {explanation}")
    print(f"{'=' * 110}")
    print(
        f"{'Strategy':<25} {'Sched':>6} {'Execs':>6} {'Bugs':>5} "
        f"{'1stBug':>7} {'1stRnd':>7} {'T2Bug':>6} {'Time':>6} "
        f"{'Retry':>6} {'Pfx/Fbk':>8}"
    )
    print(f"{'-' * 110}")

    for exp in result.experiments:
        first = str(exp.schedules_to_first_bug) if exp.schedules_to_first_bug else "-"
        rnd = str(exp.first_bug_round) if exp.first_bug_round else "-"
        t2b = f"{exp.time_to_first_bug_s:.1f}" if exp.time_to_first_bug_s is not None else "-"
        execs = str(exp.total_executions) if exp.total_executions else "-"
        retries = str(exp.llm_retry_attempts) if exp.llm_retry_attempts else "-"
        pfx_fbk = f"{exp.bugs_in_prefix}/{exp.bugs_in_fallback}" if (exp.bugs_in_prefix or exp.bugs_in_fallback) else "-"
        print(
            f"{exp.strategy:<25} {exp.total_schedules:>6} {execs:>6} "
            f"{exp.bugs_found:>5} {first:>7} {rnd:>7} {t2b:>6} "
            f"{exp.wall_time_s:>6.1f} {retries:>6} {pfx_fbk:>8}"
        )

    # If ground-truth bug types are present, print basic TP/FP indicators.
    if result.known_bug_types:
        print("\nGround truth bug types:", ", ".join(bt.value for bt in result.known_bug_types))
        for exp in result.experiments:
            any_bug = any(br.found_bug for br in exp.bug_reports)
            any_correct = any(
                br.found_bug and _bug_type_matches_truth(br.bug_type, result.known_bug_types)
                for br in exp.bug_reports
            )
            status = "TP" if any_correct else ("FN" if result.known_bug_types and not any_bug else "-")
            print(f"  [{exp.strategy}] detection={status}")
    print()


def evaluate_all(
    benchmark_dir: str | Path,
    output_dir: str | Path = "results",
    max_rounds: int = 5,
    num_schedules: int = 10,
    num_runs: int = 10,
    skip_llm: bool = False,
    skip_baselines: bool = False,
    passes: list[str] | None = None,
    # Legacy skip flags
    skip_delay: bool = False,
    skip_controlled: bool = False,
    skip_unified: bool = False,
    skip_genmc: bool = True,
) -> list[EvaluationResult]:
    """Evaluate all benchmarks in a directory."""
    benchmark_dir = Path(benchmark_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    sources = sorted(
        list(benchmark_dir.glob("*.c"))
        + list(benchmark_dir.glob("*.cpp"))
        + list(benchmark_dir.glob("*.cc"))
        + list(benchmark_dir.glob("*.go"))
    )

    if not sources:
        _log(f"No benchmark files found in {benchmark_dir}", "ERR")
        return []

    _log(f"Found {len(sources)} benchmarks in {benchmark_dir}")
    results: list[EvaluationResult] = []

    for source in sources:
        # Route to correct passes based on ground-truth bug type
        truth_bugs = _load_truth_metadata(source)
        if truth_bugs and passes is not None:
            routed_passes: set[str] = set()
            for bt in truth_bugs:
                route = ROUTING_TABLE.get(bt)
                if route is not None:
                    routed_passes.update(route)
            if routed_passes:
                passes_for_file = [p for p in passes if p in routed_passes]
                if not passes_for_file:
                    passes_for_file = passes  # fallback if no overlap
            else:
                passes_for_file = passes
        else:
            passes_for_file = passes  # clean files or no passes specified: run all

        _log(f"{source.name}: bug_types={[b.value for b in truth_bugs]} -> passes={passes_for_file}")

        try:
            result = evaluate_benchmark(
                source,
                max_rounds=max_rounds,
                num_schedules=num_schedules,
                num_runs=num_runs,
                skip_llm=skip_llm,
                skip_baselines=skip_baselines,
                passes=passes_for_file,
                skip_delay=skip_delay,
                skip_controlled=skip_controlled,
                skip_unified=skip_unified,
                skip_genmc=skip_genmc,
            )
            results.append(result)
        except Exception as e:
            _log(f"Failed to evaluate {source.name}: {e}", "ERR")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = output_dir / f"evaluation_{timestamp}.json"
    output_file.write_text(
        json.dumps([r.model_dump() for r in results], indent=2, default=str),
        encoding="utf-8",
    )
    _log(f"Results saved to {output_file}", "OK")

    # Write config metadata sidecar for reproducibility
    meta_file = output_dir / f"evaluation_{timestamp}_meta.json"
    meta_file.write_text(
        json.dumps({
            "timestamp": timestamp,
            "benchmark_dir": str(benchmark_dir),
            "config": {
                "max_rounds": max_rounds,
                "num_schedules": num_schedules,
                "num_runs": num_runs,
                "passes": passes,
                "skip_llm": skip_llm,
                "skip_baselines": skip_baselines,
            },
        }, indent=2),
        encoding="utf-8",
    )
    _log(f"Config metadata saved to {meta_file}", "OK")

    _print_summary(results)
    _print_metrics(results)
    return results


def _print_summary(results: list[EvaluationResult]) -> None:
    """Print an overall summary table across all benchmarks."""
    has_genmc = any(
        exp.strategy in ("llm_genmc", "genmc_blind")
        for r in results for exp in r.experiments
    )

    print(f"\n{'=' * 145}")
    print("  OVERALL SUMMARY")
    print(f"{'=' * 145}")
    header = (
        f"{'Benchmark':<25} {'Lang':>4} "
        f"{'LLM-D':>6} {'Rand':>6} {'PCT':>5} {'Stress':>7} "
        f"{'LLM-C':>6} {'Rand-C':>7} "
        f"{'LLM-U':>6} {'Rand-U':>7}"
    )
    sep = (
        f"{'-' * 25} {'-' * 4} "
        f"{'-' * 6} {'-' * 6} {'-' * 5} {'-' * 7} "
        f"{'-' * 6} {'-' * 7} "
        f"{'-' * 6} {'-' * 7}"
    )
    if has_genmc:
        header += f" {'LLM-G':>6} {'Blind':>6}"
        sep += f" {'-' * 6} {'-' * 6}"
    print(header)
    print(sep)

    _STRATEGY_COLS = {
        "llm_guided": "llm_bugs",
        "pct": "pct_bugs",
        "stress": "stress_bugs",
        "llm_controlled": "ctrl_bugs",
        "random_controlled": "rand_ctrl_bugs",
        "llm_unified": "unified_bugs",
        "random_unified": "rand_unified_bugs",
        "llm_genmc": "genmc_bugs",
        "genmc_blind": "genmc_blind_bugs",
    }

    for result in results:
        cols = {v: "-" for v in _STRATEGY_COLS.values()}
        cols["rand_bugs"] = "-"
        rand_exps = []

        for exp in result.experiments:
            if exp.strategy in _STRATEGY_COLS:
                cols[_STRATEGY_COLS[exp.strategy]] = str(exp.bugs_found)
            elif exp.strategy.startswith("random(seed="):
                rand_exps.append(exp)

        if rand_exps:
            avg = sum(e.bugs_found for e in rand_exps) / len(rand_exps)
            cols["rand_bugs"] = f"{avg:.1f}"

        row = (
            f"{result.benchmark:<25} {result.language.value:>4} "
            f"{cols['llm_bugs']:>6} {cols['rand_bugs']:>6} {cols['pct_bugs']:>5} "
            f"{cols['stress_bugs']:>7} "
            f"{cols['ctrl_bugs']:>6} {cols['rand_ctrl_bugs']:>7} "
            f"{cols['unified_bugs']:>6} {cols['rand_unified_bugs']:>7}"
        )
        if has_genmc:
            row += f" {cols['genmc_bugs']:>6} {cols['genmc_blind_bugs']:>6}"
        print(row)

    # Simple per-strategy detection summary when ground truth is available.
    buggy_benchmarks = [r for r in results if r.known_bug_types]
    clean_benchmarks = [r for r in results if not r.known_bug_types]
    if buggy_benchmarks or clean_benchmarks:
        print(f"\n{'-' * 40}")
        print("Detection summary (per strategy):")
        from collections import defaultdict

        tp_counts = defaultdict(int)
        fp_counts = defaultdict(int)
        buggy_total = len(buggy_benchmarks)
        clean_total = len(clean_benchmarks)

        for r in results:
            for exp in r.experiments:
                any_bug = any(br.found_bug for br in exp.bug_reports)
                any_correct = any(
                    br.found_bug and _bug_type_matches_truth(br.bug_type, r.known_bug_types)
                    for br in exp.bug_reports
                )
                if r.known_bug_types:
                    if any_correct:
                        tp_counts[exp.strategy] += 1
                else:
                    if any_bug:
                        fp_counts[exp.strategy] += 1

        for strategy in sorted(
            set(exp.strategy for r in results for exp in r.experiments)
        ):
            tp = tp_counts.get(strategy, 0)
            fp = fp_counts.get(strategy, 0)
            tp_rate = f"{tp}/{buggy_total}" if buggy_total else "-"
            fp_rate = f"{fp}/{clean_total}" if clean_total else "-"
            print(f"  {strategy:<20} TP={tp_rate} FP={fp_rate}")

    # Prefix vs fallback attribution
    prefix_counts: dict[str, int] = defaultdict(int)
    fallback_counts: dict[str, int] = defaultdict(int)
    for r in results:
        for exp in r.experiments:
            prefix_counts[exp.strategy] += exp.bugs_in_prefix
            fallback_counts[exp.strategy] += exp.bugs_in_fallback
    any_fallback = any(v > 0 for v in fallback_counts.values())
    if any_fallback:
        print(f"\n{'-' * 40}")
        print("Prefix vs fallback attribution:")
        for strategy in sorted(set(prefix_counts) | set(fallback_counts)):
            pfx = prefix_counts[strategy]
            fbk = fallback_counts[strategy]
            if pfx or fbk:
                print(f"  {strategy:<25} prefix={pfx}  fallback={fbk}")

    # Execution budget comparison
    budget_totals: dict[str, dict[str, int]] = defaultdict(lambda: {"execs": 0, "benchmarks": 0})
    for r in results:
        for exp in r.experiments:
            budget_totals[exp.strategy]["execs"] += exp.total_executions
            budget_totals[exp.strategy]["benchmarks"] += 1
    if budget_totals:
        print(f"\n{'-' * 60}")
        print("Execution budget comparison (total program runs):")
        print(f"  {'Strategy':<25} {'Total Execs':>12} {'Avg/Bench':>12}")
        print(f"  {'-' * 49}")
        for strategy in sorted(budget_totals):
            info = budget_totals[strategy]
            avg = info["execs"] / info["benchmarks"] if info["benchmarks"] else 0
            print(f"  {strategy:<25} {info['execs']:>12} {avg:>11.1f}")

    print()


def _print_metrics(results: list[EvaluationResult]) -> None:
    """Print detection and classification metrics across all benchmarks."""
    if not results:
        return

    detection = compute_detection_metrics(results)
    classification = compute_classification_metrics(results)

    print(f"\n{'=' * 75}")
    print("  DETECTION METRICS (binary: did we find a bug?)")
    print(f"{'=' * 75}")
    print(format_detection_table(detection))

    if classification.total_classified > 0:
        print(f"\n{'=' * 75}")
        print("  CLASSIFICATION METRICS (predicted vs detected bug type)")
        print(f"{'=' * 75}")
        print(format_classification_table(classification))
        print(f"  Hierarchy match rate: {classification.type_match_rate:.1%}")
        print(f"  Strict match rate:    {classification.strict_type_match_rate:.1%}")
        if classification.false_classification_count > 0:
            print(
                f"  False classification: {classification.false_classification_rate:.1%} "
                f"({classification.false_classification_count} bugs found but misclassified)"
            )
        print(f"  Avg hierarchy breadth: {classification.avg_hierarchy_breadth:.1f} accepted types per prediction")
    print()
