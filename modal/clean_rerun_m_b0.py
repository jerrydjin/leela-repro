"""Clean Modal rerun of the headline: B0 and all 12 M strengths at layer 13.

Inputs are downloaded fresh from Figshare (article 29959928) into a new
volume created for this run. No earlier volume is mounted or read, and no
result pickle from an earlier run is used. The held-out mean and sd are
computed locally from the fresh per-puzzle outcomes this run returns.

    modal run modal/clean_rerun_m_b0.py --repo-commit <sha> --out traces/<name>.json

Modal authentication stays in the process environment. This module does not
print it.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import pickle
import tarfile
import time
import urllib.request
from datetime import datetime, timezone

import modal

UPSTREAM_COMMIT = "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f"
APP_NAME = "leela-clean-rerun-m-b0-jerrydjin"
VOLUME_NAME = "leela-clean-rerun-20261206"
GPU = "T4"
LAYER = 13
CONCEPT_M = "threats_opponent_ph"
STRENGTHS = [-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]
FIGSHARE_ARTICLE = 29959928
# (Figshare file id, name, pinned md5 from the Figshare API)
INPUTS = [
    (71086722, "lc0-original.onnx", "1243ff74b88e5a31b2e07b76af060d75"),
    (71086671, "puzzles.csv", "25c0ed4842bd5ff5e507f00ca29b4d53"),
    (71086692, "steering.tar.gz", "3be5a2e82640c0ba41d0c2bc897ccc33"),
]
# Only the two gradient caches are extracted. sweep.pkl.gz (the authors'
# results table) is never extracted on the run volume.
EXTRACT = ["steering/gradient_vectors.pkl", "steering/layer_mean_norms.pkl"]

app = modal.App(APP_NAME)
clean_vol = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "git",
        "wget",
        "ca-certificates",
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
        "git clone https://github.com/hartigel/leela-logit-lens.git /opt/upstream",
        f"cd /opt/upstream && git checkout {UPSTREAM_COMMIT}",
        "pip install -e /opt/upstream",
    )
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_file(path: str) -> tuple[str, str]:
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest()


@app.function(image=image, cpu=2, timeout=30 * 60, volumes={"/clean": clean_vol})
def fetch_inputs() -> dict:
    """Download the Figshare inputs fresh onto the new volume and hash them."""
    os.makedirs("/clean/inputs", exist_ok=True)
    if os.listdir("/clean/inputs"):
        raise RuntimeError("/clean/inputs is not empty; this run must start from a fresh volume")
    files = []
    for fid, name, pinned_md5 in INPUTS:
        url = f"https://ndownloader.figshare.com/files/{fid}"
        dest = f"/clean/inputs/{name}"
        t0 = time.time()
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (compatible; leela-repro-hackathon/0.1)"}
        )
        with urllib.request.urlopen(req, timeout=900) as resp, open(dest, "wb") as out:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
        md5, sha = _hash_file(dest)
        if md5 != pinned_md5:
            raise RuntimeError(f"md5 mismatch for {name}: {md5} != {pinned_md5}")
        files.append(
            {
                "name": name,
                "figshare_file_id": fid,
                "url": url,
                "bytes": os.path.getsize(dest),
                "md5": md5,
                "sha256": sha,
                "downloaded_utc": utc_now(),
                "download_sec": round(time.time() - t0, 1),
            }
        )
    extracted = []
    with tarfile.open("/clean/inputs/steering.tar.gz", "r:gz") as tf:
        for member in EXTRACT:
            src = tf.extractfile(member)
            if src is None:
                raise RuntimeError(f"missing {member} in steering.tar.gz")
            data = src.read()
            dest = f"/clean/inputs/{os.path.basename(member)}"
            with open(dest, "wb") as out:
                out.write(data)
            extracted.append(
                {
                    "member": member,
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
    clean_vol.commit()
    manifest = {
        "figshare_article": FIGSHARE_ARTICLE,
        "files": files,
        "extracted_from_steering_tar": extracted,
        "not_extracted": "steering/sweep.pkl.gz",
        "volume": VOLUME_NAME,
        "finished_utc": utc_now(),
    }
    with open("/clean/inputs_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    clean_vol.commit()
    return manifest


@app.cls(
    gpu=GPU,
    image=image,
    volumes={"/clean": clean_vol},
    timeout=15 * 60,
    startup_timeout=15 * 60,
    max_containers=7,
    retries=1,
    scaledown_window=60,
)
class Worker:
    @modal.enter()
    def setup(self) -> None:
        import pandas as pd
        from leela_interp import Lc0sight
        from leela_logit_lens.tools.utils import set_device

        os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
        clean_vol.reload()
        self.model = Lc0sight("/clean/inputs/lc0-original.onnx", device=set_device())
        self.puzzles = pd.read_csv("/clean/inputs/puzzles.csv")
        with open("/clean/inputs/gradient_vectors.pkl", "rb") as f:
            self.vectors = pickle.load(f)
        with open("/clean/inputs/layer_mean_norms.pkl", "rb") as f:
            self.norms = pickle.load(f)
        self.layer_norm = float(self.norms[str(LAYER)])

    @modal.method()
    def run_one(self, label: str, strength: float) -> dict:
        import numpy as np
        from leela_logit_lens.tools.concept_steering import evaluate_steered

        started = utc_now()
        t0 = time.time()
        vector = self.vectors[(CONCEPT_M, str(LAYER))]
        alpha = 0.0 if label == "B0" else float(strength) * self.layer_norm
        result = evaluate_steered(self.model, self.puzzles, vector, LAYER, alpha)
        pv = np.asarray(result["pv"], dtype=bool)
        name = "baseline.pkl" if label == "B0" else f"{CONCEPT_M}_L{LAYER}_s{strength}.pkl"
        os.makedirs("/clean/outputs", exist_ok=True)
        with open(f"/clean/outputs/{name}", "wb") as f:
            pickle.dump(result, f)
        clean_vol.commit()
        return {
            "label": label,
            "name": name,
            "strength": float(strength),
            "alpha": alpha,
            "layer_mean_norm": self.layer_norm,
            "n": int(pv.size),
            "pv_pct": float(100.0 * pv.mean()),
            "pv_packbits_b64": base64.b64encode(np.packbits(pv).tobytes()).decode("ascii"),
            "pv_sha256": hashlib.sha256(np.packbits(pv).tobytes()).hexdigest(),
            "device": str(self.model.device),
            "started_utc": started,
            "finished_utc": utc_now(),
            "elapsed_sec": round(time.time() - t0, 1),
            "modal_task_id": os.environ.get("MODAL_TASK_ID"),
        }


@app.local_entrypoint()
def main(repo_commit: str, out: str) -> None:
    started = utc_now()
    app_id = app.app_id
    print(f"app_id={app_id} started={started}", flush=True)
    manifest = fetch_inputs.remote()
    print(json.dumps({"inputs": [(f["name"], f["sha256"]) for f in manifest["files"]]}), flush=True)
    jobs = [("B0", 0.0)] + [("M", s) for s in STRENGTHS]
    worker = Worker()
    results = list(worker.run_one.starmap(jobs))
    for r in results:
        print(f"{r['label']} {r['name']} PV={r['pv_pct']:.2f}% in {r['elapsed_sec']}s", flush=True)
    trace = {
        "run_id": os.path.splitext(os.path.basename(out))[0],
        "mode": "clean_modal_rerun_m_b0",
        "started_utc": started,
        "finished_utc": utc_now(),
        "modal_app_name": APP_NAME,
        "modal_app_id": app_id,
        "modal_volume": VOLUME_NAME,
        "gpu": GPU,
        "repo_commit": repo_commit,
        "upstream_commit": UPSTREAM_COMMIT,
        "inputs": manifest,
        "no_cached_results": (
            "Fresh volume; inputs downloaded from Figshare in this run; sweep.pkl.gz not "
            "extracted; no earlier volume mounted; no earlier result pickle read."
        ),
        "configs": results,
    }
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        json.dump(trace, f, indent=2)
    print(f"wrote {out}", flush=True)
