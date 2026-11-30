# Results table (paper vs ours)

| Claim component | Paper | Our measure | Run type | Status |
| --- | ---: | ---: | --- | --- |
| B0 unsteered solve (10k) | 88.6% | see `traces/*_verify_sweep.json` | **Artifact consistency check** (author `sweep.pkl.gz`) | Done (CPU) |
| M opponent threats L13 held-out | 92.43 ± 0.25% | 92.425 ± 0.245% | **Artifact consistency check** | Done (CPU) |
| B1 random L13 | ~89% | 88.965% [88.80, 89.13] | **Artifact consistency check** | Done (CPU) |
| B2 covariance random L13 | — | — | Independent rerun | Not started |
| Forgotten recovery @ α=−0.5 (8,595) | 71.7% | **69.70%** [95% CI **66.8, 72.5**] on **n=1000** held-out forgotten, **seed 42** | **Independent ONNX rerun** (CPU) | Done (subset) |
| Full layer-13 steering arms | paper sweep | — | **Independent rerun** (Modal after $100 credit) | Pending Jerry credit |

**Artifact consistency check** = re-compute metrics from released Figshare tables; not counted as hackathon reproduction.

**Independent ONNX rerun** = load `lc0-original.onnx`, call `evaluate_steered` (same protocol as paper_numbers).