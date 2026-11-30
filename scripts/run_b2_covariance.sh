#!/usr/bin/env bash
# B2 arm: 50 covariance random directions at layer 13 (5 vector seeds × 10 dirs each = 50).
# Requires GPU + cached concept_deltas_raw.pkl + CCRL sample for covariance estimation.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export CUBLAS_WORKSPACE_CONFIG=:4096:8
echo "B2 runner: estimate layer-13 residual covariance from CCRL sample, then call upstream evaluate_steered."
echo "Implementation hook: leela_repro.covariance_vectors.sample_covariance_unit_vectors"
echo "Wire into a future scripts/run_b2_layer13.py once activations are cached on GPU."
echo "Repo: $ROOT"
exit 0