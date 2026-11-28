"""Analysis passes for InterleaveSynth pipeline."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .base import AnalysisPass


def get_pass_class(name: str) -> type[AnalysisPass]:
    """Get the pass class by name. Lazy imports to avoid circular dependencies."""
    if name == "tsan":
        from .tsan import TSanPass
        return TSanPass
    elif name == "controlled":
        from .controlled import ControlledPass
        return ControlledPass
    elif name == "genmc":
        from .genmc import GenMCPass
        return GenMCPass
    elif name == "nidhugg":
        from .nidhugg import NidhuggPass
        return NidhuggPass
    elif name == "probabilistic":
        from .probabilistic import ProbabilisticPass
        return ProbabilisticPass
    else:
        raise ValueError(f"Unknown pass: {name!r}. Available: tsan, controlled, genmc, nidhugg, probabilistic")
