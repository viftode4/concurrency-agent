"""Tests for probabilistic LLM functions (mocked — no real LLM calls)."""
import json
from unittest.mock import patch

from interleavesynth.llm import predict_probabilistic, refine_probabilistic
from interleavesynth.schemas import (
    ProbabilisticFeedback,
    ProbabilisticPrediction,
    RunTrace,
    SyncPointStats,
)

_VALID_RESPONSE = json.dumps({
    "scheduler_distributions": [
        {
            "sync_point": "mutex_lock at line 42",
            "line_number": 42,
            "thread_weights": [
                {"thread_id": "writer", "probability": 0.8, "reasoning": "more likely"},
                {"thread_id": "reader", "probability": 0.2, "reasoning": "less likely"},
            ],
        }
    ],
    "delay_distributions": [
        {
            "thread_id": "writer",
            "line_number": 55,
            "prob_inject": 0.7,
            "mean_us": 300.0,
            "std_us": 100.0,
            "reasoning": "widen race window",
        }
    ],
    "overall_reasoning": "writer reads while reader writes",
    "confidence": 0.75,
})


def test_predict_probabilistic_parses_response():
    with patch("interleavesynth.llm._call_llm", return_value=_VALID_RESPONSE):
        result, retries = predict_probabilistic("int x = 0;", timeout=10)
    assert isinstance(result, ProbabilisticPrediction)
    assert len(result.scheduler_distributions) == 1
    assert result.confidence == 0.75
    assert retries == 0


def test_predict_probabilistic_returns_empty_on_empty_distributions():
    response = json.dumps({
        "scheduler_distributions": [],
        "delay_distributions": [],
        "overall_reasoning": "no shared state",
        "confidence": 0.1,
    })
    with patch("interleavesynth.llm._call_llm", return_value=response):
        result, retries = predict_probabilistic("int main() {}", timeout=10)
    assert len(result.scheduler_distributions) == 0
    assert len(result.delay_distributions) == 0


def test_refine_probabilistic_parses_response():
    feedback = ProbabilisticFeedback(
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
        run_traces=[RunTrace(run_index=i, bug_found=False, output_summary="") for i in range(20)],
    )
    with patch("interleavesynth.llm._call_llm", return_value=_VALID_RESPONSE):
        result, retries = refine_probabilistic("int x = 0;", feedback, timeout=10)
    assert isinstance(result, ProbabilisticPrediction)
    assert retries == 0
