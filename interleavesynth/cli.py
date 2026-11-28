"""CLI for InterleaveSynth: all commands under one entry point.

Usage:
    python -m interleavesynth predict <file>
    python -m interleavesynth run <file> [--pass tsan] [--json]
    python -m interleavesynth evaluate <dir> [--all]
    python -m interleavesynth instrument <file> --hints <json>
    python -m interleavesynth ordering ground-truth <dir>
    python -m interleavesynth ordering evaluate <dir>
    python -m interleavesynth ordering compare <dir>
    python -m interleavesynth ordering repair <file>
"""

from __future__ import annotations

import json
import sys
from argparse import ArgumentParser
from pathlib import Path

from .utils.logging import log as _log


# ─── Command Handlers ────────────────────────────────────────────────────────


def cmd_predict(args) -> None:
    """Predict dangerous interleavings for a source file."""
    from .instrumenter import detect_language
    from .llm import predict_schedule

    source_path = Path(args.source)
    if not source_path.exists():
        _log(f"File not found: {source_path}", "ERR")
        sys.exit(1)

    language = detect_language(source_path)
    source = source_path.read_text(encoding="utf-8")

    _log(f"Predicting interleavings for {source_path.name} ({language.value})...")
    prediction = predict_schedule(source, language)

    if args.json:
        print(json.dumps(prediction.model_dump(), indent=2, default=str))
        return

    print(f"\nPredicted bug type: {prediction.predicted_bug_type.value}")
    print(f"Confidence: {prediction.confidence:.0%}")
    print(f"\nSchedule hints ({len(prediction.hints)}):")
    print(f"{'Thread':<20} {'Action':<8} {'Line':>6} {'Delay(us)':>10}  Reasoning")
    print(f"{'-' * 20} {'-' * 8} {'-' * 6} {'-' * 10}  {'-' * 40}")
    for hint in prediction.hints:
        print(
            f"{hint.thread_id:<20} {hint.action.value:<8} {hint.line_number:>6} "
            f"{hint.delay_us:>10}  {hint.reasoning[:60]}"
        )
    print(f"\nOverall reasoning: {prediction.overall_reasoning}")


def cmd_run(args) -> None:
    """Run the analysis pipeline on a source file."""
    from .config import apply_cli_overrides, load_config
    from .instrumenter import detect_language
    from .orchestrator import run_pipeline

    source_path = Path(args.source)
    if not source_path.exists():
        _log(f"File not found: {source_path}", "ERR")
        sys.exit(1)

    config = load_config(getattr(args, "config", None))
    config = apply_cli_overrides(
        config,
        rounds=getattr(args, "rounds", None),
        num_runs=getattr(args, "num_runs", None),
        stop_first=getattr(args, "stop_first", False),
        mode=getattr(args, "mode", None),
        pass_name=getattr(args, "pass_name", None),
    )

    mm = getattr(args, "memory_model", None)
    if mm:
        config.passes.genmc.memory_model = mm
        config.passes.nidhugg.memory_model = mm

    language = detect_language(source_path)

    _log(f"Pipeline: {' → '.join(config.pipeline.passes)}")
    _log(f"Max rounds: {config.pipeline.max_rounds}")

    run_baselines = getattr(args, "baselines", False)
    skip_llm = getattr(args, "skip_llm", False)

    result = run_pipeline(
        source_path, language, config,
        skip_baselines=not run_baselines,
        skip_llm=skip_llm,
        explicit_pass=getattr(args, "pass_name", None) is not None,
    )

    if getattr(args, "json", False):
        output = {
            "source": result.source,
            "wall_time_s": result.wall_time_s,
            "any_bug_found": result.any_bug_found,
            "pass_results": [r.model_dump() for r in result.pass_results],
        }
        if run_baselines:
            output["baseline_results"] = [r.model_dump() for r in result.baseline_results]
        errors = _pipeline_errors(result, skip_llm)
        output["errors"] = errors
        print(json.dumps(output, indent=2, default=str))
        if errors and not result.any_bug_found:
            sys.exit(2)
        return

    print(f"\n{'=' * 50}")
    print(f"  Pipeline Result: {result.source}")
    print(f"{'=' * 50}")
    for r in result.pass_results:
        if r.bugs_found > 0:
            status = "BUG FOUND"
        elif _llm_never_answered(r):
            status = f"ERROR: LLM failed in all {r.llm_schema_failures} round(s), nothing was run"
        else:
            status = "No bugs"
        print(f"  [{r.strategy}] {status} ({r.total_schedules} schedules, {r.wall_time_s:.1f}s)")
    for r in result.baseline_results:
        status = "BUG FOUND" if r.bugs_found > 0 else "No bugs"
        print(f"  [{r.strategy}] {status} ({r.total_schedules} schedules, {r.wall_time_s:.1f}s)")
    print(f"\nTotal time: {result.wall_time_s:.1f}s")
    errors = _pipeline_errors(result, skip_llm)
    if errors and not result.any_bug_found:
        # A failed backend must not read as a clean "no bugs" result.
        for e in errors:
            print(f"  ERROR: {e}", file=sys.stderr)
        sys.exit(2)


def _llm_never_answered(r) -> bool:
    """True if a pass ran nothing because every LLM call failed."""
    return r.total_schedules == 0 and getattr(r, "llm_schema_failures", 0) > 0


def _pipeline_errors(result, skip_llm: bool) -> list[str]:
    errors = [
        f"{r.strategy}: LLM failed in all {r.llm_schema_failures} round(s); no schedules were run"
        for r in result.pass_results
        if _llm_never_answered(r)
    ]
    if not result.pass_results and not skip_llm:
        errors.append("no pass produced a result (see the log for 'Pass failed')")
    return errors


def cmd_evaluate(args) -> None:
    """Evaluate benchmarks with all strategies."""
    from .evaluator import evaluate_all, evaluate_benchmark

    source_path = Path(args.source)

    # Determine passes to run
    passes_arg = getattr(args, "passes", None)
    if passes_arg:
        eval_passes = [p.strip() for p in passes_arg.split(",")]
    else:
        # Default: tsan + controlled (the core evaluation modes)
        eval_passes = ["tsan", "controlled"]

    eval_kwargs = dict(
        max_rounds=args.rounds,
        num_schedules=args.schedules,
        num_runs=args.num_runs,
        skip_llm=args.skip_llm,
        skip_baselines=args.skip_baselines,
        passes=eval_passes,
    )

    if args.all or source_path.is_dir():
        benchmark_dir = source_path if source_path.is_dir() else source_path.parent
        results = evaluate_all(benchmark_dir, output_dir=args.output, **eval_kwargs)
        if args.json:
            print(json.dumps([r.model_dump() for r in results], indent=2, default=str))
    else:
        result = evaluate_benchmark(source_path, **eval_kwargs)
        if args.json:
            print(json.dumps(result.model_dump(), indent=2, default=str))

        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)
        out_file = output_dir / f"{source_path.stem}_result.json"
        out_file.write_text(
            json.dumps(result.model_dump(), indent=2, default=str), encoding="utf-8",
        )
        _log(f"Result saved to {out_file}", "OK")


def cmd_instrument(args) -> None:
    """Instrument a source file with schedule hints from a JSON file."""
    from .instrumenter import detect_language, instrument_file
    from .schemas import ScheduleHint

    source_path = Path(args.source)
    if not source_path.exists():
        _log(f"File not found: {source_path}", "ERR")
        sys.exit(1)

    hints_data = json.loads(Path(args.hints).read_text(encoding="utf-8"))
    if isinstance(hints_data, dict) and "hints" in hints_data:
        hints_data = hints_data["hints"]

    hints = [ScheduleHint.model_validate(h) for h in hints_data]
    language = detect_language(source_path)

    output = args.output or source_path.with_suffix(f".instrumented{source_path.suffix}")
    instrument_file(source_path, output, hints, language)
    _log(f"Instrumented file written to {output}", "OK")


# ─── Ordering Subcommands ────────────────────────────────────────────────────


def cmd_ordering_ground_truth(args) -> None:
    from .ordering.ground_truth import generate_ground_truth_dir
    from .utils.docker import ensure_docker_image
    from .ordering import GENMC_IMAGE

    bench_dir = Path(args.bench_dir)
    output_dir = Path(args.output) if args.output else bench_dir.parent.parent / "results" / "ordering"

    if not ensure_docker_image(GENMC_IMAGE):
        _log("Cannot pull GenMC Docker image. Aborting.", "ERR")
        sys.exit(1)

    generate_ground_truth_dir(bench_dir, output_dir)


def cmd_ordering_evaluate(args) -> None:
    from .ordering.evaluate import run_evaluate_dir

    bench_dir = Path(args.bench_dir)
    results_dir = Path(args.output) if args.output else bench_dir.parent.parent / "results" / "ordering"
    results_dir.mkdir(parents=True, exist_ok=True)

    run_evaluate_dir(bench_dir, results_dir, mode=args.mode, max_rounds=args.rounds)


def cmd_ordering_compare(args) -> None:
    from .ordering.compare import compare_methods

    bench_dir = Path(args.bench_dir)
    results_dir = Path(args.output) if args.output else bench_dir.parent.parent / "results" / "ordering"
    compare_methods(bench_dir, results_dir)


def cmd_ordering_repair(args) -> None:
    from .ordering.repair import repair_file, repair_directory
    from .utils.docker import ensure_docker_image
    from .ordering import GENMC_IMAGE
    from dataclasses import asdict

    bench_dir = Path(args.bench_dir)
    output_dir = Path(args.output) if args.output else bench_dir.parent.parent / "results" / "repair"
    max_rounds = args.rounds
    mm = getattr(args, "memory_model", None) or "rc11"

    if not ensure_docker_image(GENMC_IMAGE):
        _log("Cannot pull GenMC Docker image. Aborting.", "ERR")
        sys.exit(1)

    if bench_dir.is_file():
        output_dir.mkdir(parents=True, exist_ok=True)
        result = repair_file(bench_dir, max_rounds, mm)
        results = {bench_dir.name: asdict(result)}
        if result.repaired:
            fixed_path = output_dir / f"{bench_dir.stem}_fixed.c"
            fixed_path.write_text(result.fixed_source, encoding="utf-8")
            _log(f"Saved fixed source to {fixed_path}", "OK")
        (output_dir / "repair_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    else:
        repair_directory(bench_dir, output_dir, max_rounds, mm)


# ─── Parser ──────────────────────────────────────────────────────────────────


def main() -> None:
    parser = ArgumentParser(
        prog="interleavesynth",
        description="InterleaveSynth: LLM-guided concurrency bug detection and repair",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # predict
    p_predict = subparsers.add_parser("predict", help="Predict dangerous interleavings")
    p_predict.add_argument("source", help="Path to source file")
    p_predict.add_argument("--json", action="store_true", help="Output as JSON")
    p_predict.set_defaults(func=cmd_predict)

    # run
    p_run = subparsers.add_parser("run", help="Run analysis pipeline")
    p_run.add_argument("source", help="Path to source file")
    p_run.add_argument("--config", help="Path to TOML config file")
    p_run.add_argument("--rounds", type=int, help="Max feedback rounds")
    p_run.add_argument("--num-runs", type=int, help="Runs per round")
    p_run.add_argument("--stop-first", action="store_true", help="Stop on first bug")
    p_run.add_argument(
        "--mode", choices=["delay", "tsan", "controlled", "unified", "genmc", "both", "all"],
        help="Legacy mode selector",
    )
    p_run.add_argument(
        "--pass", dest="pass_name",
        choices=["tsan", "controlled", "genmc", "nidhugg", "probabilistic"],
        help="Run a single pass",
    )
    p_run.add_argument("--memory-model", dest="memory_model", help="Memory model override")
    p_run.add_argument("--json", action="store_true", help="Output as JSON")
    p_run.add_argument("--baselines", action="store_true", help="Also run baselines")
    p_run.add_argument("--skip-llm", dest="skip_llm", action="store_true", help="Skip LLM strategies (baselines only)")
    p_run.set_defaults(func=cmd_run)

    # evaluate
    p_eval = subparsers.add_parser("evaluate", help="Evaluate with all strategies")
    p_eval.add_argument("source", help="Path to source file or directory")
    p_eval.add_argument("--all", action="store_true", help="Process all files in directory")
    p_eval.add_argument(
        "--passes", default=None,
        help="Comma-separated pass names to evaluate (e.g. tsan,controlled,probabilistic,genmc,nidhugg). Default: tsan,controlled",
    )
    p_eval.add_argument("--rounds", type=int, default=5, help="Max LLM feedback rounds")
    p_eval.add_argument("--schedules", type=int, default=10, help="Schedules per baseline")
    p_eval.add_argument("--num-runs", type=int, default=10, help="Runs per schedule")
    p_eval.add_argument("--skip-llm", action="store_true", help="Skip LLM strategies (baselines only)")
    p_eval.add_argument("--skip-baselines", action="store_true", help="Skip baselines (LLM only)")
    p_eval.add_argument("-o", "--output", default="results", help="Output directory")
    p_eval.add_argument("--json", action="store_true", help="Output as JSON")
    p_eval.set_defaults(func=cmd_evaluate)

    # instrument
    p_inst = subparsers.add_parser("instrument", help="Instrument source with hints JSON")
    p_inst.add_argument("source", help="Path to source file")
    p_inst.add_argument("--hints", required=True, help="Path to hints JSON file")
    p_inst.add_argument("--output", help="Output file path")
    p_inst.set_defaults(func=cmd_instrument)

    # ordering (subcommand group)
    p_ordering = subparsers.add_parser("ordering", help="Memory ordering analysis and repair")
    ordering_sub = p_ordering.add_subparsers(dest="ordering_command", required=True)

    oo_gt = ordering_sub.add_parser("ground-truth", help="Generate ground truth with GenMC")
    oo_gt.add_argument("bench_dir", help="Directory with benchmark .c files")
    oo_gt.add_argument("-o", "--output", help="Output directory")
    oo_gt.set_defaults(func=cmd_ordering_ground_truth)

    oo_ev = ordering_sub.add_parser("evaluate", help="Run LLM evaluation on ordering")
    oo_ev.add_argument("bench_dir", help="Directory with benchmark .c files")
    oo_ev.add_argument("--mode", choices=["oneshot", "feedback", "random", "all"], default="oneshot")
    oo_ev.add_argument("--rounds", type=int, default=3, help="Max feedback rounds")
    oo_ev.add_argument("--memory-model", dest="memory_model", help="Memory model override")
    oo_ev.add_argument("-o", "--output", help="Results directory")
    oo_ev.set_defaults(func=cmd_ordering_evaluate)

    oo_cp = ordering_sub.add_parser("compare", help="Compare all methods")
    oo_cp.add_argument("bench_dir", help="Directory with benchmark .c files")
    oo_cp.add_argument("-o", "--output", help="Results directory")
    oo_cp.set_defaults(func=cmd_ordering_compare)

    oo_rp = ordering_sub.add_parser("repair", help="Auto-repair ordering bugs")
    oo_rp.add_argument("bench_dir", help="File or directory with buggy .c files")
    oo_rp.add_argument("--rounds", type=int, default=3, help="Max repair rounds")
    oo_rp.add_argument("--memory-model", dest="memory_model", help="Memory model override")
    oo_rp.add_argument("-o", "--output", help="Output directory")
    oo_rp.set_defaults(func=cmd_ordering_repair)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
