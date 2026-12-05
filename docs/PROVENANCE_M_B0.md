# Provenance of independent Modal B0 and M

Short answer: **B0 and M come from actual Modal T4 `evaluate_steered` runs**, not from a copy of the Figshare artifact sweep. They were salvaged from `leela-repro-outputs:/layer13_rerun/` into `leela-repro-artifacts:/independent_runs/`. The final ledger's layer-13 job then shows `ran_ok` 0 (`results/modal_independent/ledger_summary.json`): those pickles were already present. A later fresh T4 recompute of B0 and of M at strength −0.5 matched those pkls on every one of the 10,000 puzzles.

The steering vector and the layer-mean norm passed into those calls are the authors' Figshare caches (`gradient_vectors.pkl`, `layer_mean_norms.pkl`), not gradients recomputed from CCRL. The same cache supplies the B1 `random_v*` directions. B2 directions are sampled by this harness.

## What the metas say

Every official M and B0 config hash has

```
source: salvaged:leela-repro-outputs:/layer13_rerun/<filename>
```

The sharded app `ap-CGrr0PwUOtMO9HJ84NSeJX` therefore did **not** re-evaluate M/B0; it reused those already-finished Modal pkls (skip-if-exists). The 560 remaining B1 configs, all 50 B2 configs, and forgotten were written later with `source: sharded_eval`.

## When those pkls were written

On `leela-repro-outputs` (mtimes UTC):

| File | mtime |
| --- | --- |
| `baseline.pkl` | 18:07:13 |
| `threats_opponent_ph_L13_s-1.5.pkl` … `s1.5.pkl` | 18:17:14 through 18:34:24, ~100 s apart |

- B0 was written by `ap-BQ74FY1OyJosYh2np8IcnU` (started 18:05). Log line: `Baseline PV: 88.6%`.
- M was written by `ap-jDRCmlY4f0rVbZc5wKYwca` (started 18:15). The live log shows `[1/612]` through `[12/612]` for `threats_opponent_ph` with the same one-decimal PV rates (e.g. s=−0.5: `PV=92.5%`). Those lines are evaluations, not “skipped, already cached”.

## Fresh recompute (22:16–22:20 UTC)

`modal run modal/verify_m_b0.py` on T4 (`ap-dXzD1Qc0AkXRZWFqDcjOgu`) loaded the same ONNX model and Figshare gradient cache and called `evaluate_steered` again for unsteered B0 and for M at s=−0.5. Compared with the salvaged pkls:

- B0: 88.56% vs 88.56%, **0 / 10,000** puzzles disagree
- M s=−0.5: 92.46% vs 92.46%, **0 / 10,000** puzzles disagree

JSON: `results/modal_independent/verify_m_b0.json`. Official hashes were not overwritten.

## Why the numbers also match the author sweep

The salvaged Modal PV vectors are bit-identical to the corresponding rows of the Figshare `sweep.pkl.gz` (0 disagreements on B0 and all 12 M strengths). The held-out mean is then one function of that table: 200 half-splits, seed 0, file-name order for ties. M = 92.425% (paper 92.43%) is that statistic at three decimals, and the sd 0.245 is the sample standard deviation across those splits. It is not a result chosen among runs, and it is not evidence that the volume files were copied out of the deposit. The Modal pkls are full `evaluate_steered` records (`fm`, `pv`, `entropy`, `strength`, `alpha`, `layer`), written during the 18:05–18:34 T4 jobs, and they reappear unchanged in a later T4 recompute.
