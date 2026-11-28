"""Source code transformation: inject scheduling delays/yields at predicted points."""

from __future__ import annotations

import re
from pathlib import Path

from .schemas import HintAction, Language, ScheduleHint

# --- C/C++ instrumentation ---

C_YIELD_CALL = "sched_yield();"
C_DELAY_CALL = "usleep({delay_us});"
C_INCLUDES = "#include <sched.h>\n#include <unistd.h>\n"


def _instrument_c(source: str, hints: list[ScheduleHint]) -> str:
    """Insert sched_yield()/usleep() calls into C source at specified lines."""
    lines = source.split("\n")

    # Sort hints by line number descending so insertions don't shift later line numbers
    sorted_hints = sorted(hints, key=lambda h: h.line_number, reverse=True)

    for hint in sorted_hints:
        idx = hint.line_number - 1  # Convert to 0-based
        if idx < 0 or idx >= len(lines):
            continue

        # Determine indentation from the target line
        target_line = lines[idx]
        indent = re.match(r"^(\s*)", target_line).group(1)

        if hint.action == HintAction.YIELD:
            injection = f"{indent}{C_YIELD_CALL}  /* InterleaveSynth: {hint.reasoning[:60]} */"
        else:
            delay = hint.delay_us if hint.delay_us > 0 else 100
            call = C_DELAY_CALL.format(delay_us=delay)
            injection = f"{indent}{call}  /* InterleaveSynth: {hint.reasoning[:60]} */"

        # Insert BEFORE the target line
        lines.insert(idx, injection)

    result = "\n".join(lines)

    # Add required declarations for sched_yield/usleep
    is_preprocessed = any(
        line.startswith("# 1 ") for line in source.split("\n")[:5]
    )
    if "sched_yield" in result or "usleep" in result:
        if is_preprocessed:
            # Preprocessed files already have system headers inlined;
            # adding #include would cause type conflicts from struct redefinitions.
            # Duplicate extern function declarations are safe in C.
            result = "extern int sched_yield(void);\nextern int usleep(unsigned);\n" + result
        else:
            if "#include <sched.h>" not in result:
                result = _add_include(result, "#include <sched.h>")
            if "#include <unistd.h>" not in result:
                result = _add_include(result, "#include <unistd.h>")

    return result


def _add_include(source: str, include: str) -> str:
    """Add an #include after the last existing #include line."""
    lines = source.split("\n")
    last_include_idx = -1
    for i, line in enumerate(lines):
        if line.strip().startswith("#include"):
            last_include_idx = i
    if last_include_idx >= 0:
        lines.insert(last_include_idx + 1, include)
    else:
        lines.insert(0, include)
    return "\n".join(lines)


# --- Go instrumentation ---

GO_YIELD_CALL = "runtime.Gosched()"
GO_DELAY_CALL = 'time.Sleep({delay_us} * time.Microsecond)'


def _instrument_go(source: str, hints: list[ScheduleHint]) -> str:
    """Insert runtime.Gosched()/time.Sleep() calls into Go source at specified lines."""
    lines = source.split("\n")

    sorted_hints = sorted(hints, key=lambda h: h.line_number, reverse=True)

    needs_runtime = False
    needs_time = False

    for hint in sorted_hints:
        idx = hint.line_number - 1
        if idx < 0 or idx >= len(lines):
            continue

        target_line = lines[idx]
        indent = re.match(r"^(\s*)", target_line).group(1)

        if hint.action == HintAction.YIELD:
            injection = f"{indent}{GO_YIELD_CALL} // InterleaveSynth: {hint.reasoning[:60]}"
            needs_runtime = True
        else:
            delay = hint.delay_us if hint.delay_us > 0 else 100
            call = GO_DELAY_CALL.format(delay_us=delay)
            injection = f"{indent}{call} // InterleaveSynth: {hint.reasoning[:60]}"
            needs_time = True
            needs_runtime = True  # time package might already be imported, but runtime needed

        lines.insert(idx, injection)

    result = "\n".join(lines)

    # Add imports if needed
    if needs_runtime and '"runtime"' not in result:
        result = _add_go_import(result, '"runtime"')
    if needs_time and '"time"' not in result:
        result = _add_go_import(result, '"time"')

    return result


def _add_go_import(source: str, import_path: str) -> str:
    """Add a Go import to an existing import block or create one."""
    # Try to add to existing import block
    match = re.search(r'(import\s*\(([^)]*)\))', source, re.DOTALL)
    if match:
        existing = match.group(2)
        if import_path not in existing:
            new_imports = existing.rstrip() + f"\n\t{import_path}\n"
            return source.replace(match.group(2), new_imports)
        return source

    # Try single import statement — convert to block
    match = re.search(r'import\s+"([^"]+)"', source)
    if match:
        existing_pkg = match.group(1)
        block = f'import (\n\t"{existing_pkg}"\n\t{import_path}\n)'
        return source.replace(match.group(0), block)

    # No imports at all — add after package declaration
    match = re.search(r'(package\s+\w+)', source)
    if match:
        return source.replace(match.group(0), f'{match.group(0)}\n\nimport {import_path}')

    return f'import {import_path}\n\n' + source


# --- Public API ---


def detect_language(filepath: str | Path) -> Language:
    """Detect language from file extension."""
    ext = Path(filepath).suffix.lower()
    if ext in (".c", ".cc", ".cpp", ".h", ".hpp"):
        return Language.C
    if ext == ".go":
        return Language.GO
    raise ValueError(f"Unsupported file extension: {ext}")


def instrument(
    source: str,
    hints: list[ScheduleHint],
    language: Language,
) -> str:
    """Instrument source code with scheduling hints."""
    if not hints:
        return source
    if language == Language.C:
        return _instrument_c(source, hints)
    if language == Language.GO:
        return _instrument_go(source, hints)
    raise ValueError(f"Unsupported language: {language}")


def instrument_file(
    input_path: str | Path,
    output_path: str | Path,
    hints: list[ScheduleHint],
    language: Language | None = None,
) -> Path:
    """Read source file, instrument it, and write to output path."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    if language is None:
        language = detect_language(input_path)

    source = input_path.read_text(encoding="utf-8")
    instrumented = instrument(source, hints, language)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(instrumented, encoding="utf-8")
    return output_path
