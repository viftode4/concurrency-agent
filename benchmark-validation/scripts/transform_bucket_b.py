#!/usr/bin/env python3
"""Generate Bucket B (Public Transformed) from Bucket A sources.

Applies deterministic, semantics-preserving transformations to Bucket A
programs to reduce LLM pattern memorization while keeping bug behavior intact.

Transforms applied:
  1. Identifier renaming (functions, globals, defines)
  2. Thread-count / constant perturbation (safe range)
  3. Pthread call wrapper indirection (macro wrappers)
  4. Global declaration reordering

Usage:
    python scripts/transform_bucket_b.py                     # default
    python scripts/transform_bucket_b.py --seed 42           # custom seed
    python scripts/transform_bucket_b.py --file bucket-a/X.c # single file
"""

import argparse
import hashlib
import json
import os
import re
import random
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BV_ROOT = SCRIPT_DIR.parent
BUCKET_A = BV_ROOT / "bucket-a"
BUCKET_B = BV_ROOT / "bucket-b"

# Identifiers that must never be renamed
RESERVED = {
    # C standard
    "main", "NULL", "stdin", "stdout", "stderr", "errno", "EOF",
    "size_t", "ssize_t", "int", "char", "void", "long", "short",
    "unsigned", "signed", "float", "double", "const", "static",
    "volatile", "extern", "struct", "typedef", "enum", "union",
    "if", "else", "for", "while", "do", "return", "break",
    "continue", "switch", "case", "default", "goto", "sizeof",
    "true", "false", "bool", "_Bool",
    # pthread / posix
    "pthread_t", "pthread_mutex_t", "pthread_cond_t", "pthread_attr_t",
    "pthread_mutexattr_t", "pthread_rwlock_t", "pthread_barrier_t",
    "pthread_create", "pthread_join", "pthread_exit", "pthread_cancel",
    "pthread_mutex_init", "pthread_mutex_destroy",
    "pthread_mutex_lock", "pthread_mutex_unlock", "pthread_mutex_trylock",
    "pthread_cond_init", "pthread_cond_destroy",
    "pthread_cond_wait", "pthread_cond_signal", "pthread_cond_broadcast",
    "pthread_rwlock_init", "pthread_rwlock_destroy",
    "pthread_rwlock_rdlock", "pthread_rwlock_wrlock", "pthread_rwlock_unlock",
    "pthread_barrier_init", "pthread_barrier_destroy", "pthread_barrier_wait",
    "pthread_self", "pthread_equal", "pthread_detach",
    "PTHREAD_MUTEX_INITIALIZER", "PTHREAD_COND_INITIALIZER",
    "PTHREAD_RWLOCK_INITIALIZER", "PTHREAD_BARRIER_SERIAL_THREAD",
    # C11 atomics
    "atomic_int", "atomic_long", "atomic_flag", "atomic_bool",
    "atomic_load", "atomic_store", "atomic_exchange",
    "atomic_load_explicit", "atomic_store_explicit",
    "atomic_exchange_explicit", "atomic_compare_exchange_strong",
    "atomic_compare_exchange_weak", "atomic_compare_exchange_strong_explicit",
    "atomic_compare_exchange_weak_explicit",
    "atomic_fetch_add", "atomic_fetch_sub", "atomic_fetch_add_explicit",
    "atomic_fetch_sub_explicit",
    "atomic_thread_fence", "atomic_signal_fence",
    "memory_order_relaxed", "memory_order_acquire", "memory_order_release",
    "memory_order_acq_rel", "memory_order_seq_cst", "memory_order_consume",
    "ATOMIC_FLAG_INIT",
    # Standard library
    "printf", "fprintf", "sprintf", "snprintf",
    "malloc", "calloc", "realloc", "free",
    "memset", "memcpy", "memmove", "memcmp",
    "strlen", "strcmp", "strncmp", "strcpy", "strncpy",
    "assert", "abort", "exit", "usleep", "sleep", "sched_yield",
    "rand", "srand", "atoi", "atol",
    "EINVAL", "ENOMEM",
    # Common macros
    "TRUE", "FALSE", "EMPTY", "FULL",
}

# ─── Helper ───────────────────────────────────────────────────────────

def _deterministic_name(original: str, file_seed: int, prefix: str = "sym") -> str:
    """Generate a deterministic obfuscated identifier from original + seed."""
    h = hashlib.sha256(f"{file_seed}:{original}".encode()).hexdigest()[:6]
    return f"{prefix}_{h}"


def _file_seed(filename: str, global_seed: int) -> int:
    """Per-file deterministic seed."""
    return int(hashlib.md5(f"{global_seed}:{filename}".encode()).hexdigest()[:8], 16)


# ─── Transform 1: Identifier Renaming (AST-based) ───────────────────

# Add interleavesynth package to path for import
_PROJECT_DIR = BV_ROOT.parent
if str(_PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJECT_DIR))


def rename_identifiers(source: str, seed: int, source_dir: Path | None = None) -> tuple[str, list[str]]:
    """Rename user-defined identifiers using AST-based obfuscation.

    Uses pycparser to parse the source into an AST, collect all user-defined
    identifiers, and rename them with deterministic hash-based names.

    Args:
        source_dir: Directory of the resolved source file. The temp file is
            written here so that gcc -E can find companion includes like
            common.inc.
    """
    from interleavesynth.obfuscator import obfuscate_source

    def hash_namer(identifiers):
        return {name: _deterministic_name(name, seed) for name in identifiers}

    # Write temp file in source_dir so #include "common.inc" etc. resolve
    if source_dir:
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".c", dir=str(source_dir))
    else:
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".c")
    os.write(tmp_fd, source.encode())
    os.close(tmp_fd)

    try:
        obfuscated, rename_map = obfuscate_source(
            source_text=source,
            input_path=tmp_path,
            keep_names=list(RESERVED),
            name_generator=hash_namer,
        )
    except Exception as e:
        print(f"    [WARN] AST rename failed, skipping: {e}")
        return source, []
    finally:
        os.unlink(tmp_path)

    # Sanity: re-inject any system includes dropped by AST regeneration.
    # Normalize to "header name" for comparison (handles #include<X> vs #include <X>).
    _INC_RE = r'#include\s*<([^>]+)>'
    orig_headers = set(re.findall(_INC_RE, source))
    regen_headers = set(re.findall(_INC_RE, obfuscated))
    missing = orig_headers - regen_headers
    if missing:
        inject = "\n".join(f"#include <{h}>" for h in sorted(missing))
        last_inc = -1
        for m in re.finditer(r'^#include\s*<[^>]+>', obfuscated, re.MULTILINE):
            last_inc = m.end()
        if last_inc >= 0:
            obfuscated = obfuscated[:last_inc] + "\n" + inject + obfuscated[last_inc:]
        else:
            obfuscated = inject + "\n" + obfuscated

    # If original had local includes (#include "X") that got inlined by the
    # preprocessor and lost in regen, fall back to no-rename
    local_includes = re.findall(r'#include\s+"([^"]+)"', source)
    if local_includes and '#include "' not in obfuscated:
        print(f"    [WARN] Local includes lost ({local_includes}), skipping AST rename")
        return source, []

    applied = [f"{old}->{new}" for old, new in rename_map.items()] if rename_map else []
    return obfuscated, applied


# ─── Transform 2: Thread/Constant Perturbation ───────────────────────

_THREAD_COUNT_RE = re.compile(
    r"^(#define\s+(?:N_THREADS|NUM_THREADS|NTHREADS|THREADS|N_THREAD|PRODUCERS|CONSUMERS)\s+)(\d+)",
    re.MULTILINE | re.IGNORECASE
)

_ITER_COUNT_RE = re.compile(
    r"^(#define\s+(?:ITERS|ITERATIONS|N_ITERS|ITEMS|ITEMS_PER|COUNT|LOOPS)\s+)(\d+)",
    re.MULTILINE | re.IGNORECASE
)


def perturb_constants(source: str, seed: int) -> tuple[str, list[str]]:
    """Adjust thread counts and iteration constants within safe ranges."""
    rng = random.Random(seed)
    changes = []

    def _perturb_threads(m):
        old_val = int(m.group(2))
        # Keep in range [2, 8], adjust by ±1
        delta = rng.choice([-1, 1])
        new_val = max(2, min(8, old_val + delta))
        if new_val != old_val:
            changes.append(f"thread_count_{old_val}_to_{new_val}")
        return m.group(1) + str(new_val)

    def _perturb_iters(m):
        old_val = int(m.group(2))
        if old_val < 2:
            return m.group(0)
        # Multiply or divide by 2
        factor = rng.choice([0.5, 2.0])
        new_val = max(1, int(old_val * factor))
        if new_val != old_val:
            changes.append(f"iter_count_{old_val}_to_{new_val}")
        return m.group(1) + str(new_val)

    result = _THREAD_COUNT_RE.sub(_perturb_threads, source)
    result = _ITER_COUNT_RE.sub(_perturb_iters, result)

    return result, changes


# ─── Transform 3: Pthread Call Wrapper Indirection ────────────────────

_PTHREAD_WRAPPERS = {
    "pthread_mutex_lock":      "MTX_LOCK",
    "pthread_mutex_unlock":    "MTX_UNLOCK",
    "pthread_mutex_init":      "MTX_INIT",
    "pthread_mutex_destroy":   "MTX_DESTROY",
    "pthread_cond_wait":       "COND_WAIT",
    "pthread_cond_signal":     "COND_SIGNAL",
    "pthread_cond_broadcast":  "COND_BCAST",
    "pthread_create":          "THR_CREATE",
    "pthread_join":            "THR_JOIN",
}


def wrap_pthread_calls(source: str) -> tuple[str, list[str]]:
    """Replace pthread_* calls with macro wrappers to change surface patterns."""
    used_wrappers = {}

    for original, macro in _PTHREAD_WRAPPERS.items():
        if original in source:
            used_wrappers[original] = macro

    if not used_wrappers:
        return source, []

    # Build macro block
    macro_lines = [
        "/* ── Wrapper macros (semantics-preserving transform) ── */",
    ]
    for original, macro in sorted(used_wrappers.items(), key=lambda x: x[1]):
        # Count args by looking at first usage
        macro_lines.append(f"#define {macro}(...) {original}(__VA_ARGS__)")

    macro_block = "\n".join(macro_lines) + "\n\n"

    # Replace calls FIRST (before inserting macro block, so macros keep original names)
    result = source
    for original, macro in used_wrappers.items():
        result = result.replace(original + "(", macro + "(")

    # Insert macro block after last #include
    last_include = -1
    for m in re.finditer(r"^#include\s+[<\"].*[>\"]", result, re.MULTILINE):
        last_include = m.end()

    if last_include == -1:
        result = macro_block + result
    else:
        result = result[:last_include] + "\n\n" + macro_block + result[last_include:]

    return result, [f"wrap_{fn}" for fn in used_wrappers]


# ─── Transform 4: Reorder Global Declarations ────────────────────────

def reorder_globals(source: str, seed: int) -> tuple[str, list[str]]:
    """Shuffle independent global variable declarations (before main).

    Only shuffles single-line declarations (no function definitions or struct bodies).
    """
    main_match = re.search(r"^(?:int|void)\s+main\s*\(", source, re.MULTILINE)
    if not main_match:
        return source, []

    header = source[:main_match.start()]
    rest = source[main_match.start():]

    # Parse header into chunks: each chunk is either a single-line declaration
    # or a multi-line block (function/struct/comment). Only shuffle single-line decls.
    # A single-line decl: matches "type name ;" or "type name = ...;" at top level.
    DECL_RE = re.compile(
        r"^(?:static\s+|volatile\s+|_Bool\s+|extern\s+)*"
        r"(?:int|long|char|unsigned|float|double|void|pthread_\w+|atomic_\w+|_Bool)\s+",
    )

    lines = header.split("\n")
    chunks: list[tuple[str, bool]] = []  # (text, is_shuffleable)
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip blank lines — preserve them as separators
        if not stripped:
            chunks.append((line, False))
            i += 1
            continue

        # Includes, #defines, comments — not shuffleable
        if stripped.startswith("#") or stripped.startswith("//"):
            chunks.append((line, False))
            i += 1
            continue

        # Multi-line comment
        if stripped.startswith("/*"):
            block = [line]
            while i < len(lines) - 1 and "*/" not in lines[i]:
                i += 1
                block.append(lines[i])
            chunks.append(("\n".join(block), False))
            i += 1
            continue

        # Function definition (has opening brace) — collect entire body
        if "{" in stripped or (i + 1 < len(lines) and lines[i + 1].strip() == "{"):
            block = [line]
            brace_depth = stripped.count("{") - stripped.count("}")
            i += 1
            while i < len(lines) and brace_depth > 0:
                block.append(lines[i])
                brace_depth += lines[i].count("{") - lines[i].count("}")
                i += 1
            # Grab the closing brace line if we stopped at depth 0
            if i < len(lines) and brace_depth == 0 and not block[-1].strip().endswith("}"):
                block.append(lines[i])
                i += 1
            chunks.append(("\n".join(block), False))
            continue

        # Single-line variable declaration — shuffleable
        if DECL_RE.match(stripped) and ";" in stripped and "{" not in stripped:
            chunks.append((line, True))
            i += 1
            continue

        # Anything else (typedef, struct forward decl, etc.) — not shuffleable
        chunks.append((line, False))
        i += 1

    shuffleable = [text for text, s in chunks if s]
    if len(shuffleable) < 2:
        return source, []

    rng = random.Random(seed + 1)
    rng.shuffle(shuffleable)

    # Rebuild header, replacing shuffleable lines in order
    rebuilt = []
    si = 0
    for text, is_shuf in chunks:
        if is_shuf:
            rebuilt.append(shuffleable[si])
            si += 1
        else:
            rebuilt.append(text)

    return "\n".join(rebuilt) + rest, ["reorder_globals"]


# ─── Main Pipeline ────────────────────────────────────────────────────

def transform_file(source: str, filename: str, global_seed: int, source_dir: Path | None = None) -> tuple[str, list[str]]:
    """Apply all transforms to a single source file."""
    seed = _file_seed(filename, global_seed)
    all_transforms = []

    result, changes = rename_identifiers(source, seed, source_dir=source_dir)
    if changes:
        all_transforms.append("rename_identifiers")

    result, changes = perturb_constants(result, seed)
    all_transforms.extend(changes)

    result, changes = wrap_pthread_calls(result)
    all_transforms.extend(changes)

    # reorder_globals disabled — text-based shuffling breaks AST-regenerated
    # code (duplicate declarations, use-before-decl, global-scope expressions).
    # The AST rename + pthread wrappers + constant perturbation are sufficient.
    # result, changes = reorder_globals(result, seed)
    # all_transforms.extend(changes)

    # Add header comment noting this is a transform
    header = (
        f"/* Bucket B: transformed from {filename}\n"
        f" * Transforms: {', '.join(all_transforms) or 'none'}\n"
        f" * Seed: {global_seed}\n"
        f" * Bug behavior preserved — surface patterns changed.\n"
        f" */\n\n"
    )

    return header + result, all_transforms


def main():
    parser = argparse.ArgumentParser(description="Generate Bucket B transforms")
    parser.add_argument("--seed", type=int, default=2026, help="Global random seed")
    parser.add_argument("--file", type=str, help="Transform single file from bucket-a/")
    args = parser.parse_args()

    BUCKET_B.mkdir(parents=True, exist_ok=True)

    # Determine input files
    if args.file:
        sources = [Path(args.file)]
    else:
        sources = sorted(BUCKET_A.glob("*.c")) + sorted(BUCKET_A.glob("*.cpp"))

    if not sources:
        print(f"No source files found in {BUCKET_A}")
        return

    created = 0
    manifest_entries = []

    for src_path in sources:
        # Resolve symlink to read actual content.
        # On Windows, Git creates text files containing relative paths instead
        # of real symlinks. Detect and follow them.
        real_path = src_path.resolve()
        content = real_path.read_text(encoding="utf-8")
        if "\n" not in content.strip() and content.strip().endswith((".c", ".cpp")):
            # Pseudo-symlink: content is a relative path
            target = (real_path.parent / content.strip()).resolve()
            if target.exists():
                real_path = target
                content = real_path.read_text(encoding="utf-8")
            else:
                print(f"  SKIP {src_path.name}: broken pseudo-symlink -> {content.strip()}")
                continue
        elif not real_path.exists():
            print(f"  SKIP {src_path.name}: broken symlink")
            continue

        source = content
        name = src_path.name

        # Transform
        transformed, transform_chain = transform_file(source, name, args.seed, source_dir=real_path.parent)

        # Write transformed source
        out_name = name.replace(".c", "_transformed.c").replace(".cpp", "_transformed.cpp")
        out_path = BUCKET_B / out_name
        out_path.write_text(transformed, encoding="utf-8")

        # Read and update truth file
        truth_name = name.rsplit(".", 1)[0] + ".truth.json"
        truth_src = BUCKET_A / truth_name
        if truth_src.exists():
            truth = json.loads(truth_src.read_text(encoding="utf-8"))
        else:
            truth = {
                "known_bug_types": [],
                "explanation": "Unknown — truth file missing in Bucket A.",
            }

        truth["origin_bucket"] = "B"
        truth["transform_chain"] = transform_chain
        # Keep origin_source pointing to original Bucket A source
        if "origin_source" not in truth:
            truth["origin_source"] = name

        truth_out = BUCKET_B / (out_name.rsplit(".", 1)[0] + ".truth.json")
        truth_out.write_text(json.dumps(truth, indent=2) + "\n", encoding="utf-8")

        manifest_entries.append({
            "file": f"bucket-b/{out_name}",
            "truth": f"bucket-b/{truth_out.name}",
            "origin_source": truth.get("origin_source", name),
            "known_bug_types": truth["known_bug_types"],
            "split": "test_transformed",
            "transform_chain": transform_chain
        })

        print(f"  {name} -> {out_name}  [{', '.join(transform_chain) or 'no changes'}]")
        created += 1

    # Update manifest with Bucket B entries
    manifest_path = BV_ROOT / "benchmark_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {"version": "1.0", "buckets": {"A": {"entries": []}, "B": {"entries": []}, "C": {"entries": []}}}

    manifest["buckets"]["B"]["entries"] = manifest_entries
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"\nBucket B: {created} transformed files written to {BUCKET_B}")
    print(f"Manifest updated: {manifest_path}")


if __name__ == "__main__":
    main()
