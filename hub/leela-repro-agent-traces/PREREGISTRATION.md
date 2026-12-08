# Pre-registered protocol (v1, Leela backup)

Copied from the [HF Repro Hackathon project hub](https://app.notion.com/p/421a0919f1fc81d59e17fa49d93119d2) on 30 Nov 2026. **Do not change arms, splits, or verdict lines after runs start** without a Decision log entry.

## Claim (hackathon row 32)

Steering after layer 13 against Stockfish-8 **opponent threats** gives **92.43 ± 0.25%** held-out solve rate vs **88.6%** unsteered vs ~**89%** random directions; **α = −0.5** recovers **71.7%** of **8,595** held-out forgotten puzzles (Fig. 6 right, §3.3, App. O).

## Setup

- Lc0 **T82-768x15x24h**, policy only, no search; Jenner et al. (2024) inference via `leela-interp`.
- 10,000 Lichess puzzles (`data/puzzles.csv`); PV solve criterion as in upstream.
- Steering vector: gradient of concept preference ΔcL, 10k CCRL positions × 64 squares, unit norm, add as α·E‖h‖·v̂ with α ∈ {±0.25 … ±1.5}, chosen on random half, scored on other half, **200 splits**.

## Arms (layer 13)

| Arm | Description |
| --- | --- |
| **M** | `threats_opponent_ph` steering at layer 13 |
| **B0** | Unsteered baseline |
| **B1** | 50 isotropic Gaussian unit vectors (paper random control) |
| **B2** | 50 directions from layer-13 activation covariance (ours) |
| **B3** | Best non-safety concept at layer 13 (ours) |
| **Fixed** | α = −0.5 on forgotten set |

## Uncertainty

200 CV splits; 1000-resample bootstrap 95% CIs over puzzles; 95% CI across random vectors; 5 RNG seeds for vector draws (B1/B2).

## Verdict lines (fixed)

- **Reproduced:** B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43.
- **Falsified-as-stated:** M exceeds the better of B1 and B2 by ≤1 pt, or their 95% CIs overlap, or fixed α = −0.5 forgotten recovery &lt;50%.
- **Claim holds:** M exceeds both B1 and B2 by ≥2 pts with non-overlapping CIs, and forgotten recovery ≥60%.
- **Inconclusive:** anything else.

## Compute policy

Free GPUs first (Kaggle T4×2, Colab). Modal scaffold only until Jerry claims the $100 hackathon credit. No paid Modal runs from this agent.