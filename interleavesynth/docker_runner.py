"""Unified Docker execution for InterleaveSynth.

All Docker operations — TSan/Controlled (via runner.py), GenMC, Nidhugg —
go through this module. Provides a single lifecycle: write temp files →
mount → run container → handle timeout → clean up.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .utils.docker import to_docker_path, ensure_docker_image
from .utils.logging import log as _log


@dataclass(frozen=True)
class DockerResult:
    """Result of a single Docker container execution."""

    stdout: str = ""
    stderr: str = ""
    returncode: int = -1
    timed_out: bool = False
    elapsed_s: float = 0.0

    @property
    def output(self) -> str:
        """Combined stdout + stderr."""
        return self.stdout + "\n" + self.stderr


def run_in_docker(
    image: str,
    script: str,
    timeout: int,
    source_content: str | None = None,
    source_ext: str = ".c",
    extra_files: dict[str, str] | None = None,
    mount_dir: Path | str | None = None,
    privileged: bool = False,
    name_prefix: str = "isyn",
) -> DockerResult:
    """Run a script inside a Docker container with proper lifecycle management.

    Two modes of operation:
    1. **Source mode** (source_content provided): Creates a temp dir, writes source
       as ``prog{source_ext}`` plus any extra_files, mounts at /work.
    2. **Mount mode** (mount_dir provided): Mounts an existing directory at /work.

    Args:
        image: Docker image name (e.g. "gcc:13", "genmc/genmc:latest").
        script: Bash script to execute inside the container.
        timeout: Total timeout in seconds.
        source_content: Source code to write to a temp file (mode 1).
        source_ext: File extension for the source file.
        extra_files: Additional files to write in the temp dir (filename → content).
        mount_dir: Existing directory to mount (mode 2). Mutually exclusive with source_content.
        privileged: Run with --privileged (needed for TSan on WSL2).
        name_prefix: Prefix for the container name.

    Returns:
        DockerResult with stdout, stderr, returncode, timed_out, elapsed_s.
    """
    tmpdir: str | None = None

    if source_content is not None:
        tmpdir = tempfile.mkdtemp(prefix=f"{name_prefix}_")
        src_file = Path(tmpdir) / f"prog{source_ext}"
        src_file.write_text(source_content, encoding="utf-8")
        if extra_files:
            for fname, content in extra_files.items():
                (Path(tmpdir) / fname).write_text(content, encoding="utf-8")
        work_dir = tmpdir
    elif mount_dir is not None:
        work_dir = str(mount_dir)
    else:
        raise ValueError("Either source_content or mount_dir must be provided")

    mount_src = to_docker_path(work_dir)
    container_dir = "/work"
    name = f"{name_prefix}-{uuid.uuid4().hex[:8]}"

    flags = ["--privileged"] if privileged else []
    cmd = [
        "docker", "run", "--rm", "--name", name,
        *flags,
        "-v", f"{mount_src}:{container_dir}:ro",
        image, "bash", "-c", script,
    ]

    start = time.time()
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        elapsed = time.time() - start
        return DockerResult(
            stdout=result.stdout,
            stderr=result.stderr,
            returncode=result.returncode,
            timed_out=False,
            elapsed_s=elapsed,
        )
    except subprocess.TimeoutExpired:
        elapsed = time.time() - start
        try:
            subprocess.run(["docker", "kill", name], capture_output=True, timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        return DockerResult(
            stdout="",
            stderr="",
            returncode=-1,
            timed_out=True,
            elapsed_s=elapsed,
        )
    finally:
        if tmpdir is not None:
            shutil.rmtree(tmpdir, ignore_errors=True)


# Re-export for convenience
__all__ = ["DockerResult", "run_in_docker", "ensure_docker_image", "to_docker_path"]
