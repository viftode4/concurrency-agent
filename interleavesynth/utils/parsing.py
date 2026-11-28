"""Shared output parsing utilities for InterleaveSynth."""

from __future__ import annotations

from ..schemas import BugType, RunStatus

# Separator printed between individual runs in multi-run Docker scripts
RUN_SEP = "---RUN_SEP---"


def parse_runs(
    output: str,
    parse_fn,
) -> tuple[int, BugType, list[str]]:
    """Parse multi-run output split by RUN_SEP.

    Args:
        output: Combined stdout+stderr from a multi-run Docker script.
        parse_fn: Callable(text) -> (found: bool, bug_type: BugType, report: str).

    Returns:
        (bugs_found, bug_type, reports) where reports is the list of non-empty
        sanitizer outputs (capped at 3).
    """
    bugs_found = 0
    all_reports: list[str] = []
    bug_type = BugType.UNKNOWN

    for run_output in output.split(RUN_SEP):
        run_output = run_output.strip()
        if not run_output:
            continue
        found, bt, report = parse_fn(run_output)
        if found:
            bugs_found += 1
            bug_type = bt
            all_reports.append(report)

    return bugs_found, bug_type, all_reports[:3]


def classify_multi_run_output(
    output: str,
    parse_fn,
) -> tuple[RunStatus, int, BugType, list[str]]:
    """Classify multi-run output into status + parsed bug report aggregates."""
    bugs_found, bug_type, reports = parse_runs(output, parse_fn)
    if bugs_found > 0:
        return RunStatus.BUG_FOUND, bugs_found, bug_type, reports
    # If we had explicit run separators but no parsed bug, consider this clean.
    if RUN_SEP in output:
        return RunStatus.CLEAN, 0, BugType.UNKNOWN, []
    # No separators means runs may not have executed or output format was broken.
    return RunStatus.INCONCLUSIVE, 0, BugType.UNKNOWN, []
