"""Tests for probabilistic prompt templates."""
from interleavesynth.prompts import (
    PROBABILISTIC_INITIAL_PREDICTION,
    PROBABILISTIC_REFINEMENT,
    format_probabilistic_feedback,
)
from interleavesynth.schemas import (
    ProbabilisticFeedback,
    RunTrace,
    SyncPointStats,
)


def test_initial_template_has_required_placeholders():
    assert "{source_code}" in PROBABILISTIC_INITIAL_PREDICTION
    assert "{language}" in PROBABILISTIC_INITIAL_PREDICTION


def test_initial_template_formats():
    from interleavesynth.prompts import BUG_TYPE_DEFINITIONS
    result = PROBABILISTIC_INITIAL_PREDICTION.format(
        language="c",
        source_code="int x = 0;",
        bug_type_reference=BUG_TYPE_DEFINITIONS,
    )
    assert "int x = 0;" in result
    assert "probability" in result.lower()


def test_refinement_template_has_required_placeholders():
    assert "{source_code}" in PROBABILISTIC_REFINEMENT
    assert "{feedback_text}" in PROBABILISTIC_REFINEMENT


def test_format_feedback_contains_round():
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
                sync_point_outcomes=[("mutex_lock@42", "writer")],
                delays_applied=[],
                bug_found=False,
                output_summary="ok",
            )
            for i in range(20)
        ],
    )
    text = format_probabilistic_feedback(fb)
    assert "Round 1" in text
    assert "20" in text
    assert "writer" in text
    assert "16" in text


def test_format_feedback_shows_all_traces():
    fb = ProbabilisticFeedback(
        round=2,
        num_runs=5,
        bugs_found=1,
        sync_point_stats=[],
        run_traces=[
            RunTrace(
                run_index=i,
                sync_point_outcomes=[],
                delays_applied=[],
                bug_found=(i == 3),
                output_summary=f"run {i}",
            )
            for i in range(5)
        ],
    )
    text = format_probabilistic_feedback(fb)
    assert "BUG" in text.upper()
    assert "run 3" in text
