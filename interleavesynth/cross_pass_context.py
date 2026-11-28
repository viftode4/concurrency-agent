"""Cross-pass context: accumulates findings from previous passes for inter-pass feedback.

Immutable data structure that grows as each pass completes. Later passes see
what earlier passes found, enabling smarter predictions (e.g., controlled scheduler
targets the same lines where TSan found a race).
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

from .schemas import BugType, ExperimentResult

if TYPE_CHECKING:
    from .triage import TriageResult


class PassFinding(BaseModel):
    """Summary of what one pass found, for cross-pass communication."""

    pass_name: str
    found_bug: bool
    bug_type: BugType = BugType.UNKNOWN
    key_lines: list[int] = Field(default_factory=list)
    sanitizer_excerpt: str = ""


class CrossPassContext:
    """Immutable accumulator of findings from previous passes."""

    def __init__(
        self,
        triage: TriageResult | None = None,
        findings: tuple[PassFinding, ...] = (),
    ) -> None:
        self.triage = triage
        self.findings = findings

    def with_finding(self, finding: PassFinding) -> CrossPassContext:
        """Return a new context with an additional finding (immutable)."""
        return CrossPassContext(
            triage=self.triage,
            findings=self.findings + (finding,),
        )

    @property
    def has_findings(self) -> bool:
        return len(self.findings) > 0

    @property
    def any_bug_found(self) -> bool:
        return any(f.found_bug for f in self.findings)


def extract_finding(pass_name: str, result: ExperimentResult) -> PassFinding:
    """Extract a PassFinding from an ExperimentResult by parsing sanitizer output."""
    found = result.bugs_found > 0
    bug_type = BugType.UNKNOWN
    key_lines: list[int] = []
    excerpt = ""

    if found and result.bug_reports:
        # Use the first bug report
        report = next((r for r in result.bug_reports if r.found_bug), None)
        if report:
            bug_type = report.bug_type or BugType.UNKNOWN
            excerpt = (report.sanitizer_output or "")[:300]
            key_lines = _extract_lines_from_output(excerpt)

    return PassFinding(
        pass_name=pass_name,
        found_bug=found,
        bug_type=bug_type,
        key_lines=key_lines,
        sanitizer_excerpt=excerpt,
    )


def _extract_lines_from_output(output: str) -> list[int]:
    """Extract source line numbers from TSan/controlled scheduler output."""
    lines: list[int] = []
    # TSan format: "filename.c:42:5" or similar
    for match in re.finditer(r"\.(?:c|cpp|go):(\d+)", output):
        try:
            lines.append(int(match.group(1)))
        except ValueError:
            pass
    # Controlled scheduler format: "line 42" or "Line: 42"
    for match in re.finditer(r"[Ll]ine[\s:]+(\d+)", output):
        try:
            lines.append(int(match.group(1)))
        except ValueError:
            pass
    # Deduplicate, preserve order
    seen: set[int] = set()
    unique: list[int] = []
    for ln in lines:
        if ln not in seen:
            seen.add(ln)
            unique.append(ln)
    return unique


def format_cross_pass_context(ctx: CrossPassContext) -> str:
    """Format cross-pass findings for inclusion in a prompt."""
    if not ctx.has_findings and ctx.triage is None:
        return ""

    parts: list[str] = ["## Context from Previous Analysis"]

    if ctx.triage is not None:
        parts.append(
            f"**Bug type triage:** {ctx.triage.predicted_bug_type.value} "
            f"(confidence: {ctx.triage.confidence:.0%})"
        )
        if ctx.triage.reasoning:
            parts.append(f"**Triage reasoning:** {ctx.triage.reasoning[:200]}")

    for finding in ctx.findings:
        if finding.found_bug:
            lines_str = ", ".join(str(ln) for ln in finding.key_lines[:5])
            parts.append(
                f"- **[{finding.pass_name}]** Found {finding.bug_type.value}"
                + (f" at lines {lines_str}" if lines_str else "")
            )
            if finding.sanitizer_excerpt:
                # Show first 3 lines of output
                excerpt_lines = finding.sanitizer_excerpt.strip().split("\n")[:3]
                parts.append(f"  ```\n  {chr(10).join(excerpt_lines)}\n  ```")
        else:
            parts.append(f"- **[{finding.pass_name}]** No bug found.")

    if ctx.any_bug_found:
        parts.append(
            "\n**Use these findings to inform your prediction.** "
            "Focus on the same shared variables and lines identified above."
        )

    return "\n".join(parts)
