"""CLI entry for leela-repro."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Leela steering hackathon harness")
    parser.add_argument(
        "mode",
        choices=["verify-sweep", "print-protocol"],
        help="verify-sweep: check Figshare sweep; print-protocol: dump paths",
    )
    parser.add_argument("--sweep", type=Path, default=repo_root / "results/steering/sweep.pkl.gz")
    parser.add_argument("--upstream", type=Path, default=repo_root / "upstream")
    parser.add_argument("--trace-out", type=Path, default=None)
    args = parser.parse_args()

    if args.mode == "print-protocol":
        print((repo_root / "PREREGISTRATION.md").read_text())
        return

    from leela_repro.sweep_analysis import analyze_released_sweep

    if not args.sweep.is_file():
        raise SystemExit(
            f"Missing {args.sweep}. Extract steering.tar.gz from Figshare — see docs/FIGSHARE_ARTIFACTS.md"
        )

    report = analyze_released_sweep(args.sweep, args.upstream)
    print(json.dumps(report, indent=2))

    trace_dir = repo_root / "traces"
    trace_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_verify_sweep")
    trace_path = args.trace_out or (trace_dir / f"{run_id}.json")
    payload = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "verify_sweep",
        "upstream_commit": "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f",
        "report": report,
    }
    trace_path.write_text(json.dumps(payload, indent=2))
    print(f"Wrote trace {trace_path}", flush=True)


if __name__ == "__main__":
    main()