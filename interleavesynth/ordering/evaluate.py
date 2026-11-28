"""LLM and random baseline evaluation for memory ordering predictions."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from ..llm import call_llm, extract_json
from ..prompts import ORDERING_PREDICTION, ORDERING_PREDICTION_FEEDBACK
from .atoms import FENCE_ORDERINGS, LOAD_ORDERINGS, ORDERING_STRENGTH, RMW_ORDERINGS, STORE_ORDERINGS
from .schemas import BenchmarkGroundTruth, OpGroundTruth, PredictionResult

from ..utils.logging import log as _log


# ─── Shared scoring helpers ───


def _score_prediction(prediction: dict, ground_truth: OpGroundTruth) -> dict:
    """Score a single prediction against ground truth."""
    pred_ordering = prediction.get("minimum_ordering", "").lower().replace("memory_order_", "")
    gt_minimum = ground_truth.minimum_safe

    pred_strength = ORDERING_STRENGTH.get(pred_ordering, -1)
    gt_strength = ORDERING_STRENGTH.get(gt_minimum, -1)

    if pred_strength == -1:
        verdict = "invalid"
    elif pred_ordering == gt_minimum:
        verdict = "correct"
    elif pred_strength > gt_strength:
        verdict = "over_conservative"
    elif pred_strength < gt_strength:
        verdict = "UNSAFE" if ground_truth.mutations.get(pred_ordering) == "bug" else "correct"
    else:
        verdict = "UNSAFE" if ground_truth.mutations.get(pred_ordering) == "bug" else "correct"

    return {
        "line": ground_truth.line,
        "variable": ground_truth.variable,
        "predicted": pred_ordering,
        "ground_truth": gt_minimum,
        "verdict": verdict,
    }


def _match_predictions_to_gt(
    predictions: list[dict], ground_truth: BenchmarkGroundTruth
) -> list[dict]:
    """Match predictions to ground truth by line number (fuzzy ±3 lines)."""
    gt_by_line = {op.line: op for op in ground_truth.ops}
    gt_lines = sorted(gt_by_line.keys())
    matched_gt: set[int] = set()
    scores = []

    for pred in predictions:
        line = pred.get("line", 0)
        if line in gt_by_line and line not in matched_gt:
            matched_gt.add(line)
            scores.append(_score_prediction(pred, gt_by_line[line]))
        else:
            best = None
            best_dist = 999
            for gl in gt_lines:
                if gl not in matched_gt and abs(gl - line) <= 3 and abs(gl - line) < best_dist:
                    best = gl
                    best_dist = abs(gl - line)
            if best is not None:
                matched_gt.add(best)
                _log(f"  Fuzzy match: LLM line {line} -> GT line {best} (off by {best_dist})", "INFO")
                scores.append(_score_prediction(pred, gt_by_line[best]))
            else:
                _log(f"  Warning: LLM predicted for line {line} which has no ground truth", "WARN")

    return scores


def _compute_metrics(scores: list[dict]) -> tuple[float, float, float]:
    """Return (accuracy, safety_rate, unsafe_rate)."""
    total = len(scores) if scores else 1
    correct = sum(1 for s in scores if s["verdict"] == "correct")
    safe = sum(1 for s in scores if s["verdict"] in ("correct", "over_conservative"))
    unsafe = sum(1 for s in scores if s["verdict"] == "UNSAFE")
    return correct / total, safe / total, unsafe / total


# ─── LLM callers ───


def _call_ordering_llm(source: str, timeout: int = 900) -> list[dict]:
    prompt = ORDERING_PREDICTION.format(source_code=source)
    response = call_llm(prompt, timeout=timeout)
    data = extract_json(response)
    return data.get("predictions", [])


def _call_ordering_llm_feedback(source: str, feedback: str, timeout: int = 900) -> list[dict]:
    prompt = ORDERING_PREDICTION_FEEDBACK.format(source_code=source, feedback=feedback)
    response = call_llm(prompt, timeout=timeout)
    data = extract_json(response)
    return data.get("predictions", [])


def _format_feedback(predictions: list[dict], scores: list[dict]) -> str:
    emoji = {
        "correct": "CORRECT",
        "over_conservative": "SAFE (over-conservative)",
        "UNSAFE": "**UNSAFE** -- GenMC found a bug!",
        "invalid": "INVALID ordering",
    }
    lines = []
    for pred, score in zip(predictions, scores):
        lines.append(
            f"- Line {score['line']} ({score['variable']}): "
            f"you predicted `{score['predicted']}`, ground truth minimum is `{score['ground_truth']}` "
            f"-- {emoji.get(score['verdict'], score['verdict'])}"
        )
    return "\n".join(lines)


# ─── Public evaluation functions ───


def evaluate_oneshot(
    source_path: Path, ground_truth: BenchmarkGroundTruth
) -> PredictionResult:
    """Run one-shot LLM prediction and score against ground truth."""
    source = source_path.read_text(encoding="utf-8")
    _log(f"One-shot evaluation of {source_path.name}...", "INFO")

    predictions = _call_ordering_llm(source)
    _log(f"  Got {len(predictions)} predictions from LLM", "INFO")

    scores = _match_predictions_to_gt(predictions, ground_truth)
    accuracy, safety_rate, unsafe_rate = _compute_metrics(scores)

    result = PredictionResult(
        file=source_path.name,
        round_num=1,
        predictions=predictions,
        scores=scores,
        accuracy=accuracy,
        safety_rate=safety_rate,
        unsafe_rate=unsafe_rate,
    )
    _log(
        f"  Accuracy: {accuracy:.1%}, Safety: {safety_rate:.1%}, Unsafe: {unsafe_rate:.1%}",
        "INFO",
    )
    return result


def evaluate_feedback(
    source_path: Path, ground_truth: BenchmarkGroundTruth, max_rounds: int = 3
) -> list[PredictionResult]:
    """Run LLM prediction with GenMC feedback loop."""
    source = source_path.read_text(encoding="utf-8")
    _log(f"Feedback evaluation of {source_path.name} (max {max_rounds} rounds)...", "INFO")

    results = []

    for round_num in range(1, max_rounds + 1):
        _log(f"  Round {round_num}/{max_rounds}...", "INFO")

        if round_num == 1:
            predictions = _call_ordering_llm(source)
        else:
            prev = results[-1]
            feedback = _format_feedback(prev.predictions, prev.scores)
            predictions = _call_ordering_llm_feedback(source, feedback)

        scores = _match_predictions_to_gt(predictions, ground_truth)
        accuracy, safety_rate, unsafe_rate = _compute_metrics(scores)

        result = PredictionResult(
            file=source_path.name,
            round_num=round_num,
            predictions=predictions,
            scores=scores,
            accuracy=accuracy,
            safety_rate=safety_rate,
            unsafe_rate=unsafe_rate,
        )
        results.append(result)
        _log(
            f"    Accuracy: {accuracy:.1%}, Safety: {safety_rate:.1%}, Unsafe: {unsafe_rate:.1%}",
            "INFO",
        )

        if safety_rate >= 1.0:
            _log(f"    Converged at round {round_num}!", "OK")
            break

    return results


def evaluate_random(
    source_path: Path, ground_truth: BenchmarkGroundTruth, num_trials: int = 10
) -> dict:
    """Random baseline: randomly predict orderings, check against ground truth."""
    import random

    ops = ground_truth.ops
    total_correct = total_safe = total_unsafe = total_ops = 0

    for _ in range(num_trials):
        for op in ops:
            if op.op_kind == "store":
                candidates = STORE_ORDERINGS
            elif op.op_kind == "load":
                candidates = LOAD_ORDERINGS
            elif op.op_kind == "fence":
                candidates = FENCE_ORDERINGS
            else:
                candidates = RMW_ORDERINGS

            guess = random.choice(candidates)
            total_ops += 1
            gt_strength = ORDERING_STRENGTH.get(op.minimum_safe, 3)
            guess_strength = ORDERING_STRENGTH.get(guess, 3)

            if guess == op.minimum_safe:
                total_correct += 1
                total_safe += 1
            elif guess_strength >= gt_strength:
                total_safe += 1
            elif op.mutations.get(guess) == "bug":
                total_unsafe += 1
            else:
                total_correct += 1

    return {
        "method": "random",
        "trials": num_trials,
        "accuracy": total_correct / total_ops if total_ops else 0,
        "safety_rate": total_safe / total_ops if total_ops else 0,
        "unsafe_rate": total_unsafe / total_ops if total_ops else 0,
    }


# ─── Directory-level evaluation ───


def _load_ground_truth(results_dir: Path, file_name: str, gt_data: dict) -> BenchmarkGroundTruth | None:
    """Reconstruct a BenchmarkGroundTruth from loaded JSON data."""
    if file_name not in gt_data:
        _log(f"Skipping {file_name}: no ground truth", "WARN")
        return None
    gt = BenchmarkGroundTruth(**gt_data[file_name])
    for i, op_dict in enumerate(gt.ops):
        if isinstance(op_dict, dict):
            gt.ops[i] = OpGroundTruth(**op_dict)
    return gt


def run_evaluate_dir(
    bench_dir: Path,
    results_dir: Path,
    mode: str = "oneshot",
    max_rounds: int = 3,
) -> None:
    """Run evaluation on all .c files in bench_dir, save results to results_dir."""
    gt_file = results_dir / "ground_truth_all.json"
    if not gt_file.exists():
        _log(f"No ground truth at {gt_file}. Run 'ground-truth' first.", "ERR")
        import sys
        sys.exit(1)

    with open(gt_file) as f:
        gt_data = json.load(f)

    c_files = sorted(bench_dir.glob("*.c"))

    if mode in ("oneshot", "all"):
        _log("Running one-shot LLM evaluation...", "INFO")
        oneshot_results = {}
        for src in c_files:
            gt = _load_ground_truth(results_dir, src.name, gt_data)
            if gt is None:
                continue
            result = evaluate_oneshot(src, gt)
            oneshot_results[src.name] = asdict(result)
        out_file = results_dir / "oneshot_results.json"
        with open(out_file, "w") as f:
            json.dump(oneshot_results, f, indent=2)
        _log(f"Saved one-shot results to {out_file}", "OK")

    if mode in ("feedback", "all"):
        _log(f"Running feedback LLM evaluation (max {max_rounds} rounds)...", "INFO")
        feedback_results = {}
        for src in c_files:
            gt = _load_ground_truth(results_dir, src.name, gt_data)
            if gt is None:
                continue
            results = evaluate_feedback(src, gt, max_rounds)
            feedback_results[src.name] = [asdict(r) for r in results]
        out_file = results_dir / "feedback_results.json"
        with open(out_file, "w") as f:
            json.dump(feedback_results, f, indent=2)
        _log(f"Saved feedback results to {out_file}", "OK")

    if mode in ("random", "all"):
        _log("Running random baseline...", "INFO")
        random_results = {}
        for src in c_files:
            gt = _load_ground_truth(results_dir, src.name, gt_data)
            if gt is None:
                continue
            random_results[src.name] = evaluate_random(src, gt, num_trials=100)
        out_file = results_dir / "random_results.json"
        with open(out_file, "w") as f:
            json.dump(random_results, f, indent=2)
        _log(f"Saved random results to {out_file}", "OK")
