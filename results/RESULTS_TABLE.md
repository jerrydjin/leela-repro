# Results table (paper vs ours)

Headline numbers are the recorded aggregates in `results/modal_independent/results_table.json`. Held-out protocol: upstream `heldout()` (200 half-splits, seed=0, settings in `combine_sweep` **file-name order** for tie-breaks), 1000-resample bootstrap 95% CIs over puzzles (seed=1), and a t-interval across the 50 B1/B2 vectors. The M and B0 rows are salvaged Modal pickles evaluated with the authors' Figshare steering-vector cache. The README verdict states that provenance in full.

| Claim component | Paper | Recorded | 95% CI | How it was produced | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Salvaged Modal pickle (ledger `ran_ok` 0) | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Salvaged Modal pickle; Figshare steering vector | Mean of 200 half-splits; sd across splits |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Modal ONNX; Figshare `random_v*` cache | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Modal ONNX; fixed α | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Modal ONNX; Figshare steering vector | ≥60% |

Artifact-consistency checks of the author `sweep.pkl.gz` (CPU, not a reproduction) are unchanged and are not used for the verdicts below. See `traces/` and the previous table history. CPU forgotten subset n=1000 remains a supplementary pre-Modal figure.

## Pre-registered verdicts

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43) | **Yes** — B0 88.56; M 92.425 ± 0.245 |
| **Falsified-as-stated** (M exceeds the better of B1 and B2 by ≤1 pt, or 95% CIs overlap, or forgotten <50%) | **No** — M − B1 = 3.46 pp, M − B2 = 3.97 pp; M bootstrap CI [91.93, 92.97] overlaps neither B1 [88.80, 89.13] nor B2 [88.07, 88.85]; forgotten 71.68% ≥ 50% |
| **Claim holds** (M beats both B1 and B2 by ≥2 pp with non-overlapping CIs, and forgotten ≥60%) | **Yes** — margins 3.46 and 3.97 pp, CIs separated, forgotten 71.68% ≥ 60% |
| **Inconclusive** | **No** |

M = 92.425% is the mean of 200 half-splits on puzzle rows that the provenance record marks bit-identical to the authors' `sweep.pkl.gz`. The sd 0.245 is across those splits. B2 used a fixed α = −0.5 × layer mean norm, not 12-strength CV. B3 was preregistered and was not run on Modal, so it is not in this table. This table covers one claim family, layer-13 opponent-threat steering (hackathon row 32).

The final ledger's layer-13 job shows `ran_ok` 0 (`results/modal_independent/ledger_summary.json`). Producing apps: B0 `ap-BQ74FY1OyJosYh2np8IcnU`, M `ap-jDRCmlY4f0rVbZc5wKYwca`. Log excerpts are in `docs/PROVENANCE_M_B0.md`. Full logs are not in the repo; read them with `modal app logs <app-id>`.

No file records a dollar cost or a wall-clock of about 2 hours. The ledger records a $60 cap and an orchestrator window from 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z. The figures $13.95 metered, $0.00 billed, about 2 hours, and about 15.5 hours sequential are unsourced.

### Modal (workspace `jerrydjin`, cap **$60**)

```bash
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
# after the run:
modal run modal/leela_independent_runs.py::aggregate
```

See `docs/MODAL_SHARDED_RUNS.md` for progress, resume, and volume layout. B0/M provenance is in `docs/PROVENANCE_M_B0.md`.
