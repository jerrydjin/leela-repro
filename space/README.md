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

**Code:** [jerrydjin/leela-repro](https://github.com/jerrydjin/leela-repro). End-to-end CPU entry: `scripts/run_end_to_end.py`. Modal entry: `modal/leela_independent_runs.py`. Environment: `pyproject.toml`, `uv.lock`, `environment.yml`.

## Verdict

| Line | Assessment |
| --- | --- |
| Paper | 92.43 ± 0.25% held-out vs 88.6% unsteered; ~89% random; 71.7% of 8,595 forgotten puzzles at α = −0.5 |
| Recorded | B0 **88.56%**; M **92.425 ± 0.245%**; B1 **88.965%**; B2 **88.455%**; forgotten **71.68%** |
| Reproduced | **Yes** — B0 within ±0.5 of 88.6; M within ±1.0 of 92.43 |
| Claim holds | **Yes** — M beats B1 and B2 by 3.46 pp and 3.97 pp with separated 95% CIs; forgotten 71.68% ≥ 60% |
| Falsified-as-stated | **No** |
| Inconclusive | **No** |

The opponent-threat steering vector and the layer-mean norm are the authors' Figshare caches (`gradient_vectors.pkl`, `layer_mean_norms.pkl`), not recomputed from CCRL. The same cache supplies the B1 `random_v*` directions. B2 directions are sampled by this harness.

M and B0 puzzle outcomes were salvaged from earlier Modal run pickles. The final ledger's layer-13 job shows `ran_ok` 0 (`results/modal_independent/ledger_summary.json`). Those puzzle outcomes are bit-identical to the authors' `sweep.pkl.gz` (0 disagreements on B0 and all 12 M strengths), so M = 92.425% against the paper's 92.43% is that deterministic held-out statistic, not a result chosen among runs. M is the mean of 200 half-splits. The sd 0.245 is across those splits, not across runs.

**B2** used a fixed α = −0.5 × layer mean norm, not 12-strength cross-validation. **B3** (best non-safety concept) was preregistered and was never run on Modal, so it is not reported; the only figure in the tree is an author-sweep artifact check (`threats_t_ph`, 90.8322%). Probing, activation patching, head ablation, and search were not run.

## Modal evidence

| Role | App ID | Log record |
| --- | --- | --- |
| B0 | `ap-BQ74FY1OyJosYh2np8IcnU` | `docs/PROVENANCE_M_B0.md`, `results/modal_independent/provenance_m_b0.json` (started 18:05 UTC; `Baseline PV: 88.6%`) |
| M | `ap-jDRCmlY4f0rVbZc5wKYwca` | same files (started 18:15 UTC; `[1/612]` through `[12/612]` for `threats_opponent_ph`) |

Full Modal logs are not in the repository. Read them with `modal app logs ap-BQ74FY1OyJosYh2np8IcnU` and `modal app logs ap-jDRCmlY4f0rVbZc5wKYwca`.

No file in the repository records a dollar cost or a wall-clock of about 2 hours. The ledger records a $60 cap and an orchestrator window of 2026-11-30T21:40:40Z to 2026-11-30T21:55:41Z. The figures $13.95, $0.00 billed, about 2 hours, and about 15.5 hours sequential are unsourced.

## Where the submission pieces are

| Piece | Path |
| --- | --- |
| Results | `results/RESULTS_TABLE.md`, `results/modal_independent/results_table.json` |
| Logs | `logs/` |
| Agent traces | `traces/` (`docs/TRACE_LAYOUT.md`) |
| Provenance | `docs/PROVENANCE_M_B0.md` |

## Author's note

*(Empty. Jerry writes this section in his own words: why this paper, and what was confusing.)*
