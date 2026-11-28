"""Bug type hierarchy: maps semantic bug types to the symptoms verifiers detect."""

from __future__ import annotations

from .schemas import BugType

# Semantic bug type -> set of verifier-reported symptoms that count as a match.
# E.g., atomicity violations manifest as data races or assertion failures at the
# TSan/GenMC level, so both are valid detections.
BUG_TYPE_HIERARCHY: dict[BugType, frozenset[BugType]] = {
    BugType.DATA_RACE: frozenset({BugType.DATA_RACE}),
    BugType.ATOMICITY_VIOLATION: frozenset({BugType.DATA_RACE, BugType.ASSERTION_VIOLATION}),
    BugType.ORDER_VIOLATION: frozenset({BugType.DATA_RACE, BugType.ASSERTION_VIOLATION}),
    BugType.DEADLOCK: frozenset({BugType.DEADLOCK}),
    BugType.WEAK_MEMORY: frozenset(
        {BugType.WEAK_MEMORY, BugType.DATA_RACE, BugType.UNINITIALIZED_READ,
         BugType.ASSERTION_VIOLATION}
    ),
    BugType.ASSERTION_VIOLATION: frozenset({BugType.ASSERTION_VIOLATION}),
    BugType.UNINITIALIZED_READ: frozenset({BugType.UNINITIALIZED_READ}),
    BugType.THREAD_LEAK: frozenset({BugType.THREAD_LEAK}),
}

# Coarse categories for confusion matrix readability
_COARSE_MAP: dict[BugType, str] = {
    BugType.DATA_RACE: "race",
    BugType.ATOMICITY_VIOLATION: "race",
    BugType.ORDER_VIOLATION: "race",
    BugType.DEADLOCK: "deadlock",
    BugType.WEAK_MEMORY: "memory",
    BugType.UNINITIALIZED_READ: "memory",
    BugType.ASSERTION_VIOLATION: "assertion",
    BugType.THREAD_LEAK: "resource_leak",
    BugType.UNKNOWN: "unknown",
}


def bug_type_matches(predicted: BugType, detected: BugType) -> bool:
    """Check if the detected verifier symptom is consistent with the predicted type.

    UNKNOWN on either side is not a match — the LLM must make a real prediction.
    """
    if predicted == BugType.UNKNOWN or detected == BugType.UNKNOWN:
        return False
    return detected in BUG_TYPE_HIERARCHY.get(predicted, frozenset())


def bug_type_matches_strict(predicted: BugType, detected: BugType) -> bool:
    """Strict match: exact equality. UNKNOWN never matches anything."""
    if predicted == BugType.UNKNOWN or detected == BugType.UNKNOWN:
        return False
    return predicted == detected


def hierarchy_breadth(bug_type: BugType) -> int:
    """Number of detection types accepted for a given semantic type."""
    return len(BUG_TYPE_HIERARCHY.get(bug_type, frozenset()))


def coarsen_bug_type(bt: BugType) -> str:
    """Map a BugType to a coarse category: race, deadlock, memory, assertion, unknown."""
    return _COARSE_MAP.get(bt, "unknown")
