"""GenMC analysis pass: LLM-guided weak memory model checking."""

from __future__ import annotations

import re
import time
from pathlib import Path

from ..config import Config
from ..docker_runner import run_in_docker, ensure_docker_image as _ensure_docker_image
from ..ordering.atoms import C11_ORDERING_MAP
from ..schemas import (
    BugReport,
    BugType,
    ExperimentResult,
    Language,
    WeakMemoryPrediction,
)
from ..utils.logging import log as _log
from .base import MemoryModelPass


# ─── GenMC output parsing ───


def _parse_genmc_output(text: str) -> tuple[bool, BugType, str]:
    """Parse GenMC output to detect bugs."""
    lower = text.lower()

    if "no errors were detected" in lower:
        return False, BugType.UNKNOWN, ""

    has_error = (
        "error:" in lower
        and ("safety violation" in lower or "race" in lower or "uninit" in lower
             or "assertion" in lower or "non-atomic" in lower)
    )

    if has_error:
        if "non-atomic race" in lower or "data race" in lower:
            bug_type = BugType.DATA_RACE
        elif "uninit" in lower:
            bug_type = BugType.UNINITIALIZED_READ
        elif "safety violation" in lower:
            bug_type = BugType.ASSERTION_VIOLATION
        else:
            bug_type = BugType.WEAK_MEMORY

        error_start = text.lower().find("error:")
        report = text[error_start:error_start + 1000] if error_start >= 0 else text[:1000]
        return True, bug_type, report

    if "error:" in lower and ("compilation" in lower or "cannot" in lower or "unknown" in lower):
        return False, BugType.UNKNOWN, f"Compilation error: {text[:500]}"

    if "number of complete executions explored" in lower:
        return False, BugType.UNKNOWN, ""

    return False, BugType.UNKNOWN, ""


# ─── GenMC Docker execution (also used by ordering_experiment) ───


def run_genmc_docker(
    source_content: str,
    source_ext: str,
    memory_model: str,
    image_name: str,
    timeout: int = 120,
) -> BugReport:
    """Run GenMC in Docker on the given source content."""
    container_src = f"/work/prog{source_ext}"
    genmc_bin = "/usr/local/bin/genmc/genmc"
    mm_flag = f"-{memory_model}" if memory_model else ""
    script = (
        f"cp {container_src} /tmp/prog{source_ext} && "
        f"{genmc_bin} {mm_flag} /tmp/prog{source_ext} 2>&1"
    )

    result = run_in_docker(
        image=image_name,
        script=script,
        timeout=timeout,
        source_content=source_content,
        source_ext=source_ext,
        name_prefix="isyn-genmc",
    )

    if result.timed_out:
        return BugReport(
            found_bug=False,
            sanitizer_output="GenMC timed out (state space explosion?)",
            execution_time_s=result.elapsed_s,
            num_runs=1,
        )

    found, bug_type, report = _parse_genmc_output(result.output)
    return BugReport(
        found_bug=found,
        bug_type=bug_type if found else BugType.UNKNOWN,
        sanitizer_output=report if report else result.output[:1000],
        execution_time_s=result.elapsed_s,
        num_runs=1,
        runs_with_bugs=1 if found else 0,
    )


# Backward compat alias
_run_genmc_docker = run_genmc_docker


# ─── Source transformation ───


def apply_ordering_changes(source: str, prediction: WeakMemoryPrediction) -> str:
    """Apply atomic ordering changes suggested by the LLM."""
    if prediction.source_transform:
        return prediction.source_transform

    lines = source.split("\n")
    for suggestion in prediction.atomic_suggestions:
        current = C11_ORDERING_MAP.get(suggestion.current_ordering, "")
        suggested = C11_ORDERING_MAP.get(suggestion.suggested_ordering, "")
        if current and suggested:
            ln = suggestion.line_number - 1
            if 0 <= ln < len(lines):
                lines[ln] = lines[ln].replace(current, suggested)

    return "\n".join(lines)


def inject_assertions(source: str, prediction: WeakMemoryPrediction) -> str:
    """Inject litmus assertions into source for GenMC to check."""
    if not prediction.litmus_assertions:
        return source

    if "#include <assert.h>" not in source:
        source = "#include <assert.h>\n" + source

    lines = source.split("\n")
    main_return_idx = None
    for i in range(len(lines) - 1, -1, -1):
        if re.match(r'\s*return\s+0\s*;', lines[i]):
            main_return_idx = i
            break

    if main_return_idx is not None:
        assertion_lines = [
            f"    assert({a.condition}); /* {a.description} */"
            for a in prediction.litmus_assertions
        ]
        lines = lines[:main_return_idx] + assertion_lines + lines[main_return_idx:]
        return "\n".join(lines)

    return source


# ─── Pass implementation ───


class GenMCPass(MemoryModelPass):
    """GenMC pass: LLM predicts atomic ordering mutations, GenMC exhaustively checks
    all executions under the specified memory model (RC11/IMM)."""

    name = "genmc"
    _strategy_name = "llm_genmc"
    _tool_label = "genmc"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self._pass_cfg = config.passes.genmc

    def _image(self) -> str:
        return self.config.docker.genmc_image

    def _timeout_multiplier(self) -> int:
        return 12

    def _build_script(self, container_src: str, memory_model: str, **kw) -> str:
        src_ext = container_src.rsplit(".", 1)[-1] if "." in container_src else "c"
        genmc_bin = "/usr/local/bin/genmc/genmc"
        mm_flag = f"-{memory_model}" if memory_model else ""
        return (
            f"cp {container_src} /tmp/prog.{src_ext} && "
            f"{genmc_bin} {mm_flag} /tmp/prog.{src_ext} 2>&1"
        )

    def _parse_output(self, text: str) -> tuple[bool, BugType, str]:
        return _parse_genmc_output(text)

    def run_baselines(self, source_path: Path, language: Language) -> list[ExperimentResult]:
        results = []
        if "genmc_blind" in self.config.baselines.enabled:
            results.append(self._run_blind_baseline(source_path))
        return results

    def _run_blind_baseline(self, source_path: Path) -> ExperimentResult:
        """Run GenMC without LLM guidance under both memory models."""
        if not _ensure_docker_image(self._image()):
            return ExperimentResult(
                benchmark=source_path.name,
                strategy="genmc_blind",
                total_schedules=0,
                bugs_found=0,
            )

        source = source_path.read_text(encoding="utf-8")
        src_ext = source_path.suffix.lower()
        tool_timeout = self.config.docker.timeout_per_run * 12
        start = time.time()
        bug_reports: list[BugReport] = []
        total_bugs = 0
        schedules_to_first: int | None = None

        for i, mm in enumerate(["rc11", "imm"]):
            _log(f"[genmc_blind] Checking under {mm}...", "INFO")
            report = _run_genmc_docker(source, src_ext, mm, self._image(), timeout=tool_timeout)
            bug_reports.append(report)
            if report.found_bug:
                total_bugs += 1
                if schedules_to_first is None:
                    schedules_to_first = i + 1

        return ExperimentResult(
            benchmark=source_path.name,
            strategy="genmc_blind",
            total_schedules=2,
            bugs_found=total_bugs,
            schedules_to_first_bug=schedules_to_first,
            wall_time_s=time.time() - start,
            bug_reports=bug_reports,
        )
