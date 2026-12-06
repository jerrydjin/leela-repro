# Leela layer-13 steering reproduction

**Build category:** Open artifact.

**Dataset license:** GPL-3.0. This repository, and the Hub dataset of its logs, traces, and results, are GPL-3.0, the same license as `LICENSE` and upstream `hartigel/leela-logit-lens` (GPLv3; see `UPSTREAM.md`). The authors' Figshare deposit stays CC BY 4.0, as recorded in `docs/FIGSHARE_ARTIFACTS.md`.

This entry is inference on the authors' released steering vectors. It does not retrain the method, and it does not recompute the concept gradients from CCRL.

It covers one claim family: opponent-threat steering after layer 13 (arXiv [2508.21380](https://arxiv.org/abs/2508.21380), hackathon claim row 32; Fig. 6 right, §3.3, App. O). The paper reports **92.43 ± 0.25%** held-out solve versus **88.6%** unsteered and about **89%** for random directions, and **71.7%** recovery of **8,595** held-out forgotten puzzles at **α = −0.5**. The recorded numbers meet the pre-registered numeric lines in `PREREGISTRATION.md`. A clean Modal rerun on 2026-12-06 (`ap-in0qQopWPIiwtTK1qGthu4`) recomputed B0 and all 12 M strengths from freshly downloaded Figshare inputs and gave the same held-out mean as the authors' notebook, 92.4252%. B1, B2, and the forgotten set were not part of that rerun.

## Results

Numeric rows match `results/RESULTS_TABLE.md`. Exact JSON: `results/modal_independent/results_table.json`. No figures below were recomputed for this page.

| Claim component | Paper | Recorded | 95% CI | How it was produced | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Clean Modal rerun 2026-12-06: `88.56`. Same as the 09:02 trace and the earlier pickle | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Clean Modal rerun 2026-12-06: `92.42519999999999` ± `0.24530354491064474`. Equal to the authors' notebook value | Mean of 200 half-splits; sd across splits |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Modal aggregate `88.96511999999998`. Sweep trace is `88.96487` | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Modal volume pkls. Ledger names 44 of 50 | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Ledger forgotten job. Matches the notebook's 71.681210. Absent from the 09:02 trace | ≥60% |

## Verdict

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43) | **Yes** — the clean Modal rerun from fresh Figshare inputs gives B0 88.56 and M 92.425 ± 0.245 (`traces/20261206T000911Z_clean_modal_rerun_m_b0.json`) |
| **Falsified-as-stated** (M exceeds the better of B1 and B2 by ≤1 pt, or 95% CIs overlap, or forgotten <50%) | **No** — M − B1 = 3.46 pp, M − B2 = 3.97 pp; M bootstrap CI [91.93, 92.97] overlaps neither B1 [88.80, 89.13] nor B2 [88.07, 88.85]; forgotten 71.68% ≥ 50% |
| **Claim holds** (M beats both B1 and B2 by ≥2 pp with non-overlapping CIs, and forgotten ≥60%) | **Yes, with a caveat** — margins 3.46 and 3.97 pp, CIs separated, forgotten 71.68% ≥ 60%. M is from the clean rerun. B1, B2, and forgotten come from the earlier Modal run and were not rerun cleanly |
| **Inconclusive** | **No** |

### Provenance of the recorded numbers

This is inference on the authors' released vectors (`gradient_vectors.pkl` and `layer_mean_norms.pkl`), loaded by `ConfigWorker.setup`. It is not a retraining, and the concept gradients were not recomputed from CCRL. B2 directions are the exception: this harness samples them from a layer-13 activation covariance (`src/leela_repro/covariance_vectors.py`).

**Where 92.4252 comes from.** `traces/20261130T090257Z_verify_sweep.json` is timestamped `2026-11-30T09:02:57Z`, mode `verify_sweep`. `scripts/run_end_to_end.py` writes that trace from `analyze_released_sweep`, which loads the authors' `sweep.pkl.gz` and sets `M_heldout_mean_pct` to `100 * heldout_mean` over 200 half-splits, seed 0 (`src/leela_repro/sweep_analysis.py`, `src/leela_repro/heldout.py`). The stored float is `92.42519999999999`. The sd float is `0.24530354491064474`. At the pinned commit, `upstream/notebooks/paper_numbers.ipynb` prints `100 * threats["heldout_mean"]` with `check()`, which formats to 4 decimals, so the log line is `computed 92.4252`. The same cell prints the sd as `computed 0.2453`. A later notebook output shows `92.425200` and `0.245304`. Those are the same floats. The Modal apps cited for B0 and M started at 18:05 and 18:15 UTC that day, after this trace. `results/modal_independent/results_table.json` stores the identical M floats. That float match alone did not show a fresh Modal computation. The clean rerun below does.

The final ledger's layer-13 job shows `ran_ok` 0, `already` 613, and `elapsed_sec` 0 (`results/modal_independent/ledger_summary.json`). The salvage step in that ledger uploaded 0 files and skipped 53 already present. Those M and B0 pickles were salvaged from earlier apps. The clean rerun does not use them.

**Clean Modal rerun (2026-12-06).** App `ap-in0qQopWPIiwtTK1qGthu4` ran from 00:09:13 to 00:13:31 UTC on T4 (`modal/clean_rerun_m_b0.py`, repo commit `85a7e867c8ca14d86f7dcfd0198d14b81c695312`). It downloaded `lc0-original.onnx`, `puzzles.csv`, and `steering.tar.gz` from Figshare onto a new volume (`leela-clean-rerun-20261206`), checked each MD5 against the pinned value, and recorded each sha256 in the trace. Only `gradient_vectors.pkl` and `layer_mean_norms.pkl` were extracted; `sweep.pkl.gz` was not. No earlier volume was mounted and no earlier result pickle was read. It ran `evaluate_steered` for B0 and all 12 M strengths on the 10,000 puzzles and stored every per-puzzle outcome in `traces/20261206T000911Z_clean_modal_rerun_m_b0.json`. `scripts/aggregate_clean_rerun.py` then applied the vendored upstream `heldout()` (200 half-splits, seed 0) on CPU and wrote `results/clean_rerun/20261206T000911Z_summary.json`. Results, verbatim: B0 `88.56`; M held-out mean `92.42519999999999`, sd `0.24530354491064474`, most-selected strength −0.5 (`92.46` full-set). The difference from the recorded 92.4252 / 0.2453 / 88.56 is 0.0 for all three. Puzzle by puzzle, all 13 fresh rows equal the corresponding rows of the authors' `sweep.pkl.gz` (0 disagreements out of 130,000). This rerun covers B0 and M only. B1, B2, and the forgotten set were not rerun.

M is the mean of those 200 half-splits. The sd 0.245 is the sample standard deviation of the 200 split scores (`heldout_sd`, `ddof=1`). It is not a standard deviation across runs.

**Identity check that is actually numeric.** `results/modal_independent/verify_m_b0.json` compares a fresh T4 `evaluate_steered` with the salvaged pickles for two configs only: unsteered B0 (`88.56` vs `88.56`, 0 disagreements out of 10,000) and M at s=−0.5 (`92.46` vs `92.46`, 0 disagreements out of 10,000). It does not compare the other 11 M strengths. The earlier all-12 bit-identity sentence was withdrawn. The clean rerun now supplies that check: `results/clean_rerun/20261206T000911Z_summary.json` stores a per-puzzle disagreement count against `sweep.pkl.gz` for B0 and each of the 12 M strengths, and every count is 0.

### Modal evidence

| Role | App ID | Log record in this repo |
| --- | --- | --- |
| B0 | `ap-BQ74FY1OyJosYh2np8IcnU` | Started 18:05 UTC. Recorded line: `Baseline PV: 88.6%`. |
| M | `ap-jDRCmlY4f0rVbZc5wKYwca` | Started 18:15 UTC. Recorded lines: `[1/612]` through `[12/612]` for `threats_opponent_ph`. |
| Clean rerun, B0 and 12 M strengths | `ap-in0qQopWPIiwtTK1qGthu4` | `traces/20261206T000911Z_clean_modal_rerun_m_b0.json` (inputs, hashes, timestamps, per-puzzle outcomes) and `results/clean_rerun/20261206T000911Z_summary.json` |

The excerpts are written in [`docs/PROVENANCE_M_B0.md`](docs/PROVENANCE_M_B0.md) and [`results/modal_independent/provenance_m_b0.json`](results/modal_independent/provenance_m_b0.json). The full Modal logs are not files in this repository. Read them with:

```bash
modal app logs ap-BQ74FY1OyJosYh2np8IcnU
modal app logs ap-jDRCmlY4f0rVbZc5wKYwca
```

A later T4 check, `ap-dXzD1Qc0AkXRZWFqDcjOgu`, is the two-config comparison in `results/modal_independent/verify_m_b0.json` (B0 and M at s=−0.5 versus the salvaged pickles). The sharded app `ap-CGrr0PwUOtMO9HJ84NSeJX` reused those pickles and did not re-evaluate M or B0.

### Scope against the preregistration

**B1.** Two stored means, one displayed value. The 09:02 author-sweep trace has `B1_mean_pct` `88.96487` and CI `[88.79742445685405, 89.13231554314596]`. `results_table.json` has `88.96511999999998` and CI `[88.79769052108549, 89.13254947891448]`. The gap is 0.00025 percentage points. Both CIs are the same t-interval on 50 vector means (`ci_across_vectors` and `_ci_across_vectors`), so the shift follows the means. The trace reads `sweep.pkl.gz`. The table reads Modal `by_name` pickles; the provenance record says 560 of 600 B1 configs were `sharded_eval`. For M, the two pipelines stored the same float, so M's tie-break agreed. For B1, either the puzzle rows differ or the within-cell row order differs. This repo has no per-vector series, so the 0.00025 pp gap is not assigned to a named vector. Rounded to 3 decimals both means are 88.965%, which is the figure in the table, taken from `results_table.json`.

**B2** used a fixed strength, α = −0.5 times the layer-mean norm, on each of 50 covariance directions (`cov_v0` through `cov_v49`). It did not use the 12-strength cross-validation used for M. The recorded protocol string is `fixed strength -0.5 x layer mean norm (not 12-strength CV)`. The ledger's b2 job records `total` 50, `already` 1, `ran_ok` 43, and `errors` 0. It has no `skipped` field and no per-config names. `50 - 1 - 43 - 0 = 6` configs are absent from those counters. `results_table.json` reports `present.B2` 50, so all 50 files existed when the table was built. Which 6 the ledger omitted is not in this repo. The current runner's only other counter is `skipped` (the worker found the hash already present). That key is not in the saved ledger, so it is not evidence those 6 were skipped.

**B3** has no config. `layer13_configs` builds B0, M, and B1. `b2_configs` builds the 50 fixed-α covariance directions. Nothing in `modal/leela_independent_runs.py` constructs a B3 config, and this change does not add one. The only B3 figure in the tree is a CPU re-analysis of the author sweep: `threats_t_ph` at 90.8322% (`traces/20261130T090257Z_verify_sweep.json`). `sweep_analysis.py` labels that path `artifact_consistency_check`.

**One claim family.** Row 32 is the only claim reproduced here: layer-13 opponent-threat steering, including forgotten-set recovery at α = −0.5. Probing, activation patching, head ablation, and search are other Figshare bundles (`docs/FIGSHARE_ARTIFACTS.md`) and were not run.

### Modal cost and wall time

No file in this repository records a dollar cost or a wall-clock of about 2 hours for the earlier run. `results/modal_independent/ledger_summary.json` records a $60 cap and an orchestrator window from 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z. The figures $13.95 metered, $0.00 billed, about 2 hours, and about 15.5 hours sequential are unsourced. Modal's billing report, read on 2026-12-06, shows $13.91 metered for apps named `leela-independent-repro-jerrydjin`, and $0.28 for the clean rerun app `ap-in0qQopWPIiwtTK1qGthu4`.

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

5. **Clean Modal rerun of B0 and M** (fresh Figshare inputs, new volume), then the CPU held-out aggregate:

```bash
modal run modal/clean_rerun_m_b0.py --repo-commit $(git rev-parse HEAD) --out traces/<run>.json
python scripts/aggregate_clean_rerun.py traces/<run>.json --out results/clean_rerun/<run>_summary.json --authors-sweep results/steering/sweep.pkl.gz
```

6. **Modal independent rerun** — same commands as above:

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
| `modal/clean_rerun_m_b0.py`, `scripts/aggregate_clean_rerun.py`, `results/clean_rerun/` | Clean B0/M rerun and its held-out aggregate |
| `logs/`, `traces/` | Submission logs + JSON traces (`docs/TRACE_LAYOUT.md`) |
| `space/README.md` | Space card: build category, dataset license, verdict |

## Arms (layer 13)

See `PREREGISTRATION.md`. The recorded table covers **M**, **B0**, **B1**, **B2**, and the forgotten set. **B3** has no config and was not run. Re-analysis of the author `sweep.pkl.gz` is an artifact check. The M held-out mean in that check is the same float as the table.

## Upstream

- **Pinned:** [hartigel/leela-logit-lens](https://github.com/hartigel/leela-logit-lens) @ `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f` → `upstream/`
- **Figshare:** [10.6084/m9.figshare.29959928](https://doi.org/10.6084/m9.figshare.29959928)

## Out of scope

- Master Key (arXiv 2604.06377) — reserve only

## Author's note

*(Empty. Jerry writes this section in his own words: why this paper, and what was confusing.)*
