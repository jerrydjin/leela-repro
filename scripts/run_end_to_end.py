#!/usr/bin/env python3
"""
One end-to-end entry point for the hackathon Space (Michael publishes).

Phases:
  1. verify-sweep  — CPU; needs Figshare sweep.pkl.gz (+ optional puzzle_results.csv)
  2. run-layer13   — GPU; delegates to upstream concept_steering.py (layer 13 only)
  3. forgotten     — GPU; fixed alpha=-0.5 on held-out forgotten set (paper App. O)

This agent does not execute billed Modal jobs. See modal/layer13_repro.py.

Usage:
  python scripts/run_end_to_end.py verify-sweep
  python scripts/run_end_to_end.py run-layer13 --concept-deltas results/concept_deltas_raw.pkl
  python scripts/run_end_to_end.py forgotten
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
UPSTREAM = REPO / "upstream"
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")


def _log_path(name: str) -> Path:
    REPO.joinpath("logs").mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return REPO / "logs" / f"{ts}_{name}.log"


def _write_trace(mode: str, report: dict) -> Path:
    trace_dir = REPO / "traces"
    trace_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + f"_{mode}"
    path = trace_dir / f"{run_id}.json"
    path.write_text(
        json.dumps(
            {
                "run_id": run_id,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "mode": mode,
                "upstream_commit": "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f",
                "report": report,
            },
            indent=2,
        )
    )
    return path


def cmd_verify_sweep(args: argparse.Namespace) -> int:
    sys.path.insert(0, str(REPO / "src"))
    from leela_repro.sweep_analysis import analyze_released_sweep

    sweep = Path(args.sweep)
    if not sweep.is_file():
        report = {
            "status": "blocked",
            "reason": f"Missing {sweep}",
            "next": "Download steering.tar.gz from Figshare and extract to results/steering/",
        }
        print(json.dumps(report, indent=2))
        _write_trace("verify_sweep", report)
        return 2

    report = analyze_released_sweep(
        sweep,
        UPSTREAM,
        puzzle_results_csv=Path(args.puzzle_results),
    )
    report["status"] = "ok"
    print(json.dumps(report, indent=2))
    _write_trace("verify_sweep", report)
    return 0


def cmd_run_layer13(args: argparse.Namespace) -> int:
    """Wrap upstream steering sweep restricted to layer 13 + 50 random baselines."""
    script = UPSTREAM / "scripts/concept_steering.py"
    if not script.is_file():
        print("Upstream submodule missing; git submodule update --init", file=sys.stderr)
        return 2

    cmd = [
        sys.executable,
        str(script),
        "--concept_deltas",
        str(args.concept_deltas),
        "--puzzles_csv",
        str(args.puzzles_csv),
        "--output_dir",
        str(args.output_dir),
        "--model_path",
        str(args.model_path),
        "--concepts",
        "all",
        "--random_vectors",
        "50",
        "--layers",
        "13",
        "--seed",
        str(args.seed),
    ]
    log = _log_path("run_layer13")
    with open(log, "w") as lf:
        lf.write(" ".join(cmd) + "\n")
        proc = subprocess.run(cmd, cwd=REPO, stdout=lf, stderr=subprocess.STDOUT)
    report = {"status": "ok" if proc.returncode == 0 else "failed", "log": str(log), "returncode": proc.returncode}
    _write_trace("run_layer13", report)
    print(json.dumps(report, indent=2))
    return proc.returncode


def cmd_forgotten(args: argparse.Namespace) -> int:
    """GPU: paper_numbers forgotten recovery (not in 10k sweep table)."""
    runner = REPO / "scripts" / "forgotten_fixed_alpha.py"
    if not runner.is_file():
        report = {
            "status": "blocked",
            "reason": "Forgotten eval script or data not ready",
            "next": "Place forgotten_puzzles_without_corruptions.pkl + gradient caches from Figshare; run on free GPU",
        }
        print(json.dumps(report, indent=2))
        _write_trace("forgotten", report)
        return 2
    cmd = [sys.executable, str(runner)]
    log = _log_path("forgotten")
    with open(log, "w") as lf:
        proc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
    report = {"status": "ok" if proc.returncode == 0 else "failed", "log": str(log)}
    _write_trace("forgotten", report)
    return proc.returncode


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("verify-sweep", help="CPU check of author sweep.pkl.gz")
    v.add_argument("--sweep", default=str(REPO / "results/steering/sweep.pkl.gz"))
    v.add_argument(
        "--puzzle-results",
        default=str(REPO / "results/puzzle_results.csv"),
    )

    r = sub.add_parser("run-layer13", help="GPU layer-13 steering rerun via upstream")
    r.add_argument("--concept-deltas", default=str(REPO / "results/concept_deltas_raw.pkl"))
    r.add_argument("--puzzles-csv", default=str(REPO / "data/puzzles.csv"))
    r.add_argument("--output-dir", default=str(REPO / "results/steering_layer13_rerun"))
    r.add_argument("--model-path", default=str(REPO / "lc0-original.onnx"))
    r.add_argument("--seed", type=int, default=42)

    sub.add_parser("forgotten", help="GPU forgotten-set recovery at alpha=-0.5")

    args = p.parse_args()
    if args.command == "verify-sweep":
        return cmd_verify_sweep(args)
    if args.command == "run-layer13":
        return cmd_run_layer13(args)
    if args.command == "forgotten":
        return cmd_forgotten(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())