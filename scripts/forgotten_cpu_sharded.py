#!/usr/bin/env python3
"""
Sharded CPU forgotten-set eval @ alpha=-0.5 (paper App. O).

Independent ONNX rerun (not the author sweep table). Shards checkpoint to
results/forgotten_cpu/<run_name>/shard_<id>.pkl.

Recovery metric (paper): 100 * steered[~unsteered].mean()
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import pickle
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
UPSTREAM_SRC = REPO / "upstream" / "src"
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(UPSTREAM_SRC))
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

MODEL = REPO / "lc0-original.onnx"
VECTORS = REPO / "results" / "steering" / "gradient_vectors.pkl"
NORMS = REPO / "results" / "steering" / "layer_mean_norms.pkl"
FORGOTTEN = REPO / "forgotten_puzzles_without_corruptions.pkl"
GENERAL = REPO / "data" / "puzzles.csv"
HISTORIES = REPO / "data" / "puzzle_histories.csv"
DEFAULT_OUT = REPO / "results" / "forgotten_cpu"

# Research-lead fixed subset (logged for Space)
SUBSET_SIZE_DEFAULT = 1000
SUBSET_SEED_DEFAULT = 42
BOOTSTRAP_RESAMPLES = 1000
BOOTSTRAP_SEED = 0

OUT_DIR: Path = DEFAULT_OUT


def load_heldout_full() -> pd.DataFrame:
    forgotten = pd.read_pickle(FORGOTTEN)
    general = pd.read_csv(GENERAL)
    pgn_by_id = pd.read_csv(HISTORIES).set_index("PuzzleId")
    heldout = forgotten[~forgotten["PuzzleId"].isin(general["PuzzleId"])].merge(
        pgn_by_id.reset_index(), on="PuzzleId", how="left"
    )
    return heldout.reset_index(drop=True)


def select_subset(heldout: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    if n >= len(heldout):
        return heldout.copy()
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(heldout))[:n]
    return heldout.iloc[idx].sort_values("PuzzleId").reset_index(drop=True)


def bootstrap_recovery_ci(
    unsteered: np.ndarray,
    steered: np.ndarray,
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float, float]:
    mask = ~unsteered.astype(bool)
    idx_fail = np.arange(len(unsteered))[mask]
    if len(idx_fail) == 0:
        return float("nan"), float("nan"), float("nan")
    point = 100 * steered[mask].mean()
    rng = np.random.default_rng(seed)
    samples = [
        100 * steered[rng.choice(idx_fail, size=len(idx_fail), replace=True)].mean()
        for _ in range(n_resamples)
    ]
    lo, hi = np.quantile(samples, [0.025, 0.975])
    return float(point), float(lo), float(hi)


def forgotten_verdict_line(recovery_pct: float) -> str:
    if recovery_pct < 50.0:
        return "falsified-as-stated (<50% forgotten recovery)"
    if recovery_pct >= 60.0:
        return "forgotten arm supports claim-holds (>=60% recovery)"
    return "forgotten inconclusive (50% <= recovery < 60%)"


def _shard_worker(args: tuple) -> dict:
    shard_id, puzzle_ids, rows_pickle, torch_threads, out_dir_str = args
    out_dir = Path(out_dir_str)
    os.environ["OMP_NUM_THREADS"] = str(torch_threads)
    os.environ["MKL_NUM_THREADS"] = str(torch_threads)
    os.environ["OPENBLAS_NUM_THREADS"] = str(torch_threads)

    import torch
    from leela_interp import Lc0sight
    from leela_logit_lens.tools import concept_steering as steering
    from leela_logit_lens.tools.utils import set_device

    torch.set_num_threads(torch_threads)

    t0 = time.perf_counter()
    shard_df = pickle.loads(rows_pickle)
    device = set_device()
    vectors = pickle.load(open(VECTORS, "rb"))
    norms = pickle.load(open(NORMS, "rb"))
    model = Lc0sight(str(MODEL), device=device)
    vector = vectors[("threats_opponent_ph", "13")]
    alpha_neg = -0.5 * float(norms["13"])

    un = steering.evaluate_steered(model, shard_df, vector, 13, 0.0)["pv"]
    st = steering.evaluate_steered(model, shard_df, vector, 13, alpha_neg)["pv"]
    del model

    elapsed = time.perf_counter() - t0
    out = {
        "shard_id": shard_id,
        "puzzle_ids": puzzle_ids,
        "unsteered": un.astype(bool),
        "steered": st.astype(bool),
        "n": len(puzzle_ids),
        "elapsed_sec": elapsed,
        "device": str(device),
        "torch_threads": torch_threads,
    }
    out_path = out_dir / f"shard_{shard_id:04d}.pkl"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        pickle.dump(out, f, protocol=pickle.HIGHEST_PROTOCOL)
    return {"shard_id": shard_id, "n": len(puzzle_ids), "elapsed_sec": elapsed, "path": str(out_path)}


def merge_shards(out_dir: Path) -> tuple[np.ndarray, np.ndarray, list[str]]:
    parts = sorted(out_dir.glob("shard_*.pkl"))
    if not parts:
        raise FileNotFoundError(f"No shards in {out_dir}")
    us, st, ids = [], [], []
    for p in parts:
        with open(p, "rb") as f:
            d = pickle.load(f)
        us.append(d["unsteered"])
        st.append(d["steered"])
        ids.extend(d["puzzle_ids"])
    return np.concatenate(us), np.concatenate(st), ids


def run_sharded(
    heldout: pd.DataFrame,
    shard_size: int,
    num_workers: int,
    torch_threads: int,
    resume: bool,
    log_path: Path,
    out_dir: Path,
    meta_extra: dict,
) -> float:
    out_dir.mkdir(parents=True, exist_ok=True)
    meta_path = out_dir / "run_meta.json"
    n = len(heldout)
    shards = []
    for start in range(0, n, shard_size):
        end = min(start + shard_size, n)
        shard_df = heldout.iloc[start:end]
        sid = start // shard_size
        ckpt = out_dir / f"shard_{sid:04d}.pkl"
        if resume and ckpt.is_file():
            continue
        shards.append(
            (
                sid,
                shard_df["PuzzleId"].tolist(),
                pickle.dumps(shard_df, protocol=pickle.HIGHEST_PROTOCOL),
                torch_threads,
                str(out_dir),
            )
        )

    meta = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "n_puzzles": n,
        "shard_size": shard_size,
        "num_workers": num_workers,
        "torch_threads_per_worker": torch_threads,
        "pending_shards": len(shards),
        **meta_extra,
    }
    meta_path.write_text(json.dumps(meta, indent=2))

    if not shards:
        with log_path.open("a") as lf:
            lf.write(json.dumps({"status": "resume_complete", **meta}) + "\n")
        return 0.0

    ctx = mp.get_context("spawn")
    t0 = time.perf_counter()
    with log_path.open("a") as lf:
        lf.write(f"Running {len(shards)} shards with {num_workers} workers\n")
        with ctx.Pool(processes=num_workers) as pool:
            for res in pool.imap_unordered(_shard_worker, shards):
                lf.write(json.dumps(res) + "\n")
                lf.flush()
                print(json.dumps(res), flush=True)

    wall = time.perf_counter() - t0
    meta["shard_wall_sec"] = wall
    meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
    meta_path.write_text(json.dumps(meta, indent=2))
    return wall


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", type=int, default=0, help="Throughput test cap (head of held-out set)")
    parser.add_argument("--subset", type=int, default=0, help=f"Random subset size (default off; use {SUBSET_SIZE_DEFAULT})")
    parser.add_argument("--subset-seed", type=int, default=SUBSET_SEED_DEFAULT)
    parser.add_argument("--shard-size", type=int, default=50)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--torch-threads", type=int, default=2)
    parser.add_argument("--resume", action="store_true", default=True)
    parser.add_argument("--no-resume", action="store_false", dest="resume")
    parser.add_argument("--output-dir", type=str, default="")
    args = parser.parse_args()

    full = load_heldout_full()
    full_n = len(full)

    if args.benchmark > 0:
        heldout = full.iloc[: args.benchmark].copy()
        run_name = f"bench_{args.benchmark}"
        meta_extra = {"mode": "benchmark", "benchmark_n": args.benchmark}
    elif args.subset > 0:
        heldout = select_subset(full, args.subset, args.subset_seed)
        run_name = f"subset_n{args.subset}_seed{args.subset_seed}"
        meta_extra = {
            "mode": "subset",
            "subset_n": args.subset,
            "subset_seed": args.subset_seed,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
            "bootstrap_seed": BOOTSTRAP_SEED,
        }
    else:
        heldout = full
        run_name = "full"
        meta_extra = {"mode": "full", "n_full_heldout": full_n}

    out_dir = Path(args.output_dir) if args.output_dir else DEFAULT_OUT / run_name
    meta_path = out_dir / "run_meta.json"
    summary_path = out_dir / "summary.json"

    missing = [p for p in (MODEL, VECTORS, NORMS, FORGOTTEN, GENERAL, HISTORIES) if not p.is_file()]
    if missing:
        print(json.dumps({"error": "missing_inputs", "paths": [str(m) for m in missing]}))
        return 2

    manifest_path = out_dir / "subset_manifest.json"
    if args.subset > 0 or args.benchmark > 0:
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            json.dumps(
                {
                    "puzzle_ids": heldout["PuzzleId"].tolist(),
                    **meta_extra,
                },
                indent=2,
            )
        )

    log_dir = REPO / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_forgotten_cpu_{run_name}.log"

    wall = run_sharded(
        heldout,
        shard_size=args.shard_size,
        num_workers=args.workers,
        torch_threads=args.torch_threads,
        resume=args.resume,
        log_path=log_path,
        out_dir=out_dir,
        meta_extra=meta_extra,
    )

    un, st, ids = merge_shards(out_dir)
    recovery_point, ci_lo, ci_hi = bootstrap_recovery_ci(un, st)
    n_fail = int((~un).sum())
    n_recovered = int((st & ~un).sum())

    resume_cmd = (
        f"python3 scripts/forgotten_cpu_sharded.py --output-dir {out_dir} "
        f"--workers {args.workers} --torch-threads {args.torch_threads} "
        f"--shard-size {args.shard_size} --resume"
    )
    if args.subset > 0:
        resume_cmd = (
            f"python3 scripts/forgotten_cpu_sharded.py --subset {args.subset} "
            f"--subset-seed {args.subset_seed} --workers {args.workers} "
            f"--torch-threads {args.torch_threads} --shard-size {args.shard_size} --resume"
        )

    summary = {
        "run_type": "independent_onnx_rerun",
        "mode": meta_extra.get("mode"),
        "n_evaluated": int(len(un)),
        "n_full_heldout_population": full_n,
        "subset_seed": args.subset_seed if args.subset > 0 else None,
        "n_baseline_unsolved": n_fail,
        "n_recovered": n_recovered,
        "recovery_pct": recovery_point,
        "recovery_ci_95": [ci_lo, ci_hi],
        "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "paper_recovery_pct": 71.7,
        "claim_holds_bar_pct": 60.0,
        "falsified_bar_pct": 50.0,
        "forgotten_verdict_line": forgotten_verdict_line(recovery_point)
        if not np.isnan(recovery_point)
        else None,
        "resume_command": resume_cmd,
        "output_dir": str(out_dir),
        "log": str(log_path),
    }

    if wall > 0 and len(un) > 0:
        summary["throughput_puzzles_per_sec"] = len(un) / wall
        summary["wall_sec"] = wall
        if meta_extra.get("mode") == "benchmark":
            summary["projected_full_8595_hours"] = full_n / summary["throughput_puzzles_per_sec"] / 3600

    summary_path.write_text(json.dumps(summary, indent=2))
    (REPO / "results" / "forgotten_subset_latest.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    mp.set_start_method("spawn", force=True)
    raise SystemExit(main())