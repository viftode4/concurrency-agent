"""DEPRECATED: Feedback loop functions — now delegated to pass classes via orchestrator.

These shims exist for backward compatibility with evaluator.py.
Use TSanPass(config).run() / ControlledPass(config).run() instead.
"""

from __future__ import annotations

from pathlib import Path

from .config import Config, load_config
from .instrumenter import detect_language
from .schemas import ExperimentResult, Language


def _build_compat_config(
    max_rounds: int = 5,
    num_runs_per_round: int = 10,
    timeout_per_run: int = 10,
    llm_timeout: int = 600,
    stop_on_first_bug: bool = False,
) -> Config:
    """Build a Config from legacy kwargs for backward compat."""
    config = load_config()
    data = config.model_dump()
    data["pipeline"]["max_rounds"] = max_rounds
    data["pipeline"]["stop_on_first_bug"] = stop_on_first_bug
    data["passes"]["tsan"]["runs_per_round"] = num_runs_per_round
    data["passes"]["controlled"]["runs_per_round"] = num_runs_per_round
    data["docker"]["timeout_per_run"] = timeout_per_run
    data["llm"]["timeout"] = llm_timeout
    return Config.model_validate(data)


def run_feedback_loop(
    source_path: str | Path,
    max_rounds: int = 5,
    num_runs_per_round: int = 10,
    timeout_per_run: int = 10,
    llm_timeout: int = 600,
    stop_on_first_bug: bool = False,
) -> ExperimentResult:
    """DEPRECATED: Use TSanPass(config).run() instead."""
    from .passes.tsan import TSanPass
    config = _build_compat_config(max_rounds, num_runs_per_round, timeout_per_run, llm_timeout, stop_on_first_bug)
    sp = Path(source_path)
    return TSanPass(config).run(sp, detect_language(sp))


def run_controlled_feedback_loop(
    source_path: str | Path,
    max_rounds: int = 5,
    num_runs_per_round: int = 10,
    timeout_per_run: int = 10,
    llm_timeout: int = 600,
    stop_on_first_bug: bool = False,
) -> ExperimentResult:
    """DEPRECATED: Use ControlledPass(config).run() instead."""
    from .passes.controlled import ControlledPass
    config = _build_compat_config(max_rounds, num_runs_per_round, timeout_per_run, llm_timeout, stop_on_first_bug)
    sp = Path(source_path)
    return ControlledPass(config).run(sp, detect_language(sp))


