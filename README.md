# Leela layer-13 steering reproduction

This is an independent reproduction of opponent-threat steering after layer 13 (arXiv [2508.21380](https://arxiv.org/abs/2508.21380), hackathon claim row 32). The paper reports **92.43 ± 0.25%** held-out solve versus **88.6%** unsteered and about **89%** for random directions, and **71.7%** recovery of **8,595** held-out forgotten puzzles at **α = −0.5**. The Modal T4 rerun meets the pre-registered **reproduced** line (baseline within ±0.5 of 88.6, steered arm within ±1.0 of 92.43) and the **claim-holds** line (the steered arm beats both random controls by at least 2 points, the 95% CIs do not overlap, and forgotten recovery is at least 60%). It is not falsified-as-stated and not inconclusive. Thresholds are fixed in `PREREGISTRATION.md`.

## Results

Copied from `results/RESULTS_TABLE.md`. Exact JSON: `results/modal_independent/results_table.json`. No figures below were recomputed for this page.

| Claim component | Paper | Independent Modal (T4) | 95% CI | Run type | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Independent ONNX on Modal | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Independent ONNX on Modal | Within ±1.0 of 92.43; most-selected strength −0.5 |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Independent ONNX on Modal | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Independent ONNX on Modal | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Independent ONNX on Modal | ≥60% |

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43) | **Yes** — B0 88.56; M 92.425 ± 0.245 |
| **Falsified-as-stated** (M exceeds the better of B1 and B2 by ≤1 pt, or 95% CIs overlap, or forgotten <50%) | **No** — M − B1 = 3.46 pp, M − B2 = 3.97 pp; M bootstrap CI [91.93, 92.97] overlaps neither B1 [88.80, 89.13] nor B2 [88.07, 88.85]; forgotten 71.68% ≥ 50% |
| **Claim holds** (M beats both B1 and B2 by ≥2 pp with non-overlapping CIs, and forgotten ≥60%) | **Yes** — margins 3.46 and 3.97 pp, CIs separated, forgotten 71.68% ≥ 60% |
| **Inconclusive** | **No** |
| **Modal spend** (leela-* only, 30 Nov 2026) | **$13.95** metered; workspace **billed $0.00** (credits applied). Cap $60. |

## Re-run on Modal

```bash
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
modal run modal/leela_independent_runs.py::aggregate
```

The recorded run cost **$13.95** total on T4, sharded across up to 20 containers. Configs are content-hashed, so a rerun resumes instead of repeating finished work. Wall time was about 2 hours, versus about 15.5 hours sequential.

B0 and M were produced by Modal `evaluate_steered` runs. Provenance, including the later T4 recompute that matched all 10,000 puzzles, is in [`docs/PROVENANCE_M_B0.md`](docs/PROVENANCE_M_B0.md).

## Quick start

```bash
git submodule update --init upstream
pip install -e ./upstream
pip install -e .
```

CPU checks (no GPU, no Modal) are `ruff`, `pyright`, and `pytest` via `uv`. See `.github/workflows/ci.yml`. Pyright runs in standard mode on `src/` and `tests/`; `src/leela_repro/sweep_analysis.py` is excluded because current pandas stubs mis-type boolean DataFrame indexing.

1. Fetch minimum Figshare files (checksums in `manifests/figshare_29959928_minimum.json`):

```bash
python3 scripts/fetch_figshare.py
```

2. **Artifact consistency check** (author `sweep.pkl.gz`, CPU — **not** counted as reproduction):

```bash
python3 scripts/run_end_to_end.py verify-sweep
```

3. **Supplementary CPU forgotten subset** (ONNX rerun): fixed **n=1000**, **seed=42** held-out forgotten puzzles @ α=−0.5. The pre-registered full forgotten result is the Modal row in the table above (8,595 puzzles).

```bash
python3 scripts/forgotten_cpu_sharded.py --subset 1000 --subset-seed 42 --workers 2 --torch-threads 2 --shard-size 50
# Resume: same command with --resume (default)
```

Subset output: `results/forgotten_subset_latest.json`, manifest in `subset_n1000_seed42/`. Full CPU run, if repeated locally: `results/forgotten_full_latest.json`.

4. **GPU smoke** (free Colab / Kaggle):

```bash
python scripts/smoke_gpu.py
python scripts/run_end_to_end.py run-layer13
python scripts/run_end_to_end.py forgotten
```

5. **Modal independent rerun** — same commands as above:

```bash
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
modal run modal/leela_independent_runs.py::aggregate
```

## Layout

| Path | Purpose |
| --- | --- |
| `scripts/run_end_to_end.py` | CPU artifact-check entry |
| `src/leela_repro/` | Held-out analysis, bootstrap CIs, verdict |
| `docs/` | Figshare inventory, Lc0 env, provenance, Modal sharding |
| `modal/leela_independent_runs.py` | Sharded Modal rerun and `aggregate` |
| `results/modal_independent/` | Recorded independent results |
| `logs/`, `traces/` | Submission logs + JSON traces (`docs/TRACE_LAYOUT.md`) |

## Arms (layer 13)

See `PREREGISTRATION.md`. The independent Modal run covers **M**, **B0**, **B1**, **B2**, and the full forgotten set. Re-analysis of the author `sweep.pkl.gz` is an artifact check only.

## Upstream

- **Pinned:** [hartigel/leela-logit-lens](https://github.com/hartigel/leela-logit-lens) @ `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f` → `upstream/`
- **Figshare:** [10.6084/m9.figshare.29959928](https://doi.org/10.6084/m9.figshare.29959928)

## Out of scope

- `interpretableintelligence` / Interpretable Intelligence work
- Master Key (arXiv 2604.06377) — reserve only
- Publishing the Hugging Face Space (Michael)
