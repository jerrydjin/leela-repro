"""The committed clean-rerun trace reproduces the headline held-out numbers."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / "traces" / "20261206T000911Z_clean_modal_rerun_m_b0.json"


def test_trace_records_fresh_inputs_and_app() -> None:
    trace = json.loads(TRACE.read_text())
    assert trace["modal_app_id"] == "ap-in0qQopWPIiwtTK1qGthu4"
    assert trace["modal_volume"] == "leela-clean-rerun-20261206"
    names = {f["name"] for f in trace["inputs"]["files"]}
    assert names == {"lc0-original.onnx", "puzzles.csv", "steering.tar.gz"}
    assert all(len(f["sha256"]) == 64 for f in trace["inputs"]["files"])
    assert trace["inputs"]["not_extracted"] == "steering/sweep.pkl.gz"
    assert len(trace["configs"]) == 13


def test_aggregate_reproduces_headline(tmp_path: Path) -> None:
    out = tmp_path / "summary.json"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "aggregate_clean_rerun.py"), str(TRACE), "--out", str(out)],
        check=True,
        capture_output=True,
    )
    summary = json.loads(out.read_text())
    assert f"{summary['M_heldout_mean_pct']:.4f}" == "92.4252"
    assert f"{summary['M_heldout_sd_pct']:.4f}" == "0.2453"
    assert summary["B0_pct"] == 88.56
    assert summary["M_most_selected_strength"] == -0.5


REST_TRACE = ROOT / "traces" / "20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json"


def test_rest_trace_records_fresh_inputs_and_complete_configs() -> None:
    trace = json.loads(REST_TRACE.read_text())
    assert trace["modal_app_ids"] == ["ap-q9Vj9M65AzaVhdo9BQxwBM"]
    assert trace["modal_volume"] == "leela-clean-rerun-rest2-20261206"
    assert trace["errors"] == []
    assert trace["inputs"]["not_extracted"] == "steering/sweep.pkl.gz"
    assert all(len(f["sha256"]) == 64 for f in trace["inputs"]["files"])
    arms = [c["arm"] for c in trace["configs"]]
    assert arms.count("B1") == 600
    assert arms.count("B2") == 50
    assert len({c["name"] for c in trace["configs"]}) == 650
    assert all(c["started_utc"] < c["finished_utc"] for c in trace["configs"])
    assert trace["forgotten"]["n_heldout"] == 8595


def test_aggregate_reproduces_b1_b2_forgotten_and_verdict(tmp_path: Path) -> None:
    out = tmp_path / "rest.json"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "aggregate_clean_rerun_rest.py"), str(TRACE), str(REST_TRACE), "--out", str(out)],
        check=True,
        capture_output=True,
    )
    s = json.loads(out.read_text())
    assert f"{s['B1_mean_pct']:.3f}" == "88.965"
    assert f"{s['B2_mean_pct']:.3f}" == "88.455"
    assert f"{s['forgotten_recovery_pct']:.2f}" == "71.68"
    assert f"{s['verdicts']['M_minus_B1']:.2f}" == "3.46"
    assert f"{s['verdicts']['M_minus_B2']:.2f}" == "3.97"
    assert s["verdicts"]["claim-holds"] is True
    assert s["verdicts"]["falsified-as-stated"] is False
    assert s["verdicts"]["M_CI_overlaps_B1"] is False
    assert s["verdicts"]["M_CI_overlaps_B2"] is False
