"""Controlled scheduler analysis pass: LLM-guided deterministic thread scheduling."""

from __future__ import annotations

from pathlib import Path

from ..baselines import run_random_controlled_baseline
from ..config import Config
from ..cross_pass_context import CrossPassContext, format_cross_pass_context
from ..llm import predict_controlled_schedule, refine_controlled_schedule
from ..orchestrator import run_feedback_loop
from ..runner import run_controlled
from ..schemas import ControlledFeedbackEntry, ExperimentResult, Language
from ..utils.logging import log as _log
from .base import AnalysisPass


class ControlledPass(AnalysisPass):
    """Controlled pass: LLM predicts exact thread execution order, enforced
    via LD_PRELOAD scheduler library."""

    name = "controlled"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self._pass_cfg = config.passes.controlled

    def run(self, source_path: Path, language: Language, context: CrossPassContext | None = None) -> ExperimentResult:
        source = source_path.read_text(encoding="utf-8")
        llm_config = self.config.llm
        num_runs = self._pass_cfg.runs_per_round
        timeout_per_run = self.config.docker.timeout_per_run
        adaptive = self.config.pipeline.adaptive_rounds

        # Extract bug type hint from triage for few-shot examples
        bug_type_hint = context.triage.predicted_bug_type if context and context.triage else None
        cross_pass_text = format_cross_pass_context(context) if context and context.has_findings else ""

        def predict_fn(round_num, history):
            if round_num == 1:
                _log("Requesting initial controlled schedule from LLM...", "INFO")
                schedule, retries = predict_controlled_schedule(
                    source, language, timeout=llm_config.timeout, config=llm_config,
                    bug_type_hint=bug_type_hint, cross_pass_context=cross_pass_text,
                )
            else:
                _log("Requesting refined controlled schedule...", "INFO")
                schedule, retries = refine_controlled_schedule(source, language, history, timeout=llm_config.timeout, config=llm_config, bug_type_hint=bug_type_hint)
            schedule.fallback = "fifo"
            return schedule, retries

        def execute_fn(schedule):
            report = run_controlled(source_path, language, schedule, num_runs, timeout_per_run)
            entry = ControlledFeedbackEntry(round_number=0, schedule=schedule, result=report)
            return [report], entry

        def log_fn(schedule):
            _log(
                f"Schedule: {len(schedule.steps)} steps, "
                f"type={schedule.predicted_bug_type.value}, "
                f"confidence={schedule.confidence:.0%}, "
                f"fallback={schedule.fallback}",
                "INFO",
            )
            for step in schedule.steps[:5]:
                _log(f"  [Ctrl] T{step.thread_id} ({step.operation}): {step.reasoning[:60]}", "INFO")
            if len(schedule.steps) > 5:
                _log(f"  ... ({len(schedule.steps) - 5} more steps)", "INFO")

        return run_feedback_loop(
            source_path, language,
            strategy_name="llm_controlled",
            max_rounds=self.config.get_rounds("controlled"),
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

        if "random_controlled" in enabled:
            for seed in self.config.baselines.random_seeds:
                results.append(
                    run_random_controlled_baseline(
                        source_path,
                        num_schedules=self.config.baselines.random_schedules,
                        seed=seed,
                    )
                )

        return results
