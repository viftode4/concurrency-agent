"""LLM backend for InterleaveSynth schedule prediction.

Uses the Google Gemini API (gemini-2.0-flash-lite) for fast, high-throughput
inference. Falls back to Claude CLI if GEMINI_API_KEY is not set.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from .prompts import (
    BUG_TYPE_DEFINITIONS,
    CONTROLLED_INITIAL_PREDICTION,
    CONTROLLED_REFINEMENT_PREDICTION,
    GENMC_INITIAL_PREDICTION,
    GENMC_REFINEMENT_PREDICTION,
    INITIAL_PREDICTION,
    LANGUAGE_HINTS,
    PROBABILISTIC_INITIAL_PREDICTION,
    PROBABILISTIC_REFINEMENT,
    REFINEMENT_PREDICTION,
    UNIFIED_INITIAL_PREDICTION,
    UNIFIED_REFINEMENT_PREDICTION,
    WEAK_MEMORY_DEFINITIONS,
    format_controlled_feedback_history,
    format_feedback_history,
    format_genmc_feedback_history,
    format_probabilistic_feedback,
    format_unified_feedback_history,
)
from .schemas import (
    BugType,
    ControlledFeedbackEntry,
    DeterministicSchedule,
    FeedbackEntry,
    Language,
    ProbabilisticFeedback,
    ProbabilisticPrediction,
    SchedulePrediction,
    UnifiedFeedbackEntry,
    UnifiedPrediction,
    WeakMemoryFeedbackEntry,
    WeakMemoryPrediction,
)

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .config import LLMConfig

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash-lite")

# Runtime config (set by set_llm_config, falls back to env vars)
_llm_config: LLMConfig | None = None


def set_llm_config(config: LLMConfig) -> None:
    """DEPRECATED: Pass config directly to call_llm(config=...) instead.

    Kept for backward compatibility. New code should pass config explicitly.
    """
    global _llm_config, CLAUDE_MODEL, GEMINI_MODEL
    _llm_config = config
    if config.backend in ("claude-api", "claude"):
        CLAUDE_MODEL = config.model
    elif config.backend == "gemini":
        GEMINI_MODEL = config.model
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent?key={key}"
)


# --------------- Gemini API ---------------

def _call_gemini(prompt: str, timeout: int = 60, max_retries: int = 5, config: "LLMConfig | None" = None) -> str:
    """Call Gemini REST API with retry on rate limits."""
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY environment variable is not set. "
            "Set it or use INTERLEAVESYNTH_BACKEND=claude."
        )
    url = GEMINI_URL.format(model=GEMINI_MODEL, key=GEMINI_API_KEY)
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": (config or _llm_config).temperature if (config or _llm_config) else 0.3,
            "maxOutputTokens": (config or _llm_config).max_output_tokens if (config or _llm_config) else 4096,
            "responseMimeType": "application/json",
        },
    }).encode("utf-8")

    for attempt in range(max_retries):
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code == 429:
                # Extract retry delay from error message
                match = re.search(r"retry in ([\d.]+)s", body)
                wait = float(match.group(1)) + 1 if match else (2 ** attempt) * 5
                print(f"\033[33m[WARN]\033[0m Rate limited, waiting {wait:.0f}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            raise RuntimeError(f"Gemini API error {e.code}: {body[:500]}") from e
        except (KeyError, IndexError) as e:
            raise RuntimeError(f"Unexpected Gemini response: {json.dumps(data)[:500]}") from e

    raise RuntimeError("Gemini API: max retries exceeded on rate limit")


# --------------- Claude CLI fallback ---------------

def find_claude() -> str:
    """Locate the claude CLI binary."""
    path = shutil.which("claude")
    if path:
        return path
    nvm_dir = Path.home() / ".nvm" / "versions" / "node"
    if nvm_dir.exists():
        for node_dir in sorted(nvm_dir.iterdir(), reverse=True):
            candidate = node_dir / "bin" / "claude"
            if candidate.exists():
                return str(candidate)
    path = shutil.which("claude.exe")
    if path:
        return path
    raise RuntimeError("claude CLI not found")


CLAUDE_MODEL = os.environ.get("INTERLEAVESYNTH_CLAUDE_MODEL", "claude-sonnet-4-6")


def _call_claude(prompt: str, timeout: int = 600, config: "LLMConfig | None" = None) -> str:
    """Call claude CLI with a prompt and return the response text."""
    claude_bin = find_claude()
    model = config.model if config else CLAUDE_MODEL
    env = os.environ.copy()
    env.pop("CLAUDECODE", None)
    cmd = [claude_bin, "-p", "--output-format", "json",
           "--model", model, "--max-turns", "1"]
    result = subprocess.run(
        cmd,
        input=prompt,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"claude CLI failed (rc={result.returncode}): {result.stderr}"
        )
    stdout = result.stdout.strip()
    if not stdout:
        raise RuntimeError(f"claude returned empty output. stderr: {result.stderr}")
    try:
        wrapper = json.loads(stdout)
        return wrapper.get("result", stdout)
    except json.JSONDecodeError:
        return stdout


# --------------- Claude API (anthropic SDK) ---------------

_CREDENTIALS_PATH = Path.home() / ".claude" / ".credentials.json"

# Required headers and system prompt for OAuth token auth
_OAUTH_BETA_HEADERS = (
    "claude-code-20250219,"
    "oauth-2025-04-20,"
    "interleaved-thinking-2025-05-14"
)
_OAUTH_SYSTEM_PROMPT = "You are Claude Code, Anthropic's official CLI for Claude."
_OAUTH_USER_AGENT = "claude-cli/1.0.118 (external, sdk-ts)"


def _load_oauth_token() -> str:
    """Load OAuth access token from Claude Code credentials, refresh if expired."""
    if not _CREDENTIALS_PATH.exists():
        raise RuntimeError(
            f"Claude Code credentials not found at {_CREDENTIALS_PATH}. "
            "Run 'claude auth login' first."
        )
    creds = json.loads(_CREDENTIALS_PATH.read_text(encoding="utf-8"))
    oauth = creds.get("claudeAiOauth", {})
    token = oauth.get("accessToken", "")
    refresh_token = oauth.get("refreshToken", "")
    expires_at = int(oauth.get("expiresAt", "0")) / 1000.0

    if not token:
        raise RuntimeError("No OAuth access token in credentials file")

    # Refresh if expired or expiring within 5 minutes
    if time.time() > expires_at - 300:
        token = _refresh_oauth_token(refresh_token, creds)

    return token


def _refresh_oauth_token(refresh_token: str, creds: dict) -> str:
    """Refresh the OAuth token and persist back to credentials file."""
    if not refresh_token:
        raise RuntimeError("OAuth token expired and no refresh token available")

    payload = json.dumps({
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": "9d1c250a-e61b-44d9-88ed-5944d1962f5e",
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://console.anthropic.com/v1/oauth/token",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read())

    new_token = data["access_token"]
    new_refresh = data.get("refresh_token", refresh_token)
    expires_in = data.get("expires_in", 3600)

    # Persist back
    creds["claudeAiOauth"]["accessToken"] = new_token
    creds["claudeAiOauth"]["refreshToken"] = new_refresh
    creds["claudeAiOauth"]["expiresAt"] = str(int((time.time() + expires_in) * 1000))
    _CREDENTIALS_PATH.write_text(json.dumps(creds, indent=2), encoding="utf-8")

    print(f"\033[36m[INFO]\033[0m OAuth token refreshed, expires in {expires_in}s", file=sys.stderr)
    return new_token


def _call_claude_api(prompt: str, timeout: int = 600, max_retries: int = 5, config: "LLMConfig | None" = None) -> str:
    """Call Claude via the official anthropic SDK.

    Supports:
    - OAuth tokens from Claude Code (auto-read from ~/.claude/.credentials.json)
    - Regular API keys (ANTHROPIC_API_KEY env var)
    - Custom base URL (ANTHROPIC_BASE_URL env var)
    """
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("pip install anthropic  (required for claude-api backend)")

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    base_url = os.environ.get("ANTHROPIC_BASE_URL")

    # Determine auth method: explicit API key or OAuth token
    if api_key:
        # Standard API key auth
        client_kwargs: dict = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        system_msgs: list = []
    else:
        # OAuth token auth from Claude Code credentials
        token = _load_oauth_token()
        client_kwargs = {
            "auth_token": token,
            "default_headers": {
                "anthropic-beta": _OAUTH_BETA_HEADERS,
                "user-agent": _OAUTH_USER_AGENT,
                "x-app": "cli",
            },
        }
        if base_url:
            client_kwargs["base_url"] = base_url
        # OAuth requires the Claude Code system prompt
        system_msgs = [{"type": "text", "text": _OAUTH_SYSTEM_PROMPT}]

    client = anthropic.Anthropic(**client_kwargs)

    effective_config = config or _llm_config
    thinking_budget = effective_config.thinking_budget if effective_config else 0
    max_tokens = effective_config.max_output_tokens if effective_config else 16000

    for attempt in range(max_retries):
        try:
            create_kwargs: dict = {
                "model": config.model if config else CLAUDE_MODEL,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
                "timeout": timeout,
            }
            if system_msgs:
                create_kwargs["system"] = system_msgs

            # Enable extended thinking for deeper concurrency reasoning
            if thinking_budget > 0:
                create_kwargs["thinking"] = {
                    "type": "enabled",
                    "budget_tokens": thinking_budget,
                }
                # temperature must be 1 when thinking is enabled
                create_kwargs["temperature"] = 1
            else:
                create_kwargs["temperature"] = (
                    effective_config.temperature if effective_config else 0.3
                )

            message = client.messages.create(**create_kwargs)

            # Extract text blocks (skip thinking blocks)
            text_blocks = [b for b in message.content if b.type == "text"]
            if not text_blocks:
                return ""
            return text_blocks[0].text
        except anthropic.RateLimitError:
            wait = (2 ** attempt) * 5
            print(f"\033[33m[WARN]\033[0m Rate limited, waiting {wait:.0f}s...", file=sys.stderr)
            time.sleep(wait)
            continue
        except anthropic.APIStatusError as e:
            if e.status_code == 529:
                wait = (2 ** attempt) * 5
                print(f"\033[33m[WARN]\033[0m API overloaded, waiting {wait:.0f}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            if e.status_code == 403:
                # OAuth token likely expired — refresh and rebuild client
                print(f"\033[33m[WARN]\033[0m 403 Forbidden — refreshing OAuth token...", file=sys.stderr)
                try:
                    token = _load_oauth_token()
                    client = anthropic.Anthropic(
                        auth_token=token,
                        default_headers=_OAUTH_HEADERS,
                        timeout=timeout,
                    )
                    continue
                except Exception as refresh_err:
                    raise RuntimeError(f"OAuth refresh failed: {refresh_err}") from e
            raise RuntimeError(f"Claude API error {e.status_code}: {e.message}") from e

    raise RuntimeError("Claude API: max retries exceeded on rate limit")


# --------------- Dispatch ---------------

def call_llm(prompt: str, timeout: int = 600, config: "LLMConfig | None" = None) -> str:
    """Call the configured LLM backend.

    Args:
        config: LLM config. If provided, used directly. Otherwise falls back to
                the global _llm_config (set via set_llm_config), then env vars.
    """
    effective = config or _llm_config
    if effective:
        backend = effective.backend
        timeout = effective.timeout or timeout
    else:
        backend = os.environ.get("INTERLEAVESYNTH_BACKEND", "claude-api")
    if backend == "gemini":
        return _call_gemini(prompt, timeout=timeout, config=effective)
    if backend == "claude":
        return _call_claude(prompt, timeout=timeout, config=effective)
    # claude-api: use SDK when credentials are available, otherwise fall back to CLI
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key and not _CREDENTIALS_PATH.exists():
        return _call_claude(prompt, timeout=timeout, config=effective)
    return _call_claude_api(prompt, timeout=timeout, config=effective)


# --------------- Source cleaning ---------------


def _clean_source_for_llm(source_code: str) -> tuple[str, dict[int, int]]:
    """Strip preprocessor noise from preprocessed C files.

    Returns (cleaned_source, line_map) where line_map maps cleaned line numbers
    to original line numbers. For non-preprocessed files, line_map is empty
    (meaning identity mapping).
    """
    lines = source_code.split("\n")

    # Quick check: if the file isn't preprocessed, return as-is
    if not any(line.startswith("# 1 ") for line in lines[:5]):
        return source_code, {}

    # Find where user code starts (last '# <N> "filename"' for a non-system file)
    user_file = None
    last_marker_idx = 0
    for i, line in enumerate(lines):
        m = re.match(r'^# (\d+) "([^"]+)"', line)
        if m:
            fname = m.group(2)
            if not fname.startswith("/") and not fname.startswith("<"):
                user_file = fname
                last_marker_idx = i

    if user_file is None:
        return source_code, {}

    # Extract user code, build line mapping (cleaned_linenum -> original_linenum)
    header = (
        f"/* Preprocessed file — system headers stripped from {user_file}. */\n"
        "#include <stdio.h>\n#include <stdlib.h>\n#include <pthread.h>\n"
        "#include <assert.h>\n\n"
    )
    header_line_count = len(header.split("\n")) - 1  # -1 because split on trailing \n

    user_lines = []
    line_map = {}
    for orig_idx in range(last_marker_idx + 1, len(lines)):
        line = lines[orig_idx]
        if re.match(r'^# \d+ ', line):
            continue
        cleaned_linenum = header_line_count + len(user_lines) + 1  # 1-based
        orig_linenum = orig_idx + 1  # 1-based
        line_map[cleaned_linenum] = orig_linenum
        user_lines.append(line)

    cleaned = header + "\n".join(user_lines)
    return cleaned, line_map


def _adjust_line_numbers(data: dict, line_map: dict[int, int]) -> dict:
    """Remap line_number fields in hints from cleaned source to original source."""
    if not line_map:
        return data
    if "hints" in data and isinstance(data["hints"], list):
        for h in data["hints"]:
            if isinstance(h, dict) and "line_number" in h:
                try:
                    cleaned_ln = int(h["line_number"])
                    # Exact match or find nearest mapped line
                    if cleaned_ln in line_map:
                        h["line_number"] = line_map[cleaned_ln]
                    else:
                        # Find closest mapped line
                        candidates = sorted(line_map.keys())
                        closest = min(candidates, key=lambda k: abs(k - cleaned_ln))
                        h["line_number"] = line_map[closest]
                except (ValueError, TypeError):
                    pass
    return data


def _build_controlled_prefix_template(source_code: str, language: Language) -> str:
    """Build an advisory executable-prefix template for controlled refinement."""
    if language != Language.C:
        return (
            "1) Release main through thread creation sync points first.\n"
            "2) Only schedule worker threads after they are created.\n"
            "3) Delay main joins until worker interleavings of interest have occurred."
        )
    create_count = len(re.findall(r"pthread_create\s*\(", source_code))
    join_count = len(re.findall(r"pthread_join\s*\(", source_code))
    lines = []
    step = 1
    for _ in range(create_count):
        lines.append(f"{step}) T0(create)  # release main past pthread_create")
        step += 1
    lines.append(f"{step}) Interleave worker lock/unlock sync points to target bug")
    step += 1
    for _ in range(join_count):
        lines.append(f"{step}) T0(join)    # release main past pthread_join")
        step += 1
    lines.append("Note: keep this prefix executable; do not schedule unavailable thread ids.")
    return "\n".join(lines)


# --------------- JSON extraction ---------------

def _extract_json(text: str | dict) -> dict:
    """Extract JSON object from LLM response, handling wrappers/fences."""
    if isinstance(text, dict):
        data = text
        # Common wrapper shape: {"type":"result", "result": {... or "...json..."}}
        if "result" in data:
            inner = data["result"]
            if isinstance(inner, dict):
                return inner
            if isinstance(inner, str):
                return _extract_json(inner)
        # Already a JSON object; caller validates required fields.
        return data

    cleaned = text.strip()
    if "```" in cleaned:
        lines = cleaned.split("\n")
        filtered = []
        in_fence = False
        for line in lines:
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or not cleaned.startswith("```"):
                filtered.append(line)
        cleaned = "\n".join(filtered)

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in response: {text[:200]}")
    parsed = json.loads(cleaned[start : end + 1])
    if isinstance(parsed, dict) and "result" in parsed:
        inner = parsed["result"]
        if isinstance(inner, dict):
            return inner
        if isinstance(inner, str):
            return _extract_json(inner)
    if not isinstance(parsed, dict):
        raise ValueError("LLM response JSON root must be an object.")
    return parsed


# Public alias used by ordering submodules
extract_json = _extract_json


def _predict_controlled_with_retry(
    prompt: str, timeout: int = 60, max_attempts: int = 3, config: "LLMConfig | None" = None,
) -> tuple[DeterministicSchedule, int]:
    """Call LLM for controlled schedule with schema-aware retry on parser/validation errors.

    Returns (schedule, retry_count) where retry_count is the number of retries needed.
    """
    retry_prompt = prompt
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = _call_llm(retry_prompt, timeout=timeout, config=config)
            data = _extract_json(response)
            if "steps" not in data:
                raise ValueError("Missing required top-level key 'steps' in controlled schedule response.")
            return DeterministicSchedule.model_validate(data), attempt
        except Exception as e:
            last_error = e
            if attempt == max_attempts - 1:
                raise
            err = str(e).replace("\n", " ")[:500]
            retry_prompt = (
                prompt
                + "\n\nIMPORTANT CORRECTION:\n"
                + f"Your previous output was invalid for schema validation: {err}\n"
                + "Return ONLY a single raw JSON object with top-level keys: "
                + "steps, predicted_bug_type, confidence, overall_reasoning, fallback.\n"
                + "Do NOT return wrapper keys like type/result and do NOT use markdown fences."
            )
    if last_error:
        raise last_error
    raise RuntimeError("Controlled schedule prediction failed without explicit error.")

def _predict_probabilistic_with_retry(
    prompt: str, timeout: int = 60, max_attempts: int = 3, config: "LLMConfig | None" = None,
) -> tuple[ProbabilisticPrediction, int]:
    """Call LLM for probabilistic prediction with schema-aware retry on validation errors.

    Returns (prediction, retry_count) where retry_count is the number of retries needed.
    On ValidationError, sends the error back to the LLM with the exact required field
    names so it can self-correct. If still invalid after max_attempts, raises — the
    pass records this as an LLM schema failure (not silently defaulted).
    """
    retry_prompt = prompt
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = _call_llm(retry_prompt, timeout=timeout, config=config)
            data = _extract_json(response)
            return ProbabilisticPrediction.model_validate(data), attempt
        except Exception as e:
            last_error = e
            if attempt == max_attempts - 1:
                raise
            err = str(e).replace("\n", " ")[:600]
            retry_prompt = (
                prompt
                + "\n\nCORRECTION REQUIRED:\n"
                + f"Your previous output failed schema validation: {err}\n"
                + "You MUST use these EXACT field names (no synonyms, no aliases):\n"
                + "  top-level: scheduler_distributions, delay_distributions, overall_reasoning, confidence, detection_mode\n"
                + "  detection_mode must be one of: \"tsan\", \"controlled\", \"both\"\n"
                + "  delay_distributions items: thread_id, line_number, prob_inject, mean_us, std_us, reasoning\n"
                + "  scheduler_distributions items: sync_point, line_number, thread_weights\n"
                + "  thread_weights items: thread_id, probability, reasoning\n"
                + "Return ONLY a single raw JSON object. No markdown fences, no wrapper keys."
            )
    if last_error:
        raise last_error
    raise RuntimeError("Probabilistic prediction failed without explicit error.")


# Backward-compatible aliases (must be after definitions)
_call_llm = call_llm


# --------------- Temperature override ---------------

def with_temperature(config: "LLMConfig", temperature: float) -> "LLMConfig":
    """Return a new LLMConfig with overridden temperature (immutable)."""
    return config.model_copy(update={"temperature": temperature})


# --------------- Few-shot examples ---------------

def _format_triage_hint(bug_type_hint: "BugType | None") -> str:
    """Return an explicit triage section to inject into the prompt, or empty string."""
    if bug_type_hint is None:
        return ""
    return (
        f"\n## Triage Analysis\n"
        f"A prior static analysis predicts this is likely a **{bug_type_hint.value}** bug. "
        f"Focus your analysis on interleavings that would expose this bug type.\n"
    )


def _get_few_shot_block(pass_name: str, bug_type_hint: "BugType | None") -> str:
    """Get few-shot examples for a pass, if available."""
    try:
        from .few_shot import get_few_shot_examples
        return get_few_shot_examples(pass_name, bug_type_hint)
    except (ImportError, Exception):
        return ""


# --------------- Schema retry (generic) ---------------

def _predict_with_retry(
    prompt: str,
    schema_class: type,
    timeout: int = 60,
    max_attempts: int = 3,
    config: "LLMConfig | None" = None,
    required_keys: str = "",
    line_map: dict | None = None,
) -> tuple:
    """Generic schema-aware retry: call LLM, parse, validate, retry on error.

    Returns (validated_result, retry_count) where retry_count is the number of
    retries needed (0 means succeeded on first try).
    """
    retry_prompt = prompt
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = _call_llm(retry_prompt, timeout=timeout, config=config)
            data = _extract_json(response)
            if line_map:
                data = _adjust_line_numbers(data, line_map)
            return schema_class.model_validate(data), attempt
        except Exception as e:
            last_error = e
            if attempt == max_attempts - 1:
                raise
            err = str(e).replace("\n", " ")[:500]
            retry_prompt = (
                prompt
                + "\n\nIMPORTANT CORRECTION:\n"
                + f"Your previous output was invalid: {err}\n"
                + (f"Required top-level keys: {required_keys}\n" if required_keys else "")
                + "Return ONLY a single raw JSON object. No markdown fences, no wrapper keys."
            )
    if last_error:
        raise last_error
    raise RuntimeError("Prediction failed without explicit error.")


# --------------- Public API ---------------

def predict_schedule(
    source_code: str,
    language: Language,
    timeout: int = 60,
    config: "LLMConfig | None" = None,
    bug_type_hint: "BugType | None" = None,
    cross_pass_context: str = "",
) -> tuple[SchedulePrediction, int]:
    """Ask the LLM to predict dangerous interleavings for the given source code.

    Returns (prediction, retry_count).
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    lang_str = language.value
    few_shot = _get_few_shot_block("tsan", bug_type_hint)
    prompt = INITIAL_PREDICTION.format(
        language=lang_str,
        source_code=cleaned,
        language_specific_hints=LANGUAGE_HINTS.get(lang_str, ""),
        bug_type_reference=BUG_TYPE_DEFINITIONS,
    )
    triage_hint = _format_triage_hint(bug_type_hint)
    if triage_hint:
        prompt += triage_hint
    if few_shot:
        prompt += f"\n{few_shot}\n"
    if cross_pass_context:
        prompt += f"\n{cross_pass_context}\n"
    return _predict_with_retry(
        prompt, SchedulePrediction, timeout=timeout, config=config,
        required_keys="hints, predicted_bug_type, confidence, overall_reasoning",
        line_map=line_map,
    )


def refine_schedule(
    source_code: str,
    language: Language,
    feedback_history: list[FeedbackEntry],
    timeout: int = 60,
    config: "LLMConfig | None" = None,
    bug_type_hint: "BugType | None" = None,
) -> tuple[SchedulePrediction, int]:
    """Ask the LLM to refine predictions based on previous results.

    Returns (prediction, retry_count). No retry logic here, so retry_count is always 0.
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    lang_str = language.value
    history_str = format_feedback_history(feedback_history)
    prompt = REFINEMENT_PREDICTION.format(
        language=lang_str,
        source_code=cleaned,
        feedback_history=history_str,
    )
    triage_hint = _format_triage_hint(bug_type_hint)
    if triage_hint:
        prompt += triage_hint
    response = _call_llm(prompt, timeout=timeout, config=config)
    data = _adjust_line_numbers(extract_json(response), line_map)
    return SchedulePrediction.model_validate(data), 0


def predict_controlled_schedule(
    source_code: str,
    language: Language,
    timeout: int = 60,
    config: "LLMConfig | None" = None,
    bug_type_hint: "BugType | None" = None,
    cross_pass_context: str = "",
) -> tuple[DeterministicSchedule, int]:
    """Ask the LLM to predict an exact thread execution schedule.

    Returns (schedule, retry_count).
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    lang_str = language.value
    few_shot = _get_few_shot_block("controlled", bug_type_hint)
    prompt = CONTROLLED_INITIAL_PREDICTION.format(
        language=lang_str,
        source_code=cleaned,
        language_specific_hints=LANGUAGE_HINTS.get(lang_str, ""),
        bug_type_reference=BUG_TYPE_DEFINITIONS,
    )
    triage_hint = _format_triage_hint(bug_type_hint)
    if triage_hint:
        prompt += triage_hint
    if few_shot:
        prompt += f"\n{few_shot}\n"
    if cross_pass_context:
        prompt += f"\n{cross_pass_context}\n"
    return _predict_controlled_with_retry(prompt, timeout=timeout, config=config)


def refine_controlled_schedule(
    source_code: str,
    language: Language,
    feedback_history: list[ControlledFeedbackEntry],
    timeout: int = 60,
    config: "LLMConfig | None" = None,
    bug_type_hint: "BugType | None" = None,
) -> tuple[DeterministicSchedule, int]:
    """Ask the LLM to refine a controlled schedule based on previous results.

    Returns (schedule, retry_count).
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    lang_str = language.value
    history_str = format_controlled_feedback_history(feedback_history)
    prefix_template = _build_controlled_prefix_template(cleaned, language)
    prompt = CONTROLLED_REFINEMENT_PREDICTION.format(
        language=lang_str,
        source_code=cleaned,
        feedback_history=history_str,
        execution_prefix_template=prefix_template,
    )
    triage_hint = _format_triage_hint(bug_type_hint)
    if triage_hint:
        prompt += triage_hint
    return _predict_controlled_with_retry(prompt, timeout=timeout, config=config)


def predict_unified(
    source_code: str,
    language: Language,
    timeout: int = 60,
    config: "LLMConfig | None" = None,
) -> tuple[UnifiedPrediction, int]:
    """Ask the LLM to predict both delay hints and a thread schedule in one call.

    Returns (prediction, retry_count). No retry logic here, so retry_count is always 0.
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    lang_str = language.value
    prompt = UNIFIED_INITIAL_PREDICTION.format(
        language=lang_str,
        source_code=cleaned,
        language_specific_hints=LANGUAGE_HINTS.get(lang_str, ""),
        bug_type_reference=BUG_TYPE_DEFINITIONS,
    )
    response = _call_llm(prompt, timeout=timeout, config=config)
    data = _adjust_line_numbers(extract_json(response), line_map)
    return UnifiedPrediction.model_validate(data), 0


def refine_unified(
    source_code: str,
    language: Language,
    feedback_history: list[UnifiedFeedbackEntry],
    timeout: int = 60,
    config: "LLMConfig | None" = None,
) -> tuple[UnifiedPrediction, int]:
    """Ask the LLM to refine a unified prediction based on results from both modes.

    Returns (prediction, retry_count). No retry logic here, so retry_count is always 0.
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    lang_str = language.value
    history_str = format_unified_feedback_history(feedback_history)
    prompt = UNIFIED_REFINEMENT_PREDICTION.format(
        language=lang_str,
        source_code=cleaned,
        feedback_history=history_str,
    )
    response = _call_llm(prompt, timeout=timeout, config=config)
    data = _adjust_line_numbers(extract_json(response), line_map)
    return UnifiedPrediction.model_validate(data), 0


# ─── GenMC / Weak Memory ───


def predict_weak_memory(
    source_code: str,
    language: Language,
    memory_model: str = "rc11",
    timeout: int = 60,
    config: "LLMConfig | None" = None,
) -> tuple[WeakMemoryPrediction, int]:
    """Ask the LLM to analyze source for weak memory ordering bugs.

    Returns (prediction, retry_count). No retry logic here, so retry_count is always 0.
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    prompt = GENMC_INITIAL_PREDICTION.format(
        language=language.value,
        source_code=cleaned,
        memory_model=memory_model,
        weak_memory_reference=WEAK_MEMORY_DEFINITIONS,
    )
    response = _call_llm(prompt, timeout=timeout, config=config)
    data = extract_json(response)
    # Adjust line numbers in atomic_suggestions
    if line_map and "atomic_suggestions" in data:
        for s in data["atomic_suggestions"]:
            if isinstance(s, dict) and "line_number" in s:
                ln = s["line_number"]
                if ln in line_map:
                    s["line_number"] = line_map[ln]
    return WeakMemoryPrediction.model_validate(data), 0


def refine_weak_memory(
    source_code: str,
    language: Language,
    feedback_history: list[WeakMemoryFeedbackEntry],
    memory_model: str = "rc11",
    timeout: int = 60,
    config: "LLMConfig | None" = None,
) -> tuple[WeakMemoryPrediction, int]:
    """Ask the LLM to refine weak memory analysis based on GenMC results.

    Returns (prediction, retry_count). No retry logic here, so retry_count is always 0.
    """
    cleaned, line_map = _clean_source_for_llm(source_code)
    history_str = format_genmc_feedback_history(feedback_history)
    prompt = GENMC_REFINEMENT_PREDICTION.format(
        language=language.value,
        source_code=cleaned,
        feedback_history=history_str,
        memory_model=memory_model,
    )
    response = _call_llm(prompt, timeout=timeout, config=config)
    data = extract_json(response)
    if line_map and "atomic_suggestions" in data:
        for s in data["atomic_suggestions"]:
            if isinstance(s, dict) and "line_number" in s:
                ln = s["line_number"]
                if ln in line_map:
                    s["line_number"] = line_map[ln]
    return WeakMemoryPrediction.model_validate(data), 0


def predict_probabilistic(
    source: str,
    language: str = "c",
    timeout: int = 60,
    config: "LLMConfig | None" = None,
) -> tuple[ProbabilisticPrediction, int]:
    """Ask the LLM to produce probability distributions over dangerous interleavings.

    Returns (prediction, retry_count).
    """
    prompt = PROBABILISTIC_INITIAL_PREDICTION.format(
        language=language,
        source_code=source,
        bug_type_reference=BUG_TYPE_DEFINITIONS,
    )
    return _predict_probabilistic_with_retry(prompt, timeout=timeout, config=config)


def refine_probabilistic(
    source: str,
    feedback: ProbabilisticFeedback,
    language: str = "c",
    timeout: int = 60,
    config: "LLMConfig | None" = None,
) -> tuple[ProbabilisticPrediction, int]:
    """Ask the LLM to refine its distributions based on execution feedback.

    Returns (prediction, retry_count).
    """
    feedback_text = format_probabilistic_feedback(feedback)
    prompt = PROBABILISTIC_REFINEMENT.format(
        language=language,
        source_code=source,
        feedback_text=feedback_text,
    )
    return _predict_probabilistic_with_retry(prompt, timeout=timeout, config=config)
