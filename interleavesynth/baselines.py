"""Baseline comparison strategies: random delay injection, PCT, stress testing."""

from __future__ import annotations

import random
import re
import tempfile
import time
from pathlib import Path
from typing import Callable

from .instrumenter import detect_language, instrument
from .runner import run_controlled, run_dual_mode, run_instrumented
from .schemas import (
    BugReport,
    BugType,
    DeterministicSchedule,
    ExperimentResult,
    HintAction,
    Language,
    ScheduleHint,
    ScheduleStep,
    UnifiedPrediction,
    merge_dual_mode_reports,
)


# ─── Thread/goroutine function detection ───


def _find_candidate_lines(source: str, language: Language) -> list[tuple[str, int, int]]:
    """Find thread/goroutine functions. Returns (name, start_line, end_line)."""
    if language == Language.C:
        pattern = re.compile(r"void\s*\*\s*(\w+)\s*\(\s*void\s*\*", re.MULTILINE)
    else:
        pattern = re.compile(r"func\s+(\w+)\s*\(", re.MULTILINE)

    functions = []
    lines = source.split("\n")

    for match in pattern.finditer(source):
        func_name = match.group(1)
        if language == Language.GO and func_name == "main":
            continue
        start_pos = match.start()
        line_num = source[:start_pos].count("\n") + 1

        brace_count = 0
        end_line = line_num
        started = False
        for i in range(line_num - 1, len(lines)):
            for ch in lines[i]:
                if ch == "{":
                    brace_count += 1
                    started = True
                elif ch == "}":
                    brace_count -= 1
            if started and brace_count == 0:
                end_line = i + 1
                break

        functions.append((func_name, line_num, end_line))

    return functions


def _generate_random_hints(
    source: str,
    language: Language,
    num_hints: int = 3,
    seed: int | None = None,
) -> list[ScheduleHint]:
    """Generate random scheduling hints within thread function bodies."""
    rng = random.Random(seed)
    functions = _find_candidate_lines(source, language)

    if not functions:
        lines = source.split("\n")
        candidate_lines = [
            i + 1
            for i, line in enumerate(lines)
            if line.strip() and not line.strip().startswith("//") and not line.strip().startswith("#")
        ]
        if not candidate_lines:
            return []
        chosen = rng.sample(candidate_lines, min(num_hints, len(candidate_lines)))
        return [
            ScheduleHint(
                thread_id="unknown",
                action=rng.choice([HintAction.YIELD, HintAction.DELAY]),
                line_number=ln,
                delay_us=rng.choice([0, 10, 50]),
                reasoning="random injection",
            )
            for ln in chosen
        ]

    hints = []
    lines = source.split("\n")
    for _ in range(num_hints):
        func_name, start, end = rng.choice(functions)
        candidate_lines = [
            ln for ln in range(start + 1, end)
            if ln <= len(lines)
            and lines[ln - 1].strip()
            and lines[ln - 1].strip() not in ("{", "}")
        ]
        if not candidate_lines:
            continue
        line = rng.choice(candidate_lines)
        hints.append(
            ScheduleHint(
                thread_id=func_name,
                action=rng.choice([HintAction.YIELD, HintAction.DELAY]),
                line_number=line,
                delay_us=rng.choice([0, 10, 50]),
                reasoning="random injection",
            )
        )
    return hints


def _count_threads_c(source: str) -> int:
    """Count threads created via pthread_create in C source."""
    creates = len(re.findall(r"pthread_create\s*\(", source))
    return 1 + creates


def _generate_random_schedule(
    num_threads: int,
    num_steps: int = 20,
    seed: int | None = None,
) -> DeterministicSchedule:
    """Generate a random deterministic schedule."""
    rng = random.Random(seed)
    steps = [
        ScheduleStep(thread_id=rng.randint(0, num_threads - 1), operation="any", reasoning="random")
        for _ in range(num_steps)
    ]
    return DeterministicSchedule(
        steps=steps,
        predicted_bug_type=BugType.UNKNOWN,
        confidence=0.0,
        overall_reasoning="Random schedule baseline",
        fallback="fifo",
    )


# ─── Shared baseline loop ───


def _run_baseline_loop(
    source_path: Path,
    strategy_name: str,
    num_schedules: int,
    generate_fn: Callable[[int], BugReport],
) -> ExperimentResult:
    """Shared loop for all schedule-based baselines.

    Args:
        source_path: Benchmark source file.
        strategy_name: Name for the ExperimentResult strategy field.
        num_schedules: Number of schedule iterations.
        generate_fn: Called with iteration index i, returns a BugReport.
    """
    bug_reports: list[BugReport] = []
    schedules_to_first: int | None = None
    total_bugs = 0
    total_executions = 0
    time_to_first_bug: float | None = None
    start = time.time()

    for i in range(num_schedules):
        report = generate_fn(i)
        bug_reports.append(report)
        total_executions += report.num_runs
        if report.found_bug:
            total_bugs += 1
            if schedules_to_first is None:
                schedules_to_first = i + 1
                time_to_first_bug = time.time() - start

    return ExperimentResult(
        benchmark=source_path.name,
        strategy=strategy_name,
        total_schedules=num_schedules,
        bugs_found=total_bugs,
        schedules_to_first_bug=schedules_to_first,
        wall_time_s=time.time() - start,
        bug_reports=bug_reports,
        total_executions=total_executions,
        time_to_first_bug_s=time_to_first_bug,
    )


# ─── Public baseline runners ───


def run_random_baseline(
    source_path: str | Path,
    num_schedules: int = 10,
    hints_per_schedule: int = 3,
    num_runs_per_schedule: int = 5,
    seed: int = 42,
) -> ExperimentResult:
    """Run random delay injection baseline."""
    source_path = Path(source_path)
    language = detect_language(source_path)
    source = source_path.read_text(encoding="utf-8")
    suffix = ".c" if language == Language.C else ".go"

    def generate_fn(i: int) -> BugReport:
        hints = _generate_random_hints(source, language, hints_per_schedule, seed=seed + i)
        instrumented = instrument(source, hints, language)
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=suffix, delete=False, encoding="utf-8"
        ) as f:
            f.write(instrumented)
            tmp_path = f.name
        try:
            return run_instrumented(tmp_path, language, hints, num_runs_per_schedule)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    return _run_baseline_loop(source_path, "random", num_schedules, generate_fn)


def run_stress_baseline(
    source_path: str | Path,
    total_runs: int = 50,
) -> ExperimentResult:
    """Run stress testing baseline: run with sanitizer many times, no instrumentation."""
    source_path = Path(source_path)
    language = detect_language(source_path)
    start = time.time()
    report = run_instrumented(source_path, language, num_runs=total_runs)
    elapsed = time.time() - start
    return ExperimentResult(
        benchmark=source_path.name,
        strategy="stress",
        total_schedules=1,
        bugs_found=1 if report.found_bug else 0,
        schedules_to_first_bug=1 if report.found_bug else None,
        wall_time_s=elapsed,
        bug_reports=[report],
        total_executions=report.num_runs,
        time_to_first_bug_s=elapsed if report.found_bug else None,
    )


def run_pct_baseline(
    source_path: str | Path,
    num_schedules: int = 10,
    num_priority_points: int = 2,
    num_runs_per_schedule: int = 5,
    seed: int = 42,
) -> ExperimentResult:
    """Simplified PCT (Probabilistic Concurrency Testing) baseline."""
    source_path = Path(source_path)
    language = detect_language(source_path)
    source = source_path.read_text(encoding="utf-8")
    suffix = ".c" if language == Language.C else ".go"
    functions = _find_candidate_lines(source, language)

    if not functions:
        return ExperimentResult(
            benchmark=source_path.name,
            strategy="pct",
            total_schedules=0,
            bugs_found=0,
        )

    lines = source.split("\n")
    all_candidates = [
        (func_name, ln)
        for func_name, start, end in functions
        for ln in range(start + 1, end)
        if ln <= len(lines) and lines[ln - 1].strip() and lines[ln - 1].strip() not in ("{", "}")
    ]

    def generate_fn(i: int) -> BugReport:
        rng_i = random.Random(seed + i)
        chosen = (
            all_candidates if len(all_candidates) < num_priority_points
            else rng_i.sample(all_candidates, num_priority_points)
        )
        hints = [
            ScheduleHint(
                thread_id=func_name,
                action=HintAction.DELAY,
                line_number=ln,
                delay_us=(j + 1) * 50,
                reasoning=f"PCT priority change point {j + 1}",
            )
            for j, (func_name, ln) in enumerate(chosen)
        ]
        instrumented = instrument(source, hints, language)
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=suffix, delete=False, encoding="utf-8"
        ) as f:
            f.write(instrumented)
            tmp_path = f.name
        try:
            return run_instrumented(tmp_path, language, hints, num_runs_per_schedule)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    return _run_baseline_loop(source_path, "pct", num_schedules, generate_fn)


def run_random_controlled_baseline(
    source_path: str | Path,
    num_schedules: int = 10,
    steps_per_schedule: int = 20,
    num_runs_per_schedule: int = 5,
    seed: int = 42,
) -> ExperimentResult:
    """Run random controlled scheduling baseline."""
    source_path = Path(source_path)
    language = detect_language(source_path)
    source = source_path.read_text(encoding="utf-8")
    num_threads = _count_threads_c(source)

    def generate_fn(i: int) -> BugReport:
        schedule = _generate_random_schedule(num_threads, steps_per_schedule, seed=seed + i)
        return run_controlled(source_path, language, schedule, num_runs_per_schedule)

    return _run_baseline_loop(source_path, "random_controlled", num_schedules, generate_fn)


def run_random_unified_baseline(
    source_path: str | Path,
    num_schedules: int = 10,
    hints_per_schedule: int = 3,
    steps_per_schedule: int = 20,
    num_runs_per_schedule: int = 5,
    seed: int = 42,
) -> ExperimentResult:
    """Run random unified baseline: random hints + random schedule, both modes."""
    source_path = Path(source_path)
    language = detect_language(source_path)
    source = source_path.read_text(encoding="utf-8")
    num_threads = _count_threads_c(source)

    def generate_fn(i: int) -> BugReport:
        hints = _generate_random_hints(source, language, hints_per_schedule, seed=seed + i)
        rand_schedule = _generate_random_schedule(num_threads, steps_per_schedule, seed=seed + i + 1000)
        prediction = UnifiedPrediction(
            hints=hints,
            steps=rand_schedule.steps,
            predicted_bug_type=BugType.UNKNOWN,
            confidence=0.0,
            overall_reasoning="Random unified baseline",
            fallback=rand_schedule.fallback,
        )
        instrumented = instrument(source, hints, language) if hints else source
        tsan_report, ctrl_report = run_dual_mode(
            source_path, language, prediction, instrumented, num_runs_per_schedule
        )
        return merge_dual_mode_reports(tsan_report, ctrl_report)

    return _run_baseline_loop(source_path, "random_unified", num_schedules, generate_fn)
