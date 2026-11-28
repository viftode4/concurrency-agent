"""Bug type triage: LLM classifies the likely bug type before the pipeline runs.

A single LLM call reads the source code and predicts the bug type with a confidence
score. The result routes the pipeline to the most appropriate tool(s), avoiding
wasted rounds on irrelevant passes (e.g., TSan on a deadlock program).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .config import LLMConfig
from .llm import call_llm, extract_json
from .prompts import BUG_TYPE_DEFINITIONS, TRIAGE_PROMPT
from .schemas import BugType, Language
from .utils.logging import log as _log


class TriageResult(BaseModel):
    """Result of the bug type triage step."""

    predicted_bug_type: BugType = Field(default=BugType.UNKNOWN)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    recommended_passes: list[str] = Field(default_factory=list)
    reasoning: str = Field(default="")


# Maps predicted bug type → best passes to run.
# None means "use all configured passes" (no filtering).
ROUTING_TABLE: dict[BugType, list[str] | None] = {
    BugType.DATA_RACE: ["tsan"],
    BugType.DEADLOCK: ["controlled"],
    BugType.WEAK_MEMORY: ["genmc"],
    BugType.ATOMICITY_VIOLATION: ["tsan", "controlled"],
    BugType.ORDER_VIOLATION: ["controlled", "tsan"],
    BugType.ASSERTION_VIOLATION: ["tsan", "controlled"],
    BugType.UNINITIALIZED_READ: ["genmc"],
    BugType.UNKNOWN: None,
}


def classify_bug_type(
    source: str,
    language: Language,
    config: LLMConfig,
) -> TriageResult:
    """Classify the likely concurrency bug type from source code alone.

    Single LLM call (~5 seconds). Returns a TriageResult with the predicted
    bug type, confidence, and recommended passes.
    """
    prompt = TRIAGE_PROMPT.format(
        language=language.value,
        source_code=source,
        bug_type_reference=BUG_TYPE_DEFINITIONS,
    )

    try:
        response = call_llm(prompt, timeout=config.timeout, config=config)
        data = extract_json(response)
    except Exception as e:
        _log(f"Triage LLM call failed: {e}", "WARN")
        return TriageResult(
            predicted_bug_type=BugType.UNKNOWN,
            confidence=0.0,
            reasoning=f"Triage failed: {e}",
        )

    # Parse bug type
    raw_type = data.get("predicted_bug_type", "unknown")
    try:
        bug_type = BugType(raw_type)
    except ValueError:
        bug_type = BugType.UNKNOWN

    # Parse confidence (handle percentage vs decimal)
    raw_conf = data.get("confidence", 0.0)
    try:
        confidence = float(raw_conf)
        if confidence > 1.0:
            confidence = confidence / 100.0
        confidence = max(0.0, min(1.0, confidence))
    except (TypeError, ValueError):
        confidence = 0.0

    reasoning = data.get("reasoning", data.get("overall_reasoning", ""))

    # Determine recommended passes
    recommended = ROUTING_TABLE.get(bug_type)
    if recommended is None:
        recommended = []  # caller should use all configured passes

    return TriageResult(
        predicted_bug_type=bug_type,
        confidence=confidence,
        recommended_passes=recommended,
        reasoning=str(reasoning),
    )


def filter_passes(
    configured_passes: list[str],
    triage: TriageResult,
    confidence_threshold: float = 0.5,
) -> list[str]:
    """Filter configured passes based on triage result.

    If confidence is below threshold or no recommendation, returns all configured passes.
    Otherwise returns the intersection of configured and recommended passes.
    """
    if triage.confidence < confidence_threshold:
        _log(
            f"[TRIAGE] Low confidence ({triage.confidence:.0%}), running all configured passes",
            "INFO",
        )
        return configured_passes

    if not triage.recommended_passes:
        return configured_passes

    # Intersect: only run passes that are both configured AND recommended
    filtered = [p for p in configured_passes if p in triage.recommended_passes]

    # Safety: if intersection is empty (e.g., recommended genmc but only tsan configured),
    # fall back to all configured passes
    if not filtered:
        _log(
            f"[TRIAGE] Recommended passes {triage.recommended_passes} not in configured "
            f"{configured_passes}, running all",
            "WARN",
        )
        return configured_passes

    _log(
        f"[TRIAGE] Predicted: {triage.predicted_bug_type.value} "
        f"({triage.confidence:.0%}) → running: {', '.join(filtered)}",
        "OK",
    )
    return filtered
