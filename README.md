# Leela layer-13 steering reproduction (NeurIPS 2026 ML Intern Repro)

Independent reproduction scaffold for **arXiv [2508.21380](https://arxiv.org/abs/2508.21380)** (claim list row 32): opponent-threat steering at **layer 13**, **92.43 ± 0.25%** held-out solve vs **88.6%** baseline, plus fixed **α = −0.5** forgotten-set transfer.

- **Upstream (pinned):** [hartigel/leela-logit-lens](https://github.com/hartigel/leela-logit-lens) @ `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f` → `upstream/`
- **Pre-registration:** `PREREGISTRATION.md` (verdict lines fixed)
- **Figshare:** [10.6084/m9.figshare.29959928](https://doi.org/10.6084/m9.figshare.29959928)
- **Target prize:** Best Reproduction on Modal ($5,000) — Modal script is scaffold only until Jerry claims hackathon Modal credit

## Quick start

```bash
git submodule update --init upstream
pip install -e ./upstream
pip install -e .
```

1. Fetch minimum Figshare files (checksums in `manifests/figshare_29959928_minimum.json`):

```bash
python3 scripts/fetch_figshare.py
```
2. **Artifact consistency check** (author `sweep.pkl.gz`, CPU — **not** counted as reproduction):

```bash
python3 scripts/run_end_to_end.py verify-sweep
```

3. **Independent forgotten subset** (ONNX rerun, CPU): fixed **n=1000**, **seed=42** held-out forgotten puzzles @ α=−0.5:

```bash
python3 scripts/forgotten_cpu_sharded.py --subset 1000 --subset-seed 42 --workers 2 --torch-threads 2 --shard-size 50
# Resume: same command with --resume (default)
```

**Primary (pre-registered):** n=1000, seed=42 — `results/forgotten_subset_latest.json`, manifest in `subset_n1000_seed42/`.

**Supplementary:** full 8,595 held-out — `results/forgotten_full_latest.json`.

4. **GPU** (free Colab / Kaggle first):

```bash
python scripts/smoke_gpu.py
python scripts/run_end_to_end.py run-layer13
python scripts/run_end_to_end.py forgotten
```

5. **Modal independent rerun** (after Jerry’s $100 credit; layer-13 + optional full forgotten; not billed from agents):

```bash
python modal/layer13_repro.py --dry-run
# modal run modal/layer13_repro.py   # human only
```

## Layout

| Path | Purpose |
| --- | --- |
| `scripts/run_end_to_end.py` | Space end-to-end entry |
| `src/leela_repro/` | Held-out analysis, verdict, B2 covariance helpers |
| `docs/` | Figshare inventory, Lc0 env, released-code survey |
| `modal/layer13_repro.py` | Modal GPU scaffold (not executed billed) |
| `logs/`, `traces/` | Submission logs + JSON traces (`docs/TRACE_LAYOUT.md`) |

## Arms (layer 13)

See `PREREGISTRATION.md`. Author sweep covers **M**, **B0**, **B1**; **B2** and full **forgotten** metric need GPU harness paths in this repo.

## Out of scope

- `interpretableintelligence` / Interpretable Intelligence work
- Master Key (arXiv 2604.06377) — reserve only
- Publishing the Hugging Face Space (Michael)