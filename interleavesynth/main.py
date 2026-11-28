"""CLI entry point for InterleaveSynth."""

from __future__ import annotations

import json
import sys
from argparse import ArgumentParser
from pathlib import Path

from .utils.logging import log as _log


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

    # Load config and apply CLI overrides
    config = load_config(getattr(args, "config", None))
    config = apply_cli_overrides(
        config,
        rounds=getattr(args, "rounds", None),
        num_runs=getattr(args, "num_runs", None),
        stop_first=getattr(args, "stop_first", False),
        mode=getattr(args, "mode", None),
        pass_name=getattr(args, "pass_name", None),
    )

    # Override memory model from CLI if provided
    mm = getattr(args, "memory_model", None)
    if mm:
        config.passes.genmc.memory_model = mm
        config.passes.nidhugg.memory_model = mm

    # LLM config flows through the pipeline via config object (no global state needed)
    language = detect_language(source_path)

    _log(f"Pipeline: {' → '.join(config.pipeline.passes)}")
    _log(f"Max rounds: {config.pipeline.max_rounds}")

    run_baselines = getattr(args, "baselines", False)

    result = run_pipeline(
        source_path,
        language,
        config,
        skip_baselines=not run_baselines,
        skip_llm=False,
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
        print(json.dumps(output, indent=2, default=str))
        return

    print(f"\n{'=' * 50}")
    print(f"  Pipeline Result: {result.source}")
    print(f"{'=' * 50}")
    for r in result.pass_results:
        status = "BUG FOUND" if r.bugs_found > 0 else "No bugs"
        print(f"  [{r.strategy}] {status} ({r.total_schedules} schedules, {r.wall_time_s:.1f}s)")
    for r in result.baseline_results:
        status = "BUG FOUND" if r.bugs_found > 0 else "No bugs"
        print(f"  [{r.strategy}] {status} ({r.total_schedules} schedules, {r.wall_time_s:.1f}s)")
    print(f"\nTotal time: {result.wall_time_s:.1f}s")


def cmd_evaluate(args) -> None:
    """Evaluate benchmarks with all strategies."""
    from .config import apply_cli_overrides, load_config
    from .evaluator import evaluate_all, evaluate_benchmark

    source_path = Path(args.source)

    # Load config and apply CLI overrides
    config = load_config(getattr(args, "config", None))
    config = apply_cli_overrides(
        config,
        rounds=getattr(args, "rounds", None),
        num_runs=getattr(args, "num_runs", None),
        mode=getattr(args, "mode", None),
    )

    # Legacy evaluate kwargs (for backward compat with evaluator.py)
    mode = getattr(args, "mode", "both")
    skip_delay = mode in ("controlled", "unified")
    skip_controlled = mode in ("delay", "unified")
    skip_unified = mode in ("delay", "controlled", "both")
    if mode == "all":
        skip_delay = False
        skip_controlled = False
        skip_unified = False

    eval_kwargs = dict(
        max_rounds=args.rounds,
        num_schedules=args.schedules,
        num_runs=args.num_runs,
        skip_llm=args.skip_llm,
        skip_delay=skip_delay,
        skip_controlled=skip_controlled,
        skip_unified=skip_unified,
    )

    if args.all or source_path.is_dir():
        benchmark_dir = source_path if source_path.is_dir() else source_path.parent
        results = evaluate_all(
            benchmark_dir,
            output_dir=args.output,
            **eval_kwargs,
        )
        if args.json:
            print(json.dumps([r.model_dump() for r in results], indent=2, default=str))
    else:
        result = evaluate_benchmark(source_path, **eval_kwargs)
        if args.json:
            print(json.dumps(result.model_dump(), indent=2, default=str))

        # Save individual result
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)
        out_file = output_dir / f"{source_path.stem}_result.json"
        out_file.write_text(
            json.dumps(result.model_dump(), indent=2, default=str),
            encoding="utf-8",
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


def main() -> None:
    parser = ArgumentParser(
        prog="interleavesynth",
        description="InterleaveSynth: LLM-guided concurrency bug detection via schedule prediction",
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
    p_run.add_argument("--rounds", type=int, help="Max feedback rounds (overrides config)")
    p_run.add_argument("--num-runs", type=int, help="Runs per round (overrides config)")
    p_run.add_argument("--stop-first", action="store_true", help="Stop on first bug")
    p_run.add_argument(
        "--mode", choices=["delay", "tsan", "controlled", "unified", "genmc", "both", "all"],
        help="Legacy mode selector (overrides config pipeline.passes)",
    )
    p_run.add_argument(
        "--pass", dest="pass_name",
        choices=["tsan", "controlled", "genmc", "nidhugg", "probabilistic"],
        help="Run a single pass (overrides config pipeline.passes)",
    )
    p_run.add_argument("--memory-model", dest="memory_model",
                       help="Override memory model (e.g. rc11, tso, pso, arm)")
    p_run.add_argument("--json", action="store_true", help="Output as JSON")
    p_run.add_argument("--baselines", action="store_true", help="Also run baselines")
    p_run.set_defaults(func=cmd_run)

    # evaluate
    p_eval = subparsers.add_parser("evaluate", help="Evaluate with all strategies")
    p_eval.add_argument("source", help="Path to source file or directory")
    p_eval.add_argument("--config", help="Path to TOML config file")
    p_eval.add_argument("--all", action="store_true", help="Process all files in directory")
    p_eval.add_argument("--rounds", type=int, default=5, help="Max LLM feedback rounds")
    p_eval.add_argument("--schedules", type=int, default=10, help="Schedules per baseline")
    p_eval.add_argument("--num-runs", type=int, default=10, help="Runs per schedule")
    p_eval.add_argument("--skip-llm", action="store_true", help="Skip LLM-guided strategy")
    p_eval.add_argument(
        "--mode", choices=["delay", "controlled", "unified", "both", "all"], default="both",
        help="Which modes to evaluate",
    )
    p_eval.add_argument("-o", "--output", default="results", help="Output directory")
    p_eval.add_argument("--json", action="store_true", help="Output as JSON")
    p_eval.set_defaults(func=cmd_evaluate)

    # instrument
    p_inst = subparsers.add_parser("instrument", help="Instrument source with hints JSON")
    p_inst.add_argument("source", help="Path to source file")
    p_inst.add_argument("--hints", required=True, help="Path to hints JSON file")
    p_inst.add_argument("--output", help="Output file path")
    p_inst.set_defaults(func=cmd_instrument)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
