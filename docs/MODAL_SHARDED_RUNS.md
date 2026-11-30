# Modal sharded independent rerun

Workspace `jerrydjin`. GPU: T4 ($0.59/h). Spend cap: **$60** (count `leela-*` apps only). Do not touch `ii-*` or `inkling-*` apps or volumes.

Each `(vector, layer, strength)` config is one Modal function call, mapped over **20 T4 containers**. Results are written to the `leela-repro-artifacts` volume under `/independent_runs/`, keyed by a stable SHA-256 prefix of the canonical config JSON. Existing hashes are skipped, so a run can resume.

## One-command launch

```bash
export PATH="/workspace/modal-venv/bin:$PATH"
# MODAL_TOKEN_ID / MODAL_TOKEN_SECRET must already be in the environment
cd /workspace/ml-intern-repro/leela-repro
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
```

`--detach` keeps the orchestrator and workers running if the local client dies. Parallelism is 20 T4 containers.

## How to check progress

```bash
modal app list                          # find the live leela-independent-repro-jerrydjin app id
modal app logs <app-id>                 # orchestrator + worker logs
modal volume get leela-repro-artifacts /independent_runs/progress.json .
modal volume ls leela-repro-artifacts /independent_runs/configs
```

`progress.json` includes completed count, configs/min, and ETA. `ledger.json` is written when the orchestrator finishes.

## How to aggregate the table with CIs

```bash
modal run modal/leela_independent_runs.py::aggregate
```

This reads `/independent_runs/by_name/` on the volume, runs the official 200-split held-out protocol (seed 0), 1000-resample bootstrap CIs over puzzles, and a t-interval across the 50 B1/B2 vectors, then writes `/independent_runs/results_table.json` and prints it. It does not invent numbers for arms that are still pending.

## Layout on `leela-repro-artifacts`

```
/independent_runs/configs/{hash}.pkl
/independent_runs/configs/{hash}.meta.json
/independent_runs/by_name/{human_name}.pkl    # baseline.pkl, threats_opponent_ph_L13_s-0.5.pkl, ...
/independent_runs/progress.json
/independent_runs/salvage.json
/independent_runs/ledger.json
/independent_runs/b2/vectors.pkl
/independent_runs/results_table.json
```

Input artifacts (`lc0-original.onnx`, `data/puzzles.csv`, Figshare gradient caches, …) stay at the volume root and are mounted **read-only** in workers. Result writes use `Volume.batch_upload` so concurrent containers cannot clobber the input tree.

## Results and provenance

After the run finishes:

```bash
modal run modal/leela_independent_runs.py::aggregate
```

The table with CIs is written to `/independent_runs/results_table.json` and copied into `results/modal_independent/`. B0/M provenance (salvage vs a fresh T4 recompute) is in `docs/PROVENANCE_M_B0.md`.
