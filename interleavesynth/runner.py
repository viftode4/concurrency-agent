"""Compile and run instrumented programs with sanitizers to detect concurrency bugs.

On Windows, C compilation and execution is routed through Docker (gcc image)
since TSan requires a proper Linux kernel. Docker Desktop handles ASLR correctly
unlike WSL2.
"""

from __future__ import annotations

import os
import platform
import re
import subprocess
import tempfile
import time
from pathlib import Path

from .schemas import (
    BugReport,
    BugType,
    DeterministicSchedule,
    Language,
    RunStatus,
    ScheduleHint,
    UnifiedPrediction,
)
from .utils.docker import ensure_docker_image, to_docker_path, docker_run
from .utils.parsing import RUN_SEP, classify_multi_run_output

IS_WINDOWS = platform.system() == "Windows"

# Docker image for TSan compilation/execution
DOCKER_IMAGE = "gcc:13"


def _timeout_output_excerpt(exc: subprocess.TimeoutExpired, max_chars: int = 2000) -> str:
    """Best-effort extraction of partial stdout/stderr from a timeout exception."""
    chunks: list[str] = []
    for part in (getattr(exc, "stdout", None), getattr(exc, "stderr", None)):
        if part is None:
            continue
        if isinstance(part, bytes):
            chunks.append(part.decode("utf-8", errors="replace"))
        else:
            chunks.append(str(part))
    text = "\n".join(chunks).strip()
    if not text:
        return ""
    if len(text) > max_chars:
        return text[-max_chars:]
    return text


def _scheduler_debug_excerpt(text: str, max_lines: int = 40, max_chars: int = 2000) -> str:
    """Extract recent scheduler debug lines for diagnostics."""
    if not text:
        return ""
    lines = [ln for ln in text.splitlines() if "[sched]" in ln]
    if not lines:
        return ""
    excerpt = "\n".join(lines[-max_lines:])
    if len(excerpt) > max_chars:
        excerpt = excerpt[-max_chars:]
    return excerpt


def _parse_scheduler_debug_metadata(text: str) -> dict[str, str]:
    """Extract structured scheduler-debug diagnostics from raw output text."""
    if not text:
        return {}
    sched_lines = [ln.strip() for ln in text.splitlines() if "[sched]" in ln]
    if not sched_lines:
        return {}

    metadata: dict[str, str] = {
        "scheduler_last_event": sched_lines[-1],
        "scheduler_debug_line_count": str(len(sched_lines)),
    }
    loaded_steps = [
        m.group(1)
        for ln in sched_lines
        for m in [re.search(r"Loaded (\d+) schedule steps", ln)]
        if m
    ]
    if loaded_steps:
        metadata["scheduler_loaded_steps"] = loaded_steps[-1]

    invalid_ids = [
        m.group(1)
        for ln in sched_lines
        for m in [re.search(r"Skipping invalid thread_id (\d+)", ln)]
        if m
    ]
    if invalid_ids:
        metadata["scheduler_invalid_thread_ids"] = ",".join(invalid_ids)

    reg_threads = [
        m.group(1)
        for ln in sched_lines
        for m in [re.search(r"Registered thread (\d+)", ln)]
        if m
    ]
    if reg_threads:
        # Preserve order but remove duplicates
        seen: set[str] = set()
        unique = [t for t in reg_threads if not (t in seen or seen.add(t))]
        metadata["scheduler_registered_threads"] = ",".join(unique)

    # Prefix vs fallback analysis
    fallback_lines = [ln for ln in sched_lines if "Fallback" in ln]
    metadata["fallback_active"] = "true" if fallback_lines else "false"
    metadata["fallback_steps_executed"] = str(len(fallback_lines))
    # Count schedule steps dispatched before the first fallback line
    prefix_count = 0
    for ln in sched_lines:
        if "Fallback" in ln:
            break
        # Count actual dispatch events (not registration/loading lines)
        if "picking thread" in ln.lower() or "dispatch" in ln.lower():
            prefix_count += 1
    metadata["prefix_steps_executed"] = str(prefix_count)

    return metadata


def _detect_bug_during_fallback(output: str) -> bool | None:
    """Determine if a bug occurred during prefix (LLM steps) or FIFO fallback.

    Returns True if bug was during fallback, False if during prefix, None if
    indeterminate (e.g. no scheduler debug lines present).
    """
    if not output:
        return None
    sched_lines = [ln.strip() for ln in output.splitlines() if "[sched]" in ln]
    if not sched_lines:
        return None

    # Check whether fallback was ever active
    has_fallback = any("Fallback" in ln for ln in sched_lines)
    if not has_fallback:
        # Bug happened entirely within LLM prefix (fallback never reached)
        return False

    # Find the last scheduler line — if it's a fallback line, the bug likely
    # occurred during fallback. The scheduler stops dispatching when the
    # program crashes/asserts, so the last event is the best signal.
    return "Fallback" in sched_lines[-1]


def _strict_timeout_deadlock_from_partial(text: str) -> tuple[bool, list[str]]:
    """Classify timeout as true deadlock only with >=2 distinct meta-deadlock threads."""
    if not text:
        return False, []
    threads = sorted(set(re.findall(r"Meta-deadlock detected on .*?\(thread (\d+)\)", text)))
    return len(threads) >= 2, threads


def _count_threads_c_source(source: str) -> int:
    """Estimate total threads for C benchmarks: main + pthread_create count."""
    creates = len(re.findall(r"pthread_create\s*\(", source))
    return 1 + creates


def _analyze_schedule_viability(
    schedule: DeterministicSchedule,
    max_threads: int,
) -> dict[str, str]:
    """Analyze schedule executability without mutating or rewriting it."""
    invalid_id_steps: list[str] = []
    unavailable_steps: list[str] = []
    join_before_all_create_steps: list[str] = []

    # Thread 0 exists initially; others become schedulable after create sync points by main.
    created = 0
    assumed_main_any_as_create = 0
    available: set[int] = {0}

    for i, step in enumerate(schedule.steps, start=1):
        tid = step.thread_id
        if tid < 0 or tid >= max_threads:
            invalid_id_steps.append(f"{i}:{tid}")
            continue
        if tid not in available:
            unavailable_steps.append(f"{i}:{tid}")

        op = step.operation.lower().strip()
        # For LLM schedules, main often uses operation="any" while still
        # describing create progression in reasoning. Treat early main "any"
        # steps as create progression for viability diagnostics only.
        if tid == 0 and op in ("create", "any"):
            if created < max_threads - 1:
                created += 1
                available.add(created)
                if op == "any":
                    assumed_main_any_as_create += 1
        if tid == 0 and op == "join" and created < max_threads - 1:
            join_before_all_create_steps.append(f"{i}:{tid}")

    valid_prefix = not invalid_id_steps and not unavailable_steps
    md: dict[str, str] = {
        "viability_valid_prefix": "true" if valid_prefix else "false",
        "viability_max_threads": str(max_threads),
        "viability_schedule_steps": str(len(schedule.steps)),
    }
    if invalid_id_steps:
        md["viability_invalid_thread_steps"] = ",".join(invalid_id_steps[:20])
    if unavailable_steps:
        md["viability_unavailable_thread_steps"] = ",".join(unavailable_steps[:20])
    if join_before_all_create_steps:
        md["viability_join_before_create_steps"] = ",".join(join_before_all_create_steps[:20])
    if assumed_main_any_as_create:
        md["viability_assumed_main_any_as_create"] = str(assumed_main_any_as_create)
    return md


def _compiler_for(source_path: str | Path) -> str:
    """Return 'g++' for C++ files, 'gcc' for C files."""
    ext = Path(source_path).suffix.lower()
    return "g++" if ext in (".cpp", ".cc", ".cxx", ".hpp") else "gcc"


def _ext_for(source_path: str | Path) -> str:
    """Return the source file extension (e.g. '.c' or '.cpp')."""
    return Path(source_path).suffix.lower()


def _parse_tsan_output(text: str) -> tuple[bool, BugType, str]:
    """Parse ThreadSanitizer output to extract bug information."""
    if "ThreadSanitizer" not in text and "WARNING: ThreadSanitizer" not in text:
        return False, BugType.UNKNOWN, ""

    tsan_lines = []
    capture = False
    for line in text.split("\n"):
        if "WARNING: ThreadSanitizer" in line or "==================" in line:
            capture = True
        if capture:
            tsan_lines.append(line)

    report = "\n".join(tsan_lines)

    if "data race" in report.lower():
        bug_type = BugType.DATA_RACE
    elif "lock-order-inversion" in report.lower() or "deadlock" in report.lower():
        bug_type = BugType.DEADLOCK
    elif "thread leak" in report.lower():
        bug_type = BugType.THREAD_LEAK
    else:
        bug_type = BugType.DATA_RACE
    return True, bug_type, report


def _parse_go_race_output(text: str) -> tuple[bool, BugType, str]:
    """Parse Go race detector output."""
    if "DATA RACE" not in text and "WARNING: DATA RACE" not in text:
        return False, BugType.UNKNOWN, ""

    race_lines = []
    capture = False
    for line in text.split("\n"):
        if "WARNING: DATA RACE" in line or "==================" in line:
            capture = True
        if capture:
            race_lines.append(line)

    report = "\n".join(race_lines)
    return True, BugType.DATA_RACE, report


def _ensure_docker_image() -> bool:
    return ensure_docker_image(DOCKER_IMAGE)


def _docker_run(docker_args: list[str], script: str, total_timeout: int) -> subprocess.CompletedProcess:
    return docker_run(docker_args, DOCKER_IMAGE, script, total_timeout, privileged=True)


def compile_and_run_c(
    source_path: str | Path,
    num_runs: int = 10,
    timeout_per_run: int = 10,
) -> BugReport:
    """Compile C source with TSan and run multiple times.

    Uses Docker on Windows for proper TSan support.
    """
    source_path = Path(source_path).resolve()

    if IS_WINDOWS:
        return _compile_and_run_c_docker(source_path, num_runs, timeout_per_run)
    return _compile_and_run_c_native(source_path, num_runs, timeout_per_run)


def _compile_and_run_c_docker(
    source_path: Path,
    num_runs: int,
    timeout_per_run: int,
) -> BugReport:
    """Compile and run C source in Docker with TSan."""
    if not _ensure_docker_image():
        return BugReport(
            found_bug=False,
            status=RunStatus.TOOL_ERROR,
            sanitizer_output=f"Docker image {DOCKER_IMAGE} not available",
            num_runs=0,
            mode="tsan",
        )

    # Mount the source file's directory into the container
    src_dir = source_path.parent
    src_name = source_path.name
    container_dir = "/work"
    container_src = f"{container_dir}/{src_name}"
    container_bin = "/tmp/prog"

    # Build a script that sets sysctl (for TSan on WSL2 kernel), compiles, and runs N times
    cc = _compiler_for(source_path)
    run_cmds = " && ".join(
        [f"TSAN_OPTIONS='halt_on_error=0' {container_bin} 2>&1; echo '---RUN_SEP---'"]
        * num_runs
    )

    script = (
        f"sysctl -w vm.mmap_rnd_bits=28 > /dev/null 2>&1; "
        f"{cc} -fsanitize=thread -g -O1 -o {container_bin} {container_src} -lpthread 2>&1 && "
        f"{run_cmds}"
    )

    mount_src = to_docker_path(src_dir)

    start = time.time()
    total_timeout = 30 + (num_runs * timeout_per_run)

    try:
        result = _docker_run(
            ["-v", f"{mount_src}:{container_dir}:ro"],
            script, total_timeout,
        )
    except subprocess.TimeoutExpired:
        return BugReport(
            found_bug=False,
            status=RunStatus.TIMEOUT,
            sanitizer_output="Docker execution timed out",
            num_runs=num_runs,
            execution_time_s=time.time() - start,
            mode="tsan",
        )

    elapsed = time.time() - start
    output = result.stdout + "\n" + result.stderr

    if result.returncode != 0 and RUN_SEP not in output:
        return BugReport(
            found_bug=False,
            status=RunStatus.BUILD_FAILURE,
            sanitizer_output=f"Compilation/run failed:\n{output[:1000]}",
            num_runs=0,
            execution_time_s=elapsed,
            mode="tsan",
        )

    status, bugs_found, bug_type, all_reports = classify_multi_run_output(output, _parse_tsan_output)
    combined_report = "\n---\n".join(all_reports) if all_reports else ""
    return BugReport(
        found_bug=bugs_found > 0,
        status=status,
        bug_type=bug_type if bugs_found > 0 else BugType.UNKNOWN,
        sanitizer_output=combined_report,
        num_runs=num_runs,
        runs_with_bugs=bugs_found,
        execution_time_s=elapsed,
        mode="tsan",
    )


def _compile_and_run_c_native(
    source_path: Path,
    num_runs: int,
    timeout_per_run: int,
) -> BugReport:
    """Compile and run C source natively (Linux/macOS)."""
    tmpdir = tempfile.mkdtemp(prefix="interleavesynth_")
    binary = os.path.join(tmpdir, "prog")

    cc = _compiler_for(source_path)
    compile_cmd = [
        cc, "-fsanitize=thread", "-g", "-O1",
        "-o", binary, str(source_path), "-lpthread",
    ]

    try:
        result = subprocess.run(
            compile_cmd, capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return BugReport(
                found_bug=False,
                status=RunStatus.BUILD_FAILURE,
                sanitizer_output=f"Compilation failed:\n{result.stderr}",
                num_runs=0,
                mode="tsan",
            )
    except subprocess.TimeoutExpired:
        return BugReport(
            found_bug=False,
            status=RunStatus.TIMEOUT,
            sanitizer_output="Compilation timed out",
            num_runs=0,
            mode="tsan",
        )

    bugs_found = 0
    all_reports: list[str] = []
    bug_type = BugType.UNKNOWN
    start = time.time()

    for _ in range(num_runs):
        try:
            run_result = subprocess.run(
                [binary],
                capture_output=True, text=True, timeout=timeout_per_run,
                env={**os.environ, "TSAN_OPTIONS": "halt_on_error=0"},
            )
            found, bt, report = _parse_tsan_output(run_result.stderr)
            if found:
                bugs_found += 1
                bug_type = bt
                all_reports.append(report)
        except subprocess.TimeoutExpired as e:
            # Process timed out — but TSan may have already written a race report
            # to stderr before the timeout. Check the partial output.
            partial_stderr = (e.stderr or "") if isinstance(e.stderr, str) else (
                e.stderr.decode("utf-8", errors="replace") if e.stderr else ""
            )
            found, bt, report = _parse_tsan_output(partial_stderr)
            if found:
                bugs_found += 1
                bug_type = bt
                all_reports.append(report)
            else:
                all_reports.append("Execution timed out")

    elapsed = time.time() - start

    try:
        os.unlink(binary)
        os.rmdir(tmpdir)
    except OSError:
        pass

    combined_report = "\n---\n".join(all_reports[:3]) if all_reports else ""
    return BugReport(
        found_bug=bugs_found > 0,
        status=RunStatus.BUG_FOUND if bugs_found > 0 else RunStatus.CLEAN,
        bug_type=bug_type if bugs_found > 0 else BugType.UNKNOWN,
        sanitizer_output=combined_report,
        num_runs=num_runs,
        runs_with_bugs=bugs_found,
        execution_time_s=elapsed,
        mode="tsan",
    )


def compile_and_run_go(
    source_path: str | Path,
    num_runs: int = 10,
    timeout_per_run: int = 10,
) -> BugReport:
    """Run Go source with race detector multiple times."""
    source_path = Path(source_path).resolve()
    bugs_found = 0
    all_reports: list[str] = []
    bug_type = BugType.UNKNOWN
    start = time.time()

    for _ in range(num_runs):
        try:
            run_result = subprocess.run(
                ["go", "run", "-race", str(source_path)],
                capture_output=True, text=True, timeout=timeout_per_run,
            )
            found, bt, report = _parse_go_race_output(run_result.stderr)
            if found:
                bugs_found += 1
                bug_type = bt
                all_reports.append(report)
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            if isinstance(e, subprocess.TimeoutExpired):
                all_reports.append("Execution timed out")
            else:
                return BugReport(
                    found_bug=False,
                    status=RunStatus.TOOL_ERROR,
                    sanitizer_output="Go not found. Install Go to run Go benchmarks.",
                    num_runs=0,
                    execution_time_s=time.time() - start,
                    mode="go_race",
                )

    elapsed = time.time() - start
    combined_report = "\n---\n".join(all_reports[:3]) if all_reports else ""

    return BugReport(
        found_bug=bugs_found > 0,
        status=RunStatus.BUG_FOUND if bugs_found > 0 else RunStatus.CLEAN,
        bug_type=bug_type if bugs_found > 0 else BugType.UNKNOWN,
        sanitizer_output=combined_report,
        num_runs=num_runs,
        runs_with_bugs=bugs_found,
        execution_time_s=elapsed,
        mode="go_race",
    )


def run_instrumented(
    source_path: str | Path,
    language: Language,
    hints: list[ScheduleHint] | None = None,
    num_runs: int = 10,
    timeout_per_run: int = 10,
) -> BugReport:
    """Compile and run an instrumented source file with the appropriate sanitizer."""
    if language == Language.C:
        report = compile_and_run_c(source_path, num_runs, timeout_per_run)
    elif language == Language.GO:
        report = compile_and_run_go(source_path, num_runs, timeout_per_run)
    else:
        raise ValueError(f"Unsupported language: {language}")

    if hints:
        report.hints_used = hints
    return report


# ─── Controlled scheduler support ───

# Path to libscheduler.c relative to this module
_SCHEDULER_C = Path(__file__).parent / "scheduler" / "libscheduler.c"


def _format_schedule_file(schedule: DeterministicSchedule) -> str:
    """Convert a DeterministicSchedule to the text format expected by libscheduler."""
    lines = []
    for step in schedule.steps:
        lines.append(f"{step.thread_id} {step.operation}")
    return "\n".join(lines) + "\n"


def _parse_controlled_output(text: str) -> tuple[bool, BugType, str]:
    """Parse output from a controlled run to detect bugs.

    Without TSan, we detect bugs via:
    - Crash (segfault, abort)
    - Assertion failure
    - Timeout (deadlock)
    - Stderr patterns indicating errors
    """
    lower = text.lower()

    # Assertion failure
    if "assertion" in lower and ("failed" in lower or "error" in lower):
        return True, BugType.ASSERTION_VIOLATION, text

    # Segfault / signal
    if "segmentation fault" in lower or "sigsegv" in lower:
        return True, BugType.DATA_RACE, text

    # Abort (e.g. from double-free, stack smashing)
    if "aborted" in lower or "sigabrt" in lower:
        return True, BugType.UNKNOWN, text

    # Deadlock detected by our scheduler
    if "meta-deadlock" in lower or "deadlock" in lower:
        return True, BugType.DEADLOCK, text

    # Thread sanitizer output (if somehow TSan is also active)
    if "threadsanitizer" in lower:
        return _parse_tsan_output(text)

    return False, BugType.UNKNOWN, ""


def _compile_and_run_c_controlled_docker(
    source_path: Path,
    schedule: DeterministicSchedule,
    num_runs: int,
    timeout_per_run: int,
    schedule_metadata: dict[str, str] | None = None,
) -> BugReport:
    """Compile and run C source in Docker with the controlled scheduler via LD_PRELOAD."""
    if not _ensure_docker_image():
        return BugReport(
            found_bug=False,
            status=RunStatus.TOOL_ERROR,
            sanitizer_output=f"Docker image {DOCKER_IMAGE} not available",
            num_runs=0,
            mode="controlled",
        )

    src_dir = source_path.parent
    src_name = source_path.name
    container_dir = "/work"
    container_src = f"{container_dir}/{src_name}"
    container_bin = "/tmp/prog"
    scheduler_c = f"{container_dir}/_libscheduler.c"
    scheduler_so = "/tmp/libscheduler.so"
    schedule_file = "/tmp/schedule.txt"

    # Write schedule content
    schedule_text = _format_schedule_file(schedule)
    fallback = schedule.fallback if schedule.fallback in ("fifo", "random", "block") else "fifo"

    # Build the run commands: each run uses LD_PRELOAD + schedule file
    run_cmd = (
        f"LD_PRELOAD={scheduler_so} "
        f"SCHEDULER_SCHEDULE_FILE={schedule_file} "
        f"SCHEDULER_FALLBACK={fallback} "
        "SCHEDULER_DEBUG=1 "
        f"{container_bin} 2>&1; echo \"---RUN_SEP---\""
    )
    run_cmds = " && ".join([run_cmd] * num_runs)

    # Write schedule via printf (heredoc doesn't work reliably in bash -c)
    escaped_schedule = schedule_text.replace("\\", "\\\\").replace("'", "'\\''")
    cc = _compiler_for(source_path)
    script = (
        # Compile the scheduler library (always gcc — it's pure C)
        f"gcc -shared -fPIC -o {scheduler_so} {scheduler_c} -ldl -lpthread 2>&1 && "
        # Compile target WITHOUT TSan (avoids LD_PRELOAD conflict)
        f"{cc} -g -O1 -o {container_bin} {container_src} -lpthread 2>&1 && "
        # Write schedule file
        f"printf '%s' '{escaped_schedule}' > {schedule_file} && "
        f"{run_cmds}"
    )

    # Copy libscheduler.c to source directory for mounting
    scheduler_copy = src_dir / "_libscheduler.c"
    try:
        scheduler_copy.write_text(
            _SCHEDULER_C.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    except OSError as e:
        return BugReport(
            found_bug=False,
            status=RunStatus.TOOL_ERROR,
            sanitizer_output=f"Failed to copy libscheduler.c: {e}",
            num_runs=0,
            mode="controlled",
        )

    mount_src = to_docker_path(src_dir)

    start = time.time()
    total_timeout = 30 + (num_runs * timeout_per_run)

    try:
        result = _docker_run(
            ["-v", f"{mount_src}:{container_dir}:ro"],
            script, total_timeout,
        )
    except subprocess.TimeoutExpired as e:
        scheduler_copy.unlink(missing_ok=True)
        partial = _timeout_output_excerpt(e)
        debug_excerpt = _scheduler_debug_excerpt(partial)
        debug_metadata = _parse_scheduler_debug_metadata(partial)
        strict_deadlock, deadlock_threads = _strict_timeout_deadlock_from_partial(partial)
        output = "Docker execution timed out under controlled schedule"
        if partial:
            output += f"\n\n[partial output]\n{partial}"
        _total_steps = len(schedule.steps) if hasattr(schedule, "steps") else None
        _pfx_steps = int(debug_metadata.get("prefix_steps_executed", "0")) or None
        _fallback_flag = _detect_bug_during_fallback(partial)
        if strict_deadlock:
            return BugReport(
                found_bug=True,
                status=RunStatus.BUG_FOUND,
                bug_type=BugType.DEADLOCK,
                sanitizer_output=output,
                num_runs=num_runs,
                runs_with_bugs=num_runs,
                execution_time_s=time.time() - start,
                mode="controlled",
                bug_during_fallback=_fallback_flag,
                prefix_steps_executed=_pfx_steps,
                total_steps_in_schedule=_total_steps,
                metadata={
                    **(schedule_metadata or {}),
                    "timeout_likely_deadlock": "true",
                    "timeout_deadlock_thread_ids": ",".join(deadlock_threads),
                    "scheduler_debug_excerpt": debug_excerpt,
                    **debug_metadata,
                },
            )
        return BugReport(
            found_bug=False,
            status=RunStatus.INCONCLUSIVE,
            sanitizer_output=output,
            num_runs=num_runs,
            execution_time_s=time.time() - start,
            mode="controlled",
            bug_during_fallback=_fallback_flag,
            prefix_steps_executed=_pfx_steps,
            total_steps_in_schedule=_total_steps,
            metadata={
                **(schedule_metadata or {}),
                "timeout_likely_deadlock": "inconclusive",
                "timeout_deadlock_thread_ids": ",".join(deadlock_threads),
                "scheduler_debug_excerpt": debug_excerpt,
                **debug_metadata,
            },
        )
    finally:
        scheduler_copy.unlink(missing_ok=True)

    elapsed = time.time() - start
    output = result.stdout + "\n" + result.stderr
    debug_excerpt = _scheduler_debug_excerpt(output)
    debug_metadata = _parse_scheduler_debug_metadata(output)

    if result.returncode != 0 and RUN_SEP not in output:
        return BugReport(
            found_bug=False,
            status=RunStatus.BUILD_FAILURE,
            sanitizer_output=f"Compilation/run failed:\n{output[:1000]}",
            num_runs=0,
            execution_time_s=elapsed,
            mode="controlled",
        )

    status, bugs_found, bug_type, all_reports = classify_multi_run_output(output, _parse_controlled_output)
    combined_report = "\n---\n".join(all_reports) if all_reports else ""
    _total_steps = len(schedule.steps) if hasattr(schedule, "steps") else None
    _pfx_steps = int(debug_metadata.get("prefix_steps_executed", "0")) or None
    _fallback_flag = _detect_bug_during_fallback(output) if bugs_found > 0 else None
    return BugReport(
        found_bug=bugs_found > 0,
        status=status,
        bug_type=bug_type if bugs_found > 0 else BugType.UNKNOWN,
        sanitizer_output=combined_report,
        num_runs=num_runs,
        runs_with_bugs=bugs_found,
        execution_time_s=elapsed,
        mode="controlled",
        bug_during_fallback=_fallback_flag,
        prefix_steps_executed=_pfx_steps,
        total_steps_in_schedule=_total_steps,
        metadata={
            **(schedule_metadata or {}),
            "scheduler_debug_excerpt": debug_excerpt,
            **debug_metadata,
        },
    )


def run_controlled(
    source_path: str | Path,
    language: Language,
    schedule: DeterministicSchedule,
    num_runs: int = 10,
    timeout_per_run: int = 10,
) -> BugReport:
    """Run a source file under the controlled scheduler with the given schedule.

    Currently only supports C via Docker. Go support is planned.
    """
    source_path = Path(source_path).resolve()

    if language == Language.C:
        try:
            source = source_path.read_text(encoding="utf-8")
            max_threads = _count_threads_c_source(source)
            schedule_metadata = _analyze_schedule_viability(schedule, max_threads)
        except Exception:
            schedule_metadata = {}
        return _compile_and_run_c_controlled_docker(
            source_path, schedule, num_runs, timeout_per_run, schedule_metadata=schedule_metadata
        )
    else:
        raise ValueError(f"Controlled scheduling not yet supported for {language.value}")


# ─── Dual-mode (unified) support ───


def _compile_and_run_c_dual_docker(
    source_path: Path,
    instrumented_source: str,
    prediction: UnifiedPrediction,
    num_runs: int,
    timeout_per_run: int,
) -> tuple[BugReport, BugReport]:
    """Run BOTH TSan and controlled modes in a single Docker container.

    Returns (tsan_report, controlled_report).
    """
    if not _ensure_docker_image():
        empty = BugReport(
            found_bug=False,
            status=RunStatus.TOOL_ERROR,
            sanitizer_output=f"Docker image {DOCKER_IMAGE} not available",
            num_runs=0,
            mode="dual",
        )
        return empty, empty

    src_dir = source_path.parent
    src_name = source_path.name
    src_ext = _ext_for(source_path)
    cc = _compiler_for(source_path)
    container_dir = "/work"
    container_src = f"{container_dir}/{src_name}"
    instrumented_container = f"{container_dir}/_instrumented{src_ext}"
    scheduler_c = f"{container_dir}/_libscheduler.c"
    scheduler_so = "/tmp/libscheduler.so"
    schedule_file = "/tmp/schedule.txt"
    tsan_bin = "/tmp/prog_tsan"
    ctrl_bin = "/tmp/prog_ctrl"

    # Build schedule content from prediction.steps
    schedule_lines = []
    for step in prediction.steps:
        schedule_lines.append(f"{step.thread_id} {step.operation}")
    schedule_text = "\n".join(schedule_lines) + "\n" if schedule_lines else ""
    fallback = prediction.fallback if prediction.fallback in ("fifo", "random", "block") else "fifo"
    escaped_schedule = schedule_text.replace("\\", "\\\\").replace("'", "'\\''")

    # TSan run commands
    tsan_run_cmd = f"TSAN_OPTIONS='halt_on_error=0' {tsan_bin} 2>&1; echo '---RUN_SEP---'"
    tsan_runs = " && ".join([tsan_run_cmd] * num_runs)

    # Controlled run commands
    ctrl_run_cmd = (
        f"LD_PRELOAD={scheduler_so} "
        f"SCHEDULER_SCHEDULE_FILE={schedule_file} "
        f"SCHEDULER_FALLBACK={fallback} "
        "SCHEDULER_DEBUG=1 "
        f"{ctrl_bin} 2>&1; echo '---RUN_SEP---'"
    )
    ctrl_runs = " && ".join([ctrl_run_cmd] * num_runs)

    # Build the combined script
    script_parts = [
        "sysctl -w vm.mmap_rnd_bits=28 > /dev/null 2>&1",
        # Compile scheduler library (always gcc — it's pure C)
        f"gcc -shared -fPIC -o {scheduler_so} {scheduler_c} -ldl -lpthread 2>&1",
        # Compile with TSan (uses instrumented source)
        f"{cc} -fsanitize=thread -g -O1 -o {tsan_bin} {instrumented_container} -lpthread 2>&1",
        # Compile plain (uses original source, for controlled scheduling)
        f"{cc} -g -O1 -o {ctrl_bin} {container_src} -lpthread 2>&1",
    ]

    # Write schedule file (only if we have steps)
    if schedule_text:
        script_parts.append(f"printf '%s' '{escaped_schedule}' > {schedule_file}")

    # Run TSan mode
    script_parts.append("echo '===TSAN_MODE==='")
    script_parts.append(tsan_runs)

    # Run controlled mode (only if we have steps)
    if prediction.steps:
        script_parts.append("echo '===CONTROLLED_MODE==='")
        script_parts.append(ctrl_runs)

    script = " && ".join(script_parts)

    # Write temporary files to source directory for mounting
    instrumented_copy = src_dir / f"_instrumented{src_ext}"
    scheduler_copy = src_dir / "_libscheduler.c"
    try:
        instrumented_copy.write_text(instrumented_source, encoding="utf-8")
        scheduler_copy.write_text(
            _SCHEDULER_C.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    except OSError as e:
        empty = BugReport(
            found_bug=False,
            sanitizer_output=f"Failed to write temp files: {e}",
            num_runs=0,
            status=RunStatus.TOOL_ERROR,
            mode="dual",
        )
        return empty, empty

    mount_src = to_docker_path(src_dir)

    start = time.time()
    total_timeout = 30 + (num_runs * timeout_per_run * 2)  # 2x for both modes

    try:
        result = _docker_run(
            ["-v", f"{mount_src}:{container_dir}:ro"],
            script, total_timeout,
        )
    except subprocess.TimeoutExpired as e:
        instrumented_copy.unlink(missing_ok=True)
        scheduler_copy.unlink(missing_ok=True)
        partial = _timeout_output_excerpt(e)
        debug_excerpt = _scheduler_debug_excerpt(partial)
        strict_deadlock, deadlock_threads = _strict_timeout_deadlock_from_partial(partial)
        output = "Docker execution timed out under controlled schedule"
        if partial:
            output += f"\n\n[partial output]\n{partial}"
        tsan_report = BugReport(found_bug=False, num_runs=0, status=RunStatus.INCONCLUSIVE, mode="tsan")
        if strict_deadlock:
            ctrl_report = BugReport(
                found_bug=True,
                status=RunStatus.BUG_FOUND,
                bug_type=BugType.DEADLOCK,
                sanitizer_output=output,
                num_runs=num_runs,
                runs_with_bugs=num_runs,
                execution_time_s=time.time() - start,
                mode="controlled",
                metadata={
                    "timeout_likely_deadlock": "true",
                    "timeout_deadlock_thread_ids": ",".join(deadlock_threads),
                    "scheduler_debug_excerpt": debug_excerpt,
                },
            )
            return tsan_report, ctrl_report
        ctrl_report = BugReport(
            found_bug=False,
            status=RunStatus.TIMEOUT,
            bug_type=BugType.UNKNOWN,
            sanitizer_output=output,
            num_runs=num_runs,
            runs_with_bugs=0,
            execution_time_s=time.time() - start,
            mode="controlled",
            metadata={
                "timeout_likely_deadlock": "false",
                "timeout_deadlock_thread_ids": ",".join(deadlock_threads),
                "scheduler_debug_excerpt": debug_excerpt,
            },
        )
        return tsan_report, ctrl_report
    finally:
        instrumented_copy.unlink(missing_ok=True)
        scheduler_copy.unlink(missing_ok=True)

    elapsed = time.time() - start
    output = result.stdout + "\n" + result.stderr

    if result.returncode != 0 and "===TSAN_MODE===" not in output:
        empty = BugReport(
            found_bug=False,
            status=RunStatus.BUILD_FAILURE,
            sanitizer_output=f"Compilation/run failed:\n{output[:1000]}",
            num_runs=0,
            execution_time_s=elapsed,
            mode="dual",
        )
        return empty, empty

    # Split output into TSan and controlled sections
    tsan_output = ""
    ctrl_output = ""
    if "===TSAN_MODE===" in output:
        after_tsan = output.split("===TSAN_MODE===", 1)[1]
        if "===CONTROLLED_MODE===" in after_tsan:
            tsan_output = after_tsan.split("===CONTROLLED_MODE===", 1)[0]
            ctrl_output = after_tsan.split("===CONTROLLED_MODE===", 1)[1]
        else:
            tsan_output = after_tsan

    tsan_status, tsan_bugs, tsan_bug_type, tsan_reports = classify_multi_run_output(
        tsan_output, _parse_tsan_output
    )
    tsan_report = BugReport(
        found_bug=tsan_bugs > 0,
        status=tsan_status,
        bug_type=tsan_bug_type if tsan_bugs > 0 else BugType.UNKNOWN,
        sanitizer_output="\n---\n".join(tsan_reports),
        hints_used=list(prediction.hints),
        num_runs=num_runs,
        runs_with_bugs=tsan_bugs,
        execution_time_s=elapsed / 2,
        mode="tsan",
    )

    ctrl_status, ctrl_bugs, ctrl_bug_type, ctrl_reports = classify_multi_run_output(
        ctrl_output, _parse_controlled_output
    )
    ctrl_debug_excerpt = _scheduler_debug_excerpt(ctrl_output)
    ctrl_report = BugReport(
        found_bug=ctrl_bugs > 0,
        status=ctrl_status,
        bug_type=ctrl_bug_type if ctrl_bugs > 0 else BugType.UNKNOWN,
        sanitizer_output="\n---\n".join(ctrl_reports),
        num_runs=num_runs if prediction.steps else 0,
        runs_with_bugs=ctrl_bugs,
        execution_time_s=elapsed / 2,
        mode="controlled",
        metadata={
            "scheduler_debug_excerpt": ctrl_debug_excerpt,
        },
    )

    return tsan_report, ctrl_report


def run_dual_mode(
    source_path: str | Path,
    language: Language,
    prediction: UnifiedPrediction,
    instrumented_source: str,
    num_runs: int = 10,
    timeout_per_run: int = 10,
) -> tuple[BugReport, BugReport]:
    """Run both TSan and controlled modes from a unified prediction.

    Args:
        source_path: Path to the original source file.
        language: Source language.
        prediction: Unified prediction with both hints and steps.
        instrumented_source: Source code with delay hints already injected.
        num_runs: Number of times to run each mode.
        timeout_per_run: Timeout per individual run.

    Returns:
        (tsan_report, controlled_report) tuple of BugReports.
    """
    source_path = Path(source_path).resolve()

    if language == Language.C:
        return _compile_and_run_c_dual_docker(
            source_path, instrumented_source, prediction, num_runs, timeout_per_run
        )
    else:
        raise ValueError(f"Dual-mode not yet supported for {language.value}")
