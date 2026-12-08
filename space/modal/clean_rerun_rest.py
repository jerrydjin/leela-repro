"""Clean Modal rerun of B1 (50 random vectors x 12 strengths), B2 (50
covariance directions at fixed alpha) and the forgotten set, layer 13.

Same standard as modal/clean_rerun_m_b0.py: inputs are downloaded fresh from
Figshare (article 29959928) onto a new volume created for this run, MD5s are
checked against the pinned values and sha256s are recorded. No earlier
volume is mounted, no earlier result pickle is read, and sweep.pkl.gz is
never extracted. B2 directions are re-sampled in this run from a fresh
layer-13 activation covariance.

    modal run --detach modal/clean_rerun_rest.py --repo-commit <sha>
    modal volume get leela-clean-rerun-rest2-20261206 /results.json <local path>

The local entrypoint only spawns the orchestrator, so the run survives a local
disconnect. Every finished config is written to /configs/<name>.json on this
run's volume; a relaunch on the same volume skips configs already written
there and records each config's app id. Modal authentication stays in the process
environment. This module does not print it.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import pickle
import tarfile
import time
import urllib.request
from datetime import datetime, timezone

import modal

UPSTREAM_COMMIT = "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f"
APP_NAME = "leela-clean-rerun-rest-jerrydjin"
VOLUME_NAME = "leela-clean-rerun-rest2-20261206"
GPU = "T4"
LAYER = 13
CONCEPT_M = "threats_opponent_ph"
N_RANDOM = 50
N_B2 = 50
SEED = 42
STRENGTHS = [-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]
MAX_CONTAINERS = 20
FIGSHARE_ARTICLE = 29959928
INPUTS = [
    (71086722, "lc0-original.onnx", "1243ff74b88e5a31b2e07b76af060d75"),
    (71086671, "puzzles.csv", "25c0ed4842bd5ff5e507f00ca29b4d53"),
    (71086692, "steering.tar.gz", "3be5a2e82640c0ba41d0c2bc897ccc33"),
]
EXTRA_INPUTS = [
    ("puzzle_histories.csv", "3dd6d4a7346b66ac2ff70c70228da816"),
    ("forgotten_puzzles_without_corruptions.pkl", "8673da8f3f5d34cd31769c02e33a217c"),
]
EXTRACT = ["steering/gradient_vectors.pkl", "steering/layer_mean_norms.pkl"]
UA = "Mozilla/5.0 (compatible; leela-repro-hackathon/0.1)"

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


def _pack(pv) -> dict:
    import numpy as np

    arr = np.asarray(pv, dtype=bool)
    packed = np.packbits(arr).tobytes()
    return {
        "n": int(arr.size),
        "pv_pct": float(100.0 * arr.mean()),
        "pv_packbits_b64": base64.b64encode(packed).decode("ascii"),
        "pv_sha256": hashlib.sha256(packed).hexdigest(),
    }


@app.function(image=image, cpu=2, timeout=30 * 60, volumes={"/clean": clean_vol})
def fetch_inputs() -> dict:
    os.makedirs("/clean/inputs", exist_ok=True)
    if os.path.isfile("/clean/inputs_manifest.json"):
        with open("/clean/inputs_manifest.json") as f:
            return json.load(f)
    if os.listdir("/clean/inputs"):
        raise RuntimeError("/clean/inputs is not empty; this run must start from a fresh volume")
    meta = json.loads(
        urllib.request.urlopen(
            urllib.request.Request(f"https://api.figshare.com/v2/articles/{FIGSHARE_ARTICLE}", headers={"User-Agent": UA}),
            timeout=120,
        ).read()
    )
    ids = {f["name"]: f["id"] for f in meta["files"]}
    todo = list(INPUTS) + [(ids[name], name, md5) for name, md5 in EXTRA_INPUTS]
    files = []
    for fid, name, pinned_md5 in todo:
        url = f"https://ndownloader.figshare.com/files/{fid}"
        dest = f"/clean/inputs/{name}"
        t0 = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA})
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
            with open(f"/clean/inputs/{os.path.basename(member)}", "wb") as out:
                out.write(data)
            extracted.append({"member": member, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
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


@app.function(gpu=GPU, image=image, timeout=60 * 60, startup_timeout=15 * 60, volumes={"/clean": clean_vol})
def prepare_b2(n_vectors: int = N_B2, seed: int = SEED, n_boards: int = 2048) -> dict:
    """Same procedure as modal/leela_independent_runs.py::prepare_b2, on the fresh inputs."""
    import numpy as np
    import pandas as pd
    import torch
    from leela_interp import Lc0sight, LeelaBoard
    from leela_logit_lens.tools.concept_steering import module_for_layer
    from leela_logit_lens.tools.utils import set_device

    started = utc_now()
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    clean_vol.reload()
    if os.path.isfile("/clean/b2/meta.json"):
        with open("/clean/b2/meta.json") as f:
            return json.load(f)
    model = Lc0sight("/clean/inputs/lc0-original.onnx", device=set_device())
    puzzles = pd.read_csv("/clean/inputs/puzzles.csv")
    boards = []
    for idx in range(len(puzzles)):
        if len(boards) >= n_boards:
            break
        row = puzzles.iloc[idx]
        try:
            board = LeelaBoard.from_pgn(row["PGN"])
            board.push_uci(str(row["Moves"]).split()[0])
            boards.append(board)
        except Exception:
            continue
    acts: list = []

    def hook_fn(module, inp, output):
        acts.append(output.detach().float().cpu())
        return output

    target = getattr(model._lc0_model, module_for_layer(LAYER))
    for i in range(0, len(boards), 64):
        handle = target.register_forward_hook(hook_fn)
        try:
            with torch.no_grad():
                model.batch_play(boards[i : i + 64], return_probs=True)
        finally:
            handle.remove()
    stacked = torch.cat(
        [a.reshape(-1, a.shape[-1]) if a.ndim >= 2 else a.reshape(a.shape[0], -1) for a in acts], dim=0
    )
    x = stacked.numpy().astype(np.float64)
    x = x - x.mean(axis=0, keepdims=True)
    cov = (x.T @ x) / max(x.shape[0] - 1, 1)
    cov = 0.5 * (cov + cov.T)
    cov = cov + (1e-6 * np.trace(cov) / cov.shape[0]) * np.eye(cov.shape[0])
    rng = np.random.default_rng(seed)
    vectors = []
    for _ in range(n_vectors):
        v = rng.multivariate_normal(np.zeros(cov.shape[0]), cov)
        norm = np.linalg.norm(v)
        if norm < 1e-12:
            v = rng.standard_normal(cov.shape[0])
            norm = np.linalg.norm(v)
        vectors.append((v / norm).astype(np.float32))
    raw = pickle.dumps(vectors)
    os.makedirs("/clean/b2", exist_ok=True)
    with open("/clean/b2/vectors.pkl", "wb") as f:
        f.write(raw)
    meta = {
        "job": "prepare_b2",
        "n_vectors": n_vectors,
        "n_boards": len(boards),
        "n_activation_rows": int(x.shape[0]),
        "d_model": int(cov.shape[0]),
        "seed": seed,
        "cov_sha256": hashlib.sha256(cov.astype(np.float64).tobytes()).hexdigest(),
        "vectors_pkl_sha256": hashlib.sha256(raw).hexdigest(),
        "started_utc": started,
        "finished_utc": utc_now(),
    }
    with open("/clean/b2/meta.json", "w") as f:
        json.dump(meta, f, indent=2)
    clean_vol.commit()
    return meta


@app.cls(
    gpu=GPU,
    image=image,
    volumes={"/clean": clean_vol},
    timeout=15 * 60,
    startup_timeout=15 * 60,
    max_containers=MAX_CONTAINERS,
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
            self.layer_norm = float(pickle.load(f)[str(LAYER)])
        self.b2 = None
        if os.path.isfile("/clean/b2/vectors.pkl"):
            with open("/clean/b2/vectors.pkl", "rb") as f:
                self.b2 = pickle.load(f)

    @modal.method()
    def run_one(self, arm: str, concept: str, strength: float, app_id: str) -> dict:
        import torch
        from leela_logit_lens.tools.concept_steering import evaluate_steered

        started = utc_now()
        t0 = time.time()
        if arm == "B2":
            if self.b2 is None:
                raise FileNotFoundError("B2 vectors missing on the clean volume")
            vector = torch.as_tensor(self.b2[int(concept.split("cov_v", 1)[1])])
        else:
            vector = self.vectors[(concept, str(LAYER))]
        alpha = float(strength) * self.layer_norm
        result = evaluate_steered(self.model, self.puzzles, vector, LAYER, alpha)
        name = f"{concept}_L{LAYER}_s{strength}.pkl"
        out = {
            "arm": arm,
            "name": name,
            "modal_app_id": app_id,
            "concept": concept,
            "strength": float(strength),
            "alpha": alpha,
            **_pack(result["pv"]),
            "device": str(self.model.device),
            "started_utc": started,
            "finished_utc": utc_now(),
            "elapsed_sec": round(time.time() - t0, 1),
        }
        os.makedirs("/clean/configs", exist_ok=True)
        with open(f"/clean/configs/{name}.json", "w") as f:
            json.dump(out, f)
        clean_vol.commit()
        return out


@app.function(gpu=GPU, image=image, timeout=2 * 60 * 60, startup_timeout=15 * 60, volumes={"/clean": clean_vol})
def run_forgotten(app_id: str) -> dict:
    """Same procedure as modal/leela_independent_runs.py::run_forgotten, on the fresh inputs."""
    import numpy as np
    import pandas as pd
    from leela_interp import Lc0sight
    from leela_logit_lens.tools.concept_steering import evaluate_steered
    from leela_logit_lens.tools.utils import set_device

    started = utc_now()
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    clean_vol.reload()
    if os.path.isfile("/clean/forgotten.json"):
        with open("/clean/forgotten.json") as f:
            return json.load(f)
    forgotten = pd.read_pickle("/clean/inputs/forgotten_puzzles_without_corruptions.pkl")
    general = pd.read_csv("/clean/inputs/puzzles.csv")
    hist = pd.read_csv("/clean/inputs/puzzle_histories.csv").set_index("PuzzleId")
    heldout_df = forgotten[~forgotten.PuzzleId.isin(general.PuzzleId)].merge(
        hist.reset_index(), on="PuzzleId", how="left"
    )
    with open("/clean/inputs/gradient_vectors.pkl", "rb") as f:
        vectors = pickle.load(f)
    with open("/clean/inputs/layer_mean_norms.pkl", "rb") as f:
        norm = float(pickle.load(f)[str(LAYER)])
    model = Lc0sight("/clean/inputs/lc0-original.onnx", device=set_device())
    v = vectors[(CONCEPT_M, str(LAYER))]
    alpha = -0.5 * norm
    t_un = utc_now()
    un = evaluate_steered(model, heldout_df, v, LAYER, 0.0)
    t_st = utc_now()
    st = evaluate_steered(model, heldout_df, v, LAYER, alpha)
    un_pv = np.asarray(un["pv"], dtype=bool)
    st_pv = np.asarray(st["pv"], dtype=bool)
    out = {
        "job": "forgotten",
        "modal_app_id": app_id,
        "n_forgotten_file": int(len(forgotten)),
        "n_heldout": int(len(heldout_df)),
        "heldout_puzzle_ids_sha256": hashlib.sha256("\n".join(heldout_df.PuzzleId.astype(str)).encode()).hexdigest(),
        "alpha": alpha,
        "unsteered": {**_pack(un_pv), "started_utc": t_un, "finished_utc": t_st},
        "steered_s-0.5": {**_pack(st_pv), "started_utc": t_st, "finished_utc": utc_now()},
        "started_utc": started,
        "finished_utc": utc_now(),
    }
    with open("/clean/forgotten.json", "w") as f:
        json.dump(out, f)
    clean_vol.commit()
    return out


@app.function(image=image, cpu=1, timeout=4 * 60 * 60, volumes={"/clean": clean_vol})
def orchestrate(repo_commit: str, app_id: str) -> dict:
    started = utc_now()
    manifest = fetch_inputs.remote()
    forgotten_call = run_forgotten.spawn(app_id)
    b2_prep = prepare_b2.remote()
    jobs = [("B1", f"random_v{i}", s) for i in range(N_RANDOM) for s in STRENGTHS]
    jobs += [("B2", f"cov_v{i}", -0.5) for i in range(N_B2)]
    clean_vol.reload()
    done = set(os.listdir("/clean/configs")) if os.path.isdir("/clean/configs") else set()
    pending = [j for j in jobs if f"{j[1]}_L{LAYER}_s{j[2]}.pkl.json" not in done]
    print(f"{len(jobs)} jobs, {len(jobs) - len(pending)} already written on this volume, {len(pending)} to run", flush=True)
    worker = Worker()
    errors = []
    for i, res in enumerate(
        worker.run_one.starmap([(*j, app_id) for j in pending], order_outputs=False, return_exceptions=True), start=1
    ):
        if isinstance(res, Exception):
            errors.append(f"{type(res).__name__}: {res}")
        if i % 25 == 0 or i == len(pending):
            print(f"progress {i}/{len(pending)} errors={len(errors)} {utc_now()}", flush=True)
    forgotten = forgotten_call.get()
    clean_vol.reload()
    configs = []
    for name in sorted(os.listdir("/clean/configs")):
        with open(f"/clean/configs/{name}") as f:
            configs.append(json.load(f))
    out = {
        "mode": "clean_modal_rerun_b1_b2_forgotten",
        "orchestrator_started_utc": started,
        "finished_utc": utc_now(),
        "modal_app_name": APP_NAME,
        "modal_app_id_final": app_id,
        "modal_app_ids": sorted({c["modal_app_id"] for c in configs} | {forgotten["modal_app_id"]}),
        "modal_volume": VOLUME_NAME,
        "gpu": GPU,
        "repo_commit": repo_commit,
        "upstream_commit": UPSTREAM_COMMIT,
        "inputs": manifest,
        "no_cached_results": (
            "Fresh volume; inputs downloaded from Figshare in this run; sweep.pkl.gz not "
            "extracted; no earlier volume mounted; no earlier result pickle read; B2 "
            "directions re-sampled in this run."
        ),
        "n_jobs": len(jobs),
        "errors": errors,
        "prepare_b2": b2_prep,
        "configs": sorted(configs, key=lambda c: (c["arm"], c["name"])),
        "forgotten": forgotten,
    }
    with open("/clean/results.json", "w") as f:
        json.dump(out, f)
    clean_vol.commit()
    print(f"done configs={len(configs)} errors={len(errors)}", flush=True)
    return {"configs": len(configs), "errors": len(errors)}


@app.local_entrypoint()
def main(repo_commit: str) -> None:
    call = orchestrate.spawn(repo_commit, app.app_id)
    print(f"app_id={app.app_id} orchestrator_call={call.object_id} spawned={utc_now()}", flush=True)
