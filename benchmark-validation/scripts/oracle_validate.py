#!/usr/bin/env python3
"""Oracle validation: run TSan/controlled scheduler/GenMC/Nidhugg on all benchmarks.

Populates oracle_evidence fields in .truth.json files.
Uses Docker for all tool execution (Windows-compatible).

Usage:
    python scripts/oracle_validate.py                    # all buckets, all tools
    python scripts/oracle_validate.py --bucket a         # just bucket A
    python scripts/oracle_validate.py --bucket b c       # buckets B and C
    python scripts/oracle_validate.py --tsan-runs 20     # more TSan iterations
    python scripts/oracle_validate.py --skip-genmc       # skip GenMC/Nidhugg
    python scripts/oracle_validate.py --skip-controlled  # skip controlled scheduler
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BV_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = BV_ROOT.parent

TSAN_IMAGE = "gcc:13"
CONTROLLED_IMAGE = "gcc:13"
GENMC_IMAGE = "genmc/genmc:latest"
NIDHUGG_IMAGE = "nidhugg/nidhugg:latest"

LIBSCHEDULER_PATH = PROJECT_ROOT / "interleavesynth" / "scheduler" / "libscheduler.c"

# Directories that may contain companion files (#include "common.inc" etc.)
COMPANION_DIRS = [
    PROJECT_ROOT / "sctbench" / "dining-phil",
    PROJECT_ROOT / "sctbench" / "eval-hard",
    PROJECT_ROOT / "sctbench" / "eval",
]

TSAN_RUNS = 15
CONTROLLED_RUNS = 5       # number of schedule variations to try
CONTROLLED_TIMEOUT = 10   # per-run timeout (deadlock detection)
COMPILE_TIMEOUT = 30
RUN_TIMEOUT = 15
TOTAL_TIMEOUT = 300


def resolve_bucket_a_file(path: Path) -> Path:
    """Resolve bucket-a symlink text files to actual source paths."""
    content = path.read_text().strip()
    if content.startswith("../../"):
        resolved = (path.parent / content).resolve()
        if resolved.exists():
            return resolved
    if path.stat().st_size > 200:
        return path
    resolved = (path.parent / content).resolve()
    return resolved if resolved.exists() else path


def copy_source_with_companions(source_path: Path, tmpdir: str) -> None:
    """Copy source file and any companion includes into the temp dir."""
    tmp_src = Path(tmpdir) / "prog.c"
    tmp_src.write_text(source_path.read_text())
    # Scan source for local includes and copy them
    source_text = source_path.read_text()
    local_includes = re.findall(r'#include\s+"([^"]+)"', source_text)
    for inc in local_includes:
        inc_path = source_path.parent / inc
        if inc_path.exists():
            shutil.copy2(inc_path, Path(tmpdir) / inc)
            continue
        # Search companion directories
        for cdir in COMPANION_DIRS:
            candidate = cdir / inc
            if candidate.exists():
                shutil.copy2(candidate, Path(tmpdir) / inc)
                break


def docker_available() -> bool:
    try:
        r = subprocess.run(["docker", "info"], capture_output=True, timeout=10)
        return r.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def image_exists(image: str) -> bool:
    try:
        r = subprocess.run(
            ["docker", "image", "inspect", image],
            capture_output=True, timeout=5,
        )
        return r.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def docker_run(image: str, volumes: list[tuple[str, str]], script: str,
               timeout: int = TOTAL_TIMEOUT) -> subprocess.CompletedProcess:
    """Run a command in Docker with volume mounts."""
    name = f"oracle-{uuid.uuid4().hex[:8]}"
    vol_args = []
    for host, container in volumes:
        host_docker = str(host).replace("\\", "/")
        vol_args.extend(["-v", f"{host_docker}:{container}"])

    cmd = ["docker", "run", "--rm", "--name", name] + vol_args + [
        image, "bash", "-c", script,
    ]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(["docker", "kill", name], capture_output=True, timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        return subprocess.CompletedProcess(cmd, 124, stdout="TIMEOUT", stderr="TIMEOUT")


# ---------------------------------------------------------------------------
# TSan
# ---------------------------------------------------------------------------

def run_tsan(source_path: Path, num_runs: int = TSAN_RUNS) -> dict:
    """Compile with TSan and run multiple times."""
    with tempfile.TemporaryDirectory() as tmpdir:
        copy_source_with_companions(source_path, tmpdir)

        script = f"""
set -e
cd /work
gcc -fsanitize=thread -g -O1 -lpthread -o prog prog.c 2>&1
if [ $? -ne 0 ]; then
    echo "COMPILE_ERROR"
    exit 1
fi
echo "COMPILE_OK"
for i in $(seq 1 {num_runs}); do
    echo "=== RUN $i ==="
    timeout {RUN_TIMEOUT} ./prog 2>&1 || true
done
"""
        result = docker_run(TSAN_IMAGE, [(tmpdir, "/work")], script, timeout=TOTAL_TIMEOUT)

    output = result.stdout + "\n" + result.stderr
    return parse_tsan_output(output, num_runs)


def parse_tsan_output(output: str, num_runs: int) -> dict:
    """Parse TSan output into oracle evidence."""
    if "COMPILE_ERROR" in output:
        return {
            "status": "compile_error",
            "summary": output.strip()[-500:],
            "races_found": 0,
            "runs": 0,
        }

    runs_completed = output.count("=== RUN ")

    race_reports = re.findall(
        r"WARNING: ThreadSanitizer: (data race|heap-use-after-free|"
        r"thread leak|lock-order-inversion|use of uninitialized value|"
        r"signal-unsafe call|"
        r"destroy of a locked mutex|double lock of mutex)",
        output,
    )

    race_locations = set()
    for m in re.finditer(
        r"(Read|Write) of size \d+ at (0x[0-9a-f]+) by thread", output,
    ):
        race_locations.add(m.group(2))

    bug_types_found = set()
    for r in race_reports:
        if r == "data race":
            bug_types_found.add("data_race")
        elif r == "lock-order-inversion":
            bug_types_found.add("deadlock")
        elif r in ("destroy of a locked mutex", "double lock of mutex"):
            bug_types_found.add("deadlock")
        elif r == "thread leak":
            bug_types_found.add("thread_leak")
        else:
            bug_types_found.add(r.replace(" ", "_"))

    summary_parts = []
    if bug_types_found:
        summary_parts.append(f"bugs detected: {', '.join(sorted(bug_types_found))}")
    summary_parts.append(f"{len(race_reports)} reports in {runs_completed}/{num_runs} runs")
    if race_locations:
        summary_parts.append(f"{len(race_locations)} unique race locations")

    return {
        "status": "clean" if not race_reports else "buggy",
        "bug_types_found": sorted(bug_types_found),
        "summary": "; ".join(summary_parts),
        "report_count": len(race_reports),
        "runs": runs_completed,
        "unique_locations": len(race_locations),
    }


# ---------------------------------------------------------------------------
# Controlled scheduler
# ---------------------------------------------------------------------------

def run_controlled(source_path: Path, num_runs: int = CONTROLLED_RUNS) -> dict:
    """Compile and run under controlled scheduler with multiple fallback policies.

    Uses LD_PRELOAD with libscheduler.so to intercept pthread calls.
    Runs with different fallback policies (fifo, random, block) to maximize
    deadlock/order-violation detection.
    """
    if not LIBSCHEDULER_PATH.exists():
        return {"status": "skipped", "summary": f"libscheduler.c not found at {LIBSCHEDULER_PATH}"}

    with tempfile.TemporaryDirectory() as tmpdir:
        copy_source_with_companions(source_path, tmpdir)
        shutil.copy2(LIBSCHEDULER_PATH, Path(tmpdir) / "libscheduler.c")

        # We run with empty schedule + different fallback policies to explore interleavings.
        # An empty schedule means the scheduler immediately falls back to the chosen policy.
        # "block" is most aggressive for deadlock detection (threads block until explicitly scheduled).
        policies = ["fifo", "random", "block"]
        run_scripts = []
        for run_idx in range(num_runs):
            policy = policies[run_idx % len(policies)]
            run_scripts.append(f"""
echo "=== CONTROLLED RUN {run_idx + 1} (fallback={policy}) ==="
echo "" > /tmp/schedule.txt
LD_PRELOAD=/tmp/libscheduler.so \\
  SCHEDULER_SCHEDULE_FILE=/tmp/schedule.txt \\
  SCHEDULER_FALLBACK={policy} \\
  SCHEDULER_DEBUG=1 \\
  timeout {CONTROLLED_TIMEOUT} /tmp/prog 2>&1 || echo "EXIT_CODE=$?"
""")

        script = f"""
cd /work

# Compile libscheduler.so
gcc -shared -fPIC -o /tmp/libscheduler.so libscheduler.c -ldl -lpthread 2>&1
if [ $? -ne 0 ]; then
    echo "SCHEDULER_COMPILE_ERROR"
    exit 0
fi

# Compile target program (no TSan — incompatible with LD_PRELOAD scheduler)
gcc -g -O1 -o /tmp/prog prog.c -lpthread 2>&1
if [ $? -ne 0 ]; then
    echo "COMPILE_ERROR"
    exit 0
fi
echo "COMPILE_OK"

{"".join(run_scripts)}
"""
        result = docker_run(CONTROLLED_IMAGE, [(tmpdir, "/work")], script, timeout=TOTAL_TIMEOUT)

    output = result.stdout + "\n" + result.stderr
    return parse_controlled_output(output, num_runs)


def parse_controlled_output(output: str, num_runs: int) -> dict:
    """Parse controlled scheduler output for deadlocks, crashes, etc."""
    if "SCHEDULER_COMPILE_ERROR" in output:
        return {"status": "error", "summary": "libscheduler.so compile error"}
    if "COMPILE_ERROR" in output:
        return {"status": "compile_error", "summary": output.strip()[-500:]}

    runs_completed = output.count("=== CONTROLLED RUN ")

    # Detect meta-deadlocks (scheduler-detected)
    deadlock_threads = set(re.findall(
        r"Meta-deadlock detected on .*?\(thread (\d+)\)", output
    ))
    has_deadlock = len(deadlock_threads) >= 2

    # Detect crashes / signals
    has_segfault = bool(re.search(r"segmentation fault|sigsegv", output, re.IGNORECASE))
    has_abort = bool(re.search(r"aborted|sigabrt", output, re.IGNORECASE))
    has_assertion = bool(re.search(r"assertion.*(?:failed|error)", output, re.IGNORECASE))

    # Detect timeouts (potential deadlocks)
    timeout_runs = output.count("EXIT_CODE=124")

    # Detect lock-order issues from scheduler debug
    bug_types_found = set()
    # Require meta-deadlock with >=2 threads AND majority of runs timed out
    # to avoid false positives from condvar-based programs that legitimately block
    if has_deadlock and timeout_runs >= (num_runs // 2 + 1):
        bug_types_found.add("deadlock")
    # All runs timed out WITH meta-deadlock markers — real deadlock
    elif timeout_runs >= num_runs and has_deadlock:
        bug_types_found.add("deadlock")
    if has_segfault:
        bug_types_found.add("data_race")
    if has_abort:
        bug_types_found.add("unknown_crash")
    if has_assertion:
        bug_types_found.add("assertion_failure")

    summary_parts = []
    if bug_types_found:
        summary_parts.append(f"bugs detected: {', '.join(sorted(bug_types_found))}")
    if has_deadlock:
        summary_parts.append(f"meta-deadlock on threads {sorted(deadlock_threads)}")
    if timeout_runs:
        summary_parts.append(f"{timeout_runs}/{runs_completed} runs timed out")
    if not summary_parts:
        summary_parts.append(f"clean in {runs_completed}/{num_runs} runs")

    return {
        "status": "buggy" if bug_types_found else "clean",
        "bug_types_found": sorted(bug_types_found),
        "summary": "; ".join(summary_parts),
        "deadlock_threads": sorted(deadlock_threads),
        "timeout_runs": timeout_runs,
        "runs": runs_completed,
    }


# ---------------------------------------------------------------------------
# GenMC
# ---------------------------------------------------------------------------

def run_genmc(source_path: Path) -> dict:
    """Run GenMC on a source file for weak-memory analysis."""
    if not image_exists(GENMC_IMAGE):
        return {"status": "skipped", "summary": f"Docker image {GENMC_IMAGE} not found"}

    with tempfile.TemporaryDirectory() as tmpdir:
        copy_source_with_companions(source_path, tmpdir)

        script = """
cd /work
GENMC_BIN="$(command -v genmc || true)"
if [ -z "$GENMC_BIN" ] && [ -x /root/genmc/RelWithDebInfo/genmc ]; then
  GENMC_BIN=/root/genmc/RelWithDebInfo/genmc
fi
if [ -z "$GENMC_BIN" ]; then
  echo "GENMC_BIN_NOT_FOUND"
  exit 0
fi
"$GENMC_BIN" -unroll=5 -- -I/usr/include prog.c 2>&1 || true
"""
        result = docker_run(GENMC_IMAGE, [(tmpdir, "/work")], script, timeout=120)

    output = result.stdout + "\n" + result.stderr
    if "TIMEOUT" in output and len(output.strip()) < 20:
        return {"status": "timeout", "summary": "GenMC: timed out"}
    if "GENMC_BIN_NOT_FOUND" in output:
        return {"status": "compile_error", "summary": "GenMC: binary not found in container"}
    if "No errors were detected" in output:
        return {"status": "clean", "summary": "GenMC: no errors detected"}

    # Look for specific error patterns
    race_match = re.search(r"(race|non-atomic)", output, re.IGNORECASE)
    error_lines = [line.strip() for line in output.splitlines()
                   if re.search(r"error|race|bug|violation|unsafe", line, re.IGNORECASE)]
    if error_lines:
        summary = "; ".join(error_lines[:3])
        return {"status": "buggy", "summary": f"GenMC: {summary}"}
    if race_match:
        return {"status": "buggy", "summary": f"GenMC: {output.strip()[-300:]}"}
    return {"status": "unknown", "summary": f"GenMC: {output.strip()[-300:]}"}


# ---------------------------------------------------------------------------
# Nidhugg
# ---------------------------------------------------------------------------

def run_nidhugg(source_path: Path) -> dict:
    """Run Nidhugg on a source file for weak-memory analysis."""
    if not image_exists(NIDHUGG_IMAGE):
        return {"status": "skipped", "summary": f"Docker image {NIDHUGG_IMAGE} not found"}

    with tempfile.TemporaryDirectory() as tmpdir:
        copy_source_with_companions(source_path, tmpdir)

        # Try SC (sequential consistency) first, then TSO if applicable
        script = """
cd /work
echo "=== NIDHUGG SC ==="
clang -emit-llvm -S -o prog.ll prog.c -lpthread 2>&1
if [ $? -ne 0 ]; then
    echo "CLANG_COMPILE_ERROR"
    exit 0
fi
nidhugg --sc prog.ll 2>&1 || true
echo "=== NIDHUGG TSO ==="
nidhugg --tso prog.ll 2>&1 || true
"""
        result = docker_run(NIDHUGG_IMAGE, [(tmpdir, "/work")], script, timeout=180)

    output = result.stdout + "\n" + result.stderr
    if "TIMEOUT" in output and len(output.strip()) < 20:
        return {"status": "timeout", "summary": "Nidhugg: timed out"}
    if "CLANG_COMPILE_ERROR" in output:
        return {"status": "compile_error", "summary": "Nidhugg: clang compile error"}

    # Parse results for both SC and TSO
    has_error = bool(re.search(r"assertion.*fail|segmentation fault|error found|race detected", output, re.IGNORECASE))
    no_error_sc = "No errors were detected" in output.split("=== NIDHUGG TSO ===")[0] if "=== NIDHUGG TSO ===" in output else "No errors were detected" in output
    no_error_tso = "No errors were detected" in output.split("=== NIDHUGG TSO ===")[1] if "=== NIDHUGG TSO ===" in output else True

    # Extract trace counts
    trace_matches = re.findall(r"Trace count:\s*(\d+)", output)
    trace_info = f", traces: {'+'.join(trace_matches)}" if trace_matches else ""

    if has_error:
        error_lines = [line.strip() for line in output.splitlines()
                       if re.search(r"error|race|bug|violation|assert|fault", line, re.IGNORECASE)]
        summary = "; ".join(error_lines[:3]) if error_lines else output.strip()[-300:]
        return {"status": "buggy", "summary": f"Nidhugg: {summary}{trace_info}"}
    if no_error_sc and no_error_tso:
        return {"status": "clean", "summary": f"Nidhugg: no errors (SC+TSO){trace_info}"}
    if no_error_sc:
        return {"status": "clean_sc", "summary": f"Nidhugg: clean under SC, check TSO{trace_info}"}

    return {"status": "unknown", "summary": f"Nidhugg: {output.strip()[-300:]}{trace_info}"}


# ---------------------------------------------------------------------------
# Program discovery
# ---------------------------------------------------------------------------

def get_programs(bucket: str) -> list[tuple[Path, Path]]:
    """Return list of (source_path, truth_path) for a bucket."""
    bucket_dir = BV_ROOT / f"bucket-{bucket}"
    if not bucket_dir.exists():
        print(f"  WARNING: {bucket_dir} does not exist")
        return []

    programs = []
    for truth_file in sorted(bucket_dir.glob("*.truth.json")):
        stem = truth_file.name.replace(".truth.json", "")
        source_file = bucket_dir / f"{stem}.c"
        if not source_file.exists():
            print(f"  WARNING: missing source {source_file.name}")
            continue

        if bucket == "a":
            actual_source = resolve_bucket_a_file(source_file)
            if not actual_source.exists():
                print(f"  WARNING: cannot resolve {source_file.name}")
                continue
            programs.append((actual_source, truth_file))
        else:
            programs.append((source_file, truth_file))

    return programs


# ---------------------------------------------------------------------------
# Main validation loop
# ---------------------------------------------------------------------------

def validate_bucket(bucket: str, num_tsan_runs: int, controlled_runs: int,
                    skip_genmc: bool, skip_controlled: bool) -> dict:
    """Run oracle validation on all programs in a bucket."""
    programs = get_programs(bucket)
    if not programs:
        return {"total": 0, "passed": 0, "mismatches": [], "errors": []}

    print(f"\n{'='*60}")
    print(f"Bucket {bucket.upper()}: {len(programs)} programs")
    print(f"{'='*60}")

    stats = {"total": len(programs), "passed": 0, "mismatches": [], "errors": []}

    for i, (source_path, truth_path) in enumerate(programs, 1):
        truth = json.loads(truth_path.read_text())
        known_bugs = truth.get("known_bug_types", [])
        is_clean = len(known_bugs) == 0
        name = truth_path.stem.replace(".truth", "")

        print(f"\n[{i}/{len(programs)}] {name}")
        print(f"  Expected: {'clean' if is_clean else ', '.join(known_bugs)}")

        # --- TSan ---
        print(f"  TSan ({num_tsan_runs} runs)...", end=" ", flush=True)
        tsan_result = run_tsan(source_path, num_tsan_runs)
        print(tsan_result["summary"])

        # --- Controlled scheduler ---
        controlled_result = {"status": "n/a", "summary": ""}
        needs_controlled = set(known_bugs) & {"deadlock", "order_violation", "atomicity_violation", "data_race"}
        if not skip_controlled and (needs_controlled or is_clean):
            print(f"  Controlled ({controlled_runs} runs)...", end=" ", flush=True)
            controlled_result = run_controlled(source_path, controlled_runs)
            print(controlled_result["summary"])

        # --- GenMC/Nidhugg for weak_memory ---
        genmc_result = {"status": "n/a", "summary": ""}
        nidhugg_result = {"status": "n/a", "summary": ""}
        if not skip_genmc and "weak_memory" in known_bugs:
            print("  GenMC...", end=" ", flush=True)
            genmc_result = run_genmc(source_path)
            print(genmc_result["summary"])

            print("  Nidhugg...", end=" ", flush=True)
            nidhugg_result = run_nidhugg(source_path)
            print(nidhugg_result["summary"])

        # --- Aggregate detection across all tools ---
        any_bug_found = (
            tsan_result.get("status") == "buggy"
            or controlled_result.get("status") == "buggy"
            or genmc_result.get("status") == "buggy"
            or nidhugg_result.get("status") == "buggy"
        )
        any_compile_error = (
            tsan_result.get("status") == "compile_error"
            or controlled_result.get("status") == "compile_error"
        )

        # --- Check for mismatches ---
        if any_compile_error:
            stats["errors"].append(name)
            print("  !! COMPILE ERROR")
        elif is_clean and any_bug_found:
            stats["mismatches"].append(f"{name}: labeled clean but tools found bugs")
            print("  !! MISMATCH: labeled clean but tools found bugs")
        elif not is_clean and not any_bug_found:
            # Check if any tool *could* have caught this bug type
            # TSan reports data_race for races, atomicity violations, and order violations
            tsan_detectable = {"data_race", "atomicity_violation", "order_violation"}
            controlled_detectable = {"deadlock", "order_violation", "atomicity_violation", "data_race"}
            wmm_detectable = {"weak_memory"}

            could_detect = set()
            if tsan_result.get("status") != "n/a":
                could_detect |= tsan_detectable
            if controlled_result.get("status") not in ("n/a", "skipped"):
                could_detect |= controlled_detectable
            if genmc_result.get("status") not in ("n/a", "skipped"):
                could_detect |= wmm_detectable

            missed_detectable = could_detect & set(known_bugs)
            if missed_detectable:
                stats["mismatches"].append(
                    f"{name}: labeled {known_bugs} but no tool detected it"
                )
                print(f"  !! WARNING: labeled {known_bugs} but no tool detected it")
            else:
                stats["passed"] += 1
                print(f"  OK (no applicable tool for {known_bugs})")
        else:
            stats["passed"] += 1
            print("  OK")

        # --- Update truth file ---
        prev_evidence = truth.get("oracle_evidence", {})
        oracle_evidence = {
            "tsan": tsan_result.get("summary", ""),
            "controlled": controlled_result.get("summary", "") if controlled_result["status"] != "n/a" else prev_evidence.get("controlled", ""),
            "genmc": genmc_result.get("summary", "") if genmc_result["status"] != "n/a" else prev_evidence.get("genmc", ""),
            "nidhugg": nidhugg_result.get("summary", "") if nidhugg_result["status"] != "n/a" else prev_evidence.get("nidhugg", ""),
        }
        truth["oracle_evidence"] = oracle_evidence
        truth_path.write_text(json.dumps(truth, indent=2) + "\n")

    return stats


def main():
    parser = argparse.ArgumentParser(description="Oracle validation for benchmark suite")
    parser.add_argument("--bucket", nargs="+", default=["a", "b", "c"],
                        choices=["a", "b", "c"], help="Buckets to validate")
    parser.add_argument("--tsan-runs", type=int, default=TSAN_RUNS,
                        help=f"Number of TSan runs per program (default: {TSAN_RUNS})")
    parser.add_argument("--controlled-runs", type=int, default=CONTROLLED_RUNS,
                        help=f"Number of controlled scheduler runs (default: {CONTROLLED_RUNS})")
    parser.add_argument("--skip-genmc", action="store_true",
                        help="Skip GenMC and Nidhugg (weak-memory tools)")
    parser.add_argument("--skip-controlled", action="store_true",
                        help="Skip controlled scheduler")
    args = parser.parse_args()

    if not docker_available():
        print("ERROR: Docker is not available. Please start Docker Desktop.")
        sys.exit(1)

    # Check tool availability
    tools = [f"TSan={TSAN_IMAGE}"]
    if not args.skip_controlled:
        if LIBSCHEDULER_PATH.exists():
            tools.append(f"Controlled={CONTROLLED_IMAGE}")
        else:
            print("WARNING: libscheduler.c not found, skipping controlled scheduler")
            args.skip_controlled = True
    if not args.skip_genmc:
        if image_exists(GENMC_IMAGE):
            tools.append(f"GenMC={GENMC_IMAGE}")
        else:
            print(f"WARNING: {GENMC_IMAGE} not found, GenMC will be skipped")
        if image_exists(NIDHUGG_IMAGE):
            tools.append(f"Nidhugg={NIDHUGG_IMAGE}")
        else:
            print(f"WARNING: {NIDHUGG_IMAGE} not found, Nidhugg will be skipped")

    print("Oracle Validation - Full Suite")
    print(f"  Buckets: {', '.join(b.upper() for b in args.bucket)}")
    print(f"  TSan: {args.tsan_runs} runs/program")
    print(f"  Controlled: {'skip' if args.skip_controlled else f'{args.controlled_runs} runs/program'}")
    print(f"  GenMC/Nidhugg: {'skip' if args.skip_genmc else 'enabled for weak_memory'}")
    print(f"  Tools: {', '.join(tools)}")
    print()

    all_stats = {}
    for bucket in args.bucket:
        all_stats[bucket] = validate_bucket(
            bucket, args.tsan_runs, args.controlled_runs,
            args.skip_genmc, args.skip_controlled,
        )

    # --- Summary ---
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")

    total_programs = 0
    total_passed = 0
    total_mismatches = 0
    total_errors = 0

    for bucket, stats in all_stats.items():
        total_programs += stats["total"]
        total_passed += stats["passed"]
        total_mismatches += len(stats.get("mismatches", []))
        total_errors += len(stats.get("errors", []))

        print(f"\nBucket {bucket.upper()}: {stats['total']} programs")
        print(f"  Passed: {stats['passed']}/{stats['total']}")
        if stats.get("mismatches"):
            print(f"  Warnings ({len(stats['mismatches'])}):")
            for m in stats["mismatches"]:
                print(f"    - {m}")
        if stats.get("errors"):
            print(f"  Compile errors ({len(stats['errors'])}): {', '.join(stats['errors'])}")

    print(f"\n{'-'*60}")
    print(f"TOTAL: {total_passed}/{total_programs} passed, "
          f"{total_mismatches} warnings, {total_errors} errors")


if __name__ == "__main__":
    main()
