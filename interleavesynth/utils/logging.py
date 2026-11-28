"""Shared logging utility for InterleaveSynth."""

from __future__ import annotations

import sys

_COLORS = {"INFO": "\033[36m", "OK": "\033[32m", "WARN": "\033[33m", "ERR": "\033[31m"}
_RESET = "\033[0m"


def log(msg: str, level: str = "INFO") -> None:
    """Print a colored log message to stderr."""
    color = _COLORS.get(level, "")
    print(f"{color}[{level}]{_RESET} {msg}", file=sys.stderr)


def log_json(tag: str, data: dict) -> None:
    """Emit a structured JSON log line to stderr for the WebSocket pipeline.

    Format: [JSON:{tag}] {json}
    The webui.py classify_log_line() function detects this prefix and forwards
    the parsed JSON as a typed WebSocket message with type={tag}.
    """
    import json
    print(f"[JSON:{tag}] {json.dumps(data, default=str)}", file=sys.stderr)
