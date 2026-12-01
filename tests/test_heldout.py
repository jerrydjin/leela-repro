"""CPU tests for upstream held-out selection, including the file-name tie-break."""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from leela_repro.heldout import heldout

ROOT = Path(__file__).resolve().parents[1]
RESULTS_TABLE = ROOT / "results" / "modal_independent" / "results_table.json"
CONCEPT = "threats_opponent_ph"


def _first_split(n_puzzles: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    selected = np.zeros(n_puzzles, dtype=bool)
    selected[rng.permutation(n_puzzles)[: n_puzzles // 2]] = True
    return selected


def _sweep(rows: list[tuple[float, np.ndarray]]) -> pd.DataFrame:
    data = [np.asarray(pv, dtype=bool) for _, pv in rows]
    keys = [(CONCEPT, "13", float(strength)) for strength, _ in rows]
    width = data[0].shape[0]
    data.append(np.zeros(width, dtype=bool))
    keys.append(("baseline", "none", 0.0))
    index = pd.MultiIndex.from_tuples(keys, names=["concept", "layer", "strength"])
    return pd.DataFrame(np.vstack(data), index=index)


def _filename(strength: float) -> str:
    return f"{CONCEPT}_L13_s{strength}.pkl"


def _heldout(sweep: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    # One split has no sample standard deviation; numpy warns and returns NaN.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        per_concept, headline = heldout(sweep, n_splits=1, seed=0)
    return per_concept, headline


def test_filename_order_tiebreak_and_recorded_headline() -> None:
    """Tie-break is upstream file-name order, which is what the recorded headline used.

    Puzzle-level PV rows are not in ``results_table.json``, so the feasible check of
    92.425 ± 0.245 is the recorded aggregate from that protocol, not a second ONNX run.
    """
    filename_order = sorted([_filename(-1.5), _filename(-0.25)])
    assert filename_order == [_filename(-0.25), _filename(-1.5)]
    numeric_order = [-1.5, -0.25]
    assert [float(name.split("_s")[-1][:-4]) for name in filename_order] != numeric_order

    # seed 0, 4 puzzles: selection mask is stable for numpy Generator.
    selected = _first_split(4, seed=0)
    assert selected.tolist() == [True, False, True, False]
    solved_everywhere = np.ones(4, dtype=bool)
    solved_only_on_selection_half = selected.copy()

    # Equal on the selection half (both 100%), different on the held-out half.
    # File-name order lists s=-0.25 first, so argmax keeps it. Numeric order
    # lists s=-1.5 first and therefore scores the other held-out rate.
    by_filename, _ = _heldout(
        _sweep([(-0.25, solved_everywhere), (-1.5, solved_only_on_selection_half)])
    )
    by_numeric, _ = _heldout(
        _sweep([(-1.5, solved_only_on_selection_half), (-0.25, solved_everywhere)])
    )
    filename_row = by_filename.iloc[0]
    numeric_row = by_numeric.iloc[0]
    assert float(filename_row["most_selected_strength"]) == -0.25
    assert float(numeric_row["most_selected_strength"]) == -1.5
    assert float(filename_row["heldout_mean"]) == 1.0
    assert float(numeric_row["heldout_mean"]) == 0.0

    recorded = json.loads(RESULTS_TABLE.read_text())
    computed = recorded["computed"]
    assert "file-name order" in recorded["source"]
    assert f"{computed['M_heldout_mean_pct']:.3f}" == "92.425"
    assert f"{computed['M_heldout_sd_pct']:.3f}" == "0.245"


def test_higher_selection_rate_beats_filename_order() -> None:
    weak = np.zeros(4, dtype=bool)
    strong = np.ones(4, dtype=bool)
    per_concept, _ = _heldout(_sweep([(-0.25, weak), (-1.5, strong)]))
    assert float(per_concept.iloc[0]["most_selected_strength"]) == -1.5
    assert float(per_concept.iloc[0]["heldout_mean"]) == 1.0
