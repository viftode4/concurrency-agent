"""Tests for ProbabilisticPass (mocked runner and LLM)."""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from interleavesynth.config import Config
from interleavesynth.passes.probabilistic import ProbabilisticPass
from interleavesynth.schemas import (
    BugReport,
    BugType,
    DetectionMode,
    DeterministicSchedule,
    ExperimentResult,
    Language,
    ProbabilisticPrediction,
    SyncPointDistribution,
    ThreadWeight,
)


def _make_pass() -> ProbabilisticPass:
    config = Config()  # uses all defaults
    return ProbabilisticPass(config)


def _make_prediction() -> ProbabilisticPrediction:
    return ProbabilisticPrediction(
        scheduler_distributions=[],
        delay_distributions=[],
        overall_reasoning="test",
        confidence=0.5,
    )


def test_pass_name():
    assert ProbabilisticPass.name == "probabilistic"


def test_pass_returns_experiment_result(tmp_path):
    source = tmp_path / "test.c"
    source.write_text("int main() { return 0; }")

    no_bug = BugReport(found_bug=False, num_runs=10)

    with (
        patch("interleavesynth.passes.probabilistic.predict_probabilistic", return_value=_make_prediction()),
        patch("interleavesynth.passes.probabilistic.run_controlled", return_value=no_bug),
    ):
        p = _make_pass()
        result = p.run(source, Language.C)

    assert isinstance(result, ExperimentResult)
    assert result.strategy == "probabilistic"
    assert result.benchmark == "test.c"


def test_pass_finds_bug(tmp_path):
    source = tmp_path / "test.c"
    source.write_text("int main() { return 0; }")

    bug_report = BugReport(found_bug=True, bug_type=BugType.DATA_RACE, num_runs=1)

    # Prediction needs scheduler distributions so _run_sample actually calls run_controlled
    pred_with_steps = ProbabilisticPrediction(
        scheduler_distributions=[
            SyncPointDistribution(
                sync_point="mutex_lock at line 5",
                line_number=5,
                thread_weights=[
                    ThreadWeight(thread_id="writer", probability=0.7, reasoning="test"),
                    ThreadWeight(thread_id="reader", probability=0.3, reasoning="test"),
                ],
            ),
        ],
        delay_distributions=[],
        overall_reasoning="test",
        confidence=0.8,
        detection_mode=DetectionMode.CONTROLLED,
    )

    with (
        patch("interleavesynth.passes.probabilistic.predict_probabilistic", return_value=pred_with_steps),
        patch("interleavesynth.passes.probabilistic.run_controlled", return_value=bug_report),
    ):
        p = _make_pass()
        result = p.run(source, Language.C)

    assert result.bugs_found > 0


def test_pass_run_baselines_returns_list(tmp_path):
    source = tmp_path / "test.c"
    source.write_text("int main() { return 0; }")
    p = _make_pass()
    result = p.run_baselines(source, Language.C)
    assert isinstance(result, list)
