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
