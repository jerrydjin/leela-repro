# Results table (paper vs ours)

Headline independent numbers are from Modal T4 `evaluate_steered` runs, aggregated with the official protocol: upstream `heldout()` (200 half-splits, seed=0, settings in `combine_sweep` **file-name order** for tie-breaks), 1000-resample bootstrap 95% CIs over puzzles (seed=1), and a t-interval across the 50 B1/B2 vectors. Exact JSON: `results/modal_independent/results_table.json`.

| Claim component | Paper | Independent Modal (T4) | 95% CI | Run type | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | **88.56%** | **[87.91, 89.18]** | Independent ONNX on Modal | Within ±0.5 of 88.6 |
| M opponent threats L13 held-out | 92.43 ± 0.25% | **92.425 ± 0.245%** | Bootstrap at selected s=−0.5: **92.46% [91.93, 92.97]** | Independent ONNX on Modal | Within ±1.0 of 92.43; most-selected strength −0.5 |
| B1 50 isotropic randoms L13 | ~89% | **88.965%** | **[88.80, 89.13]** (across 50 vectors) | Independent ONNX on Modal | Mean of 50 held-out cell means |
| B2 50 covariance randoms L13 | — | **88.455%** | **[88.07, 88.85]** (across 50 vectors) | Independent ONNX on Modal | Fixed α = −0.5 × layer mean norm (not 12-strength CV) |
| Forgotten α=−0.5 (8,595 held-out) | 71.7% | **71.68%** | **[70.78, 72.57]** | Independent ONNX on Modal | ≥60% |

Artifact-consistency checks of the author `sweep.pkl.gz` (CPU, not a reproduction) are unchanged and are not used for the verdicts below. See `traces/` and the previous table history. CPU forgotten subset n=1000 remains a supplementary pre-Modal figure.

## Pre-registered verdicts (independent Modal)

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43) | **Yes** — B0 88.56; M 92.425 ± 0.245 |
| **Falsified-as-stated** (M exceeds the better of B1 and B2 by ≤1 pt, or 95% CIs overlap, or forgotten <50%) | **No** — M − B1 = 3.46 pp, M − B2 = 3.97 pp; M bootstrap CI [91.93, 92.97] overlaps neither B1 [88.80, 89.13] nor B2 [88.07, 88.85]; forgotten 71.68% ≥ 50% |
| **Claim holds** (M beats both B1 and B2 by ≥2 pp with non-overlapping CIs, and forgotten ≥60%) | **Yes** — margins 3.46 and 3.97 pp, CIs separated, forgotten 71.68% ≥ 60% |
| **Inconclusive** | **No** |
| **Modal spend** (leela-* only, 30 Nov 2026) | **$13.95** metered; workspace **billed $0.00** (credits applied). Cap $60. |

B0 and M pkls were computed on Modal T4 at 18:07–18:34 UTC, salvaged into the artifacts volume, and later confirmed by a fresh T4 recompute (`ap-dXzD1Qc0AkXRZWFqDcjOgu`) that matched all 10,000 puzzles. Details: `docs/PROVENANCE_M_B0.md`.

### Modal (workspace `jerrydjin`, cap **$60**)

```bash
export PATH="/workspace/modal-venv/bin:$PATH"
# MODAL_TOKEN_ID / MODAL_TOKEN_SECRET must already be in the environment
cd /workspace/ml-intern-repro/leela-repro
modal run --detach modal/leela_independent_runs.py::main --job all --include-forgotten
# after the run:
modal run modal/leela_independent_runs.py::aggregate
```

See `docs/MODAL_SHARDED_RUNS.md` for progress, resume, and volume layout.
