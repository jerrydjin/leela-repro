#!/usr/bin/env python3
"""Deterministically build or verify the self-contained Space and Hub dataset bundles.

Usage:
    python scripts/sync_hub_bundles.py          # rebuild space/ additions and hub/leela-repro-agent-traces/
    python scripts/sync_hub_bundles.py --check  # exit non-zero if committed bundles differ
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path
from typing import Any

import tomllib

REPO_ROOT = Path(__file__).resolve().parents[1]
SPACE_DIR = REPO_ROOT / "space"
HUB_DIR = REPO_ROOT / "hub" / "leela-repro-agent-traces"

if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from leela_repro import (
    PAPER_B0,
    PAPER_FORGOTTEN_RECOVERY,
    PAPER_M,
)

SYS_PATH_OLD = 'sys.path.insert(0, str(ROOT / "src"))'
SYS_PATH_NEW = "sys.path.insert(0, str(ROOT))"

# Files authored directly inside space/ or hub/ (preserved, not overwritten).
SPACE_PRESERVED = {"README.md", "run_end_to_end.py"}
SPACE_IGNORED = {"results/recomputed_summary.json"}
HUB_PRESERVED = {"README.md"}

# CPU-only runtime roots imported by space/run_end_to_end.py and its bundled modules.
CPU_RUNTIME_ROOTS = ("numpy", "pandas", "scipy")


def _marker_matches_py311_linux(marker: str | None) -> bool:
    if not marker:
        return True
    if "win32" in marker or "emscripten" in marker:
        return False
    if "python_full_version < '3.11'" in marker:
        return False
    if "python_full_version >= '3.12'" in marker:
        return False
    if "python_full_version == '3.11.*'" in marker:
        return True
    if "python_full_version >= '3.11'" in marker:
        return True
    if "python_full_version < '3.12'" in marker:
        return True
    raise ValueError(f"Unhandled uv.lock marker for Python 3.11 resolution: {marker!r}")


def _resolve_py311_pins(uv_lock_path: Path) -> list[tuple[str, str]]:
    lock = tomllib.loads(uv_lock_path.read_text())
    packages: list[dict[str, Any]] = lock["package"]

    by_name_ver: dict[tuple[str, str], dict[str, Any]] = {}
    by_name: dict[str, list[dict[str, Any]]] = {}
    for pkg in packages:
        name = str(pkg["name"])
        ver = str(pkg["version"])
        by_name_ver[(name, ver)] = pkg
        by_name.setdefault(name, []).append(pkg)

    root_pkgs = by_name.get("leela-repro-hackathon", [])
    if len(root_pkgs) != 1:
        raise RuntimeError(f"Expected 1 root package in uv.lock, found {len(root_pkgs)}")
    root = root_pkgs[0]

    pinned: dict[str, str] = {}
    queue: list[tuple[str, str]] = []

    for dep in root.get("dependencies", []):
        name = str(dep["name"])
        if name not in CPU_RUNTIME_ROOTS:
            continue
        if not _marker_matches_py311_linux(dep.get("marker")):
            continue
        ver = str(dep["version"])
        pinned[name] = ver
        queue.append((name, ver))

    while queue:
        pkg_name, pkg_ver = queue.pop(0)
        pkg = by_name_ver[(pkg_name, pkg_ver)]
        for dep in pkg.get("dependencies", []):
            if not _marker_matches_py311_linux(dep.get("marker")):
                continue
            dep_name = str(dep["name"])
            if "version" in dep:
                dep_ver = str(dep["version"])
            else:
                candidates = by_name.get(dep_name, [])
                if len(candidates) != 1:
                    raise RuntimeError(f"Ambiguous unversioned dependency {dep_name} in uv.lock")
                dep_ver = str(candidates[0]["version"])
            if dep_name not in pinned:
                pinned[dep_name] = dep_ver
                queue.append((dep_name, dep_ver))
            elif pinned[dep_name] != dep_ver:
                raise RuntimeError(f"Conflicting versions for {dep_name}: {pinned[dep_name]} vs {dep_ver}")

    missing = [r for r in CPU_RUNTIME_ROOTS if r not in pinned]
    if missing:
        raise RuntimeError(f"Missing expected CPU runtime pins from uv.lock: {missing}")
    return sorted(pinned.items())


def _render_requirements_txt(uv_lock_path: Path) -> bytes:
    pins = _resolve_py311_pins(uv_lock_path)
    lines = [
        "# Python 3.11 (pinned from uv.lock; CPU-only runtime dependencies of run_end_to_end.py)",
        *(f"{name}=={ver}" for name, ver in pins),
        "",
    ]
    return "\n".join(lines).encode("utf-8")


def _adjust_aggregate_script(src: Path) -> bytes:
    text = src.read_text(encoding="utf-8")
    count = text.count(SYS_PATH_OLD)
    if count != 1:
        raise RuntimeError(f"Expected exactly 1 occurrence of {SYS_PATH_OLD!r} in {src}, found {count}")
    adjusted = text.replace(SYS_PATH_OLD, SYS_PATH_NEW, 1)
    return adjusted.encode("utf-8")


def _render_index_html(m_b0_summary: dict[str, Any], rest_summary: dict[str, Any]) -> bytes:
    b0 = float(m_b0_summary["B0_pct"])
    b0_ci = m_b0_summary["B0_bootstrap_95ci_pct"]
    m_mean = float(m_b0_summary["M_heldout_mean_pct"])
    m_sd = float(m_b0_summary["M_heldout_sd_pct"])
    m_full = float(m_b0_summary["M_full_at_most_selected_pct"])
    m_ci = m_b0_summary["M_full_bootstrap_95ci_pct"]
    m_s = float(m_b0_summary["M_most_selected_strength"])

    b1 = float(rest_summary["B1_mean_pct"])
    b1_ci = rest_summary["B1_ci_95_across_vectors_pct"]
    b2 = float(rest_summary["B2_mean_pct"])
    b2_ci = rest_summary["B2_ci_95_across_vectors_pct"]
    fg = float(rest_summary["forgotten_recovery_pct"])
    fg_ci = rest_summary["forgotten_bootstrap_95ci_pct"]
    fg_n = int(rest_summary["forgotten_n_heldout"])

    verdicts = rest_summary["verdicts"]
    m_minus_b1 = float(verdicts["M_minus_B1"])
    m_minus_b2 = float(verdicts["M_minus_B2"])

    app_mb = html.escape(str(m_b0_summary["modal_app_id"]))
    app_rest = html.escape(str(rest_summary["modal_app_ids"][-1]))

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Leela layer-13 steering reproduction (arXiv 2508.21380)</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #fafafa;
      --card: #ffffff;
      --text: #1b1f23;
      --muted: #57606a;
      --border: #d0d7de;
      --accent: #0969da;
      --ok-bg: #dafbe1;
      --ok-text: #116329;
      --warn-bg: #fff8c5;
      --warn-border: #d4a72c;
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      margin: 0;
      padding: 2rem 1rem;
    }}
    main {{
      max-width: 960px;
      margin: 0 auto;
    }}
    h1 {{ margin-top: 0; font-size: 1.75rem; }}
    h2 {{ margin-top: 1.75rem; font-size: 1.2rem; border-bottom: 1px solid var(--border); padding-bottom: 0.25rem; }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 1rem 1.25rem;
      margin: 1rem 0;
    }}
    .badge {{
      display: inline-block;
      background: var(--ok-bg);
      color: var(--ok-text);
      font-weight: 600;
      padding: 0.15rem 0.5rem;
      border-radius: 999px;
      font-size: 0.85rem;
    }}
    .notice {{
      background: var(--warn-bg);
      border: 1px solid var(--warn-border);
      border-radius: 6px;
      padding: 0.75rem 1rem;
      margin: 1rem 0;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 0.75rem 0;
      font-size: 0.92rem;
      background: var(--card);
    }}
    th, td {{
      border: 1px solid var(--border);
      padding: 0.5rem 0.65rem;
      text-align: left;
      vertical-align: top;
    }}
    th {{ background: #f6f8fa; }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    code {{
      background: #eff1f3;
      padding: 0.1rem 0.3rem;
      border-radius: 4px;
      font-size: 0.88em;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    ul.links {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 0.5rem 1.25rem;
      padding-left: 1.2rem;
    }}
    .muted {{ color: var(--muted); font-size: 0.9rem; }}
  </style>
</head>
<body>
  <main>
    <h1>Leela layer-13 steering reproduction</h1>
    <p>
      Paper: <a href="https://arxiv.org/abs/2508.21380">arXiv 2508.21380</a> (hackathon claim row 32, opponent-threat steering after layer 13 on Lc0 T82; Fig. 6 right, &sect;3.3, App. O).
    </p>

    <div class="card">
      <p><strong>Build category:</strong> Open artifact. GPU inference runs executed on Modal (workspace <code>jerrydjin</code>, T4 GPUs; clean reruns <code>{app_mb}</code> and <code>{app_rest}</code>). License: GPL-3.0.</p>
      <p><strong>Scope:</strong> Inference on the authors' released steering vectors (<code>gradient_vectors.pkl</code>, <code>layer_mean_norms.pkl</code>) plus re-sampled layer-13 activation-covariance directions (B2). Not a retraining; concept gradients were not recomputed from CCRL; B3 not run.</p>
    </div>

    <h2>Verdict</h2>
    <div class="card">
      <p><span class="badge">Reproduced: Yes</span> &mdash; clean Modal rerun from fresh Figshare inputs gives B0 <strong>{b0:.2f}%</strong> (within &plusmn;0.5 of {PAPER_B0:.1f}) and M <strong>{m_mean:.3f} &plusmn; {m_sd:.3f}%</strong> (within &plusmn;1.0 of {PAPER_M:.2f}).</p>
      <p><span class="badge">Claim holds: Yes</span> &mdash; M beats B1 and B2 by <strong>{m_minus_b1:.2f} pp</strong> and <strong>{m_minus_b2:.2f} pp</strong> with separated 95% CIs; forgotten recovery <strong>{fg:.2f}%</strong> &ge; 60% (n = {fg_n:,}). Falsified-as-stated: <strong>No</strong>. Inconclusive: <strong>No</strong>.</p>
    </div>

    <h2>Results (paper vs recorded clean Modal reruns)</h2>
    <p class="muted">Generated from <code>results/clean_rerun/20261206T000911Z_summary.json</code> and <code>results/clean_rerun/20261206T011622Z_summary.json</code>. Recompute on CPU from bundled traces with <code>python run_end_to_end.py</code>.</p>
    <table>
      <thead>
        <tr>
          <th>Claim component</th>
          <th class="num">Paper</th>
          <th class="num">Recorded (ours)</th>
          <th>95% CI</th>
          <th>Notes</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>B0 unsteered solve (10k)</td>
          <td class="num">{PAPER_B0:.1f}%</td>
          <td class="num"><strong>{b0:.2f}%</strong></td>
          <td>[{b0_ci[0]:.2f}, {b0_ci[1]:.2f}]</td>
          <td>Within &plusmn;0.5 of {PAPER_B0:.1f}; 0 disagreements vs authors' sweep</td>
        </tr>
        <tr>
          <td>M opponent threats L13 held-out</td>
          <td class="num">{PAPER_M:.2f} &plusmn; 0.25%</td>
          <td class="num"><strong>{m_mean:.3f} &plusmn; {m_sd:.3f}%</strong></td>
          <td>Bootstrap at s={m_s:g}: {m_full:.2f}% [{m_ci[0]:.2f}, {m_ci[1]:.2f}]</td>
          <td>200 half-splits (seed 0); 0 disagreements across all 12 strengths</td>
        </tr>
        <tr>
          <td>B1 50 isotropic randoms L13</td>
          <td class="num">~89%</td>
          <td class="num"><strong>{b1:.3f}%</strong></td>
          <td>[{b1_ci[0]:.2f}, {b1_ci[1]:.2f}] (across 50 vectors)</td>
          <td>Mean of 50 held-out cell means (600 configs, 0 errors)</td>
        </tr>
        <tr>
          <td>B2 50 covariance randoms L13</td>
          <td class="num">&mdash;</td>
          <td class="num"><strong>{b2:.3f}%</strong></td>
          <td>[{b2_ci[0]:.2f}, {b2_ci[1]:.2f}] (across 50 vectors)</td>
          <td>Fixed &alpha; = &minus;0.5 &times; layer mean norm (re-sampled covariance)</td>
        </tr>
        <tr>
          <td>Forgotten &alpha;=&minus;0.5 ({fg_n:,} held-out)</td>
          <td class="num">{PAPER_FORGOTTEN_RECOVERY:.1f}%</td>
          <td class="num"><strong>{fg:.2f}%</strong></td>
          <td>[{fg_ci[0]:.2f}, {fg_ci[1]:.2f}]</td>
          <td>&ge;60%; all {fg_n:,} failed unsteered</td>
        </tr>
      </tbody>
    </table>

    <h2>Agent trace dataset</h2>
    <div class="notice">
      <strong>Hub dataset:</strong>
      <a href="https://huggingface.co/datasets/jerrydjin/leela-repro-agent-traces">https://huggingface.co/datasets/jerrydjin/leela-repro-agent-traces</a>
      &mdash; <strong>staged in this repository under <code>hub/leela-repro-agent-traces/</code>, NOT YET PUBLISHED</strong>.
    </div>

    <h2>Files in this Space</h2>
    <ul class="links">
      <li><a href="README.md">README.md</a> (full Space card &amp; provenance)</li>
      <li><a href="run_end_to_end.py">run_end_to_end.py</a> (CPU recomputation script)</li>
      <li><a href="requirements.txt">requirements.txt</a> (pinned Python 3.11 deps)</li>
      <li><a href="PREREGISTRATION.md">PREREGISTRATION.md</a> (fixed protocol v1)</li>
      <li><a href="logs/">logs/</a> (run logs incl. failed/interrupted runs)</li>
      <li><a href="traces/">traces/</a> (per-run JSON traces)</li>
      <li><a href="results/">results/</a> (summaries &amp; <a href="results/RESULTS_TABLE.md">RESULTS_TABLE.md</a>)</li>
    </ul>
  </main>
</body>
</html>
"""
    return doc.encode("utf-8")


def _collect_dir_files(src_dir: Path, dest_prefix: str) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for path in sorted(src_dir.rglob("*")):
        if not path.is_file() or path.name == ".gitkeep":
            continue
        rel = path.relative_to(src_dir).as_posix()
        out[f"{dest_prefix}/{rel}"] = path.read_bytes()
    return out


def _collect_shared_artifacts() -> tuple[dict[str, bytes], dict[str, bytes], dict[str, bytes]]:
    traces: dict[str, bytes] = {}
    for path in sorted((REPO_ROOT / "traces").glob("*.json")):
        traces[f"traces/{path.name}"] = path.read_bytes()

    results: dict[str, bytes] = {}
    results.update(_collect_dir_files(REPO_ROOT / "results" / "clean_rerun", "results/clean_rerun"))
    results.update(_collect_dir_files(REPO_ROOT / "results" / "modal_independent", "results/modal_independent"))
    results.update(_collect_dir_files(REPO_ROOT / "results" / "forgotten_cpu", "results/forgotten_cpu"))
    results["results/RESULTS_TABLE.md"] = (REPO_ROOT / "results" / "RESULTS_TABLE.md").read_bytes()
    for path in sorted((REPO_ROOT / "results").glob("forgotten_*_latest.json")):
        results[f"results/{path.name}"] = path.read_bytes()

    logs: dict[str, bytes] = {}
    for path in sorted((REPO_ROOT / "logs").glob("*.json")):
        logs[f"logs/{path.name}"] = path.read_bytes()
    logs["logs/forgotten_full_8595.log"] = (REPO_ROOT / "logs" / "forgotten_full_8595.log").read_bytes()
    logs.update(_collect_dir_files(REPO_ROOT / "logs" / "archive", "logs/archive"))

    return traces, results, logs


def build_expected_space_files() -> dict[str, bytes]:
    traces, results, logs = _collect_shared_artifacts()
    expected: dict[str, bytes] = {}

    for name in ("__init__.py", "heldout.py", "bootstrap.py"):
        expected[f"leela_repro/{name}"] = (REPO_ROOT / "src" / "leela_repro" / name).read_bytes()

    for name in ("aggregate_clean_rerun.py", "aggregate_clean_rerun_rest.py"):
        expected[f"scripts/{name}"] = _adjust_aggregate_script(REPO_ROOT / "scripts" / name)

    for name in ("clean_rerun_m_b0.py", "clean_rerun_rest.py"):
        expected[f"modal/{name}"] = (REPO_ROOT / "modal" / name).read_bytes()

    expected.update(traces)
    expected.update(results)
    expected.update(logs)

    expected["PREREGISTRATION.md"] = (REPO_ROOT / "PREREGISTRATION.md").read_bytes()
    expected["requirements.txt"] = _render_requirements_txt(REPO_ROOT / "uv.lock")

    m_b0_summary = json.loads(
        (REPO_ROOT / "results" / "clean_rerun" / "20261206T000911Z_summary.json").read_text(encoding="utf-8")
    )
    rest_summary = json.loads(
        (REPO_ROOT / "results" / "clean_rerun" / "20261206T011622Z_summary.json").read_text(encoding="utf-8")
    )
    expected["index.html"] = _render_index_html(m_b0_summary, rest_summary)

    return expected


def build_expected_hub_files() -> dict[str, bytes]:
    traces, results, logs = _collect_shared_artifacts()
    expected: dict[str, bytes] = {}
    expected.update(logs)
    expected.update(traces)
    expected.update(results)
    expected["brief/agent_task_brief_redacted.md"] = (
        REPO_ROOT / "docs" / "agent_task_brief_redacted.md"
    ).read_bytes()
    expected["PREREGISTRATION.md"] = (REPO_ROOT / "PREREGISTRATION.md").read_bytes()

    # Include authored hub README.md when computing MANIFEST.json.
    manifest_entries_src: dict[str, bytes] = dict(expected)
    for preserved in HUB_PRESERVED:
        p = HUB_DIR / preserved
        if not p.is_file():
            raise RuntimeError(f"Required authored hub file missing: {p}")
        manifest_entries_src[preserved] = p.read_bytes()

    file_records = []
    total_bytes = 0
    for rel in sorted(manifest_entries_src):
        data = manifest_entries_src[rel]
        total_bytes += len(data)
        file_records.append(
            {
                "path": rel,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )

    manifest = {
        "bundle": "leela-repro-agent-traces",
        "file_count": len(file_records),
        "total_bytes": total_bytes,
        "files": file_records,
    }
    expected["MANIFEST.json"] = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    return expected


def _is_ignored(rel: str, ignored_paths: set[str]) -> bool:
    if rel in ignored_paths:
        return True
    parts = Path(rel).parts
    return "__pycache__" in parts or rel.endswith(".pyc")


def _sync_bundle(
    target_dir: Path,
    expected: dict[str, bytes],
    preserved: set[str],
    ignored: set[str],
    check: bool,
) -> list[str]:
    diffs: list[str] = []

    for rel, data in sorted(expected.items()):
        dest = target_dir / rel
        if not dest.is_file():
            diffs.append(f"MISSING {dest.relative_to(REPO_ROOT).as_posix()}")
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
        else:
            existing = dest.read_bytes()
            if existing != data:
                diffs.append(f"DIFFERS {dest.relative_to(REPO_ROOT).as_posix()}")
                if not check:
                    dest.write_bytes(data)

    if target_dir.exists():
        for path in sorted(target_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(target_dir).as_posix()
            if rel in expected or rel in preserved or _is_ignored(rel, ignored):
                continue
            diffs.append(f"EXTRA   {path.relative_to(REPO_ROOT).as_posix()}")
            if not check:
                path.unlink()

    return diffs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build or check the self-contained space/ and hub/leela-repro-agent-traces/ bundles."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify committed bundles match a fresh build without modifying any files.",
    )
    args = parser.parse_args()

    space_expected = build_expected_space_files()
    hub_expected = build_expected_hub_files()

    space_diffs = _sync_bundle(SPACE_DIR, space_expected, SPACE_PRESERVED, SPACE_IGNORED, check=args.check)
    hub_diffs = _sync_bundle(HUB_DIR, hub_expected, HUB_PRESERVED, set(), check=args.check)

    all_diffs = [*space_diffs, *hub_diffs]
    if args.check:
        if all_diffs:
            print("Bundle check FAILED. Run `python scripts/sync_hub_bundles.py` to sync:", file=sys.stderr)
            for item in all_diffs:
                print(f"  {item}", file=sys.stderr)
            return 1
        print(
            f"Bundle check OK: {len(space_expected)} managed space/ files, "
            f"{len(hub_expected)} managed hub/leela-repro-agent-traces/ files."
        )
        return 0

    print(
        f"Synced {len(space_expected)} managed space/ files and "
        f"{len(hub_expected)} managed hub/leela-repro-agent-traces/ files "
        f"({len(all_diffs)} updated)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
