"""ConcurrencyAgent Web UI — interactive frontend for LLM-guided concurrency bug detection."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

PROJECT_DIR = Path(__file__).parent
RESULTS_DIR = PROJECT_DIR / "results" / "overnight"

app = FastAPI(title="ConcurrencyAgent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def list_benchmarks(suite_dir: Path) -> list[dict]:
    """List .c/.cpp files in a benchmark directory."""
    suite_dir = suite_dir.resolve()
    if not suite_dir.exists():
        return []
    files = sorted(
        f for f in suite_dir.iterdir()
        if f.suffix in (".c", ".cpp") and not f.name.startswith(".")
    )
    project_resolved = PROJECT_DIR.resolve()
    return [{"name": f.name, "path": str(f.relative_to(project_resolved)).replace("\\", "/")} for f in files]


def get_precomputed_results() -> dict:
    """Load the overnight evaluation results."""
    results_file = RESULTS_DIR / "final_results.json"
    if results_file.exists():
        return json.loads(results_file.read_text(encoding="utf-8"))
    return {}


def strip_ansi(text: str) -> str:
    """Remove ANSI escape codes from text."""
    return re.sub(r"\033\[[0-9;]*m", "", text)


def classify_log_line(raw: str) -> dict:
    """Parse a log line into a typed message for the frontend.

    Returns a dict with 'type' and extra fields depending on content.
    Log format: [LEVEL] message
    Structured format: [JSON:tag] {json}
    """
    text = strip_ansi(raw).strip()
    if not text:
        return {"type": "log", "data": text}

    # Structured JSON log line: [JSON:tag] {json data}
    json_match = re.match(r"^\[JSON:(\w+)\]\s*(\{.*\})\s*$", text)
    if json_match:
        tag = json_match.group(1)
        try:
            payload = json.loads(json_match.group(2))
            return {"type": tag, "data": text, **payload}
        except json.JSONDecodeError:
            pass  # fall through to normal parsing

    # Extract level
    level_match = re.match(r"^\[(\w+)\]\s*(.*)", text)
    level = level_match.group(1) if level_match else ""
    body = level_match.group(2) if level_match else text

    # Round start: "[unified] Round 1/3"
    m = re.match(r"\[(\w+)\]\s*Round\s+(\d+)/(\d+)", body)
    if m:
        return {"type": "round", "data": body, "strategy": m.group(1),
                "round": int(m.group(2)), "total": int(m.group(3))}

    # Prediction summary: "Prediction: 3 hints, 5 steps, type=deadlock, confidence=95%"
    m = re.match(r"Prediction:\s*(\d+)\s*hints?,\s*(\d+)\s*steps?,\s*type=(\w+),\s*confidence=(\d+)%", body)
    if m:
        return {"type": "prediction", "data": body, "hints": int(m.group(1)),
                "steps": int(m.group(2)), "bug_type": m.group(3), "confidence": int(m.group(4))}

    # TSan-only prediction: "Prediction: N hints, type=..., confidence=..."
    m = re.match(r"Prediction:\s*(\d+)\s*hints?,\s*type=(\w+),\s*confidence=(\d+)%", body)
    if m:
        return {"type": "prediction", "data": body, "hints": int(m.group(1)),
                "steps": 0, "bug_type": m.group(2), "confidence": int(m.group(3))}

    # Schedule summary (controlled): "Schedule: N steps, type=..."
    m = re.match(r"Schedule:\s*(\d+)\s*steps?,\s*type=(\w+),\s*confidence=(\d+)%", body)
    if m:
        return {"type": "prediction", "data": body, "hints": 0,
                "steps": int(m.group(1)), "bug_type": m.group(2), "confidence": int(m.group(3))}

    # Hint line: "  [TSan] delay at line 8 in thread1: reasoning..."
    # Also matches: "  - delay at line 8 in thread1: reasoning..."
    m = re.match(r"\s*(?:\[TSan\]|-)\s*(\w+)\s+at\s+line\s+(\d+)\s+in\s+(\S+?):\s*(.*)", body)
    if m:
        return {"type": "hint", "data": body, "action": m.group(1),
                "line": int(m.group(2)), "thread": m.group(3), "reasoning": m.group(4)}

    # Schedule step: "  [Ctrl] T1 (lock): reasoning..."
    m = re.match(r"\s*(?:\[Ctrl\]|-)\s*T(\d+)\s*\((\w+)\):\s*(.*)", body)
    if m:
        return {"type": "step", "data": body, "thread_id": int(m.group(1)),
                "operation": m.group(2), "reasoning": m.group(3)}

    # Bug found: "BUG FOUND! TSan=YES, Ctrl=no" or "BUG FOUND! Type: ..."
    if "BUG FOUND" in body:
        return {"type": "bug_found", "data": body, "level": "OK"}

    # No bug: "No bug detected..."
    if "No bug detected" in body or "No bugs" in body:
        return {"type": "no_bug", "data": body}

    # Pipeline complete
    if "complete:" in body.lower() or "pipeline complete" in body.lower():
        return {"type": "complete", "data": body}

    # LLM request
    if "requesting" in body.lower() and "llm" in body.lower():
        return {"type": "llm_request", "data": body}
    if "requesting" in body.lower() and ("prediction" in body.lower() or "schedule" in body.lower()):
        return {"type": "llm_request", "data": body}

    # Pass header
    if body.startswith("Pass:") or body.startswith("==="):
        return {"type": "header", "data": body}

    # Default
    return {"type": "log", "data": body, "level": level}


# ── WebSocket runner helper ──────────────────────────────────────────────────

async def run_subprocess_ws(ws: WebSocket, cmd: list[str], cwd: str):
    """Run a subprocess, streaming classified log lines via WebSocket."""
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=cwd,
    )

    async def stream_stderr():
        while True:
            line = await proc.stderr.readline()
            if not line:
                break
            text = line.decode("utf-8", errors="replace").rstrip()
            if text:
                await ws.send_json(classify_log_line(text))

    stderr_task = asyncio.create_task(stream_stderr())
    stdout_data = await proc.stdout.read()
    await stderr_task
    await proc.wait()
    return stdout_data.decode("utf-8", errors="replace").strip(), proc.returncode


# ── API Routes ───────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    dist = PROJECT_DIR / "frontend-dist"
    index_html = dist / "index.html"
    if not index_html.exists():
        return HTMLResponse(
            "<h1>Frontend not built</h1>"
            "<p>Run <code>cd frontend && npm run build</code> to build the React frontend.</p>",
            status_code=503,
        )
    return index_html.read_text(encoding="utf-8")


@app.get("/api/suites")
async def get_suites():
    suites = {
        "SCTBench Easy": list_benchmarks(PROJECT_DIR / "sctbench" / "eval"),
        "SCTBench Hard": list_benchmarks(PROJECT_DIR / "sctbench" / "eval-hard"),
        "Dining Philosophers": list_benchmarks(PROJECT_DIR / "sctbench" / "dining-phil"),
        "Inspect": list_benchmarks(PROJECT_DIR / "sctbench" / "inspect"),
        "ConVul CVEs": list_benchmarks(PROJECT_DIR / "convul" / "eval"),
        "Ordering (Hand-crafted)": list_benchmarks(PROJECT_DIR / "litmus" / "ordering-bench"),
        "Ordering (External)": list_benchmarks(PROJECT_DIR / "litmus" / "ordering-external"),
        "Litmus (Repair)": list_benchmarks(PROJECT_DIR / "litmus" / "eval"),
        "Validation": list_benchmarks(PROJECT_DIR / "validation"),
    }
    return JSONResponse(suites)


@app.get("/api/source")
async def get_source(path: str):
    file_path = (PROJECT_DIR / path).resolve()
    if not file_path.exists() or not file_path.is_file():
        return JSONResponse({"error": "File not found"}, status_code=404)
    return JSONResponse({"source": file_path.read_text(encoding="utf-8"), "name": file_path.name})


@app.get("/api/results")
async def get_results():
    return JSONResponse(get_precomputed_results())


@app.get("/api/config")
async def get_config():
    from interleavesynth.config import load_config
    config = load_config()
    return JSONResponse({"backend": config.llm.backend, "model": config.llm.model})


@app.get("/api/ground-truth")
async def get_ground_truth(path: str):
    """Return known bug types and explanation for a benchmark file."""
    from interleavesynth.ground_truth import load_ground_truth_with_explanation
    file_path = (PROJECT_DIR / path).resolve()
    if not file_path.exists():
        return JSONResponse({"known_bug_types": [], "explanation": ""})
    info = load_ground_truth_with_explanation(file_path)
    return JSONResponse({
        "known_bug_types": [b.value for b in info.bug_types],
        "explanation": info.explanation,
    })


@app.post("/api/upload-code")
async def upload_code(body: dict):
    """Save pasted/uploaded code to a temp file for scanning."""
    code = body.get("code", "")
    filename = body.get("filename", "uploaded.c")

    if not code.strip():
        return JSONResponse({"error": "No code provided"}, status_code=400)

    upload_dir = PROJECT_DIR / "uploads"
    upload_dir.mkdir(exist_ok=True)

    safe_name = "".join(c for c in filename if c.isalnum() or c in "._-")
    if not safe_name:
        safe_name = "uploaded.c"

    file_path = upload_dir / safe_name
    file_path.write_text(code, encoding="utf-8")

    return JSONResponse({
        "path": str(file_path.relative_to(PROJECT_DIR)),
        "name": safe_name,
    })


@app.get("/api/prompt")
async def get_prompt(path: str, mode: str = "unified"):
    """Build and return the actual LLM prompt for a given file and mode."""
    file_path = (PROJECT_DIR / path).resolve()
    if not file_path.exists() or not file_path.is_file():
        return JSONResponse({"error": "File not found"}, status_code=404)

    source = file_path.read_text(encoding="utf-8")

    from interleavesynth.llm import _clean_source_for_llm
    from interleavesynth.prompts import (
        INITIAL_PREDICTION,
        CONTROLLED_INITIAL_PREDICTION,
        UNIFIED_INITIAL_PREDICTION,
        GENMC_INITIAL_PREDICTION,
        ORDERING_PREDICTION,
        ORDERING_REPAIR,
        PROBABILISTIC_INITIAL_PREDICTION,
        BUG_TYPE_DEFINITIONS,
        LANGUAGE_HINTS,
    )

    cleaned, line_map = _clean_source_for_llm(source)
    lang = "cpp" if file_path.suffix in (".cpp", ".hpp", ".cc", ".cxx") else "c"

    templates = {
        "tsan": ("TSan (Delay Injection)", INITIAL_PREDICTION, {
            "language": lang, "source_code": cleaned,
            "language_specific_hints": LANGUAGE_HINTS.get(lang, ""),
        }),
        "controlled": ("Controlled Scheduler", CONTROLLED_INITIAL_PREDICTION, {
            "language": lang, "source_code": cleaned,
            "language_specific_hints": LANGUAGE_HINTS.get(lang, ""),
        }),
        "unified": ("Unified (TSan + Controlled)", UNIFIED_INITIAL_PREDICTION, {
            "language": lang, "source_code": cleaned,
            "language_specific_hints": LANGUAGE_HINTS.get(lang, ""),
        }),
        "genmc": ("GenMC (Weak Memory)", GENMC_INITIAL_PREDICTION, {
            "language": lang, "source_code": cleaned,
            "memory_model": "rc11",
        }),
        "nidhugg": ("Nidhugg (Weak Memory)", GENMC_INITIAL_PREDICTION, {
            "language": lang, "source_code": cleaned,
            "memory_model": "tso",
        }),
        "probabilistic": ("Probabilistic (Distribution Sampling)", PROBABILISTIC_INITIAL_PREDICTION, {
            "language": lang, "source_code": cleaned,
            "bug_type_reference": BUG_TYPE_DEFINITIONS,
        }),
        "ordering": ("Ordering Prediction", ORDERING_PREDICTION, {
            "source_code": cleaned,
        }),
        "repair": ("Repair", ORDERING_REPAIR, {
            "source_code": cleaned,
            "bug_report": "(GenMC error output would appear here)",
        }),
    }

    if mode not in templates:
        mode = "unified"

    label, template, kwargs = templates[mode]
    prompt = template.format(**kwargs)

    return JSONResponse({
        "mode": mode,
        "label": label,
        "prompt": prompt,
        "cleaned_source": cleaned,
        "was_preprocessed": bool(line_map),
        "char_count": len(prompt),
        "line_count": prompt.count("\n") + 1,
    })


@app.websocket("/ws/run")
async def ws_run(ws: WebSocket):
    await ws.accept()
    try:
        msg = await ws.receive_json()
        path = msg.get("path", "")
        mode = msg.get("mode", "unified")
        rounds = msg.get("rounds", 3)
        baselines = msg.get("baselines", False)
        skip_llm = msg.get("skip_llm", False)
        memory_model = msg.get("memory_model", "")

        file_path = PROJECT_DIR / path
        if not file_path.exists():
            await ws.send_json({"type": "error", "data": f"File not found: {path}"})
            await ws.close()
            return

        # Use --pass for modes not in --mode choices, --mode for everything else
        if mode in ("nidhugg", "probabilistic"):
            cmd = [
                sys.executable, "-m", "interleavesynth", "run",
                str(file_path), "--pass", mode, "--rounds", str(rounds), "--json",
            ]
        else:
            cmd = [
                sys.executable, "-m", "interleavesynth", "run",
                str(file_path), "--mode", mode, "--rounds", str(rounds), "--json",
            ]
        if baselines:
            cmd.append("--baselines")
        if skip_llm:
            cmd.append("--skip-llm")
            if "--baselines" not in cmd:
                cmd.append("--baselines")
        if memory_model:
            cmd.extend(["--memory-model", memory_model])
        await ws.send_json({"type": "status", "data": f"Running: {' '.join(cmd[-6:])}"})

        stdout_text, returncode = await run_subprocess_ws(ws, cmd, str(PROJECT_DIR))

        if returncode == 0 and stdout_text:
            try:
                result = json.loads(stdout_text)
                await ws.send_json({"type": "result", "data": result})
            except json.JSONDecodeError:
                await ws.send_json({"type": "output", "data": stdout_text})
        else:
            await ws.send_json({"type": "output", "data": stdout_text or "(no output)"})

        await ws.send_json({"type": "done"})
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "data": str(e)})
        except Exception:
            pass


@app.websocket("/ws/repair")
async def ws_repair(ws: WebSocket):
    await ws.accept()
    try:
        msg = await ws.receive_json()
        path = msg.get("path", "")
        rounds = msg.get("rounds", 3)
        memory_model = msg.get("memory_model", "")

        file_path = PROJECT_DIR / path
        if not file_path.exists():
            await ws.send_json({"type": "error", "data": f"File not found: {path}"})
            await ws.close()
            return

        cmd = [
            sys.executable, "-m", "interleavesynth", "ordering", "repair",
            str(file_path), "--rounds", str(rounds),
        ]
        if memory_model:
            cmd.extend(["--memory-model", memory_model])
        await ws.send_json({"type": "status", "data": f"Running repair on {file_path.name}..."})

        stdout_text, _ = await run_subprocess_ws(ws, cmd, str(PROJECT_DIR))
        await ws.send_json({"type": "output", "data": stdout_text or "(see logs above)"})
        await ws.send_json({"type": "done"})
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "data": str(e)})
        except Exception:
            pass


@app.websocket("/ws/ordering")
async def ws_ordering(ws: WebSocket):
    await ws.accept()
    try:
        msg = await ws.receive_json()
        path = msg.get("path", "")
        mode = msg.get("mode", "all")
        rounds = msg.get("rounds", 1)
        memory_model = msg.get("memory_model", "")

        file_path = PROJECT_DIR / path
        if not file_path.exists():
            await ws.send_json({"type": "error", "data": f"File not found: {path}"})
            await ws.close()
            return

        cmd = [
            sys.executable, "-m", "interleavesynth", "ordering", "evaluate",
            str(file_path), "--mode", mode, "--rounds", str(rounds),
        ]
        if memory_model:
            cmd.extend(["--memory-model", memory_model])
        await ws.send_json({"type": "status", "data": f"Running ordering analysis on {file_path.name}..."})

        stdout_text, _ = await run_subprocess_ws(ws, cmd, str(PROJECT_DIR))
        await ws.send_json({"type": "output", "data": stdout_text or "(see logs above)"})
        await ws.send_json({"type": "done"})
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "data": str(e)})
        except Exception:
            pass


# Serve React frontend static assets — must come AFTER all API routes
_frontend_dist = PROJECT_DIR / "frontend-dist"
if _frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=str(_frontend_dist / "assets")), name="frontend-assets")


if __name__ == "__main__":
    import uvicorn
    port = 5173
    print(f"Starting ConcurrencyAgent UI at http://127.0.0.1:{port}")
    uvicorn.run("webui:app", host="127.0.0.1", port=port, reload=False)
