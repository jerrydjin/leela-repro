"""
Independent Leela reproduction on Modal (workspace: jerrydjin).

Sharded T4 run: one Modal function call per (vector, layer, strength)
config, mapped over 20 T4 containers. Results land on the
``leela-repro-artifacts`` volume under ``/independent_runs/``, keyed by a
stable config hash, and existing hashes are skipped so the run can resume.

One-command re-run (detach so it survives without the local client):

    export PATH="/workspace/modal-venv/bin:$PATH"
    modal run --detach modal/leela_independent_runs.py --job all --include-forgotten

Progress / logs / aggregation:

    modal app list
    modal app logs <app-id>
    modal volume ls leela-repro-artifacts /independent_runs/configs
    modal volume get leela-repro-artifacts /independent_runs/progress.json .
    modal run modal/leela_independent_runs.py --aggregate

Never touch ii-* or inkling-* apps/volumes. Spend cap $60 (leela-* only).
Requires MODAL_TOKEN_ID + MODAL_TOKEN_SECRET in the environment (never print them).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import pickle
import re
import time
from datetime import datetime, timezone
from typing import Any

import modal

UPSTREAM_COMMIT = "e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f"
APP_NAME = "leela-independent-repro-jerrydjin"
SPEND_CAP_USD = 60.0
T4_USD_PER_HOUR = 0.59
GPU = "T4"
DEFAULT_CONTAINERS = 20
LAYER = 13
CONCEPT_M = "threats_opponent_ph"
N_RANDOM = 50
N_B2 = 50
SEED = 42
STRENGTHS = [-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]
RESULTS_ROOT = "independent_runs"
NAME_RE = re.compile(
    r"^(?P<concept>.+)_L(?P<layer>input|\d+)_s(?P<strength>-?[\d.]+)\.pkl$"
)

app = modal.App(APP_NAME)

artifact_vol = modal.Volume.from_name("leela-repro-artifacts")
output_vol = modal.Volume.from_name("leela-repro-outputs")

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


def _auth_check() -> None:
    if not os.environ.get("MODAL_TOKEN_ID") or not os.environ.get("MODAL_TOKEN_SECRET"):
        raise RuntimeError(
            "Missing MODAL_TOKEN_ID or MODAL_TOKEN_SECRET. "
            "Create a token at https://modal.com/settings for workspace jerrydjin."
        )


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_config(cfg: dict) -> dict:
    return {
        "arm": cfg["arm"],
        "concept": cfg["concept"],
        "layer": cfg["layer"],
        "strength": float(cfg["strength"]),
        "seed": int(cfg.get("seed", SEED)),
        "model": "lc0-original.onnx",
        "puzzles": cfg.get("puzzles", "data/puzzles.csv"),
        "protocol": "evaluate_steered_v1",
    }


def config_hash(cfg: dict) -> str:
    payload = json.dumps(canonical_config(cfg), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def human_name(cfg: dict) -> str:
    if cfg["arm"] == "B0" or cfg["concept"] == "baseline":
        return "baseline.pkl"
    if cfg["arm"] == "forgotten":
        if float(cfg["strength"]) == 0.0:
            return "forgotten_unsteered.pkl"
        return f"forgotten_s{cfg['strength']}.pkl"
    return f"{cfg['concept']}_L{cfg['layer']}_s{cfg['strength']}.pkl"


def layer13_configs() -> list[dict]:
    configs = [
        {
            "arm": "B0",
            "concept": "baseline",
            "layer": "none",
            "strength": 0.0,
            "seed": SEED,
            "puzzles": "data/puzzles.csv",
        }
    ]
    for s in STRENGTHS:
        configs.append(
            {
                "arm": "M",
                "concept": CONCEPT_M,
                "layer": LAYER,
                "strength": s,
                "seed": SEED,
                "puzzles": "data/puzzles.csv",
            }
        )
    for i in range(N_RANDOM):
        for s in STRENGTHS:
            configs.append(
                {
                    "arm": "B1",
                    "concept": f"random_v{i}",
                    "layer": LAYER,
                    "strength": s,
                    "seed": SEED,
                    "puzzles": "data/puzzles.csv",
                }
            )
    return configs


def b2_configs() -> list[dict]:
    return [
        {
            "arm": "B2",
            "concept": f"cov_v{i}",
            "layer": LAYER,
            "strength": -0.5,
            "seed": SEED,
            "puzzles": "data/puzzles.csv",
        }
        for i in range(N_B2)
    ]


def volume_put_bytes(vol: modal.Volume, remote_path: str, data: bytes, force: bool = True) -> None:
    if not remote_path.startswith("/"):
        remote_path = "/" + remote_path
    with vol.batch_upload(force=force) as batch:
        batch.put_file(io.BytesIO(data), remote_path)


def volume_put_json(vol: modal.Volume, remote_path: str, obj: Any, force: bool = True) -> None:
    volume_put_bytes(
        vol,
        remote_path,
        json.dumps(obj, indent=2, default=str).encode("utf-8"),
        force=force,
    )


def list_dir_safe(vol: modal.Volume, path: str) -> list:
    for candidate in (path, path.lstrip("/"), "/" + path.lstrip("/")):
        try:
            return list(vol.listdir(candidate))
        except Exception:
            continue
    return []


def list_config_hashes(vol: modal.Volume) -> set[str]:
    hashes: set[str] = set()
    for it in list_dir_safe(vol, f"{RESULTS_ROOT}/configs"):
        name = it.path.rstrip("/").split("/")[-1]
        if name.endswith(".pkl"):
            hashes.add(name[:-4])
    return hashes


def parse_salvage_filename(name: str) -> dict | None:
    if name == "baseline.pkl":
        return {
            "arm": "B0",
            "concept": "baseline",
            "layer": "none",
            "strength": 0.0,
            "seed": SEED,
            "puzzles": "data/puzzles.csv",
        }
    m = NAME_RE.match(name)
    if m is None:
        return None
    concept = m["concept"]
    layer: Any = m["layer"] if m["layer"] == "input" else int(m["layer"])
    strength = float(m["strength"])
    if concept == CONCEPT_M:
        arm = "M"
    elif concept.startswith("random_v"):
        arm = "B1"
    elif concept.startswith("cov_v"):
        arm = "B2"
    else:
        return None
    return {
        "arm": arm,
        "concept": concept,
        "layer": layer,
        "strength": strength,
        "seed": SEED,
        "puzzles": "data/puzzles.csv",
    }


def _validate_result_pkl(raw: bytes, cfg: dict) -> bool:
    try:
        obj = pickle.loads(raw)
    except Exception:
        return False
    if not isinstance(obj, dict) or "pv" not in obj:
        return False
    pv = obj["pv"]
    try:
        n = len(pv)
    except TypeError:
        return False
    if cfg["arm"] in {"B0", "M", "B1", "B2"} and n != 10000:
        return False
    return True


@app.function(
    image=image,
    cpu=1,
    timeout=30 * 60,
    volumes={"/out": output_vol.with_mount_options(read_only=True)},
)
def salvage_from_outputs() -> dict:
    """Copy already-finished layer13 pkls from leela-repro-outputs into artifacts."""
    from pathlib import Path

    src_dir = Path("/out/layer13_rerun")
    existing = list_config_hashes(artifact_vol)
    uploaded = []
    skipped = []
    rejected = []
    if not src_dir.is_dir():
        return {
            "job": "salvage",
            "error": "missing /out/layer13_rerun",
            "uploaded": [],
            "existing_hashes": sorted(existing),
        }
    for path in sorted(src_dir.glob("*.pkl")):
        if path.name in {"gradient_vectors.pkl", "layer_mean_norms.pkl"}:
            continue
        cfg = parse_salvage_filename(path.name)
        if cfg is None:
            rejected.append({"name": path.name, "reason": "not_an_official_arm"})
            continue
        h = config_hash(cfg)
        if h in existing:
            skipped.append({"name": path.name, "hash": h, "reason": "already_on_artifacts"})
            continue
        raw = path.read_bytes()
        if not _validate_result_pkl(raw, cfg):
            rejected.append({"name": path.name, "reason": "invalid_pkl"})
            continue
        meta = {
            "hash": h,
            "config": canonical_config(cfg),
            "human_name": human_name(cfg),
            "source": f"salvaged:leela-repro-outputs:/layer13_rerun/{path.name}",
            "salvaged_utc": utc_now(),
            "bytes": len(raw),
        }
        with artifact_vol.batch_upload(force=True) as batch:
            batch.put_file(io.BytesIO(raw), f"/{RESULTS_ROOT}/configs/{h}.pkl")
            batch.put_file(
                io.BytesIO(json.dumps(meta, indent=2).encode("utf-8")),
                f"/{RESULTS_ROOT}/configs/{h}.meta.json",
            )
            batch.put_file(io.BytesIO(raw), f"/{RESULTS_ROOT}/by_name/{human_name(cfg)}")
        existing.add(h)
        uploaded.append({"name": path.name, "hash": h, "arm": cfg["arm"], "bytes": len(raw)})
    summary = {
        "job": "salvage",
        "uploaded_n": len(uploaded),
        "skipped_n": len(skipped),
        "rejected_n": len(rejected),
        "uploaded": uploaded,
        "skipped": skipped,
        "rejected": rejected,
        "finished_utc": utc_now(),
    }
    volume_put_json(artifact_vol, f"/{RESULTS_ROOT}/salvage.json", summary)
    print(json.dumps({k: summary[k] for k in ("job", "uploaded_n", "skipped_n", "rejected_n")}, indent=2), flush=True)
    return summary


@app.cls(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol.with_mount_options(read_only=True)},
    timeout=30 * 60,
    startup_timeout=15 * 60,
    max_containers=DEFAULT_CONTAINERS,
    retries=2,
    scaledown_window=120,
)
class ConfigWorker:
    """Load the model once per container; evaluate one config per call."""

    @modal.enter()
    def setup(self) -> None:
        import sys

        import pandas as pd
        from leela_interp import Lc0sight
        from leela_logit_lens.tools.utils import set_device

        sys.path.insert(0, "/opt/upstream")
        os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

        self.model = Lc0sight("/artifacts/lc0-original.onnx", device=set_device())
        self.puzzles = pd.read_csv("/artifacts/data/puzzles.csv")
        with open("/artifacts/results/steering/gradient_vectors.pkl", "rb") as f:
            self.vectors = pickle.load(f)
        with open("/artifacts/results/steering/layer_mean_norms.pkl", "rb") as f:
            self.norms = pickle.load(f)
        self.b2_vectors = self._load_b2_vectors()
        self.layer_norm = float(self.norms[str(LAYER)])
        print(
            f"ConfigWorker ready device={self.model.device} "
            f"puzzles={len(self.puzzles)} cached_vectors={len(self.vectors)}",
            flush=True,
        )

    def _load_b2_vectors(self):
        # Prefer the Volume API so we see batch_uploads that happened after mount.
        for path in (
            f"{RESULTS_ROOT}/b2/vectors.pkl",
            f"/{RESULTS_ROOT}/b2/vectors.pkl",
            f"/artifacts/{RESULTS_ROOT}/b2/vectors.pkl",
        ):
            try:
                raw = b"".join(artifact_vol.read_file(path))
                return pickle.loads(raw)
            except Exception:
                continue
        if os.path.isfile(f"/artifacts/{RESULTS_ROOT}/b2/vectors.pkl"):
            with open(f"/artifacts/{RESULTS_ROOT}/b2/vectors.pkl", "rb") as f:
                return pickle.load(f)
        return None

    def _vector_for(self, cfg: dict):
        import torch

        concept = cfg["concept"]
        if cfg["arm"] == "B0" or concept == "baseline":
            key = (CONCEPT_M, str(LAYER))
            return self.vectors[key]
        if cfg["arm"] == "B2":
            if self.b2_vectors is None:
                self.b2_vectors = self._load_b2_vectors()
            if self.b2_vectors is None:
                raise FileNotFoundError("B2 vectors missing on leela-repro-artifacts")
            idx = int(concept.split("cov_v", 1)[1])
            v = self.b2_vectors[idx]
            if not hasattr(v, "norm"):
                v = torch.as_tensor(v)
            return v
        key = (concept, str(cfg["layer"]))
        return self.vectors[key]

    @modal.method()
    def run_one(self, cfg: dict) -> dict:
        from leela_logit_lens.tools.concept_steering import evaluate_steered

        t0 = time.time()
        h = config_hash(cfg)
        name = human_name(cfg)
        if h in list_config_hashes(artifact_vol):
            return {
                "status": "skipped",
                "hash": h,
                "human_name": name,
                "config": canonical_config(cfg),
                "elapsed_sec": time.time() - t0,
            }

        layer = LAYER if cfg["layer"] == "none" else int(cfg["layer"])
        strength = float(cfg["strength"])
        alpha = 0.0 if cfg["arm"] == "B0" else strength * self.layer_norm
        vector = self._vector_for(cfg)
        result = evaluate_steered(self.model, self.puzzles, vector, layer, alpha)
        result["strength"] = strength
        result["alpha"] = alpha
        result["layer"] = layer
        raw = pickle.dumps(result)
        pv_mean = float(result["pv"].mean())
        meta = {
            "hash": h,
            "config": canonical_config(cfg),
            "human_name": name,
            "source": "sharded_eval",
            "finished_utc": utc_now(),
            "elapsed_sec": time.time() - t0,
            "pv_mean": pv_mean,
            "pv_pct": 100.0 * pv_mean,
            "bytes": len(raw),
        }
        with artifact_vol.batch_upload(force=True) as batch:
            batch.put_file(io.BytesIO(raw), f"/{RESULTS_ROOT}/configs/{h}.pkl")
            batch.put_file(
                io.BytesIO(json.dumps(meta, indent=2, default=str).encode("utf-8")),
                f"/{RESULTS_ROOT}/configs/{h}.meta.json",
            )
            batch.put_file(io.BytesIO(raw), f"/{RESULTS_ROOT}/by_name/{name}")
        print(
            f"OK {cfg['arm']} {name} hash={h} PV={100.0 * pv_mean:.1f}% "
            f"in {meta['elapsed_sec']:.1f}s",
            flush=True,
        )
        return {
            "status": "ok",
            "hash": h,
            "human_name": name,
            "config": canonical_config(cfg),
            "pv_pct": 100.0 * pv_mean,
            "elapsed_sec": meta["elapsed_sec"],
        }


@app.function(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol.with_mount_options(read_only=True)},
    timeout=60 * 60,
    startup_timeout=15 * 60,
    retries=2,
)
def prepare_b2(n_vectors: int = N_B2, seed: int = SEED, n_boards: int = 2048) -> dict:
    """Estimate layer-13 activation covariance on puzzle boards and sample B2 vectors."""
    import sys

    import numpy as np
    import pandas as pd
    import torch
    from leela_interp import Lc0sight, LeelaBoard
    from leela_logit_lens.tools.concept_steering import module_for_layer
    from leela_logit_lens.tools.utils import set_device

    sys.path.insert(0, "/opt/upstream")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

    try:
        raw = b"".join(artifact_vol.read_file(f"{RESULTS_ROOT}/b2/vectors.pkl"))
        vecs = pickle.loads(raw)
        print(f"B2 vectors already present n={len(vecs)}", flush=True)
        return {"job": "prepare_b2", "status": "skipped", "n_vectors": len(vecs)}
    except Exception:
        pass

    model = Lc0sight("/artifacts/lc0-original.onnx", device=set_device())
    puzzles = pd.read_csv("/artifacts/data/puzzles.csv")
    boards = []
    for idx in range(len(puzzles)):
        if len(boards) >= n_boards:
            break
        row = puzzles.iloc[idx]
        try:
            board = LeelaBoard.from_pgn(row["PGN"])
            moves_list = str(row["Moves"]).split()
            board.push_uci(moves_list[0])
            boards.append(board)
        except Exception:
            continue
    if len(boards) < 64:
        raise RuntimeError(f"too few boards for covariance: {len(boards)}")

    module_name = module_for_layer(LAYER)
    acts: list = []

    def hook_fn(module, inp, output):
        acts.append(output.detach().float().cpu())
        return output

    target = getattr(model._lc0_model, module_name)
    batch_size = 64
    for i in range(0, len(boards), batch_size):
        batch = boards[i : i + batch_size]
        handle = target.register_forward_hook(hook_fn)
        try:
            with torch.no_grad():
                model.batch_play(batch, return_probs=True)
        finally:
            handle.remove()

    stacked = torch.cat(
        [a.reshape(-1, a.shape[-1]) if a.ndim >= 2 else a.reshape(a.shape[0], -1) for a in acts],
        dim=0,
    )
    x = stacked.numpy().astype(np.float64)
    x = x - x.mean(axis=0, keepdims=True)
    cov = (x.T @ x) / max(x.shape[0] - 1, 1)
    cov = 0.5 * (cov + cov.T)
    jitter = 1e-6 * np.trace(cov) / cov.shape[0]
    cov = cov + jitter * np.eye(cov.shape[0])

    rng = np.random.default_rng(seed)
    vectors = []
    for _ in range(n_vectors):
        v = rng.multivariate_normal(np.zeros(cov.shape[0]), cov)
        norm = np.linalg.norm(v)
        if norm < 1e-12:
            v = rng.standard_normal(cov.shape[0])
            norm = np.linalg.norm(v)
        vectors.append((v / norm).astype(np.float32))

    meta = {
        "job": "prepare_b2",
        "status": "ok",
        "n_vectors": n_vectors,
        "n_boards": len(boards),
        "n_activation_rows": int(x.shape[0]),
        "d_model": int(cov.shape[0]),
        "seed": seed,
        "layer": LAYER,
        "cov_source": "layer-13 residual activations on the first 2048 valid boards from data/puzzles.csv (CCRL PGN is not on the volume)",
        "finished_utc": utc_now(),
    }
    with artifact_vol.batch_upload(force=True) as batch:
        batch.put_file(io.BytesIO(pickle.dumps(vectors)), f"/{RESULTS_ROOT}/b2/vectors.pkl")
        batch.put_file(
            io.BytesIO(json.dumps(meta, indent=2).encode("utf-8")),
            f"/{RESULTS_ROOT}/b2/meta.json",
        )
    print(json.dumps(meta, indent=2), flush=True)
    return meta


@app.function(
    gpu=GPU,
    image=image,
    volumes={"/artifacts": artifact_vol.with_mount_options(read_only=True)},
    timeout=3 * 60 * 60,
    startup_timeout=15 * 60,
    retries=2,
)
def run_forgotten() -> dict:
    """Fixed α=-0.5 recovery on held-out forgotten puzzles (not in the 10k set)."""
    import sys

    import pandas as pd
    from leela_interp import Lc0sight
    from leela_logit_lens.tools.concept_steering import evaluate_steered
    from leela_logit_lens.tools.utils import set_device

    sys.path.insert(0, "/opt/upstream")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

    un_cfg = {
        "arm": "forgotten",
        "concept": "forgotten",
        "layer": LAYER,
        "strength": 0.0,
        "seed": SEED,
        "puzzles": "forgotten_puzzles_without_corruptions.pkl",
    }
    st_cfg = {
        "arm": "forgotten",
        "concept": "forgotten",
        "layer": LAYER,
        "strength": -0.5,
        "seed": SEED,
        "puzzles": "forgotten_puzzles_without_corruptions.pkl",
    }
    hashes = list_config_hashes(artifact_vol)
    if config_hash(un_cfg) in hashes and config_hash(st_cfg) in hashes:
        print("forgotten pkls already on volume; skipping eval", flush=True)
        return {"job": "forgotten", "status": "skipped"}

    forgotten = pd.read_pickle("/artifacts/forgotten_puzzles_without_corruptions.pkl")
    general = pd.read_csv("/artifacts/data/puzzles.csv")
    hist = pd.read_csv("/artifacts/data/puzzle_histories.csv").set_index("PuzzleId")
    heldout_df = forgotten[~forgotten.PuzzleId.isin(general.PuzzleId)].merge(
        hist.reset_index(), on="PuzzleId", how="left"
    )
    with open("/artifacts/results/steering/gradient_vectors.pkl", "rb") as f:
        vectors = pickle.load(f)
    with open("/artifacts/results/steering/layer_mean_norms.pkl", "rb") as f:
        norms = pickle.load(f)
    model = Lc0sight("/artifacts/lc0-original.onnx", device=set_device())
    v = vectors[(CONCEPT_M, str(LAYER))]
    alpha = -0.5 * float(norms[str(LAYER)])
    un = evaluate_steered(model, heldout_df, v, LAYER, 0.0)
    st = evaluate_steered(model, heldout_df, v, LAYER, alpha)
    un["strength"] = 0.0
    un["alpha"] = 0.0
    un["layer"] = LAYER
    st["strength"] = -0.5
    st["alpha"] = alpha
    st["layer"] = LAYER
    mask = ~un["pv"]
    rec = float(100.0 * st["pv"][mask].mean()) if mask.any() else float("nan")
    summary = {
        "job": "forgotten",
        "status": "ok",
        "recovery_pct": rec,
        "n_heldout": int(len(heldout_df)),
        "n_unsteered_fail": int(mask.sum()),
        "unsteered_pv_pct": float(100.0 * un["pv"].mean()),
        "steered_pv_pct": float(100.0 * st["pv"].mean()),
        "finished_utc": utc_now(),
    }
    for cfg, obj in ((un_cfg, un), (st_cfg, st)):
        h = config_hash(cfg)
        raw = pickle.dumps(obj)
        meta = {
            "hash": h,
            "config": canonical_config(cfg),
            "human_name": human_name(cfg),
            "source": "sharded_eval",
            "finished_utc": utc_now(),
            "bytes": len(raw),
        }
        with artifact_vol.batch_upload(force=True) as batch:
            batch.put_file(io.BytesIO(raw), f"/{RESULTS_ROOT}/configs/{h}.pkl")
            batch.put_file(
                io.BytesIO(json.dumps(meta, indent=2, default=str).encode("utf-8")),
                f"/{RESULTS_ROOT}/configs/{h}.meta.json",
            )
            batch.put_file(io.BytesIO(raw), f"/{RESULTS_ROOT}/by_name/{human_name(cfg)}")
    volume_put_json(artifact_vol, f"/{RESULTS_ROOT}/forgotten_summary.json", summary)
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def _write_progress(payload: dict) -> None:
    volume_put_json(artifact_vol, f"/{RESULTS_ROOT}/progress.json", payload)
    print("PROGRESS " + json.dumps(payload, default=str), flush=True)


def _map_configs(label: str, configs: list[dict], max_containers: int) -> dict:
    existing = list_config_hashes(artifact_vol)
    pending = [c for c in configs if config_hash(c) not in existing]
    already = len(configs) - len(pending)
    print(
        f"{label}: {len(configs)} configs, {already} already on volume, {len(pending)} to run, "
        f"max_containers={max_containers}",
        flush=True,
    )
    t0 = time.time()
    ok = skipped = errors = 0
    elapsed_ok: list[float] = []
    worker = ConfigWorker.with_options(max_containers=max_containers)()
    if not pending:
        return {
            "label": label,
            "total": len(configs),
            "already": already,
            "ran_ok": 0,
            "skipped": 0,
            "errors": 0,
            "elapsed_sec": 0.0,
        }
    for i, res in enumerate(
        worker.run_one.map(pending, order_outputs=False, return_exceptions=True),
        start=1,
    ):
        if isinstance(res, Exception):
            errors += 1
            print(f"{label} ERROR {i}/{len(pending)}: {type(res).__name__}: {res}", flush=True)
        elif res.get("status") == "skipped":
            skipped += 1
        else:
            ok += 1
            if isinstance(res.get("elapsed_sec"), (int, float)):
                elapsed_ok.append(float(res["elapsed_sec"]))
        if i <= 8 or i % 10 == 0 or i == len(pending):
            elapsed = time.time() - t0
            rate = ok / elapsed if elapsed > 0 and ok else 0.0
            remaining = len(pending) - i
            eta_min = (remaining / rate / 60.0) if rate > 0 else None
            _write_progress(
                {
                    "phase": label,
                    "utc": utc_now(),
                    "completed_this_map": i,
                    "pending_at_start": len(pending),
                    "ok": ok,
                    "skipped": skipped,
                    "errors": errors,
                    "already_before_map": already,
                    "configs_per_min": rate * 60.0 if rate else 0.0,
                    "mean_ok_sec": (sum(elapsed_ok) / len(elapsed_ok)) if elapsed_ok else None,
                    "eta_min": eta_min,
                    "max_containers": max_containers,
                    "elapsed_sec": elapsed,
                }
            )
    return {
        "label": label,
        "total": len(configs),
        "already": already,
        "ran_ok": ok,
        "skipped": skipped,
        "errors": errors,
        "elapsed_sec": time.time() - t0,
        "mean_ok_sec": (sum(elapsed_ok) / len(elapsed_ok)) if elapsed_ok else None,
        "configs_per_min": (ok / ((time.time() - t0) / 60.0)) if ok else 0.0,
    }


@app.function(image=image, cpu=2, timeout=8 * 60 * 60)
def orchestrate(
    job: str = "all",
    include_forgotten: bool = False,
    max_containers: int = DEFAULT_CONTAINERS,
) -> dict:
    started = utc_now()
    print(
        f"orchestrate start job={job} include_forgotten={include_forgotten} "
        f"max_containers={max_containers} cap=${SPEND_CAP_USD}",
        flush=True,
    )
    ledger: dict[str, Any] = {
        "started_utc": started,
        "spend_cap_usd": SPEND_CAP_USD,
        "max_containers": max_containers,
        "gpu": GPU,
        "jobs": [],
    }
    _write_progress({"phase": "start", "utc": started, "job": job, "max_containers": max_containers})

    salvage = salvage_from_outputs.remote()
    ledger["jobs"].append({"job": "salvage", "result": salvage})
    print(f"salvage uploaded={salvage.get('uploaded_n')} skipped={salvage.get('skipped_n')}", flush=True)

    if job in ("layer13", "all"):
        ledger["jobs"].append(
            {"job": "layer13", "result": _map_configs("layer13", layer13_configs(), max_containers)}
        )
    if job in ("b2", "all"):
        prep = prepare_b2.remote()
        ledger["jobs"].append({"job": "prepare_b2", "result": prep})
        if prep.get("error"):
            print(f"B2 prepare failed; skipping B2 eval: {prep}", flush=True)
        else:
            ledger["jobs"].append(
                {"job": "b2", "result": _map_configs("b2", b2_configs(), max_containers)}
            )
    if include_forgotten and job in ("forgotten", "all"):
        ledger["jobs"].append({"job": "forgotten", "result": run_forgotten.remote()})

    ledger["finished_utc"] = utc_now()
    volume_put_json(artifact_vol, f"/{RESULTS_ROOT}/ledger.json", ledger)
    _write_progress({"phase": "done", "utc": ledger["finished_utc"], "ledger_jobs": [j["job"] for j in ledger["jobs"]]})
    print(json.dumps(ledger, indent=2, default=str), flush=True)
    return ledger


def _bootstrap_ci(successes, n_resamples: int = 1000, ci: float = 0.95, seed: int = 1):
    import numpy as np

    x = np.asarray(successes, dtype=np.float64)
    n = x.size
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    point = float(x.mean())
    idx = rng.integers(0, n, size=(n_resamples, n))
    means = x[idx].mean(axis=1)
    alpha = (1 - ci) / 2
    lo, hi = np.quantile(means, [alpha, 1 - alpha])
    return point, float(lo), float(hi)


def _ci_across_vectors(per_vector_means, ci: float = 0.95):
    import numpy as np
    from scipy import stats

    arr = np.asarray(per_vector_means, dtype=np.float64)
    m = float(arr.mean())
    if arr.size < 2:
        return m, m, m
    sem = stats.sem(arr, ddof=1)
    half = stats.t.ppf((1 + ci) / 2, arr.size - 1) * sem
    return m, m - half, m + half


def _heldout(sweep, n_splits: int = 200, seed: int = 0):
    import numpy as np
    import pandas as pd

    baseline_key = ("baseline", "none", 0.0)
    settings = sweep.drop(index=[baseline_key], errors="ignore")
    keys = settings.index.to_frame(index=False)
    pv = settings.to_numpy()
    n_puzzles = pv.shape[1]
    keys["cell"] = keys["concept"].astype(str) + "|" + keys["layer"].astype(str)
    cells = keys["cell"].unique()
    cell_rows = [np.flatnonzero(keys["cell"].values == c) for c in cells]
    pv_f = pv.astype(np.float32)
    cell_heldout = np.zeros((len(cells), n_splits))
    cell_strength = np.zeros((len(cells), n_splits))
    rng = np.random.default_rng(seed)
    for s in range(n_splits):
        a = np.zeros(n_puzzles, dtype=bool)
        a[rng.permutation(n_puzzles)[: n_puzzles // 2]] = True
        b = ~a
        rate_a = pv_f @ a.astype(np.float32) / a.sum()
        rate_b = pv_f @ b.astype(np.float32) / b.sum()
        for c, rows in enumerate(cell_rows):
            chosen = rows[np.argmax(rate_a[rows])]
            cell_heldout[c, s] = rate_b[chosen]
            cell_strength[c, s] = keys["strength"].values[chosen]
    per = pd.DataFrame(
        {
            "concept": [c.split("|")[0] for c in cells],
            "layer": [c.split("|")[1] for c in cells],
            "heldout_mean": cell_heldout.mean(axis=1),
            "heldout_sd": cell_heldout.std(axis=1, ddof=1),
            "most_selected_strength": [
                pd.Series(row).mode().iloc[0] for row in cell_strength
            ],
        }
    )
    return per


def _load_named_pkls(by_name_dir: str) -> dict:
    from pathlib import Path

    out = {}
    root = Path(by_name_dir)
    if not root.is_dir():
        return out
    for path in root.glob("*.pkl"):
        with open(path, "rb") as f:
            out[path.name] = pickle.load(f)
    return out


def _cis_overlap(a, b) -> bool:
    if a is None or b is None or any(x is None or (isinstance(x, float) and x != x) for x in [*a, *b]):
        return False
    return not (a[1] < b[0] or a[0] > b[1])


@app.function(
    image=image,
    cpu=2,
    timeout=30 * 60,
    volumes={"/artifacts": artifact_vol.with_mount_options(read_only=True)},
)
def aggregate_remote() -> dict:
    """Build the official results table with CIs from volume hashes / by_name pkls."""
    import numpy as np
    import pandas as pd

    by_name = f"/artifacts/{RESULTS_ROOT}/by_name"
    files = _load_named_pkls(by_name)
    hashes = sorted(list_config_hashes(artifact_vol))
    present = {
        "baseline": "baseline.pkl" in files,
        "M": sum(1 for s in STRENGTHS if f"{CONCEPT_M}_L{LAYER}_s{s}.pkl" in files),
        "B1": sum(
            1
            for i in range(N_RANDOM)
            for s in STRENGTHS
            if f"random_v{i}_L{LAYER}_s{s}.pkl" in files
        ),
        "B2": sum(1 for i in range(N_B2) if f"cov_v{i}_L{LAYER}_s-0.5.pkl" in files),
        "forgotten": ("forgotten_unsteered.pkl" in files and "forgotten_s-0.5.pkl" in files),
    }

    report: dict[str, Any] = {
        "source": "Modal independent rerun (T4). Held-out protocol: upstream heldout(), 200 half-splits, seed=0, settings stacked in combine_sweep file-name order (tie-break). Bootstrap: 1000 resamples over puzzles (seed=1). B1/B2 CI: t-interval across 50 vectors.",
        "recorded_utc": utc_now(),
        "n_config_hashes": len(hashes),
        "present": present,
        "pending": {},
        "paper": {"B0": 88.6, "M": 92.43, "M_sd": 0.25, "forgotten": 71.7},
        "computed": {},
        "verdicts": {},
    }

    def pending(msg: str, key: str) -> None:
        report["pending"][key] = msg

    if present["baseline"] and present["M"] == 12:
        # Upstream combine_sweep stacks settings in lexicographic file-name
        # order; that order breaks ties when a strength is selected. Using
        # numeric STRENGTHS order changes the held-out mean (92.412 vs 92.425).
        rows = []
        keys = []
        puzzle_n = len(files["baseline.pkl"]["pv"])
        dummy_ids = [str(i) for i in range(puzzle_n)]
        setting_names = sorted(
            name for name in files
            if NAME_RE.match(name) and not name.startswith("forgotten")
        )
        for name in setting_names:
            m = NAME_RE.match(name)
            rows.append(np.asarray(files[name]["pv"], dtype=bool))
            keys.append((m["concept"], m["layer"], float(m["strength"])))
        rows.append(np.asarray(files["baseline.pkl"]["pv"], dtype=bool))
        keys.append(("baseline", "none", 0.0))
        index = pd.MultiIndex.from_tuples(keys, names=["concept", "layer", "strength"])
        sweep = pd.DataFrame(np.stack(rows), index=index, columns=dummy_ids)
        per = _heldout(sweep, n_splits=200, seed=0)
        m_row = per[(per["concept"] == CONCEPT_M) & (per["layer"] == str(LAYER))]
        b0 = 100.0 * float(files["baseline.pkl"]["pv"].mean())
        b0_pt, b0_lo, b0_hi = _bootstrap_ci(files["baseline.pkl"]["pv"], seed=1)
        report["computed"]["B0_full_pct"] = b0
        report["computed"]["B0_bootstrap_95ci_pct"] = [100.0 * b0_lo, 100.0 * b0_hi]
        if len(m_row):
            m_mean = 100.0 * float(m_row.iloc[0]["heldout_mean"])
            m_sd = 100.0 * float(m_row.iloc[0]["heldout_sd"])
            m_s = float(m_row.iloc[0]["most_selected_strength"])
            report["computed"]["M_heldout_mean_pct"] = m_mean
            report["computed"]["M_heldout_sd_pct"] = m_sd
            report["computed"]["M_most_selected_strength"] = m_s
            key = f"{CONCEPT_M}_L{LAYER}_s{m_s}.pkl"
            if key not in files:
                for s in STRENGTHS:
                    if abs(s - m_s) < 1e-9:
                        key = f"{CONCEPT_M}_L{LAYER}_s{s}.pkl"
                        break
            m_pt, m_lo, m_hi = _bootstrap_ci(files[key]["pv"], seed=1)
            report["computed"]["M_full_at_most_selected_pct"] = 100.0 * m_pt
            report["computed"]["M_full_bootstrap_95ci_pct"] = [100.0 * m_lo, 100.0 * m_hi]
            report["computed"]["M_ci_used_for_verdict_pct"] = report["computed"]["M_full_bootstrap_95ci_pct"]
        b1_rows = per[per["concept"].astype(str).str.startswith("random_v")]
        if len(b1_rows) == N_RANDOM:
            b1_vals = b1_rows["heldout_mean"].astype(float).values * 100.0
            b1_mean, b1_lo, b1_hi = _ci_across_vectors(b1_vals)
            report["computed"]["B1_random_n"] = int(len(b1_vals))
            report["computed"]["B1_mean_pct"] = b1_mean
            report["computed"]["B1_ci_95_across_vectors_pct"] = [b1_lo, b1_hi]
            report["computed"]["B1_best_heldout_pct"] = float(np.max(b1_vals))
        else:
            pending(
                f"B1 incomplete: {len(b1_rows)}/{N_RANDOM} random vectors have all 12 strengths "
                f"({present['B1']}/{N_RANDOM * len(STRENGTHS)} pkls)",
                "B1",
            )
    else:
        pending(
            f"layer13 M/B0 incomplete: baseline={present['baseline']} M={present['M']}/12",
            "M_B0",
        )

    if present["B2"] == N_B2:
        b2_vals = []
        for i in range(N_B2):
            b2_vals.append(100.0 * float(files[f"cov_v{i}_L{LAYER}_s-0.5.pkl"]["pv"].mean()))
        b2_mean, b2_lo, b2_hi = _ci_across_vectors(b2_vals)
        report["computed"]["B2_n"] = N_B2
        report["computed"]["B2_mean_pct"] = b2_mean
        report["computed"]["B2_ci_95_across_vectors_pct"] = [b2_lo, b2_hi]
        report["computed"]["B2_best_pct"] = float(max(b2_vals))
        report["computed"]["B2_protocol"] = "fixed strength -0.5 x layer mean norm (not 12-strength CV)"
    else:
        pending(f"B2 incomplete: {present['B2']}/{N_B2} covariance vectors", "B2")

    if present["forgotten"]:
        un = files["forgotten_unsteered.pkl"]
        st = files["forgotten_s-0.5.pkl"]
        mask = ~np.asarray(un["pv"], dtype=bool)
        steered = np.asarray(st["pv"], dtype=bool)
        rec_pt, rec_lo, rec_hi = _bootstrap_ci(steered[mask], seed=1)
        report["computed"]["forgotten_recovery_pct"] = 100.0 * rec_pt
        report["computed"]["forgotten_bootstrap_95ci_pct"] = [100.0 * rec_lo, 100.0 * rec_hi]
        report["computed"]["forgotten_n_heldout"] = int(len(un["pv"]))
        report["computed"]["forgotten_n_unsteered_fail"] = int(mask.sum())
    else:
        pending("forgotten unsteered/steered pkls not on volume yet", "forgotten")

    c = report["computed"]
    b0 = c.get("B0_full_pct")
    m = c.get("M_heldout_mean_pct")
    b1 = c.get("B1_mean_pct")
    b2 = c.get("B2_mean_pct")
    m_ci = c.get("M_ci_used_for_verdict_pct")
    b1_ci = c.get("B1_ci_95_across_vectors_pct")
    b2_ci = c.get("B2_ci_95_across_vectors_pct")
    forg = c.get("forgotten_recovery_pct")

    verdicts: dict[str, Any] = {}
    if b0 is not None and m is not None:
        verdicts["reproduced"] = (abs(b0 - 88.6) <= 0.5) and (abs(m - 92.43) <= 1.0)
        verdicts["reproduced_detail"] = {
            "B0_within_0.5_of_88.6": abs(b0 - 88.6) <= 0.5,
            "M_within_1.0_of_92.43": abs(m - 92.43) <= 1.0,
        }
    else:
        verdicts["reproduced"] = "pending"

    if m is None or b1 is None or b2 is None:
        verdicts["falsified-as-stated"] = "pending" if forg is None or forg >= 50.0 else True
        verdicts["claim-holds"] = "pending"
        if forg is not None and forg < 50.0:
            verdicts["falsified-as-stated"] = True
            verdicts["falsified_detail"] = "forgotten recovery < 50%"
    else:
        best = max(b1, b2)
        best_ci = b1_ci if b1 >= b2 else b2_ci
        overlap_best = _cis_overlap(m_ci, best_ci) if m_ci and best_ci else None
        overlap_b1 = _cis_overlap(m_ci, b1_ci) if m_ci and b1_ci else None
        overlap_b2 = _cis_overlap(m_ci, b2_ci) if m_ci and b2_ci else None
        falsified = (m - best) <= 1.0 or overlap_best or (forg is not None and forg < 50.0)
        claim = (
            (m - b1) >= 2.0
            and (m - b2) >= 2.0
            and not overlap_b1
            and not overlap_b2
            and forg is not None
            and forg >= 60.0
        )
        verdicts["falsified-as-stated"] = bool(falsified)
        verdicts["claim-holds"] = bool(claim)
        verdicts["detail"] = {
            "M_minus_B1": m - b1,
            "M_minus_B2": m - b2,
            "M_minus_better_random": m - best,
            "M_CI_overlaps_better_random": overlap_best,
            "M_CI_overlaps_B1": overlap_b1,
            "M_CI_overlaps_B2": overlap_b2,
            "forgotten_recovery_pct": forg,
        }
        if not claim and not falsified:
            verdicts["inconclusive"] = True
        else:
            verdicts["inconclusive"] = False

    report["verdicts"] = verdicts
    volume_put_json(artifact_vol, f"/{RESULTS_ROOT}/results_table.json", report)
    print(json.dumps(report, indent=2, default=str), flush=True)
    return report


@app.local_entrypoint()
def main(job: str = "all", include_forgotten: bool = False):
    _auth_check()
    call = orchestrate.spawn(
        job=job,
        include_forgotten=include_forgotten,
        max_containers=DEFAULT_CONTAINERS,
    )
    print(
        json.dumps(
            {
                "status": "spawned",
                "function_call_id": call.object_id,
                "app": APP_NAME,
                "job": job,
                "include_forgotten": include_forgotten,
                "max_containers": DEFAULT_CONTAINERS,
                "gpu": GPU,
                "spend_cap_usd": SPEND_CAP_USD,
                "t4_usd_per_hour": T4_USD_PER_HOUR,
                "commands": {
                    "logs": "modal app logs <app-id>",
                    "progress": "modal volume get leela-repro-artifacts /independent_runs/progress.json .",
                    "list_hashes": "modal volume ls leela-repro-artifacts /independent_runs/configs",
                    "aggregate": "modal run modal/leela_independent_runs.py::aggregate",
                },
                "note": "Relaunch with: modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten",
            },
            indent=2,
        )
    )


@app.local_entrypoint()
def aggregate():
    """Build the results table with CIs from volume artifacts."""
    _auth_check()
    report = aggregate_remote.remote()
    print(json.dumps(report, indent=2, default=str))
