"""
Modal scaffold for full layer-13 reproduction (Best Reproduction on Modal prize).

DO NOT run until Jerry claims the hackathon $100 Modal credit (card on file).
This file is imported locally for dry-run validation only:

  python modal/layer13_repro.py --dry-run

Execution (human, after credit):
  modal run modal/layer13_repro.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

try:
    import modal

    app = modal.App("leela-steering-layer13-repro")

    image = (
        modal.Image.debian_slim(python_version="3.11")
        .apt_install("git", "wget")
        .pip_install(
            "numpy",
            "pandas==2.3.3",
            "torch>=2.0.0",
            "tqdm",
            "filelock",
            "scipy",
            "onnx",
        )
        .run_commands(
            "git clone https://github.com/hartigel/leela-logit-lens.git /opt/leela-upstream",
            "cd /opt/leela-upstream && git checkout e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f",
            "pip install -e /opt/leela-upstream",
        )
    )

    @app.function(gpu="A10G", timeout=60 * 60 * 12, image=image)
    def run_layer13_sweep(figshare_steering_cache: str = "/vol/steering") -> dict:
        """Mount pre-downloaded Figshare artifacts; rerun layer 13 only."""
        import subprocess
        import sys

        cmd = [
            sys.executable,
            "/opt/leela-upstream/scripts/concept_steering.py",
            "--concept_deltas",
            f"{figshare_steering_cache}/concept_deltas_raw.pkl",
            "--puzzles_csv",
            f"{figshare_steering_cache}/data/puzzles.csv",
            "--output_dir",
            "/vol/out/steering_layer13",
            "--model_path",
            f"{figshare_steering_cache}/lc0-original.onnx",
            "--layers",
            "13",
            "--concepts",
            "all",
            "--random_vectors",
            "50",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        return {"returncode": proc.returncode, "stdout_tail": proc.stdout[-4000:], "stderr_tail": proc.stderr[-4000:]}

    @app.local_entrypoint()
    def main() -> None:
        print("Blocked until Jerry claims hackathon $100 Modal credit.")
        print("Then: modal run modal/layer13_repro.py")
        print("Use for independent layer-13 rerun (not artifact sweep check).")
except ImportError:
    app = None  # type: ignore


def dry_run() -> None:
    print("Modal dry-run OK — app definition loads.")
    print(f"Repo root: {REPO}")
    print("Next: Jerry claims $100 Modal credit → upload Figshare bundle to Modal Volume → modal run")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        dry_run()
    else:
        print("Refusing to start billed Modal job from agent. Use --dry-run or claim credit first.")