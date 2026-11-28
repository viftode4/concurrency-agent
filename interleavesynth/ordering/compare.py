"""Method comparison and reporting for memory ordering experiments."""

from __future__ import annotations

import json
from pathlib import Path

from ..utils.logging import log as _log


def compare_methods(bench_dir: Path, results_dir: Path) -> dict:
    """Load all results and produce comparison table."""
    gt_file = results_dir / "ground_truth_all.json"
    if not gt_file.exists():
        _log(f"No ground truth found at {gt_file}. Run ground-truth first.", "ERR")
        return {}

    with open(gt_file) as f:
        ground_truths = json.load(f)

    methods = {}

    oneshot_file = results_dir / "oneshot_results.json"
    if oneshot_file.exists():
        with open(oneshot_file) as f:
            data = json.load(f)
        total_ops = sum(len(r.get("scores", [])) for r in data.values())
        correct = sum(1 for r in data.values() for s in r.get("scores", []) if s["verdict"] == "correct")
        safe = sum(1 for r in data.values() for s in r.get("scores", []) if s["verdict"] in ("correct", "over_conservative"))
        unsafe = sum(1 for r in data.values() for s in r.get("scores", []) if s["verdict"] == "UNSAFE")
        methods["LLM one-shot"] = {
            "accuracy": correct / total_ops if total_ops else 0,
            "safety_rate": safe / total_ops if total_ops else 0,
            "unsafe_rate": unsafe / total_ops if total_ops else 0,
            "total_ops": total_ops,
        }

    feedback_file = results_dir / "feedback_results.json"
    if feedback_file.exists():
        with open(feedback_file) as f:
            data = json.load(f)
        total_ops = correct = safe = unsafe = 0
        rounds_to_converge = []
        for fname, rounds in data.items():
            if not rounds:
                continue
            last = rounds[-1]
            total_ops += len(last.get("scores", []))
            correct += sum(1 for s in last.get("scores", []) if s["verdict"] == "correct")
            safe += sum(1 for s in last.get("scores", []) if s["verdict"] in ("correct", "over_conservative"))
            unsafe += sum(1 for s in last.get("scores", []) if s["verdict"] == "UNSAFE")
            for r in rounds:
                if r.get("safety_rate", 0) >= 1.0:
                    rounds_to_converge.append(r["round_num"])
                    break
            else:
                rounds_to_converge.append(len(rounds) + 1)
        methods["LLM + GenMC feedback"] = {
            "accuracy": correct / total_ops if total_ops else 0,
            "safety_rate": safe / total_ops if total_ops else 0,
            "unsafe_rate": unsafe / total_ops if total_ops else 0,
            "total_ops": total_ops,
            "avg_rounds_to_converge": (
                sum(rounds_to_converge) / len(rounds_to_converge) if rounds_to_converge else 0
            ),
        }

    random_file = results_dir / "random_results.json"
    if random_file.exists():
        with open(random_file) as f:
            data = json.load(f)
        if data:
            methods["Random guess"] = {
                "accuracy": sum(r["accuracy"] for r in data.values()) / len(data),
                "safety_rate": sum(r["safety_rate"] for r in data.values()) / len(data),
                "unsafe_rate": sum(r["unsafe_rate"] for r in data.values()) / len(data),
            }

    total_mutations = sum(gt.get("total_mutations", 0) for gt in ground_truths.values())
    total_genmc_runs = sum(gt.get("total_genmc_runs", 0) for gt in ground_truths.values())
    methods["Exhaustive GenMC"] = {
        "accuracy": 1.0,
        "safety_rate": 1.0,
        "unsafe_rate": 0.0,
        "total_genmc_runs": total_genmc_runs,
        "total_mutations": total_mutations,
    }

    print("\n" + "=" * 80)
    print("MEMORY ORDERING EXPERIMENT — METHOD COMPARISON")
    print("=" * 80)
    print(f"{'Method':<25} {'Accuracy':>10} {'Safety':>10} {'Unsafe':>10} {'Notes'}")
    print("-" * 80)
    for name, m in methods.items():
        notes = ""
        if "avg_rounds_to_converge" in m:
            notes = f"avg {m['avg_rounds_to_converge']:.1f} rounds"
        if "total_genmc_runs" in m:
            notes = f"{m['total_genmc_runs']} runs"
        print(f"{name:<25} {m['accuracy']:>9.1%} {m['safety_rate']:>9.1%} "
              f"{m['unsafe_rate']:>9.1%} {notes}")
    print("=" * 80 + "\n")

    comparison_file = results_dir / "comparison.json"
    with open(comparison_file, "w") as f:
        json.dump(methods, f, indent=2)
    _log(f"Saved comparison to {comparison_file}", "OK")

    return methods
