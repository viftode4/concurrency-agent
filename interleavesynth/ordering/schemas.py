"""Data classes for the memory ordering experiment."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AtomicOp:
    """A single atomic operation found in source code."""
    line: int               # 1-based line number
    op_kind: str            # "store", "load", "rmw", "fence", "exchange", "cas"
    variable: str           # variable name (empty for fence)
    current_ordering: str   # short name: "seq_cst", "relaxed", etc.
    raw_match: str          # full matched text for context


@dataclass
class OpGroundTruth:
    """Ground truth for one atomic operation."""
    line: int
    op_kind: str
    variable: str
    current_ordering: str
    minimum_safe: str
    mutations: dict[str, str] = field(default_factory=dict)  # ordering -> "safe"/"bug"


@dataclass
class BenchmarkGroundTruth:
    """Ground truth for one benchmark file."""
    file: str
    original_clean: bool
    ops: list[OpGroundTruth] = field(default_factory=list)
    total_mutations: int = 0
    total_genmc_runs: int = 0
    generation_time_s: float = 0.0


@dataclass
class PredictionResult:
    """Result of one LLM prediction for one benchmark."""
    file: str
    round_num: int
    predictions: list[dict]
    scores: list[dict] = field(default_factory=list)
    accuracy: float = 0.0
    safety_rate: float = 0.0
    unsafe_rate: float = 0.0


@dataclass
class RepairResult:
    """Result of attempting to repair one buggy file."""
    file: str
    original_has_bug: bool
    repaired: bool
    rounds: int
    fixes: list[dict] = field(default_factory=list)
    fixed_source: str = ""
    original_bug_report: str = ""
    final_genmc_output: str = ""
    wall_time_s: float = 0.0
