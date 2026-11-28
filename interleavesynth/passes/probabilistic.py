"""Probabilistic analysis pass: LLM outputs distributions, sampler draws N concrete schedules."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

from ..config import Config
from ..cross_pass_context import CrossPassContext
from ..instrumenter import instrument
from ..llm import predict_probabilistic, refine_probabilistic
from ..orchestrator import run_feedback_loop
from ..runner import run_controlled, run_instrumented
from ..sampler import importance_sample_n, sample_n
from ..schemas import (
    BugReport,
    BugType,
    DetectionMode,
    DeterministicSchedule,
    ExperimentResult,
    Language,
    ProbabilisticFeedback,
    RunTrace,
    ScheduleHint,
    ScheduleStep,
    SyncPointStats,
)
from ..utils.logging import log as _log, log_json
from .base import AnalysisPass


class ProbabilisticPass(AnalysisPass):
    """Probabilistic pass: LLM outputs explicit probability distributions over thread
    schedules and delay injections. The sampler draws N concrete schedules per round
    from those distributions and runs them through the controlled scheduler.

    The LLM reasons from source code alone — no TSan output is used as input.
    Feedback consists of aggregate statistics and raw per-run traces.
    """

    name = "probabilistic"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self._pass_cfg = getattr(config.passes, "probabilistic", None)
        self._num_samples: int = getattr(self._pass_cfg, "num_samples", 20) if self._pass_cfg else 20
        self._base_seed: int = getattr(self._pass_cfg, "base_seed", 42) if self._pass_cfg else 42

    def run(self, source_path: Path, language: Language, context: CrossPassContext | None = None) -> ExperimentResult:
        source = source_path.read_text(encoding="utf-8")
        num_samples = self._num_samples
        base_seed = self._base_seed
        timeout = self.config.docker.timeout_per_run
        llm_config = self.config.llm
        suffix = ".c" if language == Language.C else ".go"
        adaptive = self.config.pipeline.adaptive_rounds

        # Mutable state shared between predict_fn and execute_fn across rounds
        all_bug_reports: list[BugReport] = []
        round_counter = [0]  # mutable int for round tracking in execute_fn

        def predict_fn(round_num, history):
            round_counter[0] = round_num
            if round_num == 1:
                _log("Requesting probabilistic prediction from LLM...", "INFO")
                return predict_probabilistic(
                    source, language=language.value, timeout=llm_config.timeout, config=llm_config,
                )
            _log("Requesting refined probabilistic prediction from LLM...", "INFO")
            feedback = _build_feedback(round_num - 1, num_samples, all_bug_reports)
            return refine_probabilistic(
                source, feedback, language=language.value, timeout=llm_config.timeout, config=llm_config,
            )

        def execute_fn(prediction):
            round_num = round_counter[0]

            # Sample N schedules from the distributions
            # Round 1: uniform from LLM distributions
            # Round 2+: importance sampling (boost bug-finding orderings)
            round_seed = base_seed + (round_num - 1) * num_samples
            if round_num > 1 and all_bug_reports:
                previous_results = [
                    (None, r.found_bug) for r in all_bug_reports
                ]
                samples = importance_sample_n(
                    prediction, n=num_samples, base_seed=round_seed,
                    previous_results=previous_results,
                )
            else:
                samples = sample_n(prediction, n=num_samples, base_seed=round_seed)
            _log(f"Running {num_samples} samples (detection_mode={prediction.detection_mode.value})...", "INFO")

            round_reports: list[BugReport] = []
            for i, (schedule, hints) in enumerate(samples):
                try:
                    report = _run_sample(
                        prediction.detection_mode, source, source_path,
                        language, schedule, hints, suffix, timeout,
                    )
                except Exception as e:
                    report = BugReport(found_bug=False, sanitizer_output=str(e))

                round_reports.append(report)
                all_bug_reports.append(report)

                log_json("prob_sample_result", {
                    "sample_index": i,
                    "found_bug": report.found_bug,
                    "bug_type": report.bug_type.value if report.found_bug and report.bug_type else None,
                    "sanitizer_output": (report.sanitizer_output or "")[:200],
                })

            round_bugs = sum(1 for r in round_reports if r.found_bug)
            log_json("prob_round_summary", {
                "round": round_num,
                "total_rounds": self.config.get_rounds("probabilistic"),
                "total_samples": num_samples,
                "bugs_this_round": round_bugs,
                "total_bugs_so_far": sum(1 for r in all_bug_reports if r.found_bug),
                "total_schedules_so_far": len(all_bug_reports),
            })

            # The entry is the feedback data for the next round's predict_fn
            entry = _build_feedback(round_num, num_samples, all_bug_reports)
            return round_reports, entry

        def log_fn(prediction):
            n_sync = len(prediction.scheduler_distributions)
            n_delay = len(prediction.delay_distributions)
            conf = int(prediction.confidence * 100)
            mode = prediction.detection_mode.value
            _log(f"Prediction: {n_sync} sync points, {n_delay} delay distributions, confidence={conf}%, mode={mode}", "INFO")

            log_json("prob_prediction", {
                "scheduler_distributions": [
                    {
                        "sync_point": d.sync_point,
                        "line_number": d.line_number,
                        "thread_weights": [
                            {"thread_id": w.thread_id, "probability": w.probability, "reasoning": w.reasoning}
                            for w in d.thread_weights
                        ],
                    }
                    for d in prediction.scheduler_distributions
                ],
                "delay_distributions": [
                    {
                        "thread_id": d.thread_id,
                        "line_number": d.line_number,
                        "prob_inject": d.prob_inject,
                        "mean_us": d.mean_us,
                        "std_us": d.std_us,
                        "reasoning": d.reasoning[:200],
                    }
                    for d in prediction.delay_distributions
                ],
                "overall_reasoning": prediction.overall_reasoning[:500],
                "confidence": prediction.confidence,
                "detection_mode": prediction.detection_mode.value,
            })

        return run_feedback_loop(
            source_path, language,
            strategy_name="probabilistic",
            max_rounds=self.config.get_rounds("probabilistic"),
            stop_on_first_bug=self.config.pipeline.stop_on_first_bug,
            predict_fn=predict_fn,
            execute_fn=execute_fn,
            log_fn=log_fn,
            adaptive=adaptive,
            base_temperature=llm_config.temperature,
        )

    def run_baselines(self, source_path: Path, language: Language) -> list[ExperimentResult]:
        results = []
        if "random_probabilistic" in self.config.baselines.enabled:
            results.append(self._run_random_baseline(source_path, language))
        return results

    def _run_random_baseline(self, source_path: Path, language: Language) -> ExperimentResult:
        """Run random schedule sampling without LLM guidance (uniform distributions)."""
        import time as _time
        from ..runner import run_controlled

        source = source_path.read_text(encoding="utf-8")
        num_samples = self._num_samples
        timeout = self.config.docker.timeout_per_run
        start = _time.time()
        bug_reports: list[BugReport] = []
        total_bugs = 0
        schedules_to_first: int | None = None

        # Run with random schedules (no LLM, just random thread ordering)
        for i in range(num_samples):
            try:
                # Empty schedule with random fallback — lets threads run in arbitrary order
                from ..schemas import DeterministicSchedule
                random_schedule = DeterministicSchedule(steps=[], fallback="random")
                report = run_controlled(source_path, language, random_schedule, num_runs=1, timeout_per_run=timeout)
            except Exception as e:
                report = BugReport(found_bug=False, sanitizer_output=str(e))

            bug_reports.append(report)
            if report.found_bug:
                total_bugs += 1
                if schedules_to_first is None:
                    schedules_to_first = i + 1

        return ExperimentResult(
            benchmark=source_path.name,
            strategy="random_probabilistic",
            total_schedules=num_samples,
            bugs_found=total_bugs,
            schedules_to_first_bug=schedules_to_first,
            wall_time_s=_time.time() - start,
            bug_reports=bug_reports,
        )


# ─── Module-level helpers (shared by the pass methods) ───


def _run_sample(
    detection_mode: DetectionMode,
    source: str,
    source_path: Path,
    language: Language,
    schedule: DeterministicSchedule,
    hints: list[ScheduleHint],
    suffix: str,
    timeout: int,
) -> BugReport:
    """Execute one sampled (schedule, hints) pair using the LLM-selected detection mode."""
    tsan_report = None
    ctrl_report = None

    run_tsan = detection_mode in (DetectionMode.TSAN, DetectionMode.BOTH)
    run_ctrl = detection_mode in (DetectionMode.CONTROLLED, DetectionMode.BOTH)

    if run_tsan:
        instrumented = instrument(source, hints, language) if hints else source
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=suffix, delete=False, encoding="utf-8"
        ) as f:
            f.write(instrumented)
            tmp_path = f.name
        try:
            tsan_report = run_instrumented(
                tmp_path, language, hints,
                num_runs=1, timeout_per_run=timeout,
            )
        finally:
            Path(tmp_path).unlink(missing_ok=True)

        if tsan_report.found_bug and detection_mode == DetectionMode.BOTH:
            return tsan_report

    if run_ctrl and schedule.steps:
        ctrl_schedule = _prepend_create_prefix(source, schedule)
        ctrl_report = run_controlled(
            source_path, language, ctrl_schedule,
            num_runs=1, timeout_per_run=timeout,
        )

    if tsan_report and ctrl_report:
        if tsan_report.found_bug or ctrl_report.found_bug:
            winner = tsan_report if tsan_report.found_bug else ctrl_report
            return BugReport(
                found_bug=True,
                bug_type=winner.bug_type,
                sanitizer_output=winner.sanitizer_output,
                mode="tsan+controlled",
                num_runs=1,
                runs_with_bugs=1,
            )
        return BugReport(found_bug=False, sanitizer_output="both modes: no bug", mode="tsan+controlled")
    if tsan_report:
        return tsan_report
    if ctrl_report:
        return ctrl_report
    return BugReport(found_bug=False, sanitizer_output="no hints or steps for selected mode")


def _prepend_create_prefix(source: str, schedule: DeterministicSchedule) -> DeterministicSchedule:
    """Prepend main-thread pthread_create steps to a sampled schedule."""
    n_creates = len(re.findall(r"pthread_create\s*\(", source))
    if n_creates == 0:
        return schedule
    prefix = [
        ScheduleStep(
            thread_id=0,
            operation="create",
            reasoning=f"main releases past pthread_create #{i + 1}",
        )
        for i in range(n_creates)
    ]
    return DeterministicSchedule(
        steps=prefix + schedule.steps,
        fallback=schedule.fallback,
    )


def _build_feedback(
    round_num: int,
    num_samples: int,
    bug_reports: list[BugReport],
) -> ProbabilisticFeedback:
    recent = bug_reports[-num_samples:] if len(bug_reports) >= num_samples else bug_reports
    bugs_found = sum(1 for r in recent if r.found_bug)
    run_traces = [
        RunTrace(
            run_index=i,
            sync_point_outcomes=[],
            delays_applied=[],
            bug_found=r.found_bug,
            output_summary=(r.sanitizer_output or "")[:200],
        )
        for i, r in enumerate(recent)
    ]
    return ProbabilisticFeedback(
        round=round_num,
        num_runs=len(recent),
        bugs_found=bugs_found,
        sync_point_stats=[],
        run_traces=run_traces,
    )
