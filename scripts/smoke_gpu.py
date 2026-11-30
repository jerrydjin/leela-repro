#!/usr/bin/env python3
"""Minimal GPU smoke test: load ONNX and score a few puzzles."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "upstream" / "src"))
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-path", type=Path, default=REPO / "lc0-original.onnx")
    parser.add_argument("--puzzles-csv", type=Path, default=REPO / "data/puzzles.csv")
    parser.add_argument("--n-puzzles", type=int, default=16)
    args = parser.parse_args()

    if not args.model_path.is_file():
        print(json.dumps({"status": "blocked", "reason": f"Missing model {args.model_path}"}))
        return 2
    if not args.puzzles_csv.is_file():
        print(json.dumps({"status": "blocked", "reason": f"Missing puzzles {args.puzzles_csv}"}))
        return 2

    import pandas as pd
    import torch
    from leela_interp import LeelaBoard, Lc0sight
    from leela_logit_lens.tools.utils import set_device

    device = set_device(None)
    model = Lc0sight(str(args.model_path), device=device)
    df = pd.read_csv(args.puzzles_csv).head(args.n_puzzles)
    ok = 0
    for row in df.itertuples():
        board = LeelaBoard.from_pgn(row.PGN)
        board.push_uci(row.Moves.split()[0])
        with torch.no_grad():
            policy, _, _ = model.batch_play([board], return_probs=True)
        if policy is not None:
            ok += 1
    out = {
        "status": "ok" if ok == len(df) else "partial",
        "device": device,
        "puzzles_scored": ok,
        "n_requested": len(df),
    }
    print(json.dumps(out, indent=2))
    return 0 if ok == len(df) else 1


if __name__ == "__main__":
    raise SystemExit(main())