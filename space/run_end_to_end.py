#!/usr/bin/env python3
"""Recompute layer-13 steering statistics on CPU from bundled clean-rerun traces.

GPU stages (Lc0 inference on Modal) are not rerun here; this recomputes the
statistics from the stored per-puzzle outcomes.

Run from inside space/:
    python run_end_to_end.py
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any

SPACE_DIR = Path(__file__).resolve().parent
if str(SPACE_DIR) not in sys.path:
    sys.path.insert(0, str(SPACE_DIR))

from leela_repro import (
    PAPER_B0,
    PAPER_FORGOTTEN_RECOVERY,
    PAPER_M,
)

TOLERANCE = 1e-9

M_B0_TRACE = SPACE_DIR / "traces" / "20261206T000911Z_clean_modal_rerun_m_b0.json"
REST_TRACE = SPACE_DIR / "traces" / "20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json"
RECORDED_M_B0 = SPACE_DIR / "results" / "clean_rerun" / "20261206T000911Z_summary.json"
RECORDED_REST = SPACE_DIR / "results" / "clean_rerun" / "20261206T011622Z_summary.json"
OUT_PATH = SPACE_DIR / "results" / "recomputed_summary.json"

AGG_M_B0_SCRIPT = SPACE_DIR / "scripts" / "aggregate_clean_rerun.py"
AGG_REST_SCRIPT = SPACE_DIR / "scripts" / "aggregate_clean_rerun_rest.py"


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_aggregate_main(script_path: Path, module_name: str, argv: list[str]) -> None:
    module = _load_module(module_name, script_path)
    old_argv = sys.argv
    buf = io.StringIO()
    try:
        sys.argv = [str(script_path), *argv]
        with contextlib.redirect_stdout(buf):
            rc = module.main()
    finally:
        sys.argv = old_argv
    if rc != 0:
        raise RuntimeError(f"{script_path.name} exited with status {rc}")


def _check_close(
    name: str,
    recomputed: float,
    recorded: float,
    diffs: dict[str, float],
    failures: list[str],
) -> None:
    diff = abs(recomputed - recorded)
    diffs[name] = diff
    if diff > TOLERANCE:
        failures.append(
            f"{name}: recomputed={recomputed!r} recorded={recorded!r} "
            f"abs_diff={diff:.3e} > {TOLERANCE:.1e}"
        )


def _format_table(rows: list[tuple[str, str, str, str, str]]) -> str:
    headers = ("Metric", "Paper", "Recorded", "Recomputed", "Abs diff")
    all_rows = [headers, *rows]
    widths = [max(len(r[i]) for r in all_rows) for i in range(len(headers))]

    def fmt_row(r: tuple[str, ...]) -> str:
        return " | ".join(
            r[i].ljust(widths[i]) if i == 0 else r[i].rjust(widths[i])
            for i in range(len(r))
        )

    sep = "-+-".join("-" * w for w in widths)
    lines = [fmt_row(headers), sep, *(fmt_row(r) for r in rows)]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "GPU stages (Lc0 inference on Modal) are not rerun here; "
            "this recomputes the statistics from the stored per-puzzle outcomes."
        )
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=OUT_PATH,
        help="Output JSON path (default: results/recomputed_summary.json)",
    )
    args = parser.parse_args()

    for required in (M_B0_TRACE, REST_TRACE, RECORDED_M_B0, RECORDED_REST, AGG_M_B0_SCRIPT, AGG_REST_SCRIPT):
        if not required.is_file():
            print(f"Missing required bundled file: {required}", file=sys.stderr)
            return 2

    recorded_mb: dict[str, Any] = json.loads(RECORDED_M_B0.read_text())
    recorded_rest: dict[str, Any] = json.loads(RECORDED_REST.read_text())

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_mb = Path(tmpdir) / "m_b0.json"
        tmp_rest = Path(tmpdir) / "rest.json"

        _run_aggregate_main(
            AGG_M_B0_SCRIPT,
            "bundled_aggregate_clean_rerun",
            [str(M_B0_TRACE), "--out", str(tmp_mb)],
        )
        _run_aggregate_main(
            AGG_REST_SCRIPT,
            "bundled_aggregate_clean_rerun_rest",
            [str(M_B0_TRACE), str(REST_TRACE), "--out", str(tmp_rest)],
        )

        recomputed_mb: dict[str, Any] = json.loads(tmp_mb.read_text())
        recomputed_rest: dict[str, Any] = json.loads(tmp_rest.read_text())

    diffs: dict[str, float] = {}
    failures: list[str] = []

    scalar_checks = [
        ("B0_pct", float(recomputed_mb["B0_pct"]), float(recorded_mb["B0_pct"])),
        ("M_heldout_mean_pct", float(recomputed_mb["M_heldout_mean_pct"]), float(recorded_mb["M_heldout_mean_pct"])),
        ("M_heldout_sd_pct", float(recomputed_mb["M_heldout_sd_pct"]), float(recorded_mb["M_heldout_sd_pct"])),
        (
            "M_most_selected_strength",
            float(recomputed_mb["M_most_selected_strength"]),
            float(recorded_mb["M_most_selected_strength"]),
        ),
        (
            "M_full_at_most_selected_pct",
            float(recomputed_mb["M_full_at_most_selected_pct"]),
            float(recorded_mb["M_full_at_most_selected_pct"]),
        ),
        ("B1_mean_pct", float(recomputed_rest["B1_mean_pct"]), float(recorded_rest["B1_mean_pct"])),
        ("B2_mean_pct", float(recomputed_rest["B2_mean_pct"]), float(recorded_rest["B2_mean_pct"])),
        (
            "forgotten_recovery_pct",
            float(recomputed_rest["forgotten_recovery_pct"]),
            float(recorded_rest["forgotten_recovery_pct"]),
        ),
        (
            "M_minus_B1",
            float(recomputed_rest["verdicts"]["M_minus_B1"]),
            float(recorded_rest["verdicts"]["M_minus_B1"]),
        ),
        (
            "M_minus_B2",
            float(recomputed_rest["verdicts"]["M_minus_B2"]),
            float(recorded_rest["verdicts"]["M_minus_B2"]),
        ),
    ]
    for name, rec_val, ref_val in scalar_checks:
        _check_close(name, rec_val, ref_val, diffs, failures)

    ci_checks = [
        ("B0_bootstrap_95ci_pct", recomputed_mb["B0_bootstrap_95ci_pct"], recorded_mb["B0_bootstrap_95ci_pct"]),
        (
            "M_full_bootstrap_95ci_pct",
            recomputed_mb["M_full_bootstrap_95ci_pct"],
            recorded_mb["M_full_bootstrap_95ci_pct"],
        ),
        (
            "B1_ci_95_across_vectors_pct",
            recomputed_rest["B1_ci_95_across_vectors_pct"],
            recorded_rest["B1_ci_95_across_vectors_pct"],
        ),
        (
            "B2_ci_95_across_vectors_pct",
            recomputed_rest["B2_ci_95_across_vectors_pct"],
            recorded_rest["B2_ci_95_across_vectors_pct"],
        ),
        (
            "forgotten_bootstrap_95ci_pct",
            recomputed_rest["forgotten_bootstrap_95ci_pct"],
            recorded_rest["forgotten_bootstrap_95ci_pct"],
        ),
    ]
    for name, rec_ci, ref_ci in ci_checks:
        _check_close(f"{name}[0]", float(rec_ci[0]), float(ref_ci[0]), diffs, failures)
        _check_close(f"{name}[1]", float(rec_ci[1]), float(ref_ci[1]), diffs, failures)

    summary = {
        "computed_utc": datetime.now(timezone.utc).isoformat(),
        "note": (
            "GPU stages (Lc0 inference on Modal) are not rerun here; "
            "this recomputes the statistics from the stored per-puzzle outcomes."
        ),
        "traces": [M_B0_TRACE.name, REST_TRACE.name],
        "recorded_summaries": [RECORDED_M_B0.name, RECORDED_REST.name],
        "paper": {
            "B0_pct": PAPER_B0,
            "M_heldout_mean_pct": PAPER_M,
            "M_heldout_sd_pct": 0.25,
            "B1_random_note": "~89%",
            "B2_note": "not in paper (ours)",
            "forgotten_recovery_pct": PAPER_FORGOTTEN_RECOVERY,
        },
        "recorded": {
            "B0_pct": recorded_mb["B0_pct"],
            "B0_bootstrap_95ci_pct": recorded_mb["B0_bootstrap_95ci_pct"],
            "M_heldout_mean_pct": recorded_mb["M_heldout_mean_pct"],
            "M_heldout_sd_pct": recorded_mb["M_heldout_sd_pct"],
            "M_most_selected_strength": recorded_mb["M_most_selected_strength"],
            "M_full_at_most_selected_pct": recorded_mb["M_full_at_most_selected_pct"],
            "M_full_bootstrap_95ci_pct": recorded_mb["M_full_bootstrap_95ci_pct"],
            "B1_mean_pct": recorded_rest["B1_mean_pct"],
            "B1_ci_95_across_vectors_pct": recorded_rest["B1_ci_95_across_vectors_pct"],
            "B2_mean_pct": recorded_rest["B2_mean_pct"],
            "B2_ci_95_across_vectors_pct": recorded_rest["B2_ci_95_across_vectors_pct"],
            "forgotten_recovery_pct": recorded_rest["forgotten_recovery_pct"],
            "forgotten_bootstrap_95ci_pct": recorded_rest["forgotten_bootstrap_95ci_pct"],
        },
        "recomputed": {
            "B0_pct": recomputed_mb["B0_pct"],
            "B0_bootstrap_95ci_pct": recomputed_mb["B0_bootstrap_95ci_pct"],
            "M_heldout_mean_pct": recomputed_mb["M_heldout_mean_pct"],
            "M_heldout_sd_pct": recomputed_mb["M_heldout_sd_pct"],
            "M_most_selected_strength": recomputed_mb["M_most_selected_strength"],
            "M_full_at_most_selected_pct": recomputed_mb["M_full_at_most_selected_pct"],
            "M_full_bootstrap_95ci_pct": recomputed_mb["M_full_bootstrap_95ci_pct"],
            "B1_mean_pct": recomputed_rest["B1_mean_pct"],
            "B1_ci_95_across_vectors_pct": recomputed_rest["B1_ci_95_across_vectors_pct"],
            "B2_mean_pct": recomputed_rest["B2_mean_pct"],
            "B2_ci_95_across_vectors_pct": recomputed_rest["B2_ci_95_across_vectors_pct"],
            "forgotten_n_heldout": recomputed_rest["forgotten_n_heldout"],
            "forgotten_n_unsteered_fail": recomputed_rest["forgotten_n_unsteered_fail"],
            "forgotten_recovery_pct": recomputed_rest["forgotten_recovery_pct"],
            "forgotten_bootstrap_95ci_pct": recomputed_rest["forgotten_bootstrap_95ci_pct"],
        },
        "verdicts": recomputed_rest["verdicts"],
        "tolerance": TOLERANCE,
        "abs_diffs": diffs,
        "matches_recorded": len(failures) == 0,
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2) + "\n")

    table_rows = [
        (
            "B0 unsteered (10k)",
            f"{PAPER_B0:.1f}%",
            f"{recorded_mb['B0_pct']:.2f}%",
            f"{recomputed_mb['B0_pct']:.2f}%",
            f"{diffs['B0_pct']:.2e}",
        ),
        (
            "M held-out mean (L13)",
            f"{PAPER_M:.2f}%",
            f"{recorded_mb['M_heldout_mean_pct']:.4f}%",
            f"{recomputed_mb['M_heldout_mean_pct']:.4f}%",
            f"{diffs['M_heldout_mean_pct']:.2e}",
        ),
        (
            "M held-out sd (200 splits)",
            "0.25%",
            f"{recorded_mb['M_heldout_sd_pct']:.4f}%",
            f"{recomputed_mb['M_heldout_sd_pct']:.4f}%",
            f"{diffs['M_heldout_sd_pct']:.2e}",
        ),
        (
            "B1 50 isotropic randoms",
            "~89%",
            f"{recorded_rest['B1_mean_pct']:.5f}%",
            f"{recomputed_rest['B1_mean_pct']:.5f}%",
            f"{diffs['B1_mean_pct']:.2e}",
        ),
        (
            "B2 50 covariance randoms",
            "—",
            f"{recorded_rest['B2_mean_pct']:.4f}%",
            f"{recomputed_rest['B2_mean_pct']:.4f}%",
            f"{diffs['B2_mean_pct']:.2e}",
        ),
        (
            "Forgotten recovery (8,595)",
            f"{PAPER_FORGOTTEN_RECOVERY:.1f}%",
            f"{recorded_rest['forgotten_recovery_pct']:.3f}%",
            f"{recomputed_rest['forgotten_recovery_pct']:.3f}%",
            f"{diffs['forgotten_recovery_pct']:.2e}",
        ),
    ]

    try:
        shown_out = args.out.resolve().relative_to(SPACE_DIR.resolve()).as_posix()
    except ValueError:
        shown_out = str(args.out)

    print("Paper vs Recorded vs Recomputed (CPU from bundled traces)")
    print(_format_table(table_rows))
    print(f"\nWrote: {shown_out}")

    if failures:
        print("\nMISMATCH exceeding tolerance 1e-9:", file=sys.stderr)
        for msg in failures:
            print(f"  - {msg}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
