# Leela layer-13 steering reproduction

**Build category:** Open artifact.

**Dataset license:** GPL-3.0. This repository, and the Hub dataset of its logs, traces, and results, are GPL-3.0, the same license as `LICENSE` and upstream `hartigel/leela-logit-lens` (GPLv3; see `UPSTREAM.md`). The authors' Figshare deposit stays CC BY 4.0, as recorded in `docs/FIGSHARE_ARTIFACTS.md`.

This entry reproduces one claim family: opponent-threat steering after layer 13 (arXiv [2508.21380](https://arxiv.org/abs/2508.21380), hackathon claim row 32; Fig. 6 right, §3.3, App. O). The paper reports **92.43 ± 0.25%** held-out solve versus **88.6%** unsteered and about **89%** for random directions, and **71.7%** recovery of **8,595** held-out forgotten puzzles at **α = −0.5**. The recorded numbers meet the pre-registered **reproduced** line (baseline within ±0.5 of 88.6, steered arm within ±1.0 of 92.43) and the **claim-holds** line (the steered arm beats both random controls by at least 2 points, the 95% CIs do not overlap, and forgotten recovery is at least 60%). Thresholds are fixed in `PREREGISTRATION.md`.

## Results

Numeric rows match `results/RESULTS_TABLE.md`. Exact JSON: `results/modal_independent/results_table.json`. No figures below were recomputed for this page.

| Claim component | Paper | Recorded | 95% CI | How it was produced | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Salvaged Modal pickle (ledger `ran_ok` 0) | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Salvaged Modal pickle; Figshare steering vector | Mean of 200 half-splits; sd across splits |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Modal ONNX; Figshare `random_v*` cache | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Modal ONNX; fixed α | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Modal ONNX; Figshare steering vector | ≥60% |

## Verdict

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43) | **Yes** — B0 88.56; M 92.425 ± 0.245 |
| **Falsified-as-stated** (M exceeds the better of B1 and B2 by ≤1 pt, or 95% CIs overlap, or forgotten <50%) | **No** — M − B1 = 3.46 pp, M − B2 = 3.97 pp; M bootstrap CI [91.93, 92.97] overlaps neither B1 [88.80, 89.13] nor B2 [88.07, 88.85]; forgotten 71.68% ≥ 50% |
| **Claim holds** (M beats both B1 and B2 by ≥2 pp with non-overlapping CIs, and forgotten ≥60%) | **Yes** — margins 3.46 and 3.97 pp, CIs separated, forgotten 71.68% ≥ 60% |
| **Inconclusive** | **No** |

### Provenance of the recorded numbers

The opponent-threat steering vector and the layer-mean norm are the authors' Figshare caches, `gradient_vectors.pkl` and `layer_mean_norms.pkl` in the steering deposit. They were not recomputed from CCRL. The worker loads them in `modal/leela_independent_runs.py` (`ConfigWorker.setup`). The same cache supplies the B1 `random_v*` directions. B2 directions are the exception: this harness samples them from a layer-13 activation covariance (`src/leela_repro/covariance_vectors.py`).

M and B0 puzzle outcomes were salvaged from earlier Modal run pickles (`leela-repro-outputs:/layer13_rerun/` into `leela-repro-artifacts:/independent_runs/`). The final ledger's layer-13 job shows `ran_ok` 0, `already` 613, and `elapsed_sec` 0. The salvage step in that same ledger uploaded 0 files and skipped 53 already present (`results/modal_independent/ledger_summary.json`).

Those salvaged puzzle outcomes are bit-identical to the authors' `sweep.pkl.gz`: 0 per-puzzle PV disagreements on B0 and all 12 M strengths (`docs/PROVENANCE_M_B0.md`, `results/modal_independent/provenance_m_b0.json`). The held-out mean is then one deterministic function of that table, under the upstream protocol (200 half-splits, seed 0, file-name order for ties). M = 92.425% against the paper's 92.43% is that statistic at three decimals. It is not a result chosen among runs.

M is the mean of those 200 half-splits. The sd 0.245 is the sample standard deviation of the 200 split scores (`heldout_sd`, `ddof=1`, in `src/leela_repro/heldout.py`). It is not a standard deviation across runs.

### Modal evidence

| Role | App ID | Log record in this repo |
| --- | --- | --- |
| B0 | `ap-BQ74FY1OyJosYh2np8IcnU` | Started 18:05 UTC. Recorded line: `Baseline PV: 88.6%`. |
| M | `ap-jDRCmlY4f0rVbZc5wKYwca` | Started 18:15 UTC. Recorded lines: `[1/612]` through `[12/612]` for `threats_opponent_ph`. |

The excerpts are written in [`docs/PROVENANCE_M_B0.md`](docs/PROVENANCE_M_B0.md) and [`results/modal_independent/provenance_m_b0.json`](results/modal_independent/provenance_m_b0.json). The full Modal logs are not files in this repository. Read them with:

```bash
modal app logs ap-BQ74FY1OyJosYh2np8IcnU
modal app logs ap-jDRCmlY4f0rVbZc5wKYwca
```

A later T4 check, `ap-dXzD1Qc0AkXRZWFqDcjOgu`, matched the salvaged B0 pickle and the M pickle at s=−0.5 on all 10,000 puzzles (`results/modal_independent/verify_m_b0.json`). The sharded app `ap-CGrr0PwUOtMO9HJ84NSeJX` reused those pickles and did not re-evaluate M or B0.

### Scope against the preregistration

**B2** used a fixed strength, α = −0.5 times the layer-mean norm, on each of 50 covariance directions. It did not use the 12-strength cross-validation used for M. The recorded protocol string is `fixed strength -0.5 x layer mean norm (not 12-strength CV)` in `results/modal_independent/results_table.json`. The preregistration's uncertainty section specifies 200 CV splits for the claim protocol (`PREREGISTRATION.md`).

**B3** (best non-safety concept at layer 13) was preregistered and has no independent result, so it is absent from the table above. `layer13_configs` is B0, M, and B1; `b2_configs` is the fixed-α covariance arm; the ledger jobs are salvage, layer13, prepare_b2, b2, and forgotten. The only B3 figure in the tree is a CPU re-analysis of the author sweep: `threats_t_ph` at 90.8322% (`traces/20261130T090257Z_verify_sweep.json`). `src/leela_repro/sweep_analysis.py` labels that path `artifact_consistency_check`, so it is not reported as a reproduction.

**One claim family.** Row 32 is the only claim reproduced here: layer-13 opponent-threat steering, including forgotten-set recovery at α = −0.5. Probing, activation patching, head ablation, and search are other Figshare bundles (`docs/FIGSHARE_ARTIFACTS.md`) and were not run.

### Modal cost and wall time

No file in this repository records a dollar cost or a wall-clock of about 2 hours. `results/modal_independent/ledger_summary.json` records a $60 cap and an orchestrator window from 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z. The figures $13.95 metered, $0.00 billed, about 2 hours, and about 15.5 hours sequential are unsourced.

## Re-run on Modal

```bash
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
modal run modal/leela_independent_runs.py::aggregate
```

Configs are content-hashed, so a rerun resumes instead of repeating finished work. Provenance of the recorded B0 and M pickles is in [`docs/PROVENANCE_M_B0.md`](docs/PROVENANCE_M_B0.md).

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
| `results/modal_independent/` | Recorded Modal results |
| `logs/`, `traces/` | Submission logs + JSON traces (`docs/TRACE_LAYOUT.md`) |
| `space/README.md` | Space card: build category, dataset license, verdict |

## Arms (layer 13)

See `PREREGISTRATION.md`. The recorded Modal run covers **M**, **B0**, **B1**, **B2**, and the full forgotten set. **B3** was preregistered and was not run on Modal. Re-analysis of the author `sweep.pkl.gz` is an artifact check only.

## Upstream

- **Pinned:** [hartigel/leela-logit-lens](https://github.com/hartigel/leela-logit-lens) @ `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f` → `upstream/`
- **Figshare:** [10.6084/m9.figshare.29959928](https://doi.org/10.6084/m9.figshare.29959928)

## Out of scope

- Master Key (arXiv 2604.06377) — reserve only

## Author's note

*(Empty. Jerry writes this section in his own words: why this paper, and what was confusing.)*
