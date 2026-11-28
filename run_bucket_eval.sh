#!/bin/bash
# Curated per-bucket evaluation runner.
#
# Uses benchmark-specific pass selection so that weak-memory litmus tests are not
# forced through schedule-search passes and thread-synchronization benchmarks are
# not forced through memory-model checking.
#
# Usage:
#   bash run_bucket_eval.sh
#   bash run_bucket_eval.sh a b --skip-baselines
#   bash run_bucket_eval.sh c --limit 3 --dry-run

set -e
cd "$(dirname "$0")"

python benchmark-validation/scripts/run_curated_bucket_eval.py "$@"
