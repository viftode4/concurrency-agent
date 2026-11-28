"""Quick smoke test: run GenMC blind (no LLM) on litmus tests and hard benchmarks."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from interleavesynth.passes.genmc import _parse_genmc_output, run_genmc_docker as _run_genmc_docker
from interleavesynth.docker_runner import ensure_docker_image as _ensure_docker_image

GENMC_IMAGE = "genmc/genmc:latest"
GCC_IMAGE = "gcc:13"

# ANSI colors
G = "\033[32m"  # green
R = "\033[31m"  # red
Y = "\033[33m"  # yellow
C = "\033[36m"  # cyan
RST = "\033[0m"


def test_genmc_litmus():
    """Run GenMC on our litmus tests — these should find bugs under RC11."""
    print(f"\n{C}{'=' * 60}")
    print(f"  GenMC Blind Test: Litmus Benchmarks (RC11)")
    print(f"{'=' * 60}{RST}\n")

    litmus_dir = Path(__file__).parent / "litmus" / "eval"
    if not litmus_dir.exists():
        print(f"{R}Litmus directory not found{RST}")
        return

    results = []
    for src in sorted(litmus_dir.glob("*.c")):
        source = src.read_text(encoding="utf-8")
        print(f"  {src.name:<20}", end="", flush=True)
        start = time.time()
        report = _run_genmc_docker(source, ".c", "rc11", GENMC_IMAGE, timeout=60)
        elapsed = time.time() - start

        if report.found_bug:
            print(f"  {G}BUG FOUND{RST} ({report.bug_type.value}) [{elapsed:.1f}s]")
        else:
            # Check if it's the fixed one (should be clean)
            if "fixed" in src.name:
                print(f"  {G}CLEAN (expected){RST} [{elapsed:.1f}s]")
            else:
                print(f"  {Y}no bug{RST} [{elapsed:.1f}s]")
                if report.sanitizer_output:
                    # Show first line of output for debugging
                    first_line = report.sanitizer_output.split("\n")[0][:80]
                    print(f"         {first_line}")

        results.append((src.name, report.found_bug, report.bug_type.value, elapsed))

    bugs = sum(1 for _, found, _, _ in results if found)
    total = len(results)
    print(f"\n  Result: {bugs}/{total} bugs found")
    return results


def test_genmc_on_sctbench():
    """Run GenMC on a few SCTBench programs — these have plain pthreads races."""
    print(f"\n{C}{'=' * 60}")
    print(f"  GenMC Blind Test: SCTBench (RC11 — non-atomic race detection)")
    print(f"{'=' * 60}{RST}\n")

    sctbench_dir = Path(__file__).parent / "sctbench" / "eval"
    # Pick small ones that won't explode GenMC's state space
    targets = ["account_bad.c", "deadlock01_bad.c", "stack_bad.c", "sync01_bad.c"]

    results = []
    for name in targets:
        src = sctbench_dir / name
        if not src.exists():
            continue
        source = src.read_text(encoding="utf-8")
        print(f"  {name:<25}", end="", flush=True)
        start = time.time()
        report = _run_genmc_docker(source, ".c", "rc11", GENMC_IMAGE, timeout=30)
        elapsed = time.time() - start

        if report.found_bug:
            print(f"  {G}BUG FOUND{RST} ({report.bug_type.value}) [{elapsed:.1f}s]")
        else:
            print(f"  {Y}no bug{RST} [{elapsed:.1f}s]")
            if report.sanitizer_output:
                first_line = report.sanitizer_output.split("\n")[0][:80]
                print(f"         {first_line}")

        results.append((name, report.found_bug, elapsed))

    return results


def test_tsan_on_hard():
    """Run TSan stress test (no LLM) on ConVul CVEs — the hardest benchmarks."""
    print(f"\n{C}{'=' * 60}")
    print(f"  TSan Stress Test: ConVul-CVE (5 runs each)")
    print(f"{'=' * 60}{RST}\n")

    from interleavesynth.runner import compile_and_run_c

    convul_dir = Path(__file__).parent / "convul" / "eval"
    targets = ["2009-3547.cpp", "2013-1792.cpp", "2016-1972.cpp", "2017-6346.cpp"]

    results = []
    for name in targets:
        src = convul_dir / name
        if not src.exists():
            continue
        print(f"  {name:<25}", end="", flush=True)
        start = time.time()
        report = compile_and_run_c(src, num_runs=5, timeout_per_run=10)
        elapsed = time.time() - start

        if report.found_bug:
            print(f"  {G}BUG FOUND{RST} ({report.bug_type.value}, {report.runs_with_bugs}/5) [{elapsed:.1f}s]")
        else:
            print(f"  {R}missed{RST} [{elapsed:.1f}s]")

        results.append((name, report.found_bug, elapsed))

    bugs = sum(1 for _, found, _ in results if found)
    print(f"\n  Result: {bugs}/{len(results)} bugs found")
    return results


if __name__ == "__main__":
    print(f"{C}InterleaveSynth Smoke Test — No LLM, Pure Tool Execution{RST}")

    # Check Docker images
    if not _ensure_docker_image(GENMC_IMAGE):
        print(f"{R}GenMC Docker image not available. Pull with: docker pull genmc/genmc{RST}")
    else:
        test_genmc_litmus()
        test_genmc_on_sctbench()

    from interleavesynth.runner import _ensure_docker_image as ensure_gcc
    if ensure_gcc():
        test_tsan_on_hard()
    else:
        print(f"{R}gcc:13 Docker image not available{RST}")
