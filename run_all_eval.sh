#!/bin/bash
# Full evaluation for InterleaveSynth — Haiku 4.5 + Extended Thinking
# Runs all benchmarks with LLM-guided + baselines for fair comparison
#
# Each `evaluate` call runs BOTH:
#   - LLM-guided strategies (tsan, controlled, probabilistic)
#   - Baselines (stress, random_delay, random_controlled)
# unless --skip-llm or --skip-baselines is passed.
#
# Usage: bash run_all_eval.sh 2>&1 | tee results/fresh_haiku/run.log

set -e
cd "$(dirname "$0")"

OUT="results/fresh_haiku"
PASSES="tsan,controlled,probabilistic"
ROUNDS=3
RUNS=5

mkdir -p "$OUT"

echo "=========================================="
echo "InterleaveSynth Full Evaluation"
echo "Model: claude-haiku-4-5-20251001"
echo "Thinking budget: 10000 tokens"
echo "Max output: 16000 tokens"
echo "Passes: $PASSES"
echo "Rounds: $ROUNDS | Runs per round: $RUNS"
echo "Started: $(date)"
echo "=========================================="

# Save config snapshot for reproducibility
python -c "
from interleavesynth.config import load_config; import json
c = load_config()
json.dump({
    'model': c.llm.model,
    'thinking_budget': c.llm.thinking_budget,
    'max_output_tokens': c.llm.max_output_tokens,
    'temperature': c.llm.temperature,
    'pipeline_passes': c.pipeline.passes,
    'max_rounds': c.pipeline.max_rounds,
    'baselines': c.baselines.model_dump(),
}, open('$OUT/config.json', 'w'), indent=2)
print('Config saved to $OUT/config.json')
"

# ─── PHASE 1: Bug Detection (47 benchmarks) ───
# Runs LLM-guided (tsan + controlled + probabilistic) AND baselines for each

echo ""
echo "=== PHASE 1: Bug Detection (LLM + Baselines, passes: $PASSES) ==="
PHASE1_START=$(date +%s)

echo "--- 1a. SCTBench Easy (14 benchmarks) ---"
python -m interleavesynth evaluate sctbench/eval/ --all \
    --passes "$PASSES" --rounds $ROUNDS --num-runs $RUNS \
    -o "$OUT/sctbench-easy" 2>&1 || echo "[WARN] SCTBench easy had errors"

echo ""
echo "--- 1b. SCTBench Hard (9 benchmarks) ---"
python -m interleavesynth evaluate sctbench/eval-hard/ --all \
    --passes "$PASSES" --rounds $ROUNDS --num-runs $RUNS \
    -o "$OUT/sctbench-hard" 2>&1 || echo "[WARN] SCTBench hard had errors"

echo ""
echo "--- 1c. Dining Philosophers (6 benchmarks) ---"
python -m interleavesynth evaluate sctbench/dining-phil/ --all \
    --passes "$PASSES" --rounds $ROUNDS --num-runs $RUNS \
    -o "$OUT/dining-phil" 2>&1 || echo "[WARN] Dining phil had errors"

echo ""
echo "--- 1d. Inspect Benchmarks (8 files) ---"
python -m interleavesynth evaluate sctbench/inspect/ --all \
    --passes "$PASSES" --rounds $ROUNDS --num-runs $RUNS \
    -o "$OUT/inspect" 2>&1 || echo "[WARN] Inspect had errors"

echo ""
echo "--- 1e. ConVul CVEs (10 benchmarks) ---"
python -m interleavesynth evaluate convul/eval/ --all \
    --passes "$PASSES" --rounds $ROUNDS --num-runs $RUNS \
    -o "$OUT/convul" 2>&1 || echo "[WARN] ConVul had errors"

PHASE1_END=$(date +%s)
echo ""
echo "[TIMING] Phase 1 (Detection): $((PHASE1_END - PHASE1_START))s"

# ─── PHASE 2: Validation Suite (9 benchmarks) ───
# Same 3 passes + baselines

echo ""
echo "=== PHASE 2: Validation Suite (LLM + Baselines, passes: $PASSES) ==="
PHASE2_START=$(date +%s)

python -m interleavesynth evaluate validation/ --all \
    --passes "$PASSES" --rounds $ROUNDS --num-runs $RUNS \
    -o "$OUT/validation" 2>&1 || echo "[WARN] Validation had errors"

PHASE2_END=$(date +%s)
echo "[TIMING] Phase 2 (Validation): $((PHASE2_END - PHASE2_START))s"

# ─── PHASE 3: Memory Ordering Analysis (15 benchmarks) ───
# Ground truth (GenMC exhaustive) → LLM oneshot + feedback + random → compare

echo ""
echo "=== PHASE 3: Memory Ordering Analysis ==="
PHASE3_START=$(date +%s)

echo "--- 3a. Hand-crafted ordering benchmarks (10 files) ---"
python -m interleavesynth ordering ground-truth litmus/ordering-bench/ \
    -o "$OUT/ordering-bench" 2>&1
python -m interleavesynth ordering evaluate litmus/ordering-bench/ \
    --mode all --rounds 3 -o "$OUT/ordering-bench" 2>&1
python -m interleavesynth ordering compare litmus/ordering-bench/ \
    -o "$OUT/ordering-bench" 2>&1

echo ""
echo "--- 3b. External ordering benchmarks (5 files) ---"
python -m interleavesynth ordering ground-truth litmus/ordering-external/ \
    -o "$OUT/ordering-external" 2>&1
python -m interleavesynth ordering evaluate litmus/ordering-external/ \
    --mode all --rounds 3 -o "$OUT/ordering-external" 2>&1
python -m interleavesynth ordering compare litmus/ordering-external/ \
    -o "$OUT/ordering-external" 2>&1

PHASE3_END=$(date +%s)
echo "[TIMING] Phase 3 (Ordering): $((PHASE3_END - PHASE3_START))s"

# ─── PHASE 4: GenMC + Nidhugg Detection ───
# LLM-guided + baselines for weak memory model checking

echo ""
echo "=== PHASE 4: GenMC + Nidhugg (Weak Memory Detection) ==="
PHASE4_START=$(date +%s)

mkdir -p "$OUT/genmc" "$OUT/nidhugg"

echo "--- 4a. GenMC on litmus tests (7 files) — LLM + baselines ---"
for f in litmus/eval/*.c; do
    name=$(basename "$f" .c)
    echo "  GenMC: $name"
    python -m interleavesynth run "$f" --pass genmc --baselines --json \
        > "$OUT/genmc/${name}.json" 2>&1 || echo "[WARN] GenMC $name failed"
done

echo ""
echo "--- 4b. Nidhugg — LLM-guided vs blind baseline ---"
for f in litmus/eval/*.c litmus/ordering-bench/*.c; do
    name=$(basename "$f" .c)
    echo "  Nidhugg LLM: $name"
    python -m interleavesynth run "$f" --pass nidhugg --baselines --json \
        > "$OUT/nidhugg/${name}_llm.json" 2>&1 || echo "[WARN] Nidhugg LLM $name failed"
    echo "  Nidhugg blind: $name"
    python -m interleavesynth run "$f" --pass nidhugg --skip-llm --baselines --json \
        > "$OUT/nidhugg/${name}_blind.json" 2>&1 || echo "[WARN] Nidhugg blind $name failed"
done

PHASE4_END=$(date +%s)
echo "[TIMING] Phase 4 (GenMC+Nidhugg): $((PHASE4_END - PHASE4_START))s"

# ─── PHASE 5: Autonomous Repair ───

echo ""
echo "=== PHASE 5: Autonomous Repair ==="
PHASE5_START=$(date +%s)

echo "--- 5a. Repair litmus tests (7 files) ---"
python -m interleavesynth ordering repair litmus/eval/ --rounds 3 \
    -o "$OUT/repair-litmus" 2>&1 || echo "[WARN] Repair litmus had errors"

echo ""
echo "--- 5b. Repair external benchmarks (5 files) ---"
python -m interleavesynth ordering repair litmus/ordering-external/ --rounds 3 \
    -o "$OUT/repair-external" 2>&1 || echo "[WARN] Repair external had errors"

PHASE5_END=$(date +%s)
echo "[TIMING] Phase 5 (Repair): $((PHASE5_END - PHASE5_START))s"

# ─── Summary ───

echo ""
echo "=========================================="
echo "Full evaluation complete: $(date)"
echo "=========================================="
echo "Phase 1 (Detection 47):  $((PHASE1_END - PHASE1_START))s"
echo "Phase 2 (Validation 9):  $((PHASE2_END - PHASE2_START))s"
echo "Phase 3 (Ordering 15):   $((PHASE3_END - PHASE3_START))s"
echo "Phase 4 (GenMC+Nidhugg): $((PHASE4_END - PHASE4_START))s"
echo "Phase 5 (Repair 12):     $((PHASE5_END - PHASE5_START))s"
echo "TOTAL:                   $((PHASE5_END - PHASE1_START))s"
echo ""
echo "Results saved to $OUT/"
echo "=========================================="
