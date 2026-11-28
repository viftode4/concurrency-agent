"""Configuration system for InterleaveSynth.

Loads settings from TOML config files with Pydantic validation.
Resolution order: defaults → interleavesynth.toml → CLI overrides → env vars (secrets only).
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─── Config Models ───


class LLMConfig(BaseModel):
    """LLM backend configuration."""

    backend: str = Field(default="claude-api", description="'claude-api' (SDK/proxy) or 'gemini'")
    model: str = Field(default="claude-sonnet-4-6")
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    timeout: int = Field(default=600, description="LLM call timeout in seconds")
    max_output_tokens: int = Field(default=16000)
    thinking_budget: int = Field(default=10000, description="Extended thinking token budget (0 = disabled)")


class DockerConfig(BaseModel):
    """Docker execution configuration."""

    gcc_image: str = Field(default="gcc:13")
    genmc_image: str = Field(default="genmc/genmc:latest")
    nidhugg_image: str = Field(default="nidhugg/nidhugg:latest")
    timeout_per_run: int = Field(default=10, description="Timeout per individual run in seconds")
    privileged: bool = Field(default=True, description="Run containers with --privileged (needed for TSan on WSL2)")


class TSanPassConfig(BaseModel):
    """TSan pass-specific configuration."""

    rounds: Optional[int] = Field(default=None, description="Override pipeline.max_rounds")
    runs_per_round: int = Field(default=10)
    compiler_flags: str = Field(default="-fsanitize=thread -g -O1")


class ControlledPassConfig(BaseModel):
    """Controlled scheduler pass-specific configuration."""

    rounds: Optional[int] = Field(default=None, description="Override pipeline.max_rounds")
    runs_per_round: int = Field(default=10)
    fallback: str = Field(default="fifo", description="'fifo', 'random', or 'block'")


class GenMCPassConfig(BaseModel):
    """GenMC pass-specific configuration."""

    rounds: Optional[int] = Field(default=None, description="Override pipeline.max_rounds")
    memory_model: str = Field(default="rc11", description="'sc', 'tso', 'ra', 'rc11', 'imm', or 'lkmm'")
    bound: int = Field(default=0, description="Exploration bound (0 = unbounded)")


class NidhuggPassConfig(BaseModel):
    """Nidhugg pass-specific configuration."""

    rounds: Optional[int] = Field(default=None, description="Override pipeline.max_rounds")
    memory_model: str = Field(default="tso", description="'sc', 'tso', 'pso', 'power', or 'arm'")
    unroll: int = Field(default=5, description="Loop unrolling bound")


class ProbabilisticPassConfig(BaseModel):
    """Probabilistic pass-specific configuration."""

    rounds: Optional[int] = Field(default=None, description="Override pipeline.max_rounds for this pass")
    num_samples: int = Field(default=20, description="Number of schedules sampled per round")
    base_seed: int = Field(default=42, description="Base random seed for reproducibility")


class PipelineConfig(BaseModel):
    """Pipeline configuration — which passes to run and in what order."""

    passes: list[str] = Field(default_factory=lambda: ["tsan", "controlled"])
    stop_on_first_bug: bool = Field(default=False)
    max_rounds: int = Field(default=3)
    enable_triage: bool = Field(default=True, description="Run LLM bug classifier before pipeline")
    triage_confidence_threshold: float = Field(default=0.5, description="Below this, run all passes")
    adaptive_rounds: bool = Field(default=True, description="Enable adaptive early stopping")


class BaselinesConfig(BaseModel):
    """Baseline strategies configuration."""

    enabled: list[str] = Field(
        default_factory=lambda: ["stress", "random_delay", "random_controlled"]
    )
    stress_runs: int = Field(default=50)
    random_schedules: int = Field(default=5)
    random_seeds: list[int] = Field(default_factory=lambda: [42, 123, 456])


class EvaluationConfig(BaseModel):
    """Evaluation output configuration."""

    output_dir: str = Field(default="results")


class PassesConfig(BaseModel):
    """Container for all pass-specific configs."""

    tsan: TSanPassConfig = Field(default_factory=TSanPassConfig)
    controlled: ControlledPassConfig = Field(default_factory=ControlledPassConfig)
    genmc: GenMCPassConfig = Field(default_factory=GenMCPassConfig)
    nidhugg: NidhuggPassConfig = Field(default_factory=NidhuggPassConfig)
    probabilistic: ProbabilisticPassConfig = Field(default_factory=ProbabilisticPassConfig)


class Config(BaseModel):
    """Root configuration for InterleaveSynth."""

    llm: LLMConfig = Field(default_factory=LLMConfig)
    docker: DockerConfig = Field(default_factory=DockerConfig)
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    passes: PassesConfig = Field(default_factory=PassesConfig)
    baselines: BaselinesConfig = Field(default_factory=BaselinesConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)

    def get_rounds(self, pass_name: str) -> int:
        """Get the effective rounds for a pass (pass-specific override or pipeline default)."""
        pass_cfg = getattr(self.passes, pass_name, None)
        if pass_cfg and hasattr(pass_cfg, "rounds") and pass_cfg.rounds is not None:
            return pass_cfg.rounds
        return self.pipeline.max_rounds


# ─── Loading ───


def _find_config_file() -> Path | None:
    """Search for interleavesynth.toml starting from cwd upward."""
    cwd = Path.cwd()
    for directory in [cwd, *cwd.parents]:
        candidate = directory / "interleavesynth.toml"
        if candidate.exists():
            return candidate
        # Also check inside project/ subdirectory
        candidate2 = directory / "project" / "interleavesynth.toml"
        if candidate2.exists():
            return candidate2
    return None


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep merge override into base dict."""
    merged = base.copy()
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(config_path: str | Path | None = None) -> Config:
    """Load configuration from TOML file with defaults.

    Args:
        config_path: Explicit path to config file. If None, searches for interleavesynth.toml.

    Returns:
        Validated Config instance.
    """
    data: dict[str, Any] = {}

    if config_path is not None:
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")
        with open(path, "rb") as f:
            data = tomllib.load(f)
    else:
        found = _find_config_file()
        if found is not None:
            with open(found, "rb") as f:
                data = tomllib.load(f)

    # Apply environment variable overrides for secrets
    if "INTERLEAVESYNTH_BACKEND" in os.environ:
        data.setdefault("llm", {})["backend"] = os.environ["INTERLEAVESYNTH_BACKEND"]
    if "INTERLEAVESYNTH_CLAUDE_MODEL" in os.environ:
        data.setdefault("llm", {})["model"] = os.environ["INTERLEAVESYNTH_CLAUDE_MODEL"]

    return Config.model_validate(data)


def apply_cli_overrides(config: Config, **overrides: Any) -> Config:
    """Apply CLI argument overrides to a config.

    Supported overrides:
        rounds: int — sets pipeline.max_rounds
        num_runs: int — sets passes.tsan.runs_per_round and passes.controlled.runs_per_round
        stop_first: bool — sets pipeline.stop_on_first_bug
        mode: str — maps legacy mode names to pipeline.passes
        pass_name: str — single pass override (sets pipeline.passes to just that pass)
    """
    data = config.model_dump()

    if "rounds" in overrides and overrides["rounds"] is not None:
        data["pipeline"]["max_rounds"] = overrides["rounds"]

    if "num_runs" in overrides and overrides["num_runs"] is not None:
        data["passes"]["tsan"]["runs_per_round"] = overrides["num_runs"]
        data["passes"]["controlled"]["runs_per_round"] = overrides["num_runs"]

    if "stop_first" in overrides and overrides["stop_first"]:
        data["pipeline"]["stop_on_first_bug"] = True

    # Legacy --mode mapping
    if "mode" in overrides and overrides["mode"] is not None:
        mode = overrides["mode"]
        mode_map = {
            "delay": ["tsan"],
            "tsan": ["tsan"],
            "controlled": ["controlled"],
            "probabilistic": ["probabilistic"],
            "unified": ["tsan", "controlled"],
            "genmc": ["genmc"],
            "both": ["tsan", "controlled"],
            "all": ["tsan", "controlled", "probabilistic", "genmc", "nidhugg"],
        }
        if mode in mode_map:
            data["pipeline"]["passes"] = mode_map[mode]

    # Single pass override
    if "pass_name" in overrides and overrides["pass_name"] is not None:
        data["pipeline"]["passes"] = [overrides["pass_name"]]

    return Config.model_validate(data)
