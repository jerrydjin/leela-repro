"""Fresh T4 recompute of B0 and M at s=-0.5, compared to salvaged volume pkls.

Does not overwrite official /independent_runs/configs hashes.
"""
from __future__ import annotations

import io
import json
import os
import pickle
import time
from datetime import datetime, timezone

import modal

UPSTREAM_COMMIT = "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f"
CONCEPT_M = "threats_opponent_ph"
LAYER = 13
GPU = "T4"
RESULTS_ROOT = "independent_runs"

app = modal.App("leela-verify-m-b0-jerrydjin")
artifact_vol = modal.Volume.from_name("leela-repro-artifacts")

# Image definition must match modal/leela_independent_runs.py so it cache-hits.
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "git",
        "wget",
        "ca-certificates",
        # skia/iceberg (leela-interp) needs libGL at import time
        "libgl1",
        "libglib2.0-0",
        "libsm6",
        "libxext6",
        "libxrender1",
        "libgomp1",
        "libfontconfig1",
        "fonts-dejavu-core",
    )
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


@app.function(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol.with_mount_options(read_only=True)},
    timeout=60 * 60,
    startup_timeout=15 * 60,
)
def verify() -> dict:
    import numpy as np
    import pandas as pd
    from leela_interp import Lc0sight
    from leela_logit_lens.tools.concept_steering import evaluate_steered
    from leela_logit_lens.tools.utils import set_device

    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    t0 = time.time()
    model = Lc0sight("/artifacts/lc0-original.onnx", device=set_device())
    puzzles = pd.read_csv("/artifacts/data/puzzles.csv")
    with open("/artifacts/results/steering/gradient_vectors.pkl", "rb") as f:
        vectors = pickle.load(f)
    with open("/artifacts/results/steering/layer_mean_norms.pkl", "rb") as f:
        norms = pickle.load(f)
    v = vectors[(CONCEPT_M, str(LAYER))]
    alpha = -0.5 * float(norms[str(LAYER)])

    def load_named(name: str):
        path = f"/artifacts/{RESULTS_ROOT}/by_name/{name}"
        with open(path, "rb") as f:
            return pickle.load(f)

    saved_b0 = load_named("baseline.pkl")
    saved_m = load_named(f"{CONCEPT_M}_L{LAYER}_s-0.5.pkl")

    fresh_b0 = evaluate_steered(model, puzzles, v, LAYER, 0.0)
    fresh_m = evaluate_steered(model, puzzles, v, LAYER, alpha)

    def cmp(label, fresh, saved):
        fp = np.asarray(fresh["pv"], dtype=bool)
        sp = np.asarray(saved["pv"], dtype=bool)
        return {
            "label": label,
            "fresh_pv_pct": float(100.0 * fp.mean()),
            "saved_pv_pct": float(100.0 * sp.mean()),
            "n": int(fp.size),
            "n_disagree": int((fp != sp).sum()),
            "identical": bool(np.array_equal(fp, sp)),
        }

    out = {
        "job": "verify_m_b0",
        "gpu": GPU,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_sec": time.time() - t0,
        "device": str(model.device),
        "saved_source_note": "compared against /independent_runs/by_name (salvaged Modal layer13_rerun pkls)",
        "B0": cmp("B0", fresh_b0, saved_b0),
        "M_s-0.5": cmp("M_s-0.5", fresh_m, saved_m),
    }
    payload = json.dumps(out, indent=2, default=str).encode("utf-8")
    with artifact_vol.batch_upload(force=True) as batch:
        batch.put_file(io.BytesIO(payload), f"/{RESULTS_ROOT}/verify_m_b0.json")
    print(json.dumps(out, indent=2), flush=True)
    return out


@app.local_entrypoint()
def main():
    print(json.dumps(verify.remote(), indent=2))
