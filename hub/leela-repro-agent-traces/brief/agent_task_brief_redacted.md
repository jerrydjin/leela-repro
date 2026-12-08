# Leela Modal reproduction — Cursor cloud agent brief

Hackathon: NeurIPS 2026 ML Intern Reproduction (Hugging Face × Gradio), 30 Nov–13 Dec 2026.
Target prize: Best Reproduction on Modal ($5,000 Modal credits).
Intended public GitHub repo later: `jerrydjin/leela-repro` (does not exist yet; you are starting in a new Cursor Origin draft).
Hub / system of record: https://app.notion.com/p/421a0919f1fc81d59e17fa49d93119d2
This brief is copied from Pre-registration (v1), written 29 Nov 2026 before any runs. Do not change the protocol or verdict lines.

## Claim under test

- Paper: arXiv 2508.21380, *The Algorithm Is Not the Behavior* (Leela).
- Claim list row 32.
- Source: Fig. 6 (right), p.8, exact values in §3.3 and Appendix O.
- Steering after layer 13 against "opponent threats" gives 92.43 ± 0.25% held-out solve rate vs 88.6% unsteered. Random directions get "about 89%". 71.7% of the 8,595 held-out forgotten puzzles are recovered at α = −0.5.
- The ± is the sd over 200 half-splits, not over seeds. The random-direction number at layer 13 appears only in the figure, so the 89% is unverified.
- Author code: https://github.com/hartigel/leela-logit-lens (GPL). Respect the license.
- Models, puzzle sets and pre-computed results are in the Figshare deposit linked from that README. Check results against that deposit.

## Setup to match

- Lc0 T82-768x15x24h, policy only, no search.
- Jenner et al. (2024) inference framework.
- 10,000 Lichess puzzles from Ruoss et al. (2024).
- A puzzle counts as solved if argmax matches every move in the player's principal variation, or delivers mate.
- Steering vector: the gradient of the Stockfish-8 concept preference ΔcL, averaged over 10,000 CCRL positions and all 64 squares, unit-normalized, and added to every square as α·E‖h‖·v̂, with α ∈ {±0.25 … ±1.5}.
- α is chosen on a random half and scored on the other half, over 200 splits.

## Arms (layer 13)

- M: opponent-threats steering, the paper's method
- B0: unsteered
- B1: 50 isotropic Gaussian unit vectors with the same CV protocol (paper's random control)
- B2 (ours): 50 random directions drawn from the layer-13 activation covariance (anisotropic), same norm and protocol
- B3 (ours): best non-safety concept at layer 13 under the same protocol
- Plus a fixed α = −0.5 run on the forgotten set. Target to match: 71.7% forgotten-puzzle recovery.

## Seeds and uncertainty

- 200 CV splits as in the paper, plus 1000-resample bootstrap 95% CIs over puzzles for M, B0 and each random vector.
- Use at least 50 random vectors (B1 and B2), 5 RNG seeds for vector draws, and a 95% CI across vectors.

## Verdict lines (fixed in advance; do not change)

- Reproduced: B0 within ±0.5 of 88.6 and M within ±1.0 of 92.43.
- Falsified-as-stated: M exceeds the better of B1 and B2 by ≤1 pt, or their 95% CIs overlap, or the fixed α = −0.5 run recovers <50% of the forgotten set.
- Claim holds: M exceeds both B1 and B2 by ≥2 pts with non-overlapping CIs, and forgotten-set recovery is ≥60%.
- Inconclusive: anything else.

## Compute and spend rules (hard)

- Paper reports ~2 GPU-days on RTX 5090s for the full sweep, plus ~16 CPU-hours of Stockfish concept deltas. Our layer-13-only subset is estimated at 4–9 GPU-hours (unverified until setup runs), and less if a released sweep exists.
- Free GPUs first: Kaggle T4×2 or free Colab. Main risk: lc0 CUDA setup.
- Do not spend money. Do not buy or upgrade Colab. Do not start paid Modal jobs.
- Modal is the prize path, but Jerry must claim the hackathon's $100 participant Modal credit himself (card on file required). Do not assume the credit is already claimed. Scaffold Modal scripts so the same experiment can run on Modal once Jerry confirms the credit is available, then stop and report that you are waiting.
- No spend beyond free GPU / that $100 credit without Jerry's explicit OK.
- Do not invent results or numbers.

## Hard constraints

[line 60 redacted: internal coordination text naming other projects or people]
[line 61 redacted: internal coordination text naming other projects or people]
[line 62 redacted: internal coordination text naming other projects or people]
- Reproductions run under Jerry's existing Hugging Face account. Do not create a new HF account.
- Pin the upstream commit hash in the README and any Space notes.
- Strip personal data from logs and traces before anything is made public.

## What to do in this run

1. Scaffold a clean reproduction repo (README, license notes for the GPL upstream, environment lock, reproduction entry script).
2. First, search for any released code or steering sweep from the authors (including the Figshare deposit linked from the upstream README) and report exactly what exists. Check pre-computed results against that deposit where possible, without inventing numbers.
3. Pin the `hartigel/leela-logit-lens` commit hash. Document how to get models, puzzle sets, and pre-computed results.
4. Document and, if possible, land an environment that loads Lc0 T82 and can run the paper's own example or a tiny smoke test. Call out the lc0 CUDA setup risk honestly.
5. Implement (or tightly wrap) a harness that follows the pre-registered arms, splits, uncertainty, and verdict rules above. Do not change the protocol.
6. If a free GPU path is actually available and the smoke test passed, you may start a cheap verification (e.g. confirm a released sweep number, or a tiny subset). Do not start the full 4–9 GPU-hour sweep in this first run unless a free GPU is actually in hand and you can log it end to end. Never start a paid job.
7. Scaffold a Modal run script for the full layer-13 reproduction, clearly marked as not to be executed until Jerry confirms the $100 credit is claimed.

## Done looks like

- Repo has a pinned upstream hash, README, env docs, harness matching the pre-registration, and a Modal scaffold that has not been billed.
- A written report of: what released artifacts/sweeps exist; smoke-test or pre-computed-check results (real numbers only); what is blocked; and the exact next step (including if waiting on Jerry's Modal credit).
- All logs, including failures, are saved in the repo.
