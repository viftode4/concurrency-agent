"""Orchestrator: unified feedback loop and pipeline execution.

All analysis passes plug into ``run_feedback_loop()`` via callables.
``run_pipeline()`` sequences multiple passes from config.

Replaces the separate pipeline.py and the 4 feedback loop implementations
in feedback.py with a single, generic loop.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from .classification import bug_type_matches, bug_type_matches_strict
from .config import Config
from .cross_pass_context import CrossPassContext, extract_finding
from .passes import get_pass_class
from .schemas import BugReport, ExperimentResult, Language
from .utils.logging import log as _log, log_json


# ─── Adaptive Controller ────────────────────────────────────────────────────


class AdaptiveController:
    """Decides whether to continue the feedback loop and adjusts temperature.

    Stops early when no progress is being made. Increases temperature
    for exploration when stuck.
    """

    def __init__(self, max_rounds: int, base_temp: float = 0.3) -> None:
        self.max_rounds = max_rounds
        self.base_temp = base_temp
        self.no_progress_count = 0

    def should_continue(
        self, round_num: int, round_bugs: int, total_bugs: int
    ) -> bool:
        if round_bugs > 0:
            self.no_progress_count = 0
            return True
        self.no_progress_count += 1
        # Already found bugs + 2 dry rounds → diminishing returns
        if self.no_progress_count >= 2 and total_bugs > 0:
            return False
        # 3 consecutive dry rounds → give up on this pass
        if self.no_progress_count >= 3:
            return False
        return round_num < self.max_rounds

    def get_temperature(self) -> float:
        """Increase temperature by 0.1 per dry round (up to 0.8)."""
        return min(self.base_temp + self.no_progress_count * 0.1, 0.8)


# ─── Unified Feedback Loop ───────────────────────────────────────────────────


def run_feedback_loop(
    source_path: Path,
    language: Language,
    strategy_name: str,
    max_rounds: int,
    stop_on_first_bug: bool,
    predict_fn: Callable[[int, list], object],
    execute_fn: Callable[[object], tuple[list[BugReport], object]],
    log_fn: Callable[[object], None] | None = None,
    adaptive: bool = False,
    base_temperature: float = 0.3,
) -> ExperimentResult:
    """The ONE feedback loop that all passes use.

    Args:
        source_path: Path to the source file.
        language: Source language.
        strategy_name: Name for logging/results (e.g. "llm_guided", "probabilistic").
        max_rounds: Maximum feedback rounds.
        stop_on_first_bug: If True, stop after first bug is found.
        predict_fn: (round_num, feedback_history) -> prediction object.
                    Called with round_num=1 for initial, >1 for refinement.
                    The history list contains whatever entries execute_fn returns.
        execute_fn: (prediction) -> (list[BugReport], feedback_entry).
                    Runs the prediction. Returns one or more BugReports and
                    an opaque feedback entry to append to history.
        log_fn: Optional. (prediction) -> None. Log prediction for observability.
        adaptive: If True, enable adaptive early stopping and temperature.
        base_temperature: Starting temperature for adaptive mode.

    Returns:
        ExperimentResult with aggregated results across all rounds.
    """
    feedback_history: list = []
    bug_reports: list[BugReport] = []
    total_bugs = 0
    total_schedules = 0
    schedules_to_first: int | None = None
    llm_schema_failures = 0
    first_bug_round: int | None = None
    time_to_first_bug: float | None = None
    total_retries = 0
    total_executions = 0
    bugs_in_prefix = 0
    bugs_in_fallback = 0
    adaptive_stopped = False
    total_normalization_fixes = 0
    start_time = time.time()

    controller = AdaptiveController(max_rounds, base_temperature) if adaptive else None

    for round_num in range(1, max_rounds + 1):
        _log(f"[{strategy_name}] Round {round_num}/{max_rounds}", "INFO")

        # Predict
        try:
            raw = predict_fn(round_num, feedback_history)
            if isinstance(raw, tuple):
                prediction, retry_count = raw
                total_retries += retry_count
            else:
                prediction = raw
            if hasattr(prediction, "normalization_fixes"):
                total_normalization_fixes += prediction.normalization_fixes
        except Exception as e:
            llm_schema_failures += 1
            _log(f"LLM prediction failed: {e}", "ERR")
            continue

        if log_fn is not None:
            log_fn(prediction)

        # Execute
        try:
            reports, entry = execute_fn(prediction)
        except Exception as e:
            _log(f"Run failed: {e}", "ERR")
            continue

        # Track results
        feedback_history.append(entry)
        round_bugs = 0
        for report in reports:
            bug_reports.append(report)
            total_schedules += 1
            total_executions += report.num_runs

            # Wire predicted bug type for metrics
            if hasattr(prediction, "predicted_bug_type"):
                report.predicted_bug_type = prediction.predicted_bug_type
                if report.found_bug:
                    report.type_match = bug_type_matches(
                        prediction.predicted_bug_type, report.bug_type
                    )
                    report.strict_type_match = bug_type_matches_strict(
                        prediction.predicted_bug_type, report.bug_type
                    )

            if report.found_bug:
                total_bugs += 1
                round_bugs += 1
                # Prefix vs fallback tracking
                if report.bug_during_fallback is True:
                    bugs_in_fallback += 1
                elif report.bug_during_fallback is False:
                    bugs_in_prefix += 1
                if schedules_to_first is None:
                    schedules_to_first = total_schedules
                    first_bug_round = round_num
                    time_to_first_bug = time.time() - start_time

        # Log round outcome
        if round_bugs > 0:
            sample = reports[0] if reports else None
            type_str = sample.bug_type.value if sample and sample.found_bug else "unknown"
            pred_str = ""
            if hasattr(prediction, "predicted_bug_type"):
                match_str = ""
                if sample and sample.type_match is not None:
                    match_str = f", {'MATCH' if sample.type_match else 'MISMATCH'}"
                pred_str = f" (predicted: {prediction.predicted_bug_type.value}{match_str})"
            runs_info = f", {sum(1 for r in reports if r.found_bug)}/{len(reports)} runs" if len(reports) > 1 else ""
            _log(f"BUG FOUND! Type: {type_str}{pred_str}{runs_info}", "OK")
            if stop_on_first_bug:
                break
        else:
            _log(f"No bug detected this round ({len(reports)} schedule{'s' if len(reports) != 1 else ''}).", "WARN")

        # Adaptive early stopping
        if controller and not controller.should_continue(round_num, round_bugs, total_bugs):
            adaptive_stopped = True
            _log(
                f"[{strategy_name}] Adaptive stop after {round_num} rounds "
                f"({total_bugs} bugs found, {controller.no_progress_count} dry rounds)",
                "INFO",
            )
            break

    elapsed = time.time() - start_time
    _log(f"[{strategy_name}] complete: {total_bugs} bugs in {len(feedback_history)} rounds", "INFO")

    # Compute type match rates (hierarchy and strict)
    hierarchy_reports = [r for r in bug_reports if r.found_bug and r.type_match is not None]
    hierarchy_rate = (
        sum(1 for r in hierarchy_reports if r.type_match) / len(hierarchy_reports)
        if hierarchy_reports
        else 0.0
    )
    strict_reports = [r for r in bug_reports if r.found_bug and r.strict_type_match is not None]
    strict_rate = (
        sum(1 for r in strict_reports if r.strict_type_match) / len(strict_reports)
        if strict_reports
        else 0.0
    )

    return ExperimentResult(
        benchmark=source_path.name,
        strategy=strategy_name,
        total_schedules=total_schedules,
        bugs_found=total_bugs,
        schedules_to_first_bug=schedules_to_first,
        wall_time_s=elapsed,
        bug_reports=bug_reports,
        llm_schema_failures=llm_schema_failures,
        type_match_rate=hierarchy_rate,
        first_bug_round=first_bug_round,
        time_to_first_bug_s=time_to_first_bug,
        llm_retry_attempts=total_retries,
        total_executions=total_executions,
        strict_type_match_rate=strict_rate,
        bugs_in_prefix=bugs_in_prefix,
        bugs_in_fallback=bugs_in_fallback,
        rounds_used=len(feedback_history),
        rounds_available=max_rounds,
        adaptive_stopped=adaptive_stopped if adaptive else None,
        llm_normalization_fixes=total_normalization_fixes,
    )


# ─── Pipeline: sequence of passes ────────────────────────────────────────────


class PipelineResult:
    """Result of running the full pipeline on one source file."""

    def __init__(
        self,
        source: str,
        pass_results: list[ExperimentResult],
        baseline_results: list[ExperimentResult],
        wall_time_s: float,
        triage_result: object | None = None,
    ) -> None:
        self.source = source
        self.pass_results = pass_results
        self.baseline_results = baseline_results
        self.wall_time_s = wall_time_s
        self.triage_result = triage_result

    @property
    def any_bug_found(self) -> bool:
        return any(r.bugs_found > 0 for r in self.pass_results)

    @property
    def all_results(self) -> list[ExperimentResult]:
        return self.pass_results + self.baseline_results


def run_pipeline(
    source_path: Path,
    language: Language,
    config: Config,
    skip_baselines: bool = False,
    skip_llm: bool = False,
    explicit_pass: bool = False,
) -> PipelineResult:
    """Execute the configured pipeline of analysis passes.

    Args:
        explicit_pass: If True, user explicitly chose a pass via --pass. Skip triage.
    """
    start = time.time()
    pass_results: list[ExperimentResult] = []
    baseline_results: list[ExperimentResult] = []
    triage_result = None
    context = CrossPassContext()

    passes_to_run = list(config.pipeline.passes)

    # ─── Phase 1: Triage (smart tool routing) ────────────────────────────
    if (
        config.pipeline.enable_triage
        and not skip_llm
        and not explicit_pass
    ):
        try:
            from .triage import classify_bug_type, filter_passes

            source = source_path.read_text(encoding="utf-8")
            triage_result = classify_bug_type(source, language, config.llm)
            log_json("triage_result", {
                "predicted_bug_type": triage_result.predicted_bug_type.value,
                "confidence": triage_result.confidence,
                "recommended_passes": triage_result.recommended_passes,
                "reasoning": triage_result.reasoning[:300],
            })
            passes_to_run = filter_passes(
                passes_to_run,
                triage_result,
                config.pipeline.triage_confidence_threshold,
            )
            context = CrossPassContext(triage=triage_result)
        except Exception as e:
            _log(f"Triage failed, running all passes: {e}", "WARN")

    # ─── Run passes ──────────────────────────────────────────────────────
    for pass_name in passes_to_run:
        _log(f"{'=' * 50}")
        _log(f"Pass: {pass_name}")
        _log(f"{'=' * 50}")

        try:
            pass_cls = get_pass_class(pass_name)
        except ValueError as e:
            _log(str(e), "ERR")
            continue

        pass_instance = pass_cls(config)

        if not skip_llm:
            try:
                result = pass_instance.run(source_path, language, context=context)
                # Track triage usage for transparency
                result.triage_enabled = triage_result is not None
                if triage_result is not None:
                    result.triage_bug_type = triage_result.predicted_bug_type.value
                pass_results.append(result)

                # Update cross-pass context with findings
                finding = extract_finding(pass_name, result)
                context = context.with_finding(finding)

                if result.bugs_found > 0:
                    _log(
                        f"[{pass_name}] Found {result.bugs_found} bug(s) "
                        f"in {result.total_schedules} schedule(s)",
                        "OK",
                    )
                    if config.pipeline.stop_on_first_bug:
                        _log("Stopping pipeline (stop_on_first_bug=true)", "INFO")
                        break
                else:
                    _log(f"[{pass_name}] No bugs found in {result.total_schedules} schedule(s)", "WARN")
            except Exception as e:
                _log(f"[{pass_name}] Pass failed: {e}", "ERR")

        if not skip_baselines:
            try:
                baselines = pass_instance.run_baselines(source_path, language)
                baseline_results.extend(baselines)
                for bl in baselines:
                    status = "OK" if bl.bugs_found > 0 else "WARN"
                    _log(f"[{bl.strategy}] {bl.bugs_found} bug(s) found", status)
            except Exception as e:
                _log(f"[{pass_name}] Baselines failed: {e}", "ERR")

    elapsed = time.time() - start
    _log(f"Pipeline complete in {elapsed:.1f}s", "INFO")

    return PipelineResult(
        source=source_path.name,
        pass_results=pass_results,
        baseline_results=baseline_results,
        wall_time_s=elapsed,
        triage_result=triage_result,
    )
