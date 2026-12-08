---
title: Leela layer-13 steering reproduction
emoji: ♟
colorFrom: gray
colorTo: blue
sdk: static
app_file: index.html
pinned: false
license: gpl-3.0
---

# Leela layer-13 steering reproduction

This Space reproduces one claim family from arXiv [2508.21380](https://arxiv.org/abs/2508.21380) (hackathon claim row 32): opponent-threat steering after layer 13 on Lc0 T82 (Fig. 6 right, §3.3, App. O).
It is inference on the authors' released steering vectors (`gradient_vectors.pkl`, `layer_mean_norms.pkl`) plus re-sampled layer-13 activation-covariance directions (B2); it is not a retraining, concept gradients were not recomputed from CCRL, and B3 was not run.
Clean Modal T4 reruns from fresh Figshare inputs give B0 **88.56%**, M **92.425 ± 0.245%**, B1 **88.965%**, B2 **88.455%**, and forgotten-puzzle recovery **71.68%** of 8,595 puzzles, meeting the pre-registered Reproduced and Claim holds lines.

**Build category:** Open artifact. The GPU inference runs executed on Modal (workspace `jerrydjin`, T4 GPUs; earlier ledger records a $60 cap; clean reruns ran in apps `ap-in0qQopWPIiwtTK1qGthu4` and `ap-q9Vj9M65AzaVhdo9BQxwBM`).

**Dataset license:** GPL-3.0. Logs, traces, and results from this reproduction are GPL-3.0, the same license as the harness and upstream `hartigel/leela-logit-lens` (GPLv3). The authors' Figshare deposit stays CC BY 4.0.

## What is in this Space

| Required item | Path in this Space | Notes |
| --- | --- | --- |
| **Code** (one end-to-end script) | `run_end_to_end.py`, `leela_repro/`, `scripts/`, `modal/` | Single CPU command (`python run_end_to_end.py`) recomputes B0, M, B1, B2, and forgotten statistics from bundled traces; `modal/` holds the reference GPU scripts that produced the traces. Source repo: [jerrydjin/leela-repro](https://github.com/jerrydjin/leela-repro). |
| **Environment** (pinned) | `requirements.txt` | Exact Python 3.11 `==` pins exported from `uv.lock` for `run_end_to_end.py` (CPU-only). Full repo also includes `pyproject.toml`, `uv.lock`, and `environment.yml`. |
| **Results** (paper's number vs ours) | `results/RESULTS_TABLE.md`, `results/clean_rerun/`, `results/modal_independent/`, `results/forgotten_cpu/` | Clean Modal rerun summaries (`20261206T000911Z_summary.json`, `20261206T011622Z_summary.json`), earlier Modal table (`results_table.json`), and CPU forgotten summaries (`forgotten_full_latest.json`, `forgotten_subset_latest.json`). |
| **Logs** (incl. failed runs) | `logs/`, `logs/archive/` | Includes `logs/20261130_modal_auth_blocked.json`, `logs/forgotten_full_8595.log`, and 30 archived logs in `logs/archive/` (including the libGL smoke failure, the interrupted first launch of the B1/B2/forgotten rerun, and earlier failed/aborted runs). |
| **Verdict + short reason** | [Verdict](#verdict), `PREREGISTRATION.md` | Pre-registered verdict criteria and assessment below. |
| **Agent trace** (link to a Hub dataset) | [Agent trace](#agent-trace), `traces/` | Published at [jerrydjin/leela-repro-agent-traces](https://huggingface.co/datasets/jerrydjin/leela-repro-agent-traces) (same files in this GitHub repo under `hub/leela-repro-agent-traces/`). Bundled per-run JSON traces are in `traces/`. |

## Results

All recorded numbers below come from `results/clean_rerun/20261206T000911Z_summary.json`, `results/clean_rerun/20261206T011622Z_summary.json`, and `results/RESULTS_TABLE.md`. Run `python run_end_to_end.py` inside this Space directory to recompute them on CPU from `traces/`.

| Claim component | Paper | Recorded (ours) | 95% CI | How it was produced | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Clean Modal rerun 2026-12-06: `88.56`. Same as the 09:02 trace and the earlier pickle | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Clean Modal rerun 2026-12-06: `92.42519999999999` ± `0.24530354491064474`. Equal to the authors' notebook value | Mean of 200 half-splits; sd across splits |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Clean Modal rerun 2026-12-06: `88.96511999999998`. The 09:02 sweep trace has `88.96487` (4 puzzle flips, see below) | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Clean Modal rerun 2026-12-06: `88.4552`, 50 of 50 configs, directions re-sampled in the run | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Clean Modal rerun 2026-12-06: `71.68121000581733`. Matches the notebook's 71.681210 | ≥60% |

## Verdict

| Line | Assessment |
| --- | --- |
| Paper | 92.43 ± 0.25% held-out vs 88.6% unsteered; ~89% random; 71.7% of 8,595 forgotten puzzles at α = −0.5 |
| Recorded | B0 **88.56%**; M **92.425 ± 0.245%**; B1 **88.965%**; B2 **88.455%**; forgotten **71.68%** |
| Reproduced | **Yes** — a clean Modal rerun from fresh Figshare inputs gives B0 88.56 and M 92.425 ± 0.245: B0 within ±0.5 of 88.6, M within ±1.0 of 92.43 |
| Claim holds | **Yes** — M beats B1 and B2 by 3.46 pp and 3.97 pp with separated 95% CIs; forgotten 71.68% ≥ 60%. M, B0, B1, B2, and forgotten all come from clean Modal reruns on fresh Figshare inputs. Scope: inference on the authors' released vectors, B3 not run |
| Falsified-as-stated | **No** |
| Inconclusive | **No** |

## Provenance and clean Modal reruns

The headline M = 92.425% equals the authors' notebook value, and a clean Modal rerun reproduces it. `traces/20261130T090257Z_verify_sweep.json` at `2026-11-30T09:02:57Z` stores `92.42519999999999` and sd `0.24530354491064474` from `analyze_released_sweep` on the authors' `sweep.pkl.gz` (200 half-splits, seed 0). `paper_numbers.ipynb` prints that mean as `computed 92.4252`. The Modal apps for B0 and M started at 18:05 and 18:15 UTC, after that trace. `results_table.json` stores the same M floats. The final ledger's layer-13 job shows `ran_ok` 0, because those M and B0 pickles were salvaged.

**Clean Modal rerun (2026-12-06).** App `ap-in0qQopWPIiwtTK1qGthu4` ran from 00:09:13 to 00:13:31 UTC on T4 (`modal/clean_rerun_m_b0.py`, repo commit `85a7e867c8ca14d86f7dcfd0198d14b81c695312`). It downloaded `lc0-original.onnx`, `puzzles.csv`, and `steering.tar.gz` from Figshare onto a new volume (`leela-clean-rerun-20261206`), checked each MD5 against the pinned value, and recorded each sha256 in the trace. Only `gradient_vectors.pkl` and `layer_mean_norms.pkl` were extracted; `sweep.pkl.gz` was not. No earlier volume was mounted and no earlier result pickle was read. It ran `evaluate_steered` for B0 and all 12 M strengths on the 10,000 puzzles and stored every per-puzzle outcome in `traces/20261206T000911Z_clean_modal_rerun_m_b0.json`. `scripts/aggregate_clean_rerun.py` then applied the vendored upstream `heldout()` (200 half-splits, seed 0) on CPU and wrote `results/clean_rerun/20261206T000911Z_summary.json`. Results, verbatim: B0 `88.56`; M held-out mean `92.42519999999999`, sd `0.24530354491064474`, most-selected strength −0.5 (`92.46` full-set). The difference from the recorded 92.4252 / 0.2453 / 88.56 is 0.0 for all three. Puzzle by puzzle, all 13 fresh rows equal the corresponding rows of the authors' `sweep.pkl.gz` (0 disagreements out of 130,000). This rerun covers B0 and M only.

**Clean Modal rerun of B1, B2, and forgotten (2026-12-06).** App `ap-q9Vj9M65AzaVhdo9BQxwBM` (orchestrator started 01:16:22 UTC, last config finished 03:04:50 UTC, summary written 03:07:37 UTC; T4; `modal/clean_rerun_rest.py`, repo commit `4d1c1b005902dfb5f796cba1ae85d9b3c10546aa`) downloaded `lc0-original.onnx`, `puzzles.csv`, `steering.tar.gz`, `puzzle_histories.csv`, and `forgotten_puzzles_without_corruptions.pkl` from Figshare onto a second new volume (`leela-clean-rerun-rest2-20261206`), checked each MD5 against the pinned value, and recorded each sha256 in the trace. Only the two gradient caches were extracted; `sweep.pkl.gz` was not. No earlier volume was mounted and no earlier result pickle was read. It ran all 600 B1 configs (50 `random_v*` vectors × 12 strengths) and all 50 B2 configs (fixed α = −0.5 × layer mean norm) with 0 errors, and the forgotten set (8,595 held-out puzzles, unsteered and α = −0.5). B2 directions were re-sampled in this run from a fresh layer-13 activation covariance (seed 42, 2,048 boards, 131,072 activation rows). Every config has its own start and finish time and app id in `traces/20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json`, with all per-puzzle outcomes. `scripts/aggregate_clean_rerun_rest.py` applied the vendored upstream `heldout()` on CPU and wrote `results/clean_rerun/20261206T011622Z_summary.json`. Results, verbatim: B1 mean `88.96511999999998`, CI `[88.79769052108549, 89.13254947891448]`; B2 mean `88.4552`, CI `[88.06536006058484, 88.84503993941517]`; forgotten recovery `71.68121000581733`, CI `[70.7847585805701, 72.56544502617801]` (n = 8,595, all of which the unsteered model fails). M−B1 is `3.460080000000005` pp and M−B2 is `3.9699999999999847` pp, and M's CI overlaps neither. The differences from the recorded B1 88.965, B2 88.455, and forgotten 71.68 are 0.0 for all three (to the last printed digit), and the verdicts are unchanged.

The earlier identity check, `verify_m_b0.json`, compared a fresh T4 call with the salvaged pickles for B0 and for M at s=−0.5 only (0 disagreements out of 10,000 each). The clean rerun covers all 12 strengths and B0 against `sweep.pkl.gz` (`results/clean_rerun/20261206T000911Z_summary.json`, 0 disagreements). M's sd 0.245 is across the 200 splits, not across runs.

**B1.** The fresh rerun settles the gap. The 09:02 author-sweep trace has `B1_mean_pct` `88.96487`. The earlier Modal table and this rerun both have `88.96511999999998` (difference 0.00025 pp). Cause: the fresh GPU outcomes differ from the authors' `sweep.pkl.gz` in exactly 4 puzzle outcomes out of 6,000,000 (`random_v11` s=1.0, `random_v14` s=1.5, `random_v36` s=0.5, `random_v38` s=−1.0; one puzzle each, listed in `results/clean_rerun/20261206T011622Z_summary.json`). Only `random_v36` at s=0.5 changes a held-out mean (+0.0125 pp on that vector's mean, which is 0.00025 pp over 50 vectors). Row order is not the cause: I ran the authors' sweep in its own order and in file-name order and got `88.96487` both times. The likely reason for the 4 flips is GPU numeric differences between the authors' hardware and a T4, but I did not test that. The M and B0 rows had no such flips.

**B2** used a fixed strength, α = −0.5 times the layer-mean norm, on each of 50 covariance directions (`cov_v0` through `cov_v49`). It did not use the 12-strength cross-validation used for M. The earlier ledger's b2 job recorded `total` 50, `already` 1, `ran_ok` 43, `errors` 0, which leaves 6 configs unnamed, and that gap cannot be resolved from the repo. The clean rerun does not depend on it: all 50 B2 configs ran in one app with 0 errors and each has its own start and finish time in `traces/20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json`. Its B2 mean, `88.4552`, equals the earlier table's to the last digit, so the earlier 50 files are consistent with a full set.

**B3** has no config in `layer13_configs` or `b2_configs`, and none was added. The only figure is the author-sweep check `threats_t_ph` at 90.8322%. Probing, activation patching, head ablation, and search were not run.

## Modal evidence

| Role | App ID | Log record |
| --- | --- | --- |
| B0 | `ap-BQ74FY1OyJosYh2np8IcnU` | `docs/PROVENANCE_M_B0.md` (in repo), `results/modal_independent/provenance_m_b0.json` (started 18:05 UTC; `Baseline PV: 88.6%`) |
| M | `ap-jDRCmlY4f0rVbZc5wKYwca` | same files (started 18:15 UTC; `[1/612]` through `[12/612]` for `threats_opponent_ph`) |
| Clean rerun, B1, B2, forgotten | `ap-q9Vj9M65AzaVhdo9BQxwBM` | `traces/20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json`, `results/clean_rerun/20261206T011622Z_summary.json` (2026-12-06, 01:16 to 03:07 UTC) |
| Clean rerun, B0 and 12 M strengths | `ap-in0qQopWPIiwtTK1qGthu4` | `traces/20261206T000911Z_clean_modal_rerun_m_b0.json`, `results/clean_rerun/20261206T000911Z_summary.json` (2026-12-06, 00:09:13 to 00:13:31 UTC) |

Those log lines are one-decimal full-set rates (`88.6%`, `92.5%`). They are not the 200-split mean 92.4252, which is already in the 09:02 trace. Full Modal app logs for the earlier B0 and M runs are not in the repository (the Modal CLI launch logs are in `logs/archive/`). Read the app logs with `modal app logs ap-BQ74FY1OyJosYh2np8IcnU` and `modal app logs ap-jDRCmlY4f0rVbZc5wKYwca`.

This repository does not report a dollar cost or a total wall-clock for the earlier sharded run. The ledger (`results/modal_independent/ledger_summary.json`) records a $60 cap and an orchestrator window of 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z.

## Agent trace

Hub dataset: published at [jerrydjin/leela-repro-agent-traces](https://huggingface.co/datasets/jerrydjin/leela-repro-agent-traces) (the same files are in this GitHub repo under `hub/leela-repro-agent-traces/`).

That dataset bundles the run-level JSON traces (with per-puzzle outcomes), command logs (including failed, interrupted, and blocked runs), results summaries, pre-registration (`PREREGISTRATION.md`), redacted build-agent task brief (`brief/agent_task_brief_redacted.md`), and a SHA-256 `MANIFEST.json`. It does not contain an agent session transcript: the Leela agent session transcript could not be recovered, so the dataset is run-level evidence only.

## Author's note

*(Empty. Jerry writes this section in his own words: why this paper, and what was confusing.)*
