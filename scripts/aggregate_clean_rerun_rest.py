#!/usr/bin/env python3
"""B1, B2, forgotten and the pre-registered verdicts from the clean Modal reruns (CPU).

Inputs are the two committed clean-rerun traces: the B0/M trace and the
B1/B2/forgotten trace. B1 uses the vendored upstream heldout() (200
half-splits, seed 0, rows in combine_sweep file-name order); B2 is the full-set
rate per covariance direction at fixed alpha; forgotten recovery is the steered
solve rate on puzzles the unsteered model fails. Optionally compares every B1
row, puzzle by puzzle, with the authors' sweep.pkl.gz.

    python scripts/aggregate_clean_rerun_rest.py traces/<m_b0>.json traces/<rest>.json \
        --out results/clean_rerun/<rest>_summary.json [--authors-sweep path/to/sweep.pkl.gz]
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

from leela_repro import CONCEPT_M, LAYER
from leela_repro.bootstrap import bootstrap_ci, ci_across_vectors
from leela_repro.heldout import BASELINE, heldout

RECORDED = {"B1_mean_pct": 88.96511999999998, "B1_trace_09_02": 88.96487, "B2_mean_pct": 88.4552, "forgotten_recovery_pct": 71.68121000581733}


def unpack(c: dict) -> np.ndarray:
    raw = base64.b64decode(c["pv_packbits_b64"])
    return np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[: c["n"]].astype(bool)


def overlap(a: list[float], b: list[float]) -> bool:
    return not (a[1] < b[0] or a[0] > b[1])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("m_b0_trace")
    ap.add_argument("rest_trace")
    ap.add_argument("--out", required=True)
    ap.add_argument("--authors-sweep", default=None)
    args = ap.parse_args()
    mb = json.loads(Path(args.m_b0_trace).read_text())
    rest = json.loads(Path(args.rest_trace).read_text())

    rows: dict[str, tuple[tuple, np.ndarray]] = {}
    for c in mb["configs"]:
        key = BASELINE if c["name"] == "baseline.pkl" else (CONCEPT_M, str(LAYER), float(c["strength"]))
        rows[c["name"]] = (key, unpack(c))
    b1_cfgs = [c for c in rest["configs"] if c["arm"] == "B1"]
    b2_cfgs = [c for c in rest["configs"] if c["arm"] == "B2"]
    for c in b1_cfgs:
        rows[c["name"]] = ((c["concept"], str(LAYER), float(c["strength"])), unpack(c))
    names = sorted(n for n in rows if n != "baseline.pkl") + ["baseline.pkl"]
    sweep = pd.DataFrame(
        np.stack([rows[n][1] for n in names]),
        index=pd.MultiIndex.from_tuples([rows[n][0] for n in names], names=["concept", "layer", "strength"]),
    )
    per, _ = heldout(sweep, n_splits=200, seed=0)
    m_row = per[per["concept"] == CONCEPT_M].iloc[0]
    m_mean = 100.0 * float(m_row["heldout_mean"])
    m_sel = rows[f"{CONCEPT_M}_L{LAYER}_s{float(m_row['most_selected_strength'])}.pkl"][1]
    _, m_lo, m_hi = bootstrap_ci(m_sel, seed=1)
    m_ci = [100.0 * m_lo, 100.0 * m_hi]

    b1 = per[per["concept"].str.startswith("random_v")]
    b1_vals = b1["heldout_mean"].astype(float).to_numpy() * 100.0
    b1_mean, b1_lo, b1_hi = ci_across_vectors(b1_vals)
    b1_per_vector = dict(zip(b1["concept"], b1_vals.tolist()))

    b2_vals = np.array([c["pv_pct"] for c in sorted(b2_cfgs, key=lambda c: int(c["concept"][5:]))])
    b2_mean, b2_lo, b2_hi = ci_across_vectors(b2_vals)

    fg = rest["forgotten"]
    un = unpack(fg["unsteered"])
    st = unpack(fg["steered_s-0.5"])
    mask = ~un
    rec, rec_lo, rec_hi = bootstrap_ci(st[mask], seed=1)
    rec, rec_lo, rec_hi = 100.0 * rec, 100.0 * rec_lo, 100.0 * rec_hi

    b1_ci, b2_ci = [b1_lo, b1_hi], [b2_lo, b2_hi]
    best, best_ci = (b1_mean, b1_ci) if b1_mean >= b2_mean else (b2_mean, b2_ci)
    falsified = (m_mean - best) <= 1.0 or overlap(m_ci, best_ci) or rec < 50.0
    claim = (m_mean - b1_mean) >= 2.0 and (m_mean - b2_mean) >= 2.0 and not overlap(m_ci, b1_ci) and not overlap(m_ci, b2_ci) and rec >= 60.0

    summary: dict = {
        "traces": [Path(args.m_b0_trace).name, Path(args.rest_trace).name],
        "modal_app_ids": [mb["modal_app_id"], *rest["modal_app_ids"]],
        "computed_utc": datetime.now(timezone.utc).isoformat(),
        "n_configs": {"B1": len(b1_cfgs), "B2": len(b2_cfgs)},
        "errors_in_trace": rest["errors"],
        "M_heldout_mean_pct": m_mean,
        "M_full_bootstrap_95ci_pct": m_ci,
        "B1_random_n": len(b1_vals),
        "B1_mean_pct": b1_mean,
        "B1_ci_95_across_vectors_pct": b1_ci,
        "B1_best_heldout_pct": float(b1_vals.max()),
        "B1_per_vector_heldout_pct": b1_per_vector,
        "B2_n": len(b2_vals),
        "B2_mean_pct": b2_mean,
        "B2_ci_95_across_vectors_pct": b2_ci,
        "B2_best_pct": float(b2_vals.max()),
        "B2_per_vector_pct": b2_vals.tolist(),
        "B2_protocol": "fixed strength -0.5 x layer mean norm (not 12-strength CV); directions re-sampled in this run",
        "forgotten_n_heldout": int(un.size),
        "forgotten_n_unsteered_fail": int(mask.sum()),
        "forgotten_recovery_pct": rec,
        "forgotten_bootstrap_95ci_pct": [rec_lo, rec_hi],
        "verdicts": {
            "M_minus_B1": m_mean - b1_mean,
            "M_minus_B2": m_mean - b2_mean,
            "M_CI_overlaps_B1": overlap(m_ci, b1_ci),
            "M_CI_overlaps_B2": overlap(m_ci, b2_ci),
            "falsified-as-stated": bool(falsified),
            "claim-holds": bool(claim),
        },
        "compare_recorded": {
            "B1_mean_diff_pp_vs_results_table": b1_mean - RECORDED["B1_mean_pct"],
            "B1_mean_diff_pp_vs_09_02_trace": b1_mean - RECORDED["B1_trace_09_02"],
            "B2_mean_diff_pp": b2_mean - RECORDED["B2_mean_pct"],
            "forgotten_diff_pp": rec - RECORDED["forgotten_recovery_pct"],
            "recorded": RECORDED,
        },
    }
    if args.authors_sweep:
        authors = pd.read_pickle(args.authors_sweep)
        disagree = {}
        for c in b1_cfgs:
            ref = authors.loc[(c["concept"], str(LAYER), float(c["strength"]))].to_numpy().astype(bool)
            n = int((ref != rows[c["name"]][1]).sum())
            if n:
                disagree[c["name"]] = n
        a_per, _ = heldout(authors, n_splits=200, seed=0)
        a_b1 = a_per[a_per["concept"].str.startswith("random_v") & (a_per["layer"] == str(LAYER))]
        a_vals = a_b1["heldout_mean"].astype(float).to_numpy() * 100.0
        per_vec_diff = {
            c: b1_per_vector[c] - float(v)
            for c, v in zip(a_b1["concept"], a_vals)
            if abs(b1_per_vector[c] - float(v)) > 1e-12
        }
        summary["B1_vs_authors_sweep"] = {
            "authors_sweep_B1_mean_pct": float(a_vals.mean()),
            "fresh_minus_authors_B1_mean_pp": b1_mean - float(a_vals.mean()),
            "vectors_whose_heldout_mean_differs_pp": per_vec_diff,
            "rows_compared": len(b1_cfgs),
            "outcomes_compared": int(sum(c["n"] for c in b1_cfgs)),
            "rows_with_disagreements": disagree,
            "total_disagreements": int(sum(disagree.values())),
        }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n")
    keys = ("M_heldout_mean_pct", "B1_mean_pct", "B1_ci_95_across_vectors_pct", "B2_mean_pct", "B2_ci_95_across_vectors_pct", "forgotten_recovery_pct", "forgotten_bootstrap_95ci_pct", "verdicts", "compare_recorded")
    print(json.dumps({k: summary[k] for k in keys}, indent=2))
    if "B1_vs_authors_sweep" in summary:
        print(json.dumps(summary["B1_vs_authors_sweep"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
