"""Nidhugg analysis pass: model checking under TSO/PSO/POWER/ARM memory models."""

from __future__ import annotations

import time
from pathlib import Path

from ..config import Config
from ..schemas import BugReport, BugType, ExperimentResult, Language
from ..utils.docker import ensure_docker_image as _ensure_docker_image
from ..utils.logging import log as _log
from .base import MemoryModelPass


# ─── Nidhugg output parsing ───


def _parse_nidhugg_output(text: str) -> tuple[bool, BugType, str]:
    """Parse Nidhugg output to detect bugs."""
    lower = text.lower()

    if "no errors were detected" in lower:
        return False, BugType.UNKNOWN, ""

    if "error" in lower or "assertion" in lower or "segmentation fault" in lower:
        if "assertion" in lower:
            bug_type = BugType.ASSERTION_VIOLATION
        elif "data race" in lower or "race" in lower:
            bug_type = BugType.DATA_RACE
        elif "deadlock" in lower:
            bug_type = BugType.DEADLOCK
        else:
            bug_type = BugType.WEAK_MEMORY

        error_lines = [
            line for line in text.split("\n")
            if any(k in line.lower() for k in ("error", "assertion", "fault", "race", "warning", "trace"))
        ]
        report = "\n".join(error_lines) if error_lines else text[:500]
        return True, bug_type, report

    return False, BugType.UNKNOWN, ""


# ─── Pass implementation ───


class NidhuggPass(MemoryModelPass):
    """Nidhugg pass: DPOR-based model checking under TSO/PSO/POWER/ARM."""

    name = "nidhugg"
    _strategy_name = "llm_nidhugg"
    _tool_label = "nidhugg"

    # Nidhugg memory model flag map
    _MM_FLAGS = {
        "sc": "--sc",
        "tso": "--tso",
        "pso": "--pso",
        "power": "--power",
        "arm": "--arm",
    }

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self._pass_cfg = config.passes.nidhugg

    def _image(self) -> str:
        return self.config.docker.nidhugg_image

    def _timeout_multiplier(self) -> int:
        return 12

    def _build_script(self, container_src: str, memory_model: str, **kw) -> str:
        unroll = kw.get("unroll", self._pass_cfg.unroll)
        mm_flag = self._MM_FLAGS.get(memory_model, "--tso")
        return f"nidhugg {mm_flag} --unroll={unroll} {container_src} 2>&1"

    def _parse_output(self, text: str) -> tuple[bool, BugType, str]:
        return _parse_nidhugg_output(text)

    def _run_docker(self, source_content, source_ext, memory_model, timeout, **build_kw):
        """Override to pass unroll to _build_script."""
        return super()._run_docker(
            source_content, source_ext, memory_model, timeout,
            unroll=self._pass_cfg.unroll, **build_kw,
        )

    def run_baselines(self, source_path: Path, language: Language) -> list[ExperimentResult]:
        results = []
        if "nidhugg_blind" in self.config.baselines.enabled:
            results.append(self._run_blind_baseline(source_path))
        return results

    def _run_blind_baseline(self, source_path: Path) -> ExperimentResult:
        """Run Nidhugg without LLM guidance under multiple memory models."""
        if not _ensure_docker_image(self._image()):
            return ExperimentResult(
                benchmark=source_path.name,
                strategy="nidhugg_blind",
                total_schedules=0,
                bugs_found=0,
            )

        source = source_path.read_text(encoding="utf-8")
        src_ext = source_path.suffix.lower()
        unroll = self._pass_cfg.unroll
        tool_timeout = self.config.docker.timeout_per_run * 12
        start = time.time()
        bug_reports: list[BugReport] = []
        total_bugs = 0
        schedules_to_first: int | None = None

        for i, mm in enumerate(["sc", "tso", "pso"]):
            _log(f"[nidhugg_blind] Checking under {mm}...", "INFO")
            report = self._run_docker(source, src_ext, mm, tool_timeout)
            bug_reports.append(report)
            if report.found_bug:
                total_bugs += 1
                if schedules_to_first is None:
                    schedules_to_first = i + 1

        return ExperimentResult(
            benchmark=source_path.name,
            strategy="nidhugg_blind",
            total_schedules=3,
            bugs_found=total_bugs,
            schedules_to_first_bug=schedules_to_first,
            wall_time_s=time.time() - start,
            bug_reports=bug_reports,
        )
