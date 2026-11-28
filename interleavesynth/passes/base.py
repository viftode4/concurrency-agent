"""Base class for analysis passes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from ..config import Config
from ..cross_pass_context import CrossPassContext
from ..docker_runner import run_in_docker, ensure_docker_image
from ..schemas import BugReport, BugType, ExperimentResult, Language, WeakMemoryFeedbackEntry
from ..utils.logging import log as _log


class AnalysisPass(ABC):
    """Abstract base class for an analysis pass in the pipeline.

    Each pass implements one concurrency bug detection strategy (TSan, controlled
    scheduling, GenMC, etc.) and can also run baselines for comparison.
    """

    name: str

    def __init__(self, config: Config) -> None:
        self.config = config

    @abstractmethod
    def run(
        self,
        source_path: Path,
        language: Language,
        context: CrossPassContext | None = None,
    ) -> ExperimentResult:
        """Run the LLM-guided feedback loop for this pass."""
        ...

    @abstractmethod
    def run_baselines(
        self,
        source_path: Path,
        language: Language,
    ) -> list[ExperimentResult]:
        """Run baseline strategies for this pass."""
        ...


class MemoryModelPass(AnalysisPass):
    """Shared base for GenMC and Nidhugg model-checking passes.

    Both tools follow the same loop:
      1. LLM predicts atomic ordering changes
      2. Transform source (apply orderings + inject assertions)
      3. Run tool on original AND transformed source
      4. Merge results, update feedback history
      5. Repeat

    Subclasses provide the tool-specific image, script builder, and output parser.
    """

    # Subclasses must set these
    _strategy_name: str = ""
    _tool_label: str = ""

    @abstractmethod
    def _image(self) -> str:
        """Docker image name for this tool."""
        ...

    @abstractmethod
    def _build_script(self, container_src: str, memory_model: str, **kw) -> str:
        """Build the shell script to run inside Docker."""
        ...

    @abstractmethod
    def _parse_output(self, text: str) -> tuple[bool, BugType, str]:
        """Parse tool output. Returns (found, bug_type, report)."""
        ...

    @abstractmethod
    def _timeout_multiplier(self) -> int:
        """Multiplier for per-run timeout (tools need different amounts of time)."""
        ...

    def _run_docker(
        self,
        source_content: str,
        source_ext: str,
        memory_model: str,
        timeout: int,
        **build_kw,
    ) -> BugReport:
        """Run the tool in Docker on the given source content."""
        container_src = f"/work/prog{source_ext}"
        script = self._build_script(container_src, memory_model, **build_kw)

        result = run_in_docker(
            image=self._image(),
            script=script,
            timeout=timeout,
            source_content=source_content,
            source_ext=source_ext,
            name_prefix=f"isyn-{self._tool_label}",
        )

        if result.timed_out:
            return BugReport(
                found_bug=False,
                sanitizer_output=f"{self._tool_label} timed out (state space explosion?)",
                execution_time_s=result.elapsed_s,
                num_runs=1,
            )

        found, bug_type, report = self._parse_output(result.output)
        return BugReport(
            found_bug=found,
            bug_type=bug_type if found else BugType.UNKNOWN,
            sanitizer_output=report if report else result.output[:1000],
            execution_time_s=result.elapsed_s,
            num_runs=1,
            runs_with_bugs=1 if found else 0,
        )

    def run(self, source_path: Path, language: Language, context: CrossPassContext | None = None) -> ExperimentResult:
        from ..llm import predict_weak_memory, refine_weak_memory
        from ..orchestrator import run_feedback_loop
        from .genmc import apply_ordering_changes, inject_assertions

        if not ensure_docker_image(self._image()):
            return ExperimentResult(
                benchmark=source_path.name,
                strategy=self._strategy_name,
                total_schedules=0,
                bugs_found=0,
            )

        source = source_path.read_text(encoding="utf-8")
        src_ext = source_path.suffix.lower()
        memory_model = self._pass_cfg.memory_model
        tool_timeout = self.config.docker.timeout_per_run * self._timeout_multiplier()
        llm_config = self.config.llm

        def predict_fn(round_num, history):
            if round_num == 1:
                _log("Requesting weak memory analysis from LLM...", "INFO")
                return predict_weak_memory(
                    source, language, memory_model,
                    timeout=llm_config.timeout, config=llm_config,
                )
            _log("Requesting refined weak memory analysis...", "INFO")
            return refine_weak_memory(
                source, language, history, memory_model,
                timeout=llm_config.timeout, config=llm_config,
            )

        def execute_fn(prediction):
            transformed = apply_ordering_changes(source, prediction)
            transformed = inject_assertions(transformed, prediction)

            _log(f"Running {self._tool_label} on original source...", "INFO")
            orig_report = self._run_docker(source, src_ext, memory_model, tool_timeout)

            transformed_report = BugReport(found_bug=False, num_runs=0)
            if transformed != source:
                _log(f"Running {self._tool_label} on transformed source...", "INFO")
                transformed_report = self._run_docker(transformed, src_ext, memory_model, tool_timeout)

            # Merge original + transformed
            if orig_report.found_bug or transformed_report.found_bug:
                winner = orig_report if orig_report.found_bug else transformed_report
                merged = BugReport(
                    found_bug=True,
                    bug_type=winner.bug_type,
                    sanitizer_output=winner.sanitizer_output,
                    num_runs=orig_report.num_runs + transformed_report.num_runs,
                    runs_with_bugs=orig_report.runs_with_bugs + transformed_report.runs_with_bugs,
                    execution_time_s=orig_report.execution_time_s + transformed_report.execution_time_s,
                )
            else:
                merged = BugReport(
                    found_bug=False,
                    sanitizer_output=orig_report.sanitizer_output,
                    num_runs=orig_report.num_runs + transformed_report.num_runs,
                    execution_time_s=orig_report.execution_time_s + transformed_report.execution_time_s,
                )

            entry = WeakMemoryFeedbackEntry(round_number=0, prediction=prediction, result=merged)
            return [merged], entry

        def log_fn(prediction):
            _log(
                f"Prediction: {len(prediction.atomic_suggestions)} ordering changes, "
                f"type={prediction.predicted_bug_type.value}",
                "INFO",
            )

        return run_feedback_loop(
            source_path, language,
            strategy_name=self._strategy_name,
            max_rounds=self.config.get_rounds(self.name),
            stop_on_first_bug=self.config.pipeline.stop_on_first_bug,
            predict_fn=predict_fn,
            execute_fn=execute_fn,
            log_fn=log_fn,
        )
