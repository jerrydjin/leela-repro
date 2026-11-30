#!/usr/bin/env python3
"""Fixed alpha=-0.5 forgotten-set recovery (upstream paper_numbers cell 12)."""

from __future__ import annotations

import json
import os
import pickle
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
UPSTREAM_SRC = REPO / "upstream" / "src"
sys.path.insert(0, str(UPSTREAM_SRC))
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

MODEL = REPO / "lc0-original.onnx"
VECTORS = REPO / "results" / "steering" / "gradient_vectors.pkl"
NORMS = REPO / "results" / "steering" / "layer_mean_norms.pkl"
FORGOTTEN = REPO / "forgotten_puzzles_without_corruptions.pkl"
GENERAL = REPO / "data" / "puzzles.csv"
HISTORIES = REPO / "data" / "puzzle_histories.csv"


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--max-puzzles", type=int, default=0, help="CPU smoke: cap held-out forgotten set")
    ap.add_argument("--allow-cpu", action="store_true", help="Run on CPU (slow)")
    cli = ap.parse_args()
    missing = [p for p in (MODEL, VECTORS, NORMS, FORGOTTEN, GENERAL, HISTORIES) if not p.is_file()]
    if missing:
        print(json.dumps({"error": "missing_inputs", "paths": [str(m) for m in missing]}))
        return 2

    import torch
    from leela_interp import Lc0sight
    from leela_logit_lens.tools import concept_steering as steering
    from leela_logit_lens.tools.utils import set_device

    device = set_device()
    if device == "cpu" and not cli.allow_cpu:
        print(json.dumps({"error": "no_gpu", "message": "Pass --allow-cpu for slow CPU smoke"}))
        return 3

    forgotten = pd.read_pickle(FORGOTTEN)
    general = pd.read_csv(GENERAL)
    pgn_by_id = pd.read_csv(HISTORIES).set_index("PuzzleId")
    heldout_set = forgotten[~forgotten["PuzzleId"].isin(general["PuzzleId"])].merge(
        pgn_by_id.reset_index(), on="PuzzleId", how="left"
    )
    if cli.max_puzzles > 0:
        heldout_set = heldout_set.iloc[: cli.max_puzzles].copy()

    vectors = pickle.load(open(VECTORS, "rb"))
    norms = pickle.load(open(NORMS, "rb"))
    model = Lc0sight(str(MODEL), device=device)
    vector = vectors[("threats_opponent_ph", "13")]
    alpha_neg = -0.5 * norms["13"]
    unsteered = steering.evaluate_steered(model, heldout_set, vector, 13, 0.0)["pv"]
    steered = steering.evaluate_steered(model, heldout_set, vector, 13, alpha_neg)["pv"]
    if len(heldout_set) == 0:
        recovery = float("nan")
    else:
        recovery = 100 * steered[~unsteered].mean()
    out = {
        "n_heldout_forgotten": len(heldout_set),
        "n_shared_removed": len(forgotten) - len(heldout_set),
        "recovery_pct": float(recovery),
        "paper_recovery_pct": 71.7,
        "device": str(device),
        "max_puzzles": cli.max_puzzles or None,
    }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())