"""
Held-out steering evaluation (vendored from upstream concept_steering.py).

Upstream: hartigel/leela-logit-lens @ e5b4816 (GPLv3).
CPU-only — no leela_interp import.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

RANDOM_PREFIX = "random_v"
BASELINE = ("baseline", "none", 0.0)
NAME_RE = re.compile(r"^(?P<concept>.+)_L(?P<layer>input|\d+)_s(?P<strength>-?[\d.]+)\.pkl$")


def splits(n_puzzles: int, n_splits: int, seed: int):
    rng = np.random.default_rng(seed)
    for _ in range(n_splits):
        a = np.zeros(n_puzzles, dtype=bool)
        a[rng.permutation(n_puzzles)[: n_puzzles // 2]] = True
        yield a


def heldout(sweep: pd.DataFrame, n_splits: int = 200, seed: int = 0):
    settings = sweep.drop(index=[BASELINE])
    keys = settings.index.to_frame(index=False)
    pv = settings.to_numpy()
    n_puzzles = pv.shape[1]

    keys["cell"] = keys["concept"] + "|" + keys["layer"]
    cells = keys["cell"].unique()
    cell_rows = [np.flatnonzero(keys["cell"].values == c) for c in cells]
    concept_rows = np.flatnonzero(~keys["concept"].str.startswith(RANDOM_PREFIX).values)
    pv_f = pv.astype(np.float32)

    cell_heldout = np.zeros((len(cells), n_splits))
    cell_strength = np.zeros((len(cells), n_splits))
    headline = []
    for s, a in enumerate(splits(n_puzzles, n_splits, seed)):
        b = ~a
        rate_a = pv_f @ a.astype(np.float32) / a.sum()
        rate_b = pv_f @ b.astype(np.float32) / b.sum()
        for c, rows in enumerate(cell_rows):
            chosen = rows[np.argmax(rate_a[rows])]
            cell_heldout[c, s] = rate_b[chosen]
            cell_strength[c, s] = keys["strength"].values[chosen]
        best = concept_rows[np.argmax(rate_a[concept_rows])]
        headline.append(
            {
                "split": s,
                **keys.loc[best, ["concept", "layer", "strength"]].to_dict(),
                "solve_rate_b": pv[best][b].mean(),
            }
        )

    per_concept_layer = pd.DataFrame(
        {
            "concept": [c.split("|")[0] for c in cells],
            "layer": [c.split("|")[1] for c in cells],
            "heldout_mean": cell_heldout.mean(axis=1),
            "heldout_sd": cell_heldout.std(axis=1, ddof=1),
            "most_selected_strength": [pd.Series(row).mode().iloc[0] for row in cell_strength],
        }
    )
    return per_concept_layer, pd.DataFrame(headline)