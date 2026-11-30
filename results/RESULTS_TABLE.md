# Results table (paper vs ours)

| Claim component | Paper | Our measure | Run type | Status | Verdict note |
| --- | ---: | ---: | --- | --- | --- |
| B0 unsteered solve (10k) | 88.6% | 88.56% | **Artifact consistency** | Done (CPU) | Not a reproduction |
| M opponent threats L13 held-out | 92.43 ± 0.25% | 92.425 ± 0.245% | **Artifact consistency** | Done (CPU) | Not a reproduction |
| B1 random L13 | ~89% | 88.965% [88.80, 89.13] | **Artifact consistency** | Done (CPU) | Not a reproduction |
| B0/M/B1 independent L13 | 88.6 / 92.43 / ~89% | — | **Independent rerun (Modal)** | **Blocked** (no VM tokens) | Pending |
| B2 covariance random L13 | — | — | **Independent rerun (Modal)** | **Blocked** | Pending |
| Forgotten α=−0.5 **primary** | 71.7% | **69.70%** [66.8, 72.5] n=1000 seed **42** | **Independent ONNX (CPU)** | Done | **≥60%** → supports claim-holds (forgotten arm); **not &lt;50%** |
| Forgotten α=−0.5 **supplementary** | 71.7% | **71.68%** [70.74, 72.66] n=**8595** | **Independent ONNX (CPU)** | Done | **≥60%**; matches paper (−0.02 pp) |

## Pre-registered verdict (current evidence)

| Line | Assessment |
| --- | --- |
| **Reproduced** (B0 ±0.5, M ±1.0 of paper) | **Not claimed** — headline M/B0/B1 from artifact check only until Modal independent layer-13 completes |
| **Falsified** (M ≤ best random +1 pt, or forgotten &lt;50%) | **No** — forgotten **69.7%** (primary) and **71.68%** (full) both **≥50%**; artifact M−B1 ≈ **3.46 pp** |
| **Claim holds** (M beats B1 **and B2** by **≥2 pp**, separated CIs; forgotten **≥60%**) | **Partial** — forgotten **≥60%** ✓; **B2 missing**; independent M vs B1 **not yet** on Modal rerun |
| **Modal spend** | **$0.00** (jobs not started — see `logs/20261130_modal_auth_blocked.json`) |

**Artifact consistency** = author `sweep.pkl.gz`; **Independent** = our ONNX `evaluate_steered` / upstream `concept_steering.py`.

### Modal (workspace `jerrydjin`, cap **$60**)

```bash
export MODAL_TOKEN_ID=... MODAL_TOKEN_SECRET=...
export PATH="$HOME/.local/bin:$PATH"
# Upload Figshare minimum tree to Modal volume leela-repro-artifacts (mirror repo root layout)
modal run modal/leela_independent_runs.py --job all --include-forgotten
```