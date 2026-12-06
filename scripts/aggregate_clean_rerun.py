#!/usr/bin/env python3
"""Held-out M and B0 from a clean Modal rerun trace (CPU).

Reads the per-puzzle outcomes stored in the trace, stacks the 12 M strengths in
upstream combine_sweep file-name order, and runs the vendored upstream
heldout() (200 half-splits, seed 0). Optionally compares each fresh row,
puzzle by puzzle, with the authors' sweep.pkl.gz.

    python scripts/aggregate_clean_rerun.py traces/<run>.json --out results/clean_rerun/<run>_summary.json \
        [--authors-sweep path/to/sweep.pkl.gz]
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leela_repro import CONCEPT_M, LAYER, PAPER_B0, PAPER_M
from leela_repro.bootstrap import bootstrap_ci
from leela_repro.heldout import BASELINE, heldout

RECORDED_M_MEAN = 92.42519999999999
RECORDED_M_SD = 0.24530354491064474
RECORDED_B0 = 88.56


def unpack(cfg: dict) -> np.ndarray:
    raw = base64.b64decode(cfg["pv_packbits_b64"])
    return np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[: cfg["n"]].astype(bool)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--out", required=True)
    ap.add_argument("--authors-sweep", default=None)
    args = ap.parse_args()

    trace = json.loads(Path(args.trace).read_text())
    rows = {c["name"]: (c, unpack(c)) for c in trace["configs"]}
    m_names = sorted(n for n in rows if n != "baseline.pkl")
    if len(m_names) != 12 or "baseline.pkl" not in rows:
        raise SystemExit(f"expected baseline + 12 M strengths, got {sorted(rows)}")

    keys = [(CONCEPT_M, str(LAYER), float(rows[n][0]["strength"])) for n in m_names]
    keys.append(BASELINE)
    data = np.stack([rows[n][1] for n in m_names] + [rows["baseline.pkl"][1]])
    puzzle_ids = None
    if args.authors_sweep:
        authors = pd.read_pickle(args.authors_sweep)
        puzzle_ids = list(authors.columns)
    cols = puzzle_ids if puzzle_ids is not None else [str(i) for i in range(data.shape[1])]
    sweep = pd.DataFrame(
        data, index=pd.MultiIndex.from_tuples(keys, names=["concept", "layer", "strength"]), columns=cols
    )
    per, _ = heldout(sweep, n_splits=200, seed=0)
    m_row = per[(per["concept"] == CONCEPT_M) & (per["layer"] == str(LAYER))].iloc[0]
    m_mean = 100.0 * float(m_row["heldout_mean"])
    m_sd = 100.0 * float(m_row["heldout_sd"])
    m_s = float(m_row["most_selected_strength"])
    b0_pv = rows["baseline.pkl"][1]
    b0 = 100.0 * float(b0_pv.mean())
    _, b0_lo, b0_hi = bootstrap_ci(b0_pv, seed=1)
    m_sel = rows[f"{CONCEPT_M}_L{LAYER}_s{m_s}.pkl"][1]
    _, m_lo, m_hi = bootstrap_ci(m_sel, seed=1)

    per_strength = [
        {"strength": float(rows[n][0]["strength"]), "pv_pct": rows[n][0]["pv_pct"], "pv_sha256": rows[n][0]["pv_sha256"]}
        for n in m_names
    ]
    summary: dict = {
        "trace": Path(args.trace).name,
        "modal_app_id": trace["modal_app_id"],
        "computed_utc": datetime.now(timezone.utc).isoformat(),
        "protocol": "vendored upstream heldout(): 200 half-splits, seed 0, M rows in combine_sweep file-name order; bootstrap 1000 resamples over puzzles, seed 1",
        "B0_pct": b0,
        "B0_bootstrap_95ci_pct": [100.0 * b0_lo, 100.0 * b0_hi],
        "M_heldout_mean_pct": m_mean,
        "M_heldout_sd_pct": m_sd,
        "M_most_selected_strength": m_s,
        "M_full_at_most_selected_pct": 100.0 * float(m_sel.mean()),
        "M_full_bootstrap_95ci_pct": [100.0 * m_lo, 100.0 * m_hi],
        "per_strength": per_strength,
        "compare_recorded": {
            "M_heldout_mean_pct_recorded": RECORDED_M_MEAN,
            "M_heldout_mean_diff_pp": m_mean - RECORDED_M_MEAN,
            "M_heldout_sd_pct_recorded": RECORDED_M_SD,
            "M_heldout_sd_diff_pp": m_sd - RECORDED_M_SD,
            "B0_pct_recorded": RECORDED_B0,
            "B0_diff_pp": b0 - RECORDED_B0,
            "paper_M": PAPER_M,
            "paper_B0": PAPER_B0,
        },
    }
    if args.authors_sweep:
        authors = pd.read_pickle(args.authors_sweep)
        cmp = []
        for key, name in zip(keys, [*m_names, "baseline.pkl"]):
            ref = authors.loc[key].to_numpy().astype(bool)
            fresh = rows[name][1]
            cmp.append(
                {
                    "row": name,
                    "n": int(fresh.size),
                    "n_disagree_vs_authors_sweep": int((ref != fresh).sum()),
                    "authors_pct": 100.0 * float(ref.mean()),
                    "fresh_pct": 100.0 * float(fresh.mean()),
                }
            )
        summary["vs_authors_sweep"] = {
            "file": "steering/sweep.pkl.gz from Figshare steering.tar.gz (same sha256 as the run input)",
            "rows": cmp,
            "total_disagreements": int(sum(c["n_disagree_vs_authors_sweep"] for c in cmp)),
        }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("B0_pct", "M_heldout_mean_pct", "M_heldout_sd_pct", "M_most_selected_strength")}, indent=2))
    if "vs_authors_sweep" in summary:
        print("total disagreements vs authors' sweep:", summary["vs_authors_sweep"]["total_disagreements"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
