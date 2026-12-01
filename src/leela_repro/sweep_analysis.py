"""Analyze upstream steering sweep (CPU; needs Figshare `sweep.pkl.gz`)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from leela_repro import (
    CONCEPT_M,
    LAYER,
    N_BOOTSTRAP,
    N_SPLITS,
    PAPER_B0,
    PAPER_FORGOTTEN_RECOVERY,
    PAPER_M,
)
from leela_repro.bootstrap import bootstrap_ci, ci_across_vectors
from leela_repro.verdict import VerdictInput, evaluate_verdict

SAFETY_PREFIXES = (
    "threats_opponent",
    "threats_mine",
    "king_safety_opponent",
    "king_safety_mine",
)
LAYER_STR = str(LAYER)
RANDOM_PREFIX = "random_v"


def _ensure_upstream_import(upstream_root: Path) -> None:
    src = upstream_root / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))


def load_sweep(path: Path) -> pd.DataFrame:
    return pd.read_pickle(path)


def analyze_released_sweep(
    sweep_path: Path,
    upstream_root: Path,
    puzzle_results_csv: Path | None = None,
    forgotten_pkl: Path | None = None,
) -> dict:
    from leela_repro.heldout import BASELINE, heldout

    sweep = load_sweep(sweep_path)
    _ = upstream_root
    per_cl, _headline = heldout(sweep, n_splits=N_SPLITS, seed=0)
    layer = per_cl[per_cl["layer"] == LAYER_STR].copy()

    m_row = layer[layer["concept"] == CONCEPT_M]
    if m_row.empty:
        raise FileNotFoundError(f"{CONCEPT_M} at layer {LAYER} missing from sweep")
    m_mean = 100 * float(m_row.iloc[0]["heldout_mean"])
    m_sd = 100 * float(m_row.iloc[0]["heldout_sd"])

    b0 = 100 * float(sweep.loc[BASELINE].mean())

    random_rows = layer[layer["concept"].str.startswith(RANDOM_PREFIX)]
    b1_vals = (random_rows["heldout_mean"].astype(float).values * 100).tolist()
    if b1_vals:
        b1_mean, b1_lo, b1_hi = ci_across_vectors(np.array(b1_vals))
    else:
        b1_mean, b1_lo, b1_hi = float("nan"), float("nan"), float("nan")

    non_safety = layer[
        ~layer["concept"].str.startswith(SAFETY_PREFIXES)
        & ~layer["concept"].str.startswith(RANDOM_PREFIX)
    ]
    if len(non_safety):
        best = non_safety.loc[non_safety["heldout_mean"].idxmax()]
        b3_concept = str(best["concept"])
        b3_mean = 100 * float(best["heldout_mean"])
    else:
        b3_concept, b3_mean = "", float("nan")

    if (CONCEPT_M, LAYER_STR, -0.5) in sweep.index:
        m_point, m_lo, m_hi = bootstrap_ci(
            sweep.loc[(CONCEPT_M, LAYER_STR, -0.5)].values,
            n_resamples=N_BOOTSTRAP,
            seed=1,
        )
        m_lo *= 100
        m_hi *= 100
    else:
        m_lo, m_hi = m_mean - m_sd, m_mean + m_sd

    forgotten_recovery = None
    n_forgotten = None
    general_forgotten_recovery = None
    if puzzle_results_csv and Path(puzzle_results_csv).is_file():
        import ast

        from leela_repro.heldout import BASELINE as BL

        df = pd.read_csv(puzzle_results_csv, usecols=["PuzzleId", "solved_by_layer"])
        id_order = list(sweep.columns)
        id_to_forgotten = {}
        for row in df.itertuples():
            sl = ast.literal_eval(row.solved_by_layer)
            solved = np.array([bool(sl[k]) for k in sorted(sl)])
            id_to_forgotten[row.PuzzleId] = solved[:-1].any() and not solved[-1]
        fg = np.array([id_to_forgotten.get(pid, False) for pid in id_order])
        key = (CONCEPT_M, LAYER_STR, -0.5)
        if key in sweep.index and BL in sweep.index:
            setting = sweep.loc[key].astype(bool)
            base = sweep.loc[BL].astype(bool)
            if fg.any():
                general_forgotten_recovery = 100 * setting.values[fg].mean()  # paper §3.3 on 10k
        notes_for10k = f"10k general_forgotten solve @ fixed α=-0.5: {general_forgotten_recovery}"
    else:
        notes_for10k = None

    notes = [
        "B2 (covariance random) is not in the author sweep; run GPU harness with --arms b2.",
        "71.7% is on held-out forgotten pkl (8,595 puzzles), not in sweep.pkl.gz; needs ONNX evaluate_steered.",
    ]
    if notes_for10k:
        notes.append(notes_for10k)
    _ = forgotten_pkl

    _provisional_verdict = evaluate_verdict(
        VerdictInput(
            b0_mean=b0,
            m_mean=m_mean,
            b1_mean=b1_mean,
            b2_mean=float("nan"),
            m_ci=(m_lo, m_hi),
            b1_ci=(b1_lo, b1_hi),
            b2_ci=(float("nan"), float("nan")),
            forgotten_recovery_pct=forgotten_recovery,
        )
    )

    return {
        "paper": {"B0": PAPER_B0, "M": PAPER_M, "forgotten_recovery_pct": PAPER_FORGOTTEN_RECOVERY},
        "computed": {
            "B0_pct": b0,
            "M_heldout_mean_pct": m_mean,
            "M_heldout_sd_pct": m_sd,
            "B1_random_n": len(b1_vals),
            "B1_mean_pct": b1_mean if b1_vals else None,
            "B1_ci_95": [b1_lo, b1_hi] if b1_vals else None,
            "B2_mean_pct": None,
            "B3_best_concept": b3_concept,
            "B3_heldout_mean_pct": b3_mean,
            "forgotten_recovery_pct": forgotten_recovery,
            "forgotten_heldout_n": n_forgotten,
            "general_forgotten_solve_pct_10k": general_forgotten_recovery,
        },
        "run_type": "artifact_consistency_check",
        "verdict": "not_a_reproduction",
        "artifact_check": {
            "label": "artifact_consistency_check",
            "provisional_pre_registered_verdict_if_treated_as_rerun": _provisional_verdict,
            "note": "Re-analysis of author Figshare sweep.pkl.gz; independent ONNX rerun required for reproduction.",
        },
        "notes": notes,
    }