# Released code and steering artifacts (30 Nov 2026 search)

## GitHub — hartigel/leela-logit-lens (GPLv3)

| Item | Status |
| --- | --- |
| Full paper codebase | **Released** on `main` (pinned `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f`) |
| Steering sweep driver | `upstream/scripts/concept_steering.py`, `upstream/bash_scripts/run_steering.sh` |
| Held-out 200-split evaluator | `upstream/src/leela_logit_lens/tools/concept_steering.py::heldout` |
| Pre-registered concept key | `threats_opponent_ph` (opponent threats, phase-independent) |
| Workshop predecessor | Branch [`iterative-inference`](https://github.com/hartigel/leela-logit-lens/tree/iterative-inference) |
| Modified Stockfish 8 | Submodules `stockfish-8-linux`, `stockfish-8-mac` |
| Related repo | [hartigel/stockfish-8-mac](https://github.com/hartigel/stockfish-8-mac) (eval patches) |

**No separate “steering-only” repo.** The full sweep (all concepts, 16 layers, 12 strengths, 50 random directions) is one pipeline; layer 13 opponent threats is selected in analysis, not a standalone release.

## Figshare — steering sweep

| Item | Status |
| --- | --- |
| `steering.tar.gz` | **Released** in deposit [29959928](https://doi.org/10.6084/m9.figshare.29959928) |
| Combined table | `results/steering/sweep.pkl.gz` after extract |
| Gradient caches | `gradient_vectors.pkl`, `layer_mean_norms.pkl` in same directory (skip re-sampling CCRL) |
| Author verification | `upstream/notebooks/paper_numbers.ipynb` prints 92.4252% mean, 0.2453 sd, 88.56% baseline, 71.681210% forgotten recovery. The same mean and sd floats are in `traces/20261130T090257Z_verify_sweep.json` at 09:02:57Z, before the Modal apps. A clean Modal rerun on 2026-12-06 recomputed the same mean, sd, and baseline from fresh inputs (`traces/20261206T000911Z_clean_modal_rerun_m_b0.json`) |

## Not released as executable hackathon slice

| Item | Notes |
| --- | --- |
| Layer-13-only sweep script | Use our `scripts/run_end_to_end.py --run-layer13` (wraps upstream with `--layers 13`) |
| B2 covariance random directions | **Our harness only** (`src/leela_repro/covariance_vectors.py`; the clean rerun re-sampled them in `modal/clean_rerun_rest.py`, trace `traces/20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json`) |
| B3 best non-safety concept | Preregistered. The Modal runner has no B3 config, so B3 is absent from the results table. The verify-sweep artifact check selects one concept from the author sweep (`traces/20261130T090257Z_verify_sweep.json`, `threats_t_ph` at 90.8322%). |
| Modal / HF Space | Space card is `space/README.md` in this repository. |