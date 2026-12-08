---
license: gpl-3.0
pretty_name: Leela layer-13 steering reproduction — run traces and logs
tags:
- agent-traces
- reproduction
- neurips-2026-ml-intern-repro
---

# Leela layer-13 steering reproduction — run traces and logs

Run-level evidence for the NeurIPS 2026 ML Intern Reproduction hackathon entry on arXiv [2508.21380](https://arxiv.org/abs/2508.21380) (claim row 32: opponent-threat steering after layer 13 on Lc0 T82, Fig. 6 right, §3.3, App. O).

This bundle contains per-run JSON traces (including bit-packed per-puzzle outcomes from clean Modal T4 reruns), command and CLI logs (including failed, interrupted, and blocked runs), aggregate results tables and summaries, the pre-registration, the redacted build-agent task brief, and a SHA-256 manifest.

License: **GPL-3.0** (matching `LICENSE` and upstream `hartigel/leela-logit-lens`; the authors' Figshare deposit remains CC BY 4.0).

## What is NOT included

- **The Leela agent session transcript could not be recovered.** No transcript of the AI agent sessions that did the Leela work is available, so this dataset has no agent chat log. It stays run-level evidence: the per-run JSON traces, command logs, results summaries, pre-registration and the redacted task brief listed below.
- **What IS included:** the run-level evidence the agents produced — per-run JSON traces with per-puzzle outcomes (`traces/`), command logs including failed, interrupted, and blocked runs (`logs/`), aggregate summaries (`results/`), the pre-registration (`PREREGISTRATION.md`), and the redacted task brief given to the build agent (`brief/agent_task_brief_redacted.md`).
- **Redacted task brief:** 3 lines of `brief/agent_task_brief_redacted.md` — specifically **lines 60, 61, and 62** — are redacted because they named unrelated projects and people (replaced with `[line 60/61/62 redacted: internal coordination text naming other projects or people]`). Nothing else about how the agents were prompted is documented beyond what that file shows.
- **Modal workspace billing exports are withheld** because they list unrelated apps (also noted inside `logs/archive/20261130_modal_smoke1_libgl_fail.json`).
- **Full Modal app logs** for the earlier apps (`ap-BQ74FY1OyJosYh2np8IcnU`, `ap-jDRCmlY4f0rVbZc5wKYwca`) are not stored as files here; only recorded excerpts appear in `results/modal_independent/provenance_m_b0.json`.

## Exact inventory

`MANIFEST.json` lists relative path, byte size, and SHA-256 for all **56** other files in this bundle (**57** files total including `MANIFEST.json`).

| Folder / path | File count | Contents and what produced them |
| --- | ---: | --- |
| `traces/` | 5 | Per-run JSON traces: `20251130T085900Z_scaffold_blocked.json` (initial scaffold state); `20261130T085724Z_verify_sweep.json` and `20261130T090257Z_verify_sweep.json` (produced by `scripts/run_end_to_end.py verify-sweep`); `20261206T000911Z_clean_modal_rerun_m_b0.json` (produced by `modal/clean_rerun_m_b0.py`, app `ap-in0qQopWPIiwtTK1qGthu4`, 13 configs: B0 + 12 M strengths with per-puzzle outcomes); `20261206T011622Z_clean_modal_rerun_b1_b2_forgotten.json` (produced by `modal/clean_rerun_rest.py`, app `ap-q9Vj9M65AzaVhdo9BQxwBM`, 600 B1 + 50 B2 configs + 8,595 forgotten-set outcomes). |
| `logs/` (top level) | 2 | `20261130_modal_auth_blocked.json` (recorded when Modal CLI had no workspace auth configured); `forgotten_full_8595.log` (CPU sharded ONNX run over all 8,595 held-out forgotten puzzles via `scripts/forgotten_cpu_sharded.py`). |
| `logs/archive/` | 30 | 28 `.log` files and 2 `.json` files (`20261130_modal_smoke1_libgl_fail.json`, `smoke_modal.json`) archived from Figshare fetches (`scripts/fetch_figshare.py`), CPU sweep checks (`scripts/run_end_to_end.py verify-sweep`), CPU forgotten smoke/bench/subset/full runs (`scripts/forgotten_cpu_sharded.py`), earlier Modal runs/aggregation/verification (`modal/leela_independent_runs.py`, `modal/verify_m_b0.py`), and the 2026-12-06 clean Modal rerun CLI sessions (`modal/clean_rerun_m_b0.py`, `modal/clean_rerun_rest.py`). |
| `results/` (top level) | 3 | `RESULTS_TABLE.md` (paper-vs-recorded summary table and provenance notes), `forgotten_full_latest.json` and `forgotten_subset_latest.json` (latest CPU ONNX forgotten-set summaries from `scripts/forgotten_cpu_sharded.py`). |
| `results/clean_rerun/` | 2 | `20261206T000911Z_summary.json` (produced by `scripts/aggregate_clean_rerun.py` on the M/B0 clean-rerun trace) and `20261206T011622Z_summary.json` (produced by `scripts/aggregate_clean_rerun_rest.py` on the B1/B2/forgotten clean-rerun trace). |
| `results/modal_independent/` | 6 | Earlier Modal run summaries and ledgers produced by `modal/leela_independent_runs.py` and `modal/verify_m_b0.py`: `forgotten_summary.json`, `ledger_summary.json`, `progress.json`, `provenance_m_b0.json`, `results_table.json`, `verify_m_b0.json`. |
| `results/forgotten_cpu/` | 5 | Sharded CPU ONNX forgotten-set outputs produced by `scripts/forgotten_cpu_sharded.py`: `full/run_meta.json`, `full/summary.json`, `subset_n1000_seed42/run_meta.json`, `subset_n1000_seed42/subset_manifest.json`, `subset_n1000_seed42/summary.json`. |
| `brief/` | 1 | `agent_task_brief_redacted.md` (copy of `docs/agent_task_brief_redacted.md`, the build-agent task brief with lines 60–62 redacted). |
| Root files | 3 | `PREREGISTRATION.md` (protocol v1 copied 30 Nov 2026), `README.md` (this dataset card), `MANIFEST.json` (deterministic path/size/SHA-256 index of the 56 other files). |

## Failed, interrupted, and blocked runs

All failed, interrupted, and blocked runs retained in the repository are preserved unedited in this bundle:

### Blocked runs

- `traces/20251130T085900Z_scaffold_blocked.json` — initial scaffold trace before Figshare download, GPU access, or Modal credit (`gpu_available: false`, `smoke_test: "not_run"`).
- `traces/20261130T085724Z_verify_sweep.json` — `verify_sweep` blocked because `results/steering/sweep.pkl.gz` was missing prior to download.
- `logs/20261130_modal_auth_blocked.json` — Modal execution blocked (`reason: "missing_modal_auth"`, no `MODAL_TOKEN_ID` / `MODAL_TOKEN_SECRET` in environment and no `~/.modal.toml`).

### Failed runs

- `logs/archive/20261130_090041_verify_sweep.log` — failed with `RuntimeError: operator torchvision::nms does not exist`.
- `logs/archive/20261130_090154_forgotten_cpu_smoke.log` — failed with `/usr/bin/time: No such file or directory`.
- `logs/archive/20261130_090208_forgotten_cpu_smoke.log` — failed with `TypeError: Object of type device is not JSON serializable`.
- `logs/archive/forgotten_bench200.log` — contains `RuntimeError: Error: cannot set number of interop threads after parallel work has started or set_num_interop_threads called` traceback from a multiprocessing worker before the subsequent run completed.
- `logs/archive/20261130_modal_smoke1_libgl_fail.json` — Modal GPU smoke test failed with `ImportError: libGL.so.1` before rebuilding the container image with `libgl1` (workspace billing snapshot redacted).
- `logs/archive/20261130T1758Z_modal_all_include_forgotten.log` — Modal launch failed with `TypeError: _Secret.from_name() got an unexpected keyword argument 'required'`.
- `logs/archive/20261130T1803Z_modal_all_include_forgotten.log` — Modal run failed with `RuntimeError: stack expects a non-empty TensorList` and `NameError: name 'Path' is not defined`.
- `logs/archive/20261130T193914Z_modal_sharded_detach.log` — Modal CLI rejected argument: `Error: No such option '--n-containers'`.
- `logs/archive/20261130T193929Z_modal_sharded_detach.log` — detached sharded Modal run failed with `RemoteError`.

### Interrupted or aborted runs

- `logs/archive/20261130_090425_forgotten_cpu_bench_200.log` — partial 200-puzzle CPU benchmark log (logged 2 of 4 shards before re-running in `logs/archive/20261130_090500_forgotten_cpu_bench_200.log`).
- `logs/archive/20261130T1759Z_modal_all_include_forgotten.log` — short Modal run stopped after ~3 minutes to enable log streaming.
- `logs/archive/20261130T1805Z_modal_all_include_forgotten.log` — aborted all-concepts sweep (~45h ETA at 0.6/min) after recording B0 baseline (`88.6%`) to restart M+B1 only.
- `logs/archive/20261130T1815Z_modal_m_b1_b2_forgotten.log` — single-container M+B1 run stopped at `[48/612]` and superseded by the sharded detached launch.
- `logs/archive/20261206_clean_rerun_rest_first_launch_INTERRUPTED_modal_cli.log` — first launch (`ap-5QNYdDTaYcvGxKynAkPn5V`) of the clean B1/B2/forgotten Modal rerun cancelled at 150/650 configs (`modal.exception.InputCancellation` / `RemoteError`), superseded by relaunch `ap-q9Vj9M65AzaVhdo9BQxwBM` (`logs/archive/20261206_clean_rerun_rest_relaunch_modal_cli.log`).

## Link to code and Space

- **Code repository:** [github.com/jerrydjin/leela-repro](https://github.com/jerrydjin/leela-repro)
- **Hugging Face Space:** [huggingface.co/spaces/jerrydjin/leela-repro](https://huggingface.co/spaces/jerrydjin/leela-repro)

## Author's note

*(Empty. Jerry writes this section in his own words.)*
