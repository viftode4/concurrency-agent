"""Standard evaluation metrics for detection and classification."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Optional

from .classification import bug_type_matches, coarsen_bug_type, hierarchy_breadth
from .schemas import BugType, EvaluationResult


# ── Binary detection metrics ─────────────────────────────────────────────────


@dataclass(frozen=True)
class DetectionMetrics:
    """Binary detection metrics across a benchmark suite."""

    total: int
    true_positives: int
    false_negatives: int
    true_negatives: int = 0
    false_positives: int = 0

    @property
    def tpr(self) -> float:
        """True positive rate (recall / sensitivity)."""
        p = self.true_positives + self.false_negatives
        return self.true_positives / p if p else 0.0

    @property
    def precision(self) -> float:
        d = self.true_positives + self.false_positives
        return self.true_positives / d if d else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.tpr
        return 2 * p * r / (p + r) if (p + r) else 0.0

    @property
    def fpr(self) -> Optional[float]:
        """False positive rate (None if no negative benchmarks)."""
        n = self.true_negatives + self.false_positives
        return self.false_positives / n if n else None

    @property
    def tnr(self) -> Optional[float]:
        """True negative rate / specificity (None if no negative benchmarks)."""
        n = self.true_negatives + self.false_positives
        return self.true_negatives / n if n else None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["tpr"] = self.tpr
        d["precision"] = self.precision
        d["f1"] = self.f1
        d["fpr"] = self.fpr
        d["tnr"] = self.tnr
        return d


# ── Multi-class classification metrics ───────────────────────────────────────


@dataclass(frozen=True)
class ClassificationMetrics:
    """Bug type classification metrics (coarsened)."""

    confusion_matrix: dict[str, dict[str, int]]
    type_match_rate: float
    strict_type_match_rate: float
    per_class_precision: dict[str, float]
    per_class_recall: dict[str, float]
    total_classified: int
    false_classification_count: int = 0
    false_classification_rate: float = 0.0
    avg_hierarchy_breadth: float = 0.0

    def to_dict(self) -> dict:
        return {
            "confusion_matrix": self.confusion_matrix,
            "type_match_rate": self.type_match_rate,
            "strict_type_match_rate": self.strict_type_match_rate,
            "per_class_precision": self.per_class_precision,
            "per_class_recall": self.per_class_recall,
            "total_classified": self.total_classified,
            "false_classification_count": self.false_classification_count,
            "false_classification_rate": self.false_classification_rate,
            "avg_hierarchy_breadth": self.avg_hierarchy_breadth,
        }


# ── Computation ──────────────────────────────────────────────────────────────


def compute_detection_metrics(
    results: list[EvaluationResult],
) -> dict[str, DetectionMetrics]:
    """Compute binary detection metrics per strategy.

    A benchmark is "positive" if known_bug_types is non-empty and not just [UNKNOWN].
    """
    strategy_counts: dict[str, dict[str, int]] = defaultdict(
        lambda: {"tp": 0, "fn": 0, "tn": 0, "fp": 0, "total": 0}
    )

    for result in results:
        has_known_bug = bool(
            result.known_bug_types
            and result.known_bug_types != [BugType.UNKNOWN]
        )

        for exp in result.experiments:
            c = strategy_counts[exp.strategy]
            c["total"] += 1

            if has_known_bug:
                if exp.bugs_found > 0:
                    c["tp"] += 1
                else:
                    c["fn"] += 1
            else:
                # Clean benchmark (or unknown ground truth — skip for metrics)
                if exp.bugs_found > 0:
                    c["fp"] += 1
                else:
                    c["tn"] += 1

    return {
        strategy: DetectionMetrics(
            total=c["total"],
            true_positives=c["tp"],
            false_negatives=c["fn"],
            true_negatives=c["tn"],
            false_positives=c["fp"],
        )
        for strategy, c in strategy_counts.items()
    }


def compute_classification_metrics(
    results: list[EvaluationResult],
) -> ClassificationMetrics:
    """Compute bug type classification metrics from LLM experiments.

    Uses coarsened categories (race, deadlock, memory, assertion, unknown)
    and the bug type hierarchy to determine matches.
    """
    # Collect (predicted, detected) pairs from bug reports
    matches = 0
    total = 0
    cm: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for result in results:
        for exp in result.experiments:
            for report in exp.bug_reports:
                if not report.found_bug:
                    continue
                predicted = report.predicted_bug_type
                detected = report.bug_type
                if predicted == BugType.UNKNOWN and detected == BugType.UNKNOWN:
                    continue

                total += 1
                if bug_type_matches(predicted, detected):
                    matches += 1

                pred_coarse = coarsen_bug_type(predicted)
                det_coarse = coarsen_bug_type(detected)
                cm[pred_coarse][det_coarse] += 1

    # Per-class precision and recall from confusion matrix
    all_classes = sorted(set(list(cm.keys()) + [c for row in cm.values() for c in row]))
    per_class_precision: dict[str, float] = {}
    per_class_recall: dict[str, float] = {}

    for cls in all_classes:
        # Precision: of all predictions for this class, how many were correct?
        pred_total = sum(cm[cls].values())
        per_class_precision[cls] = cm[cls].get(cls, 0) / pred_total if pred_total else 0.0

        # Recall: of all actual instances of this class, how many did we predict?
        actual_total = sum(cm[pred][cls] for pred in cm)
        per_class_recall[cls] = cm[cls].get(cls, 0) / actual_total if actual_total else 0.0

    # Strict type match rate (exact string equality, no hierarchy, no UNKNOWN wildcard)
    strict_matches = 0
    strict_total = 0
    for result in results:
        for exp in result.experiments:
            for report in exp.bug_reports:
                if not report.found_bug or report.strict_type_match is None:
                    continue
                strict_total += 1
                if report.strict_type_match:
                    strict_matches += 1

    # False classification: bugs found but type misclassified (hierarchy match)
    found_with_type = [
        report
        for result in results
        for exp in result.experiments
        for report in exp.bug_reports
        if report.found_bug and report.type_match is not None
    ]
    false_class_count = sum(1 for r in found_with_type if not r.type_match)
    false_class_rate = false_class_count / len(found_with_type) if found_with_type else 0.0

    # Average hierarchy breadth: how many detection types each prediction accepts
    breadths = [
        hierarchy_breadth(report.predicted_bug_type)
        for result in results
        for exp in result.experiments
        for report in exp.bug_reports
        if report.found_bug and report.predicted_bug_type != BugType.UNKNOWN
    ]
    avg_breadth = sum(breadths) / len(breadths) if breadths else 0.0

    return ClassificationMetrics(
        confusion_matrix=dict(cm),
        type_match_rate=matches / total if total else 0.0,
        strict_type_match_rate=strict_matches / strict_total if strict_total else 0.0,
        per_class_precision=per_class_precision,
        per_class_recall=per_class_recall,
        total_classified=total,
        false_classification_count=false_class_count,
        false_classification_rate=false_class_rate,
        avg_hierarchy_breadth=avg_breadth,
    )


# ── Formatting ───────────────────────────────────────────────────────────────


def format_detection_table(metrics: dict[str, DetectionMetrics]) -> str:
    """Format detection metrics as an ASCII table."""
    lines = [
        f"{'Strategy':<30} {'TP':>4} {'FN':>4} {'TPR':>6} {'Prec':>6} {'F1':>6}",
        "-" * 62,
    ]
    for strategy, m in sorted(metrics.items()):
        lines.append(
            f"{strategy:<30} {m.true_positives:>4} {m.false_negatives:>4} "
            f"{m.tpr:>5.1%} {m.precision:>5.1%} {m.f1:>5.1%}"
        )

    # Note about FPR/TNR
    has_negatives = any(
        m.true_negatives + m.false_positives > 0 for m in metrics.values()
    )
    if not has_negatives:
        lines.append("")
        lines.append("Note: FPR/TNR undefined (no bug-free benchmarks in suite)")

    return "\n".join(lines)


def format_classification_table(metrics: ClassificationMetrics) -> str:
    """Format classification metrics as an ASCII table."""
    lines = [
        f"Bug Type Classification (hierarchy-aware match rate: {metrics.type_match_rate:.1%})",
        f"Total classified: {metrics.total_classified}",
        "",
    ]

    if metrics.confusion_matrix:
        all_classes = sorted(
            set(
                list(metrics.confusion_matrix.keys())
                + [c for row in metrics.confusion_matrix.values() for c in row]
            )
        )
        # Header
        header = f"{'Predicted \\ Detected':<20}" + "".join(f"{c:>10}" for c in all_classes)
        lines.append(header)
        lines.append("-" * len(header))
        for pred in all_classes:
            row = f"{pred:<20}"
            for det in all_classes:
                count = metrics.confusion_matrix.get(pred, {}).get(det, 0)
                row += f"{count:>10}"
            lines.append(row)

        lines.append("")
        lines.append(f"{'Class':<15} {'Precision':>10} {'Recall':>10}")
        lines.append("-" * 35)
        for cls in all_classes:
            p = metrics.per_class_precision.get(cls, 0.0)
            r = metrics.per_class_recall.get(cls, 0.0)
            lines.append(f"{cls:<15} {p:>9.1%} {r:>9.1%}")

    return "\n".join(lines)
