# Environment: Lc0 T82 policy-only inference

The steering claim uses **ONNX policy inference** via `leela-interp` (`Lc0sight` on `lc0-original.onnx`), not the lc0 search binary. **Lc0 CUDA** matters for search experiments (Fig. 7) and tournaments, not for this hackathon arm.

## Python (match upstream)

- Python ≥ 3.10
- Install upstream package and deps:

```bash
pip install -e ./upstream
```

Pinned transitive dep: `leela-interp @ git+https://github.com/HumanCompatibleAI/leela-interp.git@da19a5905375570995dace848c94c794bef70347` (from upstream `pyproject.toml`).

Hackathon harness:

```bash
pip install -e ".[dev]"
```

## Determinism

```bash
export CUBLAS_WORKSPACE_CONFIG=:4096:8
```

Set by our `scripts/run_end_to_end.py` and upstream steering launchers.

## Free GPU targets

| Platform | Notes |
| --- | --- |
| Kaggle T4×2 | Good for layer-13-only sweep (~4–9 GPU-h estimated, unverified) |
| Colab free T4 | Smoke test: load ONNX + 32 puzzles |
| This cloud agent VM | **No GPU** (verified 30 Nov 2026) |

## Lc0 CUDA (reserve / search only)

If you later run upstream `bash_scripts/install_lc0.sh` + `run_search.sh`:

- lc0 **0.33**, commit **d8ce482**
- ONNX Runtime **1.22** / CUDA **12**; driver must support CUDA 12 (`nvidia-smi`)
- cuDNN 9 on `LD_LIBRARY_PATH` (e.g. `pip install nvidia-cudnn-cu12` in a dedicated venv)
- Build flags documented in upstream README when toolkit is not in `/usr/local/cuda`

**Main risk for full reproduction:** CUDA/cuDNN/ORT version skew when building lc0. **This steering harness does not require lc0 binary** if Figshare `steering.tar.gz` + ONNX model are present.

## Layout after data fetch

See `docs/FIGSHARE_ARTIFACTS.md` and upstream `README.md` “Expected directory layout”. Paths are relative to repo root; ONNX and pickles sit at root; `data/` holds CSV/PGN; `results/steering/` holds sweep outputs.

## Smoke test (when GPU available)

```bash
python scripts/smoke_gpu.py --model-path lc0-original.onnx --puzzles-csv data/puzzles.csv --n-puzzles 16
```

Logs go to `logs/smoke_gpu_*.log`.