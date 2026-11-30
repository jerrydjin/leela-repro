# Figshare deposit inventory

**DOI:** [10.6084/m9.figshare.29959928](https://doi.org/10.6084/m9.figshare.29959928)  
**Title:** Models and data for *The Algorithm Is Not the Behavior…*  
**License:** CC BY 4.0 (third-party blobs retain their original licenses; see upstream README).

Single deposit bundling models, datasets, and pre-computed experiment outputs so figures can be reproduced without re-running GPU-heavy jobs.

## Minimum for hackathon layer-13 steering check

| Artifact | Role |
| --- | --- |
| `lc0-original.onnx` | Policy network (Jenner T82 768×15×24h) |
| `data/puzzles.csv` | 10k Lichess puzzles |
| `data/puzzle_histories.csv` | PGN histories for ONNX inference |
| `results/puzzle_results.csv` | Defines forgotten / never-solved groups |
| `forgotten_puzzles_without_corruptions.pkl` | Forgotten set (8,648 puzzles) |
| `steering.tar.gz` → `results/steering/` | Full sweep incl. `sweep.pkl.gz`, gradient caches |
| `concept_deltas_raw.pkl` | Input to steering if re-running vectors |

## Optional (re-run from scratch)

| Artifact | Role |
| --- | --- |
| `concept_deltas.pkl` | Layer-wise aggregated deltas (figures) |
| `solved_puzzles_without_corruptions.pkl` | Solved set |
| `unfiltered_puzzles.pkl` | Pool for regenerating puzzle sets |
| `lc0-original.pb`, `lc0-penultimate-policy.pb` | Search experiments only |
| `768x15x24h-t82-swa-7464000.pb.gz` | Tournament anchor (not needed for steering claim) |
| `act_patching.tar.gz`, `head_ablation.tar.gz`, `probing.tar.gz`, `search.tar.gz` | Other paper figures |

## CCRL (not in Figshare tarball)

Download for concept deltas / gradient recomputation:

```bash
mkdir -p data
wget https://storage.lczero.org/files/ccrl-pgn.tar.bz2 -P data/
cd data && tar -xjf ccrl-pgn.tar.bz2 && cd ..
```

Upstream expects extracted PGNs under `data/cclr/` (spelling matches the mirror tarball).

## Extract steering results

```bash
mkdir -p results/steering
tar --no-same-owner --no-same-permissions -xzf steering.tar.gz -C results/
```

After extraction, `results/steering/sweep.pkl.gz` is the table used by `upstream/src/leela_logit_lens/tools/concept_steering.py::heldout()` and `upstream/notebooks/paper_numbers.ipynb`.

## Modified Stockfish 8

Only needed to regenerate `concept_deltas_raw.pkl` (≈16 CPU-h). Pre-computed deltas are in the deposit; skip Stockfish for verify-only runs.