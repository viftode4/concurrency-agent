"""Tests for the probabilistic sampler."""
import pytest
from interleavesynth.sampler import sample_once, sample_n
from interleavesynth.schemas import (
    DelayDistribution,
    DeterministicSchedule,
    ProbabilisticPrediction,
    ScheduleHint,
    SyncPointDistribution,
    ThreadWeight,
)


def _make_prediction(
    writer_prob: float = 0.8,
    delay_prob: float = 1.0,
    mean_us: float = 300.0,
) -> ProbabilisticPrediction:
    return ProbabilisticPrediction(
        scheduler_distributions=[
            SyncPointDistribution(
                sync_point="mutex_lock at line 42",
                line_number=42,
                thread_weights=[
                    ThreadWeight(thread_id="writer", probability=writer_prob, reasoning=""),
                    ThreadWeight(thread_id="reader", probability=1.0 - writer_prob, reasoning=""),
                ],
            )
        ],
        delay_distributions=[
            DelayDistribution(
                thread_id="writer",
                line_number=55,
                prob_inject=delay_prob,
                mean_us=mean_us,
                std_us=50.0,
                reasoning="",
            )
        ],
        overall_reasoning="test",
        confidence=0.8,
    )


def test_sample_once_returns_correct_types():
    pred = _make_prediction()
    schedule, hints = sample_once(pred, seed=0)
    assert isinstance(schedule, DeterministicSchedule)
    assert isinstance(hints, list)
    assert all(isinstance(h, ScheduleHint) for h in hints)


def test_sample_once_schedule_has_correct_length():
    pred = _make_prediction()
    schedule, _ = sample_once(pred, seed=0)
    # One sync point → one step
    assert len(schedule.steps) == 1


def test_sample_once_winner_is_valid_thread():
    pred = _make_prediction()
    schedule, _ = sample_once(pred, seed=0)
    # thread_id in ScheduleStep is int (0-based index)
    # winner should be 0 (writer=thread 0) or 1 (reader=thread 1)
    assert schedule.steps[0].thread_id in (0, 1)


def test_sample_once_delay_always_injected_when_prob_1():
    pred = _make_prediction(delay_prob=1.0)
    _, hints = sample_once(pred, seed=0)
    assert len(hints) == 1
    assert hints[0].line_number == 55


def test_sample_once_delay_never_injected_when_prob_0():
    pred = _make_prediction(delay_prob=0.0)
    _, hints = sample_once(pred, seed=0)
    assert len(hints) == 0


def test_sample_once_delay_non_negative():
    """Delay must be >= 0 even with high std."""
    pred = _make_prediction(mean_us=10.0)
    for seed in range(50):
        _, hints = sample_once(pred, seed=seed)
        for h in hints:
            assert h.delay_us >= 0


def test_sample_once_deterministic():
    """Same seed produces same result."""
    pred = _make_prediction()
    r1 = sample_once(pred, seed=42)
    r2 = sample_once(pred, seed=42)
    assert r1[0].steps[0].thread_id == r2[0].steps[0].thread_id
    assert len(r1[1]) == len(r2[1])


def test_sample_once_different_seeds_differ():
    """Different seeds should not always produce the same result (probabilistically)."""
    pred = _make_prediction(writer_prob=0.5)  # 50/50 — will differ
    results = {sample_once(pred, seed=i)[0].steps[0].thread_id for i in range(20)}
    assert len(results) > 1  # should see both threads across 20 seeds


def test_sample_n_returns_n_samples():
    pred = _make_prediction()
    samples = sample_n(pred, n=10)
    assert len(samples) == 10


def test_sample_n_all_different_seeds():
    """Each sample in sample_n should use a different seed."""
    pred = _make_prediction(writer_prob=0.5)
    samples = sample_n(pred, n=20, base_seed=0)
    thread_ids = [s[0].steps[0].thread_id for s in samples]
    # With 50/50 distribution and 20 seeds, we should see both values
    assert len(set(thread_ids)) > 1


def test_sample_n_empty_prediction():
    """Empty prediction (no sync points, no delays) should produce empty schedule."""
    pred = ProbabilisticPrediction(
        scheduler_distributions=[],
        delay_distributions=[],
        overall_reasoning="",
        confidence=0.5,
    )
    samples = sample_n(pred, n=5)
    for schedule, hints in samples:
        assert len(schedule.steps) == 0
        assert len(hints) == 0


def test_sample_once_skips_empty_thread_weights():
    """Empty thread_weights list must not crash — the sync point is silently skipped."""
    pred = ProbabilisticPrediction(
        scheduler_distributions=[
            SyncPointDistribution(
                sync_point="empty_point",
                line_number=10,
                thread_weights=[],  # LLM emitted empty array
            ),
            SyncPointDistribution(
                sync_point="valid_point",
                line_number=20,
                thread_weights=[ThreadWeight(thread_id="t1", probability=1.0, reasoning="")],
            ),
        ],
        delay_distributions=[],
        overall_reasoning="",
        confidence=0.5,
    )
    schedule, _ = sample_once(pred, seed=0)
    # Only the valid sync point produces a step
    assert len(schedule.steps) == 1
