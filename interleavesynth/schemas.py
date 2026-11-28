"""Pydantic data models for InterleaveSynth."""

from __future__ import annotations

from enum import Enum
from typing import Optional

import re

from pydantic import BaseModel, Field, field_validator, model_validator


class Language(str, Enum):
    C = "c"
    GO = "go"


class HintAction(str, Enum):
    YIELD = "yield"
    DELAY = "delay"


class BugType(str, Enum):
    DATA_RACE = "data_race"
    ATOMICITY_VIOLATION = "atomicity_violation"
    ORDER_VIOLATION = "order_violation"
    DEADLOCK = "deadlock"
    WEAK_MEMORY = "weak_memory"
    ASSERTION_VIOLATION = "assertion_violation"
    UNINITIALIZED_READ = "uninitialized_read"
    THREAD_LEAK = "thread_leak"
    UNKNOWN = "unknown"


class RunStatus(str, Enum):
    """Execution-level status independent of bug classification."""

    CLEAN = "clean"
    BUG_FOUND = "bug_found"
    TIMEOUT = "timeout"
    BUILD_FAILURE = "build_failure"
    TOOL_ERROR = "tool_error"
    INCONCLUSIVE = "inconclusive"


class MemoryOrdering(str, Enum):
    """C11 memory orderings."""
    RELAXED = "relaxed"
    CONSUME = "consume"
    ACQUIRE = "acquire"
    RELEASE = "release"
    ACQ_REL = "acq_rel"
    SEQ_CST = "seq_cst"


class ScheduleHint(BaseModel):
    """A single scheduling hint: where to inject a delay/yield."""

    thread_id: str = Field(description="Thread identifier (e.g. 'thread_A', 'goroutine_1')")
    action: HintAction = Field(description="Type of scheduling action")
    line_number: int = Field(description="Source line number to inject before/after")
    delay_us: int = Field(default=0, description="Delay in microseconds (for delay action)")
    reasoning: str = Field(default="", description="Why this point is dangerous")


class SchedulePrediction(BaseModel):
    """LLM prediction of dangerous interleavings."""

    hints: list[ScheduleHint] = Field(description="List of scheduling hints")
    predicted_bug_type: BugType = Field(default=BugType.UNKNOWN)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    overall_reasoning: str = Field(default="")


class ScheduleStep(BaseModel):
    """A single step in a deterministic thread schedule."""

    thread_id: int = Field(description="Thread index (0=main, 1=first pthread_create, etc.)")
    operation: str = Field(default="any", description="Advisory: 'any', 'lock', 'unlock', 'cond_wait', etc.")
    reasoning: str = Field(default="", description="Why this scheduling decision matters")


class DeterministicSchedule(BaseModel):
    """LLM prediction of an exact thread execution order for controlled scheduling."""

    steps: list[ScheduleStep] = Field(description="Ordered list of thread scheduling steps")
    predicted_bug_type: BugType = Field(default=BugType.UNKNOWN)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    overall_reasoning: str = Field(default="")
    fallback: str = Field(default="fifo", description="Fallback policy: 'fifo', 'random', or 'block'")

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, v: float) -> float:
        """Normalize confidence from percentage (0-100) to fraction (0-1) if needed."""
        if isinstance(v, (int, float)) and v > 1.0:
            return v / 100.0
        return v


class ControlledFeedbackEntry(BaseModel):
    """One round of the controlled feedback loop."""

    round_number: int
    schedule: DeterministicSchedule
    result: "BugReport"


class UnifiedPrediction(BaseModel):
    """LLM prediction containing both delay hints and a thread schedule."""

    hints: list[ScheduleHint] = Field(default_factory=list)
    steps: list[ScheduleStep] = Field(default_factory=list)
    predicted_bug_type: BugType = Field(default=BugType.UNKNOWN)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    overall_reasoning: str = Field(default="")
    fallback: str = Field(default="fifo", description="Fallback policy for controlled scheduler")
    normalization_fixes: int = Field(
        default=0,
        description="Number of field aliases / format corrections applied during LLM output normalization",
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_llm_drift(cls, data: dict) -> dict:
        """Normalize common LLM output drift in hints and steps."""
        if not isinstance(data, dict):
            return data

        fixes = 0

        # Normalize hints: LLM uses many alternative field names
        if "hints" in data and isinstance(data["hints"], list):
            normalized = []
            for h in data["hints"]:
                if not isinstance(h, dict):
                    continue
                # thread_id aliases
                if "thread_id" not in h:
                    for alias in ("function", "func", "thread", "name", "location"):
                        if alias in h:
                            h["thread_id"] = h.pop(alias)
                            fixes += 1
                            break
                    else:
                        h["thread_id"] = "unknown"
                        fixes += 1
                # line_number aliases
                if "line_number" not in h:
                    for alias in ("line", "line_no", "lineno"):
                        if alias in h:
                            h["line_number"] = h.pop(alias)
                            fixes += 1
                            break
                # action aliases: "type" is common
                if "action" not in h:
                    for alias in ("type", "kind"):
                        if alias in h:
                            val = h.pop(alias)
                            if val in ("yield", "delay"):
                                h["action"] = val
                            else:
                                h["action"] = "yield"
                            fixes += 1
                            break
                    else:
                        h["action"] = "yield"
                        fixes += 1
                normalized.append(h)
            data["hints"] = normalized

        # Normalize steps: LLM sometimes returns strings like "T0(create)"
        if "steps" in data and isinstance(data["steps"], list):
            normalized = []
            for s in data["steps"]:
                if isinstance(s, str):
                    m = re.match(r"T(\d+)\((\w+)\)", s)
                    if m:
                        normalized.append({
                            "thread_id": int(m.group(1)),
                            "operation": m.group(2),
                        })
                        fixes += 1
                elif isinstance(s, dict):
                    # Coerce thread_id to int (LLM returns "1", "T0", "T2", etc.)
                    if "thread_id" in s:
                        tid = s["thread_id"]
                        if isinstance(tid, str):
                            # Strip "T" prefix: "T0" -> "0"
                            stripped = re.sub(r'^[Tt]', '', tid)
                            try:
                                s["thread_id"] = int(stripped)
                                fixes += 1
                            except (ValueError, TypeError):
                                s["thread_id"] = 0
                                fixes += 1
                    normalized.append(s)
            data["steps"] = normalized

        data["normalization_fixes"] = data.get("normalization_fixes", 0) + fixes
        return data

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, v: float) -> float:
        """Normalize confidence from percentage (0-100) to fraction (0-1) if needed."""
        if isinstance(v, (int, float)) and v > 1.0:
            return v / 100.0
        return v


class BugReport(BaseModel):
    """Result from running an instrumented program."""

    found_bug: bool = Field(default=False)
    status: RunStatus = Field(default=RunStatus.INCONCLUSIVE)
    bug_type: BugType = Field(default=BugType.UNKNOWN)
    predicted_bug_type: BugType = Field(
        default=BugType.UNKNOWN,
        description="LLM's predicted bug type for this run",
    )
    type_match: Optional[bool] = Field(
        default=None,
        description="Whether predicted type matches detected type (via hierarchy)",
    )
    sanitizer_output: str = Field(default="")
    hints_used: list[ScheduleHint] = Field(default_factory=list)
    execution_time_s: float = Field(default=0.0)
    num_runs: int = Field(default=0)
    runs_with_bugs: int = Field(default=0)
    mode: str = Field(default="", description="Execution mode label (tsan/controlled/unified/etc)")
    metadata: dict[str, str] = Field(default_factory=dict)
    strict_type_match: Optional[bool] = Field(
        default=None,
        description="Exact string match — no hierarchy, no UNKNOWN wildcard",
    )
    bug_during_fallback: Optional[bool] = Field(
        default=None,
        description="True if bug detected during FIFO fallback, False if during LLM prefix",
    )
    prefix_steps_executed: Optional[int] = Field(
        default=None,
        description="LLM-generated schedule steps executed before fallback or bug",
    )
    total_steps_in_schedule: Optional[int] = Field(
        default=None,
        description="Total steps in the controlled schedule",
    )


class FeedbackEntry(BaseModel):
    """One round of the feedback loop."""

    round_number: int
    prediction: SchedulePrediction
    result: BugReport


class UnifiedFeedbackEntry(BaseModel):
    """One round of the unified feedback loop."""

    round_number: int
    prediction: UnifiedPrediction
    tsan_result: BugReport
    controlled_result: BugReport


class ExperimentResult(BaseModel):
    """Result of running one strategy on one benchmark."""

    benchmark: str
    strategy: str
    total_schedules: int = Field(default=0, description="Number of schedule variations tried")
    bugs_found: int = Field(default=0)
    schedules_to_first_bug: Optional[int] = Field(default=None)
    wall_time_s: float = Field(default=0.0)
    bug_reports: list[BugReport] = Field(default_factory=list)
    type_match_rate: float = Field(
        default=0.0,
        description="Fraction of bug-finding rounds where predicted type matched detected",
    )
    llm_schema_failures: int = Field(
        default=0,
        description="Rounds where LLM output failed schema validation after retries",
    )
    first_bug_round: Optional[int] = Field(
        default=None,
        description="Which feedback round (1-indexed) found the first bug",
    )
    time_to_first_bug_s: Optional[float] = Field(
        default=None,
        description="Wall-clock seconds from experiment start to first bug",
    )
    llm_retry_attempts: int = Field(
        default=0,
        description="Total LLM schema retry attempts across all rounds (not just failures)",
    )
    total_executions: int = Field(
        default=0,
        description="Actual program execution count (num_runs summed across all reports)",
    )
    strict_type_match_rate: float = Field(
        default=0.0,
        description="Fraction of bug reports with exact type string match",
    )
    bugs_in_prefix: int = Field(
        default=0,
        description="Bugs found during LLM-generated schedule prefix",
    )
    bugs_in_fallback: int = Field(
        default=0,
        description="Bugs found during FIFO fallback phase",
    )
    rounds_used: Optional[int] = Field(
        default=None,
        description="Actual rounds executed (may be < rounds_available due to adaptive stop)",
    )
    rounds_available: Optional[int] = Field(
        default=None,
        description="Maximum rounds this experiment was allowed to run",
    )
    adaptive_stopped: Optional[bool] = Field(
        default=None,
        description="True if adaptive controller triggered early stopping",
    )
    llm_normalization_fixes: int = Field(
        default=0,
        description="Total LLM output normalizations across all rounds",
    )
    triage_enabled: Optional[bool] = Field(
        default=None,
        description="True if this experiment used triage-derived context (bug type hint)",
    )
    triage_bug_type: Optional[str] = Field(
        default=None,
        description="The triage-predicted bug type fed to this pass, if any",
    )


class EvaluationResult(BaseModel):
    """Full evaluation of one benchmark across all strategies."""

    benchmark: str
    language: Language
    num_threads: int = Field(default=2)
    known_bug_types: list[BugType] = Field(default_factory=list)
    experiments: list[ExperimentResult] = Field(default_factory=list)

    def is_buggy(self) -> bool:
        """Whether this benchmark is expected to contain a bug."""
        return bool(self.known_bug_types)


class SuiteMetrics(BaseModel):
    """Aggregate metrics across a full benchmark suite run."""

    detection: dict[str, dict] = Field(
        default_factory=dict,
        description="Strategy -> DetectionMetrics as dict",
    )
    classification: dict = Field(
        default_factory=dict,
        description="ClassificationMetrics as dict",
    )


# ─── GenMC / Weak Memory Models ───


class AtomicSuggestion(BaseModel):
    """LLM suggestion for an atomic ordering change to expose weak memory bugs."""

    variable: str = Field(description="Variable or atomic operation name")
    line_number: int = Field(description="Source line number")
    current_ordering: MemoryOrdering = Field(default=MemoryOrdering.SEQ_CST)
    suggested_ordering: MemoryOrdering = Field(description="Weaker ordering to try")
    reasoning: str = Field(default="")


class LitmusAssertion(BaseModel):
    """An assertion for GenMC to check — tests whether a specific weak outcome is reachable."""

    condition: str = Field(description="C expression (e.g., 'r1 == 1 && r2 == 0')")
    description: str = Field(default="")
    expected_reachable: bool = Field(
        default=True,
        description="True if this state should be reachable under weak memory",
    )


class WeakMemoryPrediction(BaseModel):
    """LLM prediction for weak memory model testing via GenMC."""

    atomic_suggestions: list[AtomicSuggestion] = Field(default_factory=list)
    litmus_assertions: list[LitmusAssertion] = Field(default_factory=list)
    source_transform: str = Field(
        default="",
        description="Optional: full transformed source with weakened orderings",
    )
    memory_model: str = Field(default="rc11", description="'rc11' or 'imm'")
    predicted_bug_type: BugType = Field(default=BugType.UNKNOWN)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    overall_reasoning: str = Field(default="")

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, v: float) -> float:
        if isinstance(v, (int, float)) and v > 1.0:
            return v / 100.0
        return v


class WeakMemoryFeedbackEntry(BaseModel):
    """One round of the GenMC feedback loop."""

    round_number: int
    prediction: WeakMemoryPrediction
    result: BugReport


def merge_dual_mode_reports(tsan: BugReport, ctrl: BugReport) -> BugReport:
    """Merge TSan and controlled-mode reports into one.

    Bug found if either mode found a bug. TSan bug type takes priority
    (it provides richer output). hints_used comes from tsan (already set).
    """
    if tsan.found_bug or ctrl.found_bug:
        merged_type = tsan.bug_type if tsan.found_bug else ctrl.bug_type
        output_parts = []
        if tsan.found_bug:
            output_parts.append(f"[TSan] {tsan.sanitizer_output}")
        if ctrl.found_bug:
            output_parts.append(f"[Controlled] {ctrl.sanitizer_output}")
        return BugReport(
            found_bug=True,
            bug_type=merged_type,
            sanitizer_output="\n===\n".join(output_parts),
            hints_used=tsan.hints_used,
            num_runs=tsan.num_runs + ctrl.num_runs,
            runs_with_bugs=tsan.runs_with_bugs + ctrl.runs_with_bugs,
            execution_time_s=tsan.execution_time_s + ctrl.execution_time_s,
        )
    return BugReport(
        found_bug=False,
        num_runs=tsan.num_runs + ctrl.num_runs,
        execution_time_s=tsan.execution_time_s + ctrl.execution_time_s,
    )

# ─── Probabilistic Pass ───


class DetectionMode(str, Enum):
    """Which execution backend the LLM believes will expose the bug."""
    TSAN = "tsan"          # Delay injection + ThreadSanitizer (data races, use-after-free)
    CONTROLLED = "controlled"  # Mutex-level controlled scheduler (deadlocks, order violations)
    BOTH = "both"          # Run both backends (LLM is uncertain or bug spans both types)


class ThreadWeight(BaseModel):
    """Probability weight for one thread at a sync point."""

    thread_id: str = Field(description="Thread identifier (function name or 'thread_N')")
    probability: float = Field(ge=0.0, le=1.0, description="Probability this thread runs next")
    reasoning: str = Field(default="", description="Why this thread is more/less likely dangerous")


class SyncPointDistribution(BaseModel):
    """Probability distribution over threads at one synchronization point."""

    sync_point: str = Field(description="Human-readable label, e.g. 'mutex_lock at line 42'")
    line_number: int = Field(description="Source line number of this sync point")
    thread_weights: list[ThreadWeight] = Field(
        description="Per-thread probabilities — should sum to 1.0"
    )


class DelayDistribution(BaseModel):
    """Probability distribution for delay injection at one source line."""

    thread_id: str = Field(description="Thread function to inject delay into")
    line_number: int = Field(description="Source line number to inject before")
    prob_inject: float = Field(ge=0.0, le=1.0, description="Probability of injecting a delay at all")
    mean_us: float = Field(ge=0.0, description="Mean delay in microseconds")
    std_us: float = Field(ge=0.0, description="Standard deviation of delay in microseconds")
    reasoning: str = Field(default="", description="Why this line is a good delay injection point")


class ProbabilisticPrediction(BaseModel):
    """LLM prediction as explicit probability distributions over schedules and delays."""

    scheduler_distributions: list[SyncPointDistribution] = Field(
        default_factory=list,
        description="Per-sync-point thread probability distributions",
    )
    delay_distributions: list[DelayDistribution] = Field(
        default_factory=list,
        description="Per-line delay injection probability distributions",
    )
    overall_reasoning: str = Field(
        default="", description="LLM explanation of what race condition is being modelled"
    )
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    detection_mode: DetectionMode = Field(
        default=DetectionMode.TSAN,
        description="Which backend to use: 'tsan' for races, 'controlled' for deadlocks/order violations, 'both' if uncertain",
    )
    predicted_bug_type: BugType = Field(
        default=BugType.UNKNOWN,
        description="LLM's predicted bug type for probabilistic analysis",
    )

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, v: float) -> float:
        if isinstance(v, (int, float)) and v > 1.0:
            return v / 100.0
        return v

    @model_validator(mode="before")
    @classmethod
    def normalize_llm_drift(cls, data: dict) -> dict:
        """Normalize common LLM field name aliases before Pydantic validation.

        Handles two main drift patterns:
        1. scheduler_distributions: LLM emits flat per-thread items (thread, prob_yield)
           instead of nested per-sync-point items with thread_weights list.
        2. delay_distributions: LLM uses aliases (thread, line, delay_ms_mean, delay_ms_std)
           instead of (thread_id, line_number, mean_us, std_us).
        """
        if not isinstance(data, dict):
            return data

        # detection_mode aliases — rename only, field has a default so missing is fine
        if "detection_mode" not in data:
            for alias in ("mode", "detection", "analysis_mode", "execution_mode", "backend"):
                if alias in data:
                    data["detection_mode"] = data.pop(alias)
                    break

        # ── scheduler_distributions ──────────────────────────────────────────
        raw_sched = data.get("scheduler_distributions") or []
        if raw_sched and isinstance(raw_sched, list) and isinstance(raw_sched[0], dict):
            first = raw_sched[0]
            is_flat = "thread_weights" not in first and (
                "thread" in first or "prob_yield" in first or "prob" in first
            )
            if is_flat:
                # Group flat per-thread items into per-sync-point items with thread_weights.
                from collections import defaultdict
                groups: dict = defaultdict(list)
                order: list = []
                for item in raw_sched:
                    line = (
                        item.get("line_number")
                        or item.get("line")
                        or item.get("lineno")
                        or 0
                    )
                    sync = (
                        item.get("sync_point")
                        or item.get("operation")
                        or item.get("description")
                        or f"sync_point_at_line_{line}"
                    )
                    key = (sync, line)
                    if key not in groups:
                        order.append(key)
                    thread = (
                        item.get("thread_id")
                        or item.get("thread")
                        or item.get("name")
                        or "unknown"
                    )
                    prob = next(
                        (item[k] for k in ("probability", "prob_yield", "prob") if k in item),
                        0.5,
                    )
                    groups[key].append({
                        "thread_id": thread,
                        "probability": float(prob),
                        "reasoning": item.get("reasoning", ""),
                    })
                normalized = []
                for key in order:
                    sync, line = key
                    weights = groups[key]
                    total = sum(w["probability"] for w in weights)
                    if total > 0:
                        for w in weights:
                            w["probability"] = w["probability"] / total
                    normalized.append({
                        "sync_point": sync,
                        "line_number": line,
                        "thread_weights": weights,
                    })
                data["scheduler_distributions"] = normalized
            else:
                # Already nested — fix field name aliases only, no fabrication.
                import re as _re
                for item in raw_sched:
                    # sync_point aliases — rename only
                    if "sync_point" not in item:
                        for alias in ("operation", "step_type", "event", "point",
                                      "label", "description", "name", "type"):
                            if alias in item:
                                item["sync_point"] = item.pop(alias)
                                break
                    if "line_number" not in item:
                        for alias in ("line", "lineno", "line_no"):
                            if alias in item:
                                item["line_number"] = item.pop(alias)
                                break
                        else:
                            # Try to extract from sync_point label if it contains a digit
                            sp = item.get("sync_point", "")
                            m = _re.search(r"\d+", sp)
                            if m:
                                item["line_number"] = int(m.group())

        # ── delay_distributions ──────────────────────────────────────────────
        raw_delays = data.get("delay_distributions") or []
        normalized_delays = []
        for item in raw_delays:
            if not isinstance(item, dict):
                normalized_delays.append(item)
                continue
            # thread_id aliases — rename only, no fabrication
            if "thread_id" not in item:
                for alias in ("thread", "function", "name", "func", "task",
                               "actor", "worker", "goroutine", "description"):
                    if alias in item:
                        item["thread_id"] = item.pop(alias)
                        break
            # line_number aliases — rename only, no fabrication
            if "line_number" not in item:
                for alias in ("line", "lineno", "line_no"):
                    if alias in item:
                        item["line_number"] = item.pop(alias)
                        break
                else:
                    # location may be a string — try to extract a digit
                    import re as _re
                    loc = item.pop("location", None)
                    if loc is not None:
                        m = _re.search(r"\d+", str(loc))
                        if m:
                            item["line_number"] = int(m.group())
            # mean_us — unit conversion aliases only (ms → us), no fabrication
            if "mean_us" not in item:
                ms_mean_aliases = (
                    "mean_ms", "delay_ms_mean", "delay_mean_ms", "mean_delay_ms",
                    "delay_ms", "duration_ms", "latency_ms", "avg_ms", "average_ms",
                    "max_delay_ms", "delay_max_ms", "mean_delay",
                )
                us_mean_aliases = (
                    "delay_mean_us", "mean_delay_us", "delay_us", "duration_us",
                    "latency_us", "avg_us", "average_us", "max_delay_us", "delay_max_us",
                    "mean", "average", "delay", "max", "delay_max", "amount_us",
                )
                for alias in ms_mean_aliases:
                    if alias in item:
                        item["mean_us"] = float(item.pop(alias)) * 1000.0
                        break
                else:
                    for alias in us_mean_aliases:
                        if alias in item:
                            item["mean_us"] = float(item.pop(alias))
                            break
            # std_us — unit conversion aliases only, no fabrication
            if "std_us" not in item:
                ms_std_aliases = (
                    "std_ms", "delay_ms_std", "delay_std_ms", "std_delay_ms",
                    "jitter_ms", "sigma_ms",
                )
                ms_variance_aliases = ("variance_ms",)
                us_std_aliases = (
                    "delay_std_us", "std_delay_us", "std", "sigma", "jitter",
                    "std_deviation", "deviation", "spread",
                )
                us_variance_aliases = ("variance",)
                import math
                for alias in ms_std_aliases:
                    if alias in item:
                        item["std_us"] = float(item.pop(alias)) * 1000.0
                        break
                else:
                    for alias in ms_variance_aliases:
                        if alias in item:
                            item["std_us"] = math.sqrt(float(item.pop(alias))) * 1000.0
                            break
                    else:
                        for alias in us_std_aliases:
                            if alias in item:
                                item["std_us"] = float(item.pop(alias))
                                break
                        else:
                            for alias in us_variance_aliases:
                                if alias in item:
                                    item["std_us"] = math.sqrt(float(item.pop(alias)))
                                    break
            # prob_inject aliases — rename only, no fabrication
            if "prob_inject" not in item:
                for alias in ("prob", "probability", "p_inject"):
                    if alias in item:
                        item["prob_inject"] = item.pop(alias)
                        break
            normalized_delays.append(item)
        data["delay_distributions"] = normalized_delays

        return data


class SyncPointStats(BaseModel):
    """Aggregate statistics for one sync point across N runs."""

    sync_point: str
    line_number: int
    thread_win_counts: dict[str, int] = Field(
        default_factory=dict, description="How often each thread won this sync point"
    )


class RunTrace(BaseModel):
    """Full trace of one sampled execution."""

    run_index: int
    sync_point_outcomes: list[tuple[str, str]] = Field(
        default_factory=list,
        description="(sync_point_label, winning_thread_id) per sync point",
    )
    delays_applied: list[tuple[int, float]] = Field(
        default_factory=list,
        description="(line_number, actual_delay_us) for delays that were injected",
    )
    bug_found: bool = Field(default=False)
    output_summary: str = Field(default="", description="First 200 chars of program output")


class ProbabilisticFeedback(BaseModel):
    """Feedback sent to the LLM after one round of probabilistic sampling."""

    round: int
    num_runs: int
    bugs_found: int
    sync_point_stats: list[SyncPointStats] = Field(default_factory=list)
    run_traces: list[RunTrace] = Field(default_factory=list)
