"""Tests for probabilistic pass config integration."""
import tempfile
from pathlib import Path
from interleavesynth.config import Config, load_config


def test_probabilistic_pass_config_defaults():
    config = Config()
    assert config.passes.probabilistic.num_samples == 20
    assert config.passes.probabilistic.base_seed == 42
    assert config.passes.probabilistic.rounds is None  # uses pipeline default


def test_probabilistic_pass_config_from_toml(tmp_path):
    toml_content = b"""
[passes.probabilistic]
num_samples = 50
base_seed = 99
rounds = 5
"""
    config_file = tmp_path / "interleavesynth.toml"
    config_file.write_bytes(toml_content)
    config = load_config(config_file)
    assert config.passes.probabilistic.num_samples == 50
    assert config.passes.probabilistic.base_seed == 99
    assert config.passes.probabilistic.rounds == 5


def test_get_rounds_uses_pass_override():
    config = Config()
    config.passes.probabilistic.rounds = 7
    assert config.get_rounds("probabilistic") == 7
