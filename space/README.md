---
title: Leela layer-13 steering reproduction
emoji: ♟
colorFrom: gray
colorTo: blue
sdk: static
pinned: false
license: gpl-3.0
---

# Leela layer-13 steering reproduction

**Build category:** Open artifact.

**Dataset license:** GPL-3.0. Logs, traces, and results from this reproduction are GPL-3.0, the same license as the harness and upstream `hartigel/leela-logit-lens` (GPLv3). The authors' Figshare deposit stays CC BY 4.0.

**Paper:** arXiv [2508.21380](https://arxiv.org/abs/2508.21380), hackathon claim row 32. One claim family: opponent-threat steering after layer 13 (Fig. 6 right, §3.3, App. O).

This is inference on the authors' released steering vectors. It is not a retraining of the method, and the concept gradients were not recomputed from CCRL.

**Code:** [jerrydjin/leela-repro](https://github.com/jerrydjin/leela-repro). End-to-end CPU entry: `scripts/run_end_to_end.py`. Modal entry: `modal/leela_independent_runs.py`. Environment: `pyproject.toml`, `uv.lock`, `environment.yml`.

## Verdict

| Line | Assessment |
| --- | --- |
| Paper | 92.43 ± 0.25% held-out vs 88.6% unsteered; ~89% random; 71.7% of 8,595 forgotten puzzles at α = −0.5 |
| Recorded | B0 **88.56%**; M **92.425 ± 0.245%**; B1 **88.965%**; B2 **88.455%**; forgotten **71.68%** |
| Reproduced | **Yes** — a clean Modal rerun from fresh Figshare inputs gives B0 88.56 and M 92.425 ± 0.245: B0 within ±0.5 of 88.6, M within ±1.0 of 92.43 |
| Claim holds | **Yes, with a caveat** — M beats B1 and B2 by 3.46 pp and 3.97 pp with separated 95% CIs; forgotten 71.68% ≥ 60%. B1, B2, and forgotten come from the earlier Modal run and were not rerun cleanly |
| Falsified-as-stated | **No** |
| Inconclusive | **No** |

The headline M = 92.425% equals the authors' notebook value, and a clean Modal rerun reproduces it. `traces/20261130T090257Z_verify_sweep.json` at `2026-11-30T09:02:57Z` stores `92.42519999999999` and sd `0.24530354491064474` from `analyze_released_sweep` on the authors' `sweep.pkl.gz` (200 half-splits, seed 0). `paper_numbers.ipynb` prints that mean as `computed 92.4252`. The Modal apps for B0 and M started at 18:05 and 18:15 UTC, after that trace. `results_table.json` stores the same M floats. The final ledger's layer-13 job shows `ran_ok` 0, because those M and B0 pickles were salvaged.

**Clean Modal rerun (2026-12-06).** App `ap-in0qQopWPIiwtTK1qGthu4` ran from 00:09:13 to 00:13:31 UTC on T4 (`modal/clean_rerun_m_b0.py`, repo commit `85a7e867c8ca14d86f7dcfd0198d14b81c695312`). It downloaded `lc0-original.onnx`, `puzzles.csv`, and `steering.tar.gz` from Figshare onto a new volume (`leela-clean-rerun-20261206`), checked each MD5 against the pinned value, and recorded each sha256 in the trace. Only `gradient_vectors.pkl` and `layer_mean_norms.pkl` were extracted; `sweep.pkl.gz` was not. No earlier volume was mounted and no earlier result pickle was read. It ran `evaluate_steered` for B0 and all 12 M strengths on the 10,000 puzzles and stored every per-puzzle outcome in `traces/20261206T000911Z_clean_modal_rerun_m_b0.json`. `scripts/aggregate_clean_rerun.py` then applied the vendored upstream `heldout()` (200 half-splits, seed 0) on CPU and wrote `results/clean_rerun/20261206T000911Z_summary.json`. Results, verbatim: B0 `88.56`; M held-out mean `92.42519999999999`, sd `0.24530354491064474`, most-selected strength −0.5 (`92.46` full-set). The difference from the recorded 92.4252 / 0.2453 / 88.56 is 0.0 for all three. Puzzle by puzzle, all 13 fresh rows equal the corresponding rows of the authors' `sweep.pkl.gz` (0 disagreements out of 130,000). This rerun covers B0 and M only. B1, B2, and the forgotten set were not rerun.

The earlier identity check, `verify_m_b0.json`, compared a fresh T4 call with the salvaged pickles for B0 and for M at s=−0.5 only (0 disagreements out of 10,000 each). The clean rerun covers all 12 strengths and B0 against `sweep.pkl.gz` (`results/clean_rerun/20261206T000911Z_summary.json`, 0 disagreements). M's sd 0.245 is across the 200 splits, not across runs.

**B1** in the table is the Modal aggregate `88.96511999999998`, which rounds to 88.965%. The 09:02 sweep trace stores `88.96487`. The gap is 0.00025 percentage points. The trace reads the author sweep. The table reads Modal pickles, of which 560 of 600 B1 configs are recorded as `sharded_eval`. Per-vector means are not in the repo.

**B2** used a fixed α = −0.5 × layer mean norm, not 12-strength cross-validation. The ledger records `already` 1, `ran_ok` 43, and `errors` 0 out of `total` 50, and it does not name the other 6. The aggregate later saw all 50 files.

**B3** has no config in `layer13_configs` or `b2_configs`, and none was added. The only figure is the author-sweep check `threats_t_ph` at 90.8322%. Probing, activation patching, head ablation, and search were not run.

## Modal evidence

| Role | App ID | Log record |
| --- | --- | --- |
| B0 | `ap-BQ74FY1OyJosYh2np8IcnU` | `docs/PROVENANCE_M_B0.md`, `results/modal_independent/provenance_m_b0.json` (started 18:05 UTC; `Baseline PV: 88.6%`) |
| M | `ap-jDRCmlY4f0rVbZc5wKYwca` | same files (started 18:15 UTC; `[1/612]` through `[12/612]` for `threats_opponent_ph`) |
| Clean rerun, B0 and 12 M strengths | `ap-in0qQopWPIiwtTK1qGthu4` | `traces/20261206T000911Z_clean_modal_rerun_m_b0.json`, `results/clean_rerun/20261206T000911Z_summary.json` (2026-12-06, 00:09:13 to 00:13:31 UTC) |

Those log lines are one-decimal full-set rates (`88.6%`, `92.5%`). They are not the 200-split mean 92.4252, which is already in the 09:02 trace. Full Modal logs are not in the repository. Read them with `modal app logs ap-BQ74FY1OyJosYh2np8IcnU` and `modal app logs ap-jDRCmlY4f0rVbZc5wKYwca`.

No file in the repository records a dollar cost or a wall-clock of about 2 hours for the earlier run. The ledger records a $60 cap and an orchestrator window of 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z. The figures $13.95, $0.00 billed, about 2 hours, and about 15.5 hours sequential are unsourced. Modal's billing report, read on 2026-12-06, shows $13.91 metered for apps named `leela-independent-repro-jerrydjin`, and $0.28 for the clean rerun app `ap-in0qQopWPIiwtTK1qGthu4`.

## Where the submission pieces are

| Piece | Path |
| --- | --- |
| Results | `results/RESULTS_TABLE.md`, `results/modal_independent/results_table.json` |
| Logs | `logs/` |
| Agent traces | `traces/` (`docs/TRACE_LAYOUT.md`) |
| Provenance | `docs/PROVENANCE_M_B0.md` |
| Clean rerun trace | `traces/20261206T000911Z_clean_modal_rerun_m_b0.json` |

## Author's note

*(Empty. Jerry writes this section in his own words: why this paper, and what was confusing.)*
