# Provenance of recorded B0 and M

Short answer: the headline held-out mean **matches the authors' notebook**. It is not a number this repository can show a Modal run produced.

`traces/20261130T090257Z_verify_sweep.json` is timestamped `2026-11-30T09:02:57Z`. `scripts/run_end_to_end.py` (`verify-sweep`) writes it from `analyze_released_sweep`, which loads the authors' `sweep.pkl.gz` and sets `M_heldout_mean_pct` to `100 * heldout_mean` (200 half-splits, seed 0). The stored float is `92.42519999999999`. The sd float is `0.24530354491064474`. At the pinned commit, `upstream/notebooks/paper_numbers.ipynb` prints `100 * threats["heldout_mean"]` through `check()`, which formats to 4 decimals, so the log line is `computed 92.4252`. The same cell prints the sd as `computed 0.2453`. A later notebook output shows `92.425200` and `0.245304`. Those are the same floats. `results/modal_independent/results_table.json` stores those same M floats.

The Modal apps cited below started at 18:05 and 18:15 UTC the same day, after that trace. The final ledger's layer-13 job shows `ran_ok` 0, `already` 613, and `elapsed_sec` 0 (`results/modal_independent/ledger_summary.json`). A clean rerun from the Figshare vectors, with no cached pickles, was not started: this environment has no Modal credentials, so spend could not be read and no app was launched.

What was recomputed, with a numeric file: `results/modal_independent/verify_m_b0.json` compares a fresh T4 `evaluate_steered` with the salvaged pickles for unsteered B0 and for M at s=−0.5 only (0 disagreements out of 10,000 each; rates 88.56 and 92.46). The other 11 M strengths have no stored disagreement count, against the salvaged pickles or against `sweep.pkl.gz`.

This is inference on the authors' released vectors (`gradient_vectors.pkl`, `layer_mean_norms.pkl`). It is not a retraining, and the concept gradients were not recomputed from CCRL. The same cache supplies the B1 `random_v*` directions. B2 directions are sampled by this harness.

## What the metas say

Every official M and B0 config hash has

```
source: salvaged:leela-repro-outputs:/layer13_rerun/<filename>
```

The sharded app `ap-CGrr0PwUOtMO9HJ84NSeJX` therefore did not re-evaluate M/B0; it reused those already-finished Modal pkls (skip-if-exists). The recorded meta says 560 B1 configs were written later with `source: sharded_eval`. The b2 ledger job records `already` 1, `ran_ok` 43, and `errors` 0 out of `total` 50 and does not name the other 6. `results_table.json` reports `present.B2` 50, so all 50 files existed at aggregate time. Forgotten is a separate ledger job (`status` ok), and its rate is absent from the 09:02 trace.

## When those pkls were written

On `leela-repro-outputs` (mtimes UTC):

| File | mtime |
| --- | --- |
| `baseline.pkl` | 18:07:13 |
| `threats_opponent_ph_L13_s-1.5.pkl` … `s1.5.pkl` | 18:17:14 through 18:34:24, ~100 s apart |

- B0 is attributed to `ap-BQ74FY1OyJosYh2np8IcnU` (started 18:05). The recorded log excerpt is `Baseline PV: 88.6%`.
- M is attributed to `ap-jDRCmlY4f0rVbZc5wKYwca` (started 18:15). The recorded excerpt is `[1/612]` through `[12/612]` for `threats_opponent_ph`, with one-decimal PV rates (s=−0.5: `PV=92.5%`). The full logs are not in this repo. Those one-decimal rates are not the 200-split mean.

## Fresh recompute (22:16–22:20 UTC)

`modal run modal/verify_m_b0.py` on T4 (`ap-dXzD1Qc0AkXRZWFqDcjOgu`) loaded the same ONNX model and Figshare gradient cache and called `evaluate_steered` again for unsteered B0 and for M at s=−0.5. Compared with the salvaged pkls:

- B0: 88.56% vs 88.56%, **0 / 10,000** puzzles disagree
- M s=−0.5: 92.46% vs 92.46%, **0 / 10,000** puzzles disagree

JSON: `results/modal_independent/verify_m_b0.json`. Official hashes were not overwritten.

## Why the held-out mean matches the author sweep

M = 92.425% is `92.42519999999999` printed to 3 decimals. That float is the 09:02 reanalysis of `sweep.pkl.gz` and the value the authors' notebook prints as 92.4252. The sd 0.245 is `0.24530354491064474` across the 200 splits (`ddof=1`), not across runs. No file in this repo stores a per-puzzle comparison of all 12 M strengths, or of B0, to `sweep.pkl.gz`. The earlier all-12 bit-identity sentence is withdrawn.

The log lines cited above are one-decimal full-set rates (`Baseline PV: 88.6%`, `PV=92.5%`). They are not the 200-split mean. The later T4 check matched the salvaged pickles for B0 and for M at s=−0.5 only.
