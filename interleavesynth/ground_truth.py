"""Load ground-truth bug types for benchmark files."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .schemas import BugType


@dataclass(frozen=True)
class GroundTruthInfo:
    """Ground truth for a benchmark: known bug types + human explanation."""

    bug_types: list[BugType] = field(default_factory=list)
    explanation: str = ""

# Regex to parse "Known bug type: <type>" from source file header comments.
_COMMENT_PATTERN = re.compile(r"Known bug type:\s*(\w+)", re.IGNORECASE)

# Benchmarks without header comments — hardcoded ground truth.
# Source: benchmark suite documentation + manual inspection.

# SCTBench concurrent-software-benchmarks
SCTBENCH_GROUND_TRUTH: dict[str, list[BugType]] = {
    "account_bad.c": [BugType.ATOMICITY_VIOLATION],
    "arithmetic_prog_bad.c": [BugType.ATOMICITY_VIOLATION],
    "bluetooth_driver_bad.c": [BugType.ORDER_VIOLATION],
    "carter01_bad.c": [BugType.ORDER_VIOLATION],
    "circular_buffer_bad.c": [BugType.DATA_RACE],
    "deadlock01_bad.c": [BugType.DEADLOCK],
    "fsbench_bad.c": [BugType.ASSERTION_VIOLATION],
    "lazy01_bad.c": [BugType.ORDER_VIOLATION],
    "phase01_bad.c": [BugType.ASSERTION_VIOLATION],
    "queue_bad.c": [BugType.DATA_RACE],
    "reorder_3_bad.c": [BugType.ORDER_VIOLATION],
    "reorder_4_bad.c": [BugType.ORDER_VIOLATION],
    "reorder_5_bad.c": [BugType.ORDER_VIOLATION],
    "reorder_10_bad.c": [BugType.ORDER_VIOLATION],
    "reorder_20_bad.c": [BugType.ORDER_VIOLATION],
    "stack_bad.c": [BugType.DATA_RACE],
    "sync01_bad.c": [BugType.ASSERTION_VIOLATION],
    "sync02_bad.c": [BugType.ASSERTION_VIOLATION],
    "token_ring_bad.c": [BugType.DEADLOCK],
    "twostage_bad.c": [BugType.ATOMICITY_VIOLATION],
    "twostage_100_bad.c": [BugType.ATOMICITY_VIOLATION],
    "wronglock_bad.c": [BugType.DATA_RACE],
    "wronglock_3_bad.c": [BugType.DATA_RACE],
}

# Dining philosophers — all deadlock
DINING_PHIL_GROUND_TRUTH: dict[str, list[BugType]] = {
    f"din_phil{n}_sat.c": [BugType.DEADLOCK] for n in range(2, 8)
}

# Inspect benchmarks — mixed bug types
INSPECT_GROUND_TRUTH: dict[str, list[BugType]] = {
    "bbuf.c": [BugType.DATA_RACE],
    "boundedBuffer.c": [BugType.DATA_RACE],
    "dpor-example1.c": [BugType.DATA_RACE],
    "dpor-example2.c": [BugType.DATA_RACE],
    "dpor-example3.c": [BugType.DATA_RACE],
    "philosopher.c": [BugType.DEADLOCK],
    "race01.c": [BugType.DATA_RACE],
    "simple1.c": [BugType.DATA_RACE],
}

# ConVul CVE benchmarks — real-world concurrency vulnerabilities (all data races)
CONVUL_GROUND_TRUTH: dict[str, list[BugType]] = {
    "2009-3547.cpp": [BugType.DATA_RACE],
    "2011-2183.cpp": [BugType.DATA_RACE],
    "2013-1792.cpp": [BugType.DATA_RACE],
    "2015-7550.cpp": [BugType.DATA_RACE],
    "2016-1972.cpp": [BugType.DATA_RACE],
    "2016-1973.cpp": [BugType.DATA_RACE],
    "2016-7911.cpp": [BugType.DATA_RACE],
    "2016-9806.cpp": [BugType.DATA_RACE],
    "2017-15265.cpp": [BugType.DATA_RACE],
    "2017-6346.cpp": [BugType.DATA_RACE],
}

# Litmus tests (weak memory) — these have bugs under relaxed memory models
LITMUS_EVAL_GROUND_TRUTH: dict[str, list[BugType]] = {
    "2plus2w.c": [BugType.WEAK_MEMORY],
    "cowr.c": [BugType.WEAK_MEMORY],
    "iriw.c": [BugType.WEAK_MEMORY],
    "lb.c": [BugType.WEAK_MEMORY],
    "mp.c": [BugType.WEAK_MEMORY],
    "sb.c": [BugType.WEAK_MEMORY],
    "mp_fixed.c": [],  # fixed version, no bug
}

# Validation suite — novel benchmarks for methodology validation (includes clean programs)
VALIDATION_GROUND_TRUTH: dict[str, list[BugType]] = {
    "val01_bad.c": [BugType.DATA_RACE],
    "val02_bad.c": [BugType.DEADLOCK],
    "val03_bad.c": [BugType.DATA_RACE],
    "val04_bad.c": [BugType.DEADLOCK],
    "val05_clean.c": [],
    "val06_clean.c": [],
    "val07_bad.c": [BugType.DATA_RACE],
    "val08_bad.c": [BugType.DEADLOCK],
    "val09_bad.c": [BugType.DATA_RACE],
}

# Merge all hardcoded ground truth into one lookup
_HARDCODED_GROUND_TRUTH: dict[str, list[BugType]] = {
    **SCTBENCH_GROUND_TRUTH,
    **DINING_PHIL_GROUND_TRUTH,
    **INSPECT_GROUND_TRUTH,
    **CONVUL_GROUND_TRUTH,
    **LITMUS_EVAL_GROUND_TRUTH,
    **VALIDATION_GROUND_TRUTH,
}

_BUG_TYPE_BY_VALUE: dict[str, BugType] = {bt.value: bt for bt in BugType}


def _parse_from_comment(source_path: Path) -> list[BugType] | None:
    """Try to extract bug type from source file header comment."""
    try:
        # Only read first 512 bytes — the annotation is always in the header.
        header = source_path.read_text(encoding="utf-8", errors="replace")[:512]
    except OSError:
        return None

    match = _COMMENT_PATTERN.search(header)
    if match:
        value = match.group(1).lower()
        bt = _BUG_TYPE_BY_VALUE.get(value)
        if bt and bt != BugType.UNKNOWN:
            return [bt]
    return None


def _is_ordering_benchmark(source_path: Path) -> bool:
    """Check if this is a correct synchronization benchmark (no bugs expected)."""
    path_str = str(source_path).replace("\\", "/")
    return "ordering-bench" in path_str or "ordering-external" in path_str


def load_ground_truth(source_path: Path) -> list[BugType]:
    """Load known bug types for a benchmark file.

    Priority: source comment > hardcoded dict > path heuristic > fallback UNKNOWN.
    """
    # 1. Parse from source header comment
    from_comment = _parse_from_comment(source_path)
    if from_comment:
        return from_comment

    # 2. Hardcoded lookup (SCTBench, dining phil, inspect, ConVul, litmus)
    name = source_path.name
    if name in _HARDCODED_GROUND_TRUTH:
        gt = _HARDCODED_GROUND_TRUTH[name]
        return gt if gt else []  # empty list = no bug (e.g., mp_fixed.c)

    # 3. Ordering benchmarks are correct programs (no bugs)
    if _is_ordering_benchmark(source_path):
        return []

    # 4. Fallback
    return [BugType.UNKNOWN]


def load_ground_truth_with_explanation(source_path: Path) -> GroundTruthInfo:
    """Load ground truth with optional explanation from a sidecar .truth.json file.

    Falls back to ``load_ground_truth()`` for bug types if no sidecar exists.
    """
    bug_types = load_ground_truth(source_path)
    explanation = ""

    # Try to read explanation from .truth.json sidecar
    truth_path = source_path.with_suffix(".truth.json")
    if truth_path.exists():
        try:
            data = json.loads(truth_path.read_text(encoding="utf-8"))
            explanation = data.get("explanation", "")
        except (json.JSONDecodeError, OSError):
            pass

    return GroundTruthInfo(bug_types=bug_types, explanation=explanation)
