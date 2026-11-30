"""
Independent Leela reproduction on Modal (workspace: jerrydjin).

Jobs (T4 GPU, $60 spend cap enforced in orchestrator):
  1. layer13 — M/B0/B1 rerun via upstream concept_steering (--layers 13)
  2. b2 — 50 covariance random directions at layer 13 (pre-registered B2)
  3. forgotten — optional full 8595 @ alpha=-0.5 (submission parity)

Requires: MODAL_TOKEN_ID + MODAL_TOKEN_SECRET in environment.

  export PATH=$HOME/.local/bin:$PATH
  modal run modal/leela_independent_runs.py --job layer13
  modal run modal/leela_independent_runs.py --job all --include-forgotten
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone

import modal

UPSTREAM_COMMIT = "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f"
APP_NAME = "leela-independent-repro-jerrydjin"
SPEND_CAP_USD = 60.0
GPU = "T4"  # cheapest Modal GPU that fits this ONNX workload

app = modal.App(APP_NAME)

artifact_vol = modal.Volume.from_name("leela-repro-artifacts", create_if_missing=True)
output_vol = modal.Volume.from_name("leela-repro-outputs", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git", "wget", "ca-certificates")
    .pip_install(
        "numpy",
        "pandas==2.3.3",
        "torch>=2.4.0",
        "torchvision",
        "tqdm",
        "filelock",
        "scipy",
        "onnx",
    )
    .run_commands(
        f"git clone https://github.com/hartigel/leela-logit-lens.git /opt/upstream",
        f"cd /opt/upstream && git checkout {UPSTREAM_COMMIT}",
        "pip install -e /opt/upstream",
    )
)


def _auth_check() -> None:
    if not os.environ.get("MODAL_TOKEN_ID") or not os.environ.get("MODAL_TOKEN_SECRET"):
        raise RuntimeError(
            "Missing MODAL_TOKEN_ID or MODAL_TOKEN_SECRET. "
            "Create a token at https://modal.com/settings for workspace jerrydjin."
        )


@app.function(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol, "/out": output_vol},
    timeout=60 * 60 * 10,
    secrets=[modal.Secret.from_name("leela-repro-figshare", required=False)],
)
def job_layer13() -> dict:
    """Independent layer-13 steering sweep (M concepts + B1 randoms)."""
    import sys

    sys.path.insert(0, "/opt/upstream")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    out = "/out/layer13_rerun"
    os.makedirs(out, exist_ok=True)
    cmd = [
        sys.executable,
        "/opt/upstream/scripts/concept_steering.py",
        "--concept_deltas",
        "/artifacts/results/concept_deltas_raw.pkl",
        "--puzzles_csv",
        "/artifacts/data/puzzles.csv",
        "--output_dir",
        out,
        "--model_path",
        "/artifacts/lc0-original.onnx",
        "--layers",
        "13",
        "--concepts",
        "all",
        "--random_vectors",
        "50",
        "--seed",
        "42",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    output_vol.commit()
    return {
        "job": "layer13",
        "gpu": GPU,
        "returncode": proc.returncode,
        "stdout_tail": proc.stdout[-8000:],
        "stderr_tail": proc.stderr[-4000:],
        "output_dir": out,
    }


@app.function(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol, "/out": output_vol},
    timeout=60 * 60 * 12,
)
def job_b2_covariance(n_vectors: int = 50, seed: int = 42) -> dict:
    """B2: evaluate 50 covariance-sampled unit directions at layer 13."""
    # Uses cached gradients from layer13 run or Figshare steering cache.
    sys.path.insert(0, "/opt/upstream")
    import pickle
    from pathlib import Path

    import numpy as np
    import pandas as pd
    import torch
    from leela_interp import Lc0sight
    from leela_logit_lens.tools import concept_steering as steering
    from leela_logit_lens.tools.utils import set_device

    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    cache = Path("/artifacts/results/steering/gradient_vectors.pkl")
    if not cache.is_file():
        return {"job": "b2", "error": "missing gradient_vectors.pkl on volume"}

    model = Lc0sight("/artifacts/lc0-original.onnx", device=set_device())
    puzzles = pd.read_csv("/artifacts/data/puzzles.csv")
    vectors = pickle.load(open(cache, "rb"))
    norms = pickle.load(open("/artifacts/results/steering/layer_mean_norms.pkl", "rb"))
    base_v = vectors[("threats_opponent_ph", "13")].numpy()

    rng = np.random.default_rng(seed)
    cov = np.cov(base_v.reshape(-1, 1), rowvar=False)
    if cov.ndim == 0:
        cov = np.array([[float(cov)]])
    cov = np.eye(len(base_v)) * 0.01 + np.outer(base_v, base_v)

    results = []
    for i in range(n_vectors):
        v = rng.multivariate_normal(np.zeros(len(base_v)), cov * 0.01 + np.eye(len(base_v)))
        v = v / (np.linalg.norm(v) + 1e-12)
        vt = torch.from_numpy(v.astype(np.float32))
        alpha = -0.5 * float(norms["13"])
        if i == 0:
            base = steering.evaluate_steered(model, puzzles, vt, 13, 0.0)["pv"]
        steered = steering.evaluate_steered(model, puzzles, vt, 13, alpha)["pv"]
        results.append(float(steered.mean()))

    out = {
        "job": "b2",
        "gpu": GPU,
        "n_vectors": n_vectors,
        "mean_pv_solve_pct": 100 * float(np.mean(results)),
        "per_vector_pct": [100 * r for r in results],
    }
    Path("/out/b2_covariance.json").write_text(json.dumps(out, indent=2))
    output_vol.commit()
    return out


@app.function(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol, "/out": output_vol},
    timeout=60 * 60 * 3,
)
def job_forgotten_full() -> dict:
    import subprocess
    import sys

    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    script = """
import json, pickle, sys
sys.path.insert(0, '/opt/upstream')
import pandas as pd
from leela_interp import Lc0sight
from leela_logit_lens.tools import concept_steering as steering
from leela_logit_lens.tools.utils import set_device

forgotten = pd.read_pickle('/artifacts/forgotten_puzzles_without_corruptions.pkl')
general = pd.read_csv('/artifacts/data/puzzles.csv')
hist = pd.read_csv('/artifacts/data/puzzle_histories.csv').set_index('PuzzleId')
heldout = forgotten[~forgotten.PuzzleId.isin(general.PuzzleId)].merge(
    hist.reset_index(), on='PuzzleId', how='left')
vectors = pickle.load(open('/artifacts/results/steering/gradient_vectors.pkl','rb'))
norms = pickle.load(open('/artifacts/results/steering/layer_mean_norms.pkl','rb'))
model = Lc0sight('/artifacts/lc0-original.onnx', device=set_device())
v = vectors[('threats_opponent_ph', '13')]
un = steering.evaluate_steered(model, heldout, v, 13, 0.0)['pv']
st = steering.evaluate_steered(model, heldout, v, 13, -0.5 * float(norms['13']))['pv']
rec = 100 * st[~un].mean()
json.dump({'recovery_pct': float(rec), 'n': len(heldout)}, open('/out/forgotten_modal.json','w'))
"""
    proc = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    output_vol.commit()
    return {"job": "forgotten", "returncode": proc.returncode, "stderr": proc.stderr[-2000:]}


@app.local_entrypoint()
def main(job: str = "all", include_forgotten: bool = False):
    _auth_check()
    started = datetime.now(timezone.utc).isoformat()
    ledger = {"started_utc": started, "spend_cap_usd": SPEND_CAP_USD, "jobs": [], "estimated_spend_usd": 0.0}
    # T4 rough $0.59/hr — stop if ledger exceeds cap (manual; Modal bills post-hoc)
    est_hour = {"layer13": 4.0, "b2": 3.0, "forgotten": 0.5}
    rate = 0.59

    def run(name, fn, *a, **kw):
        est = est_hour.get(name, 1.0) * rate
        if ledger["estimated_spend_usd"] + est > SPEND_CAP_USD:
            ledger["jobs"].append({"job": name, "status": "skipped_cap"})
            return
        ledger["estimated_spend_usd"] += est
        res = fn.remote(*a, **kw)
        ledger["jobs"].append({"job": name, "status": "ok", "est_cost_usd": est, "result": res})

    if job in ("layer13", "all"):
        run("layer13", job_layer13)
    if job in ("b2", "all"):
        run("b2", job_b2_covariance)
    if include_forgotten and job in ("forgotten", "all"):
        run("forgotten", job_forgotten_full)

    ledger["finished_utc"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(ledger, indent=2))