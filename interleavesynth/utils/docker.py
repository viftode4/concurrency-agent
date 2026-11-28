"""Shared Docker utilities for InterleaveSynth passes."""

from __future__ import annotations

import subprocess
import uuid
from pathlib import Path

from .logging import log as _log


def ensure_docker_image(image_name: str) -> bool:
    """Pull a Docker image if not present. Returns True if available."""
    try:
        result = subprocess.run(
            ["docker", "image", "inspect", image_name],
            capture_output=True, timeout=5,
        )
        if result.returncode == 0:
            return True
    except FileNotFoundError:
        _log("Docker is not installed or not in PATH", "ERR")
        return False
    except subprocess.TimeoutExpired:
        _log("Docker inspect timed out — is Docker daemon running?", "ERR")
        return False

    _log(f"Pulling Docker image {image_name}...", "INFO")
    try:
        result = subprocess.run(
            ["docker", "pull", image_name],
            capture_output=True, text=True, timeout=300,
        )
        if result.returncode != 0:
            _log(f"Docker pull failed:\n{result.stderr[:500]}", "ERR")
            return False
        _log(f"Docker image {image_name} pulled successfully", "OK")
        return True
    except subprocess.TimeoutExpired:
        _log("Docker pull timed out", "ERR")
        return False


def to_docker_path(path: str | Path) -> str:
    """Convert a filesystem path to Docker-compatible format (forward slashes)."""
    return str(path).replace("\\", "/")


def docker_run(
    docker_args: list[str],
    image: str,
    script: str,
    total_timeout: int,
    name_prefix: str = "isyn",
    privileged: bool = False,
) -> subprocess.CompletedProcess:
    """Run a Docker container with proper cleanup on timeout.

    Uses --name so we can force-kill the container if the timeout fires.
    """
    name = f"{name_prefix}-{uuid.uuid4().hex[:8]}"
    flags = ["--privileged"] if privileged else []
    cmd = ["docker", "run", "--rm", "--name", name] + flags + docker_args + [
        image, "bash", "-c", script,
    ]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=total_timeout)
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(["docker", "kill", name], capture_output=True, timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        raise
