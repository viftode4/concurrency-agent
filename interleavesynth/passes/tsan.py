"""TSan analysis pass: LLM-guided delay injection + ThreadSanitizer detection."""

from __future__ import annotations

import tempfile
from pathlib import Path

from ..baselines import run_pct_baseline, run_random_baseline, run_stress_baseline
from ..config import Config
from ..cross_pass_context import CrossPassContext, format_cross_pass_context
from ..instrumenter import instrument
from ..llm import predict_schedule, refine_schedule, with_temperature
from ..orchestrator import run_feedback_loop
from ..runner import run_instrumented
from ..schemas import BugReport, ExperimentResult, FeedbackEntry, Language
from ..utils.logging import log as _log
from .base import AnalysisPass


class TSanPass(AnalysisPass):
    """TSan pass: LLM predicts delay/yield injection points, source is instrumented,
    compiled with -fsanitize=thread, and run to detect data races."""

    name = "tsan"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self._pass_cfg = config.passes.tsan

    def run(self, source_path: Path, language: Language, context: CrossPassContext | None = None) -> ExperimentResult:
        source = source_path.read_text(encoding="utf-8")
        suffix = ".c" if language == Language.C else ".go"
        llm_config = self.config.llm
        num_runs = self._pass_cfg.runs_per_round
        timeout_per_run = self.config.docker.timeout_per_run
        adaptive = self.config.pipeline.adaptive_rounds

        # Extract bug type hint from triage for few-shot examples
        bug_type_hint = context.triage.predicted_bug_type if context and context.triage else None
        cross_pass_text = format_cross_pass_context(context) if context and context.has_findings else ""

        def predict_fn(round_num, history):
            if round_num == 1:
                _log("Requesting initial schedule prediction from LLM...", "INFO")
                return predict_schedule(
                    source, language, timeout=llm_config.timeout, config=llm_config,
                    bug_type_hint=bug_type_hint, cross_pass_context=cross_pass_text,
                )
            _log("Requesting refined prediction based on feedback...", "INFO")
            return refine_schedule(source, language, history, timeout=llm_config.timeout, config=llm_config, bug_type_hint=bug_type_hint)

        def execute_fn(prediction):
            instrumented = instrument(source, prediction.hints, language)
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=suffix, delete=False, encoding="utf-8"
            ) as f:
                f.write(instrumented)
                tmp_path = f.name
            try:
                report = run_instrumented(tmp_path, language, prediction.hints, num_runs, timeout_per_run)
            finally:
                Path(tmp_path).unlink(missing_ok=True)
            entry = FeedbackEntry(round_number=0, prediction=prediction, result=report)
            return [report], entry

        def log_fn(p):
            _log(
                f"Prediction: {len(p.hints)} hints, "
                f"type={p.predicted_bug_type.value}, confidence={p.confidence:.0%}",
                "INFO",
            )
            for hint in p.hints:
                _log(
                    f"  [TSan] {hint.action.value} at line {hint.line_number} "
                    f"in {hint.thread_id}: {hint.reasoning[:80]}",
                    "INFO",
                )

        return run_feedback_loop(
            source_path, language,
            strategy_name="llm_guided",
            max_rounds=self.config.get_rounds("tsan"),
            stop_on_first_bug=self.config.pipeline.stop_on_first_bug,
            predict_fn=predict_fn,
            execute_fn=execute_fn,
            log_fn=log_fn,
            adaptive=adaptive,
            base_temperature=llm_config.temperature,
        )

    def run_baselines(self, source_path: Path, language: Language) -> list[ExperimentResult]:
        results = []
        enabled = self.config.baselines.enabled
        seeds = self.config.baselines.random_seeds

        if "stress" in enabled:
            results.append(
                run_stress_baseline(source_path, total_runs=self.config.baselines.stress_runs)
            )

        if "random_delay" in enabled:
            for seed in seeds:
                results.append(
                    run_random_baseline(
                        source_path,
                        num_schedules=self.config.baselines.random_schedules,
                        seed=seed,
                    )
                )

        if "pct" in enabled:
            for seed in seeds:
                results.append(
                    run_pct_baseline(
                        source_path,
                        num_schedules=self.config.baselines.random_schedules,
                        seed=seed,
                    )
                )

        return results
