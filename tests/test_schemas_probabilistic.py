"""Tests for probabilistic pass schemas."""
import pytest
from pydantic import ValidationError
from interleavesynth.schemas import (
    ThreadWeight,
    SyncPointDistribution,
    DelayDistribution,
    ProbabilisticPrediction,
    SyncPointStats,
    RunTrace,
    ProbabilisticFeedback,
)


def test_thread_weight_valid():
    w = ThreadWeight(thread_id="writer", probability=0.8, reasoning="more likely")
    assert w.thread_id == "writer"
    assert w.probability == 0.8


def test_sync_point_distribution():
    dist = SyncPointDistribution(
        sync_point="mutex_lock at line 42",
        line_number=42,
        thread_weights=[
            ThreadWeight(thread_id="writer", probability=0.8, reasoning=""),
            ThreadWeight(thread_id="reader", probability=0.2, reasoning=""),
        ],
    )
    assert len(dist.thread_weights) == 2
    assert sum(w.probability for w in dist.thread_weights) == pytest.approx(1.0)


def test_delay_distribution():
    d = DelayDistribution(
        thread_id="writer",
        line_number=55,
        prob_inject=0.7,
        mean_us=300.0,
        std_us=100.0,
        reasoning="widen race window",
    )
    assert d.mean_us == 300.0


def test_probabilistic_prediction_full():
    pred = ProbabilisticPrediction(
        scheduler_distributions=[
            SyncPointDistribution(
                sync_point="mutex_lock at line 42",
                line_number=42,
                thread_weights=[
                    ThreadWeight(thread_id="writer", probability=1.0, reasoning=""),
                ],
            )
        ],
        delay_distributions=[
            DelayDistribution(
                thread_id="writer",
                line_number=55,
                prob_inject=0.5,
                mean_us=200.0,
                std_us=50.0,
                reasoning="",
            )
        ],
        overall_reasoning="writer holds lock too long",
        confidence=0.75,
    )
    assert pred.confidence == 0.75
    assert len(pred.scheduler_distributions) == 1
    assert len(pred.delay_distributions) == 1


def test_probabilistic_prediction_confidence_normalized():
    """Confidence given as percentage should be normalized to 0-1."""
    pred = ProbabilisticPrediction(
        scheduler_distributions=[],
        delay_distributions=[],
        overall_reasoning="",
        confidence=75,  # percentage
    )
    assert pred.confidence == pytest.approx(0.75)


def test_run_trace():
    trace = RunTrace(
        run_index=0,
        sync_point_outcomes=[("mutex_lock@42", "writer")],
        delays_applied=[(55, 312.5)],
        bug_found=False,
        output_summary="program exited normally",
    )
    assert trace.run_index == 0
    assert not trace.bug_found


def test_probabilistic_feedback():
    fb = ProbabilisticFeedback(
        round=1,
        num_runs=20,
        bugs_found=0,
        sync_point_stats=[
            SyncPointStats(
                sync_point="mutex_lock@42",
                line_number=42,
                thread_win_counts={"writer": 16, "reader": 4},
            )
        ],
        run_traces=[
            RunTrace(
                run_index=i,
                sync_point_outcomes=[],
                delays_applied=[],
                bug_found=False,
                output_summary="",
            )
            for i in range(20)
        ],
    )
    assert fb.num_runs == 20
    assert fb.bugs_found == 0
    assert len(fb.run_traces) == 20


def test_normalizer_zero_probability_not_corrupted():
    """prob=0.0 must not be replaced by 0.5 via falsy-or chain."""
    data = {
        "scheduler_distributions": [
            {
                "thread": "writer",
                "line": 9,
                "prob_yield": 0.0,   # intentionally zero
            },
        ],
        "delay_distributions": [],
        "overall_reasoning": "",
        "confidence": 0.5,
    }
    pred = ProbabilisticPrediction.model_validate(data)
    assert pred.scheduler_distributions[0].thread_weights[0].probability == 0.0


def test_normalizer_flat_format_with_prob_yield():
    """Flat per-thread items with prob_yield are grouped into thread_weights."""
    data = {
        "scheduler_distributions": [
            {"thread": "t1", "line": 9, "operation": "lock_a", "prob_yield": 0.8},
            {"thread": "t2", "line": 9, "operation": "lock_a", "prob_yield": 0.2},
        ],
        "delay_distributions": [],
        "overall_reasoning": "",
        "confidence": 0.5,
    }
    pred = ProbabilisticPrediction.model_validate(data)
    assert len(pred.scheduler_distributions) == 1
    weights = {w.thread_id: w.probability for w in pred.scheduler_distributions[0].thread_weights}
    assert weights["t1"] == pytest.approx(0.8)
    assert weights["t2"] == pytest.approx(0.2)


def test_normalizer_delay_ms_aliases_converted():
    """delay_ms_mean / delay_ms_std are converted from ms to µs."""
    data = {
        "scheduler_distributions": [],
        "delay_distributions": [
            {
                "thread_id": "writer",
                "line_number": 55,
                "prob_inject": 0.7,
                "delay_ms_mean": 10,   # 10ms → 10000µs
                "delay_ms_std": 2,     # 2ms  → 2000µs
            }
        ],
        "overall_reasoning": "",
        "confidence": 0.5,
    }
    pred = ProbabilisticPrediction.model_validate(data)
    d = pred.delay_distributions[0]
    assert d.mean_us == pytest.approx(10000.0)
    assert d.std_us == pytest.approx(2000.0)
