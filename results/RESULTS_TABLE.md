# Results table (paper vs ours)

Headline numbers are the recorded aggregates in `results/modal_independent/results_table.json`. Held-out protocol: upstream `heldout()` (200 half-splits, seed=0, settings in `combine_sweep` **file-name order** for tie-breaks), 1000-resample bootstrap 95% CIs over puzzles (seed=1), and a t-interval across the 50 B1/B2 vectors. The M held-out mean and sd equal the authors' notebook values, already present in the 09:02 sweep trace. A clean Modal rerun on 2026-12-06 (`ap-in0qQopWPIiwtTK1qGthu4`, `traces/20261206T000911Z_clean_modal_rerun_m_b0.json`) recomputed B0 and all 12 M strengths from fresh Figshare inputs and gave the same values. This table is inference on the authors' released vectors, not a retraining. The README verdict states the provenance in full.

| Claim component | Paper | Recorded | 95% CI | How it was produced | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Clean Modal rerun 2026-12-06: `88.56`. Same as the 09:02 trace and the earlier pickle | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Clean Modal rerun 2026-12-06: `92.42519999999999` ± `0.24530354491064474`. Equal to the authors' notebook value | Mean of 200 half-splits; sd across splits |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Modal aggregate `88.96511999999998`. Sweep trace is `88.96487` | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Modal volume pkls. Ledger names 44 of 50 | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Ledger forgotten job. Matches the notebook's 71.681210. Absent from the 09:02 trace | ≥60% |

Artifact-consistency checks of the author `sweep.pkl.gz` (CPU, not a reproduction) are unchanged and are not used for the verdicts below. See `traces/` and the previous table history. CPU forgotten subset n=1000 remains a supplementary pre-Modal figure.

## Pre-registered verdicts

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43) | **Yes** — the clean Modal rerun from fresh Figshare inputs gives B0 88.56 and M 92.425 ± 0.245 |
| **Falsified-as-stated** (M exceeds the better of B1 and B2 by ≤1 pt, or 95% CIs overlap, or forgotten <50%) | **No** — M − B1 = 3.46 pp, M − B2 = 3.97 pp; M bootstrap CI [91.93, 92.97] overlaps neither B1 [88.80, 89.13] nor B2 [88.07, 88.85]; forgotten 71.68% ≥ 50% |
| **Claim holds** (M beats both B1 and B2 by ≥2 pp with non-overlapping CIs, and forgotten ≥60%) | **Yes, with a caveat** — margins 3.46 and 3.97 pp, CIs separated, forgotten 71.68% ≥ 60%. B1, B2, and forgotten come from the earlier Modal run and were not rerun cleanly |
| **Inconclusive** | **No** |

M = 92.425% (`92.42519999999999`) is the mean of 200 half-splits. It is the same float as `traces/20261130T090257Z_verify_sweep.json` and the value `paper_numbers.ipynb` prints as 92.4252. The sd 0.245 (`0.24530354491064474`) is across those splits. The clean rerun (`results/clean_rerun/20261206T000911Z_summary.json`) reproduces that mean and sd exactly (difference 0.0) and matches `sweep.pkl.gz` puzzle by puzzle for B0 and all 12 M strengths (0 disagreements out of 130,000). The earlier check, `verify_m_b0.json`, covered B0 and M at s=−0.5 only, against the salvaged pickles. B1's Modal mean is `88.96511999999998`; the sweep trace stores `88.96487`. B2's ledger accounts for 44 of 50 configs (`already` 1, `ran_ok` 43, `errors` 0); the other 6 are not named, while `present.B2` is 50. B3 has no config, so it is not in this table. This table covers one claim family, layer-13 opponent-threat steering (hackathon row 32). It is inference on the authors' released vectors, not a retraining.

The final ledger's layer-13 job shows `ran_ok` 0 (`results/modal_independent/ledger_summary.json`). Producing apps: B0 `ap-BQ74FY1OyJosYh2np8IcnU`, M `ap-jDRCmlY4f0rVbZc5wKYwca`. Log excerpts are in `docs/PROVENANCE_M_B0.md`. Full logs are not in the repo; read them with `modal app logs <app-id>`.

No file records a dollar cost or a wall-clock of about 2 hours. The ledger records a $60 cap and an orchestrator window from 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z. The figures $13.95 metered, $0.00 billed, about 2 hours, and about 15.5 hours sequential are unsourced. Modal's billing report, read on 2026-12-06, shows $13.91 metered for apps named `leela-independent-repro-jerrydjin`, and $0.28 for the clean rerun app `ap-in0qQopWPIiwtTK1qGthu4`.

### Modal (workspace `jerrydjin`, cap **$60**)

```bash
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
# after the run:
modal run modal/leela_independent_runs.py::aggregate
```

See `docs/MODAL_SHARDED_RUNS.md` for progress, resume, and volume layout. B0/M provenance is in `docs/PROVENANCE_M_B0.md`.
