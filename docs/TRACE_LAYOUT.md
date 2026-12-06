# Agent trace and log layout (for HF Hub dataset)

License for this dataset: GPL-3.0.

This repository prepares artifacts under:

```
logs/           # stdout/stderr from every script invocation (including failures)
traces/         # structured JSON summaries per run (git-tracked when small)
results/        # numbers tables written by harness (gitignore large binaries)
```

## Per-run JSON schema (`traces/<run_id>.json`)

- `run_id`, `timestamp_utc`, `agent`: model + environment
- `upstream_commit`: `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f`
- `mode`: `verify_sweep` | `smoke_gpu` | `run_layer13` | `modal_dry_run`
- `inputs`: paths to sweep, puzzles, model (no secrets)
- `metrics`: arm-level solve rates, CIs, forgotten recovery
- `verdict`: one of `reproduced` | `falsified-as-stated` | `claim-holds` | `inconclusive` | `pending`
- `blocked`: list of human actions required (e.g. Modal credit, Figshare download)

## Log naming

`logs/YYYYMMDD_HHMMSS_<script>_<mode>.log`

Failed runs must remain in `logs/` unedited for submission checklist.