"""Atomic operation detection and mutation generation."""

from __future__ import annotations

import re

from .schemas import AtomicOp

# ─── Ordering hierarchy ───

ORDERING_STRENGTH = {
    "relaxed": 0,
    "acquire": 1,
    "release": 1,
    "acq_rel": 2,
    "seq_cst": 3,
}

STORE_ORDERINGS = ["relaxed", "release", "seq_cst"]
LOAD_ORDERINGS = ["relaxed", "acquire", "seq_cst"]
RMW_ORDERINGS = ["relaxed", "acquire", "release", "acq_rel", "seq_cst"]
FENCE_ORDERINGS = ["relaxed", "acquire", "release", "acq_rel", "seq_cst"]

C11_ORDERING_MAP = {
    "relaxed": "memory_order_relaxed",
    "consume": "memory_order_consume",
    "acquire": "memory_order_acquire",
    "release": "memory_order_release",
    "acq_rel": "memory_order_acq_rel",
    "seq_cst": "memory_order_seq_cst",
}

REVERSE_ORDERING_MAP = {v: k for k, v in C11_ORDERING_MAP.items()}


def _classify_op(func_name: str) -> str:
    """Classify an atomic function name into op_kind."""
    if "store" in func_name:
        return "store"
    if "load" in func_name:
        return "load"
    if "exchange" in func_name:
        return "rmw"
    if "fetch_" in func_name:
        return "rmw"
    if "compare_exchange" in func_name:
        return "rmw"
    if "fence" in func_name:
        return "fence"
    return "rmw"


def _valid_weakenings(op: AtomicOp) -> list[str]:
    """Return all orderings weaker than the current one, valid for this op kind."""
    if op.op_kind == "store":
        candidates = STORE_ORDERINGS
    elif op.op_kind == "load":
        candidates = LOAD_ORDERINGS
    elif op.op_kind == "fence":
        candidates = FENCE_ORDERINGS
    else:
        candidates = RMW_ORDERINGS

    current_strength = ORDERING_STRENGTH.get(op.current_ordering, 3)
    return [o for o in candidates if ORDERING_STRENGTH[o] < current_strength]


def find_atomic_ops(source: str) -> list[AtomicOp]:
    """Find all atomic operations with explicit orderings in source."""
    ops = []

    fence_pattern = re.compile(
        r'(atomic_thread_fence)\s*\(\s*(memory_order_\w+)\s*\)',
    )
    cas_pattern = re.compile(
        r'(atomic_compare_exchange_\w+_explicit)\s*\(\s*&?(\w+)'
        r'.*?(memory_order_\w+)\s*,\s*(memory_order_\w+)\s*\)',
        re.DOTALL,
    )
    general_pattern = re.compile(
        r'(atomic_\w+_explicit)\s*\(\s*&?(\w+)'
        r'.*?(memory_order_\w+)\s*\)',
        re.DOTALL,
    )
    nonexplicit_pattern = re.compile(
        r'(atomic_(?:load|store|fetch_add|fetch_sub|exchange))\s*\(\s*&?(\w+)',
    )

    raw_lines = source.split("\n")
    joined_lines: list[tuple[int, str]] = []
    i = 0
    while i < len(raw_lines):
        line_text = raw_lines[i]
        orig_line = i + 1
        if re.search(r'atomic_\w+\s*\(', line_text) and line_text.count("(") > line_text.count(")"):
            depth = line_text.count("(") - line_text.count(")")
            while depth > 0 and i + 1 < len(raw_lines):
                i += 1
                continuation = raw_lines[i].strip()
                line_text += " " + continuation
                depth += continuation.count("(") - continuation.count(")")
        joined_lines.append((orig_line, line_text))
        i += 1

    for line_num, line_text in joined_lines:
        stripped = line_text.strip()
        if stripped.startswith("//") or stripped.startswith("/*"):
            continue

        fm = fence_pattern.search(line_text)
        if fm:
            ordering = REVERSE_ORDERING_MAP.get(fm.group(2), "seq_cst")
            ops.append(AtomicOp(
                line=line_num, op_kind="fence", variable="",
                current_ordering=ordering, raw_match=fm.group(0),
            ))
            continue

        cm = cas_pattern.search(line_text)
        if cm:
            success_ordering = REVERSE_ORDERING_MAP.get(cm.group(3), "seq_cst")
            ops.append(AtomicOp(
                line=line_num, op_kind="rmw", variable=cm.group(2),
                current_ordering=success_ordering, raw_match=cm.group(0),
            ))
            continue

        m = general_pattern.search(line_text)
        if m:
            func_name = m.group(1)
            if "compare_exchange" in func_name:
                continue
            ordering = REVERSE_ORDERING_MAP.get(m.group(3), "seq_cst")
            ops.append(AtomicOp(
                line=line_num, op_kind=_classify_op(func_name),
                variable=m.group(2), current_ordering=ordering,
                raw_match=m.group(0),
            ))
            continue

        nm = nonexplicit_pattern.search(line_text)
        if nm:
            ops.append(AtomicOp(
                line=line_num, op_kind=_classify_op(nm.group(1)),
                variable=nm.group(2), current_ordering="seq_cst",
                raw_match=nm.group(0),
            ))

    return ops


def mutate_ordering(source: str, line: int, new_ordering: str) -> str:
    """Replace the memory ordering on a specific line."""
    lines = source.split("\n")
    idx = line - 1
    if 0 <= idx < len(lines):
        line_text = lines[idx]
        new_mo = C11_ORDERING_MAP[new_ordering]

        cas_match = re.search(r'(memory_order_\w+)(\s*,\s*)(memory_order_\w+)', line_text)
        if cas_match:
            lines[idx] = line_text[:cas_match.start(1)] + new_mo + line_text[cas_match.end(1):]
        elif "memory_order_" in line_text:
            lines[idx] = re.sub(r'memory_order_\w+', new_mo, line_text, count=1)
        else:
            m = re.search(r'(atomic_\w+)\(([^)]+)\)', line_text)
            if m:
                func = m.group(1)
                args = m.group(2)
                lines[idx] = (
                    line_text[:m.start()]
                    + f"{func}_explicit({args}, {new_mo})"
                    + line_text[m.end():]
                )
    return "\n".join(lines)


def generate_all_mutations(source: str) -> list[dict]:
    """Generate all single-op weakening mutations."""
    ops = find_atomic_ops(source)
    mutations = []
    for op in ops:
        for weaker in _valid_weakenings(op):
            mutations.append({
                "line": op.line,
                "op_kind": op.op_kind,
                "variable": op.variable,
                "original": op.current_ordering,
                "mutated_to": weaker,
                "source": mutate_ordering(source, op.line, weaker),
            })
    return mutations
