"""Tests for the self-contained Space bundle and staged Hub dataset."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from test_public_text import (
    AGENT_NAME,
    FORBIDDEN,
    INTERPRETABLE,
    TEXT_SUFFIXES,
    TOKEN_ASSIGNMENT,
)

ROOT = Path(__file__).resolve().parents[1]
SPACE_DIR = ROOT / "space"
HUB_DIR = ROOT / "hub" / "leela-repro-agent-traces"

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ABS_PATH_NEEDLES = ("/" + "home/", "/" + "workspace", "/" + "Users/")


def test_sync_hub_bundles_check_passes() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "sync_hub_bundles.py"), "--check"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"


def test_space_run_end_to_end_in_temp_copy(tmp_path: Path) -> None:
    temp_space = tmp_path / "space"
    shutil.copytree(
        SPACE_DIR,
        temp_space,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "recomputed_summary.json"),
    )

    help_proc = subprocess.run(
        [sys.executable, "run_end_to_end.py", "--help"],
        cwd=temp_space,
        check=False,
        capture_output=True,
        text=True,
    )
    assert help_proc.returncode == 0
    normalized_help = " ".join(help_proc.stdout.split())
    assert (
        "GPU stages (Lc0 inference on Modal) are not rerun here; "
        "this recomputes the statistics from the stored per-puzzle outcomes."
    ) in normalized_help

    proc = subprocess.run(
        [sys.executable, "run_end_to_end.py"],
        cwd=temp_space,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"

    recorded_mb = json.loads(
        (ROOT / "results" / "clean_rerun" / "20261206T000911Z_summary.json").read_text()
    )
    recorded_rest = json.loads(
        (ROOT / "results" / "clean_rerun" / "20261206T011622Z_summary.json").read_text()
    )
    recomputed = json.loads((temp_space / "results" / "recomputed_summary.json").read_text())["recomputed"]

    expected_m = f"{recorded_mb['M_heldout_mean_pct']:.4f}"
    expected_b0 = f"{recorded_mb['B0_pct']:.2f}"
    expected_b1 = f"{recorded_rest['B1_mean_pct']:.5f}"
    expected_b2 = f"{recorded_rest['B2_mean_pct']:.4f}"
    expected_fg = f"{recorded_rest['forgotten_recovery_pct']:.3f}"

    assert expected_m == "92.4252"
    assert expected_b0 == "88.56"
    assert expected_b1 == "88.96512"
    assert expected_b2 == "88.4552"
    assert expected_fg == "71.681"

    assert f"{recomputed['M_heldout_mean_pct']:.4f}" == expected_m
    assert f"{recomputed['B0_pct']:.2f}" == expected_b0
    assert f"{recomputed['B1_mean_pct']:.5f}" == expected_b1
    assert f"{recomputed['B2_mean_pct']:.4f}" == expected_b2
    assert f"{recomputed['forgotten_recovery_pct']:.3f}" == expected_fg

    for token in (expected_m, expected_b0, expected_b1, expected_b2, expected_fg):
        assert token in proc.stdout


def test_space_readme_has_required_sections_and_no_banned_strings() -> None:
    text = (SPACE_DIR / "README.md").read_text(encoding="utf-8")
    assert "sdk: static" in text
    assert "app_file: index.html" in text
    assert "Build category" in text
    assert "## What is in this Space" in text
    for item in ("Code", "Environment", "Results", "Logs", "Verdict", "Agent trace"):
        assert item in text, f"Missing required item label {item!r} in space/README.md"
    assert "## Results" in text
    assert "## Verdict" in text
    assert "## Agent trace" in text
    assert "NOT YET PUBLISHED" not in text
    assert "https://huggingface.co/datasets/jerrydjin/leela-repro-agent-traces" in text
    assert "unsourced" not in text.casefold()
    assert "13.95" not in text

    # Author's note heading must exist and its body must remain the empty placeholder.
    match = re.search(r"(?ms)^## Author's note\s*\n(.*?)(?:^## |\Z)", text)
    assert match is not None, "Missing '## Author's note' heading"
    body = match.group(1).strip()
    assert body.startswith("*(Empty.") and body.endswith(")*"), f"Author's note was unexpectedly filled: {body!r}"


def test_hub_manifest_hashes_match_files() -> None:
    manifest_path = HUB_DIR / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest["files"]
    assert manifest["file_count"] == len(entries)

    listed_paths = [e["path"] for e in entries]
    assert listed_paths == sorted(listed_paths)
    assert len(listed_paths) == len(set(listed_paths))
    assert "MANIFEST.json" not in listed_paths

    actual_paths = sorted(
        p.relative_to(HUB_DIR).as_posix()
        for p in HUB_DIR.rglob("*")
        if p.is_file() and p.name != "MANIFEST.json"
    )
    assert listed_paths == actual_paths

    total_bytes = 0
    for entry in entries:
        file_path = HUB_DIR / entry["path"]
        data = file_path.read_bytes()
        assert entry["size"] == len(data), entry["path"]
        assert entry["sha256"] == hashlib.sha256(data).hexdigest(), entry["path"]
        total_bytes += len(data)
    assert manifest["total_bytes"] == total_bytes


def test_space_and_hub_public_text_scan() -> None:
    offenders: list[str] = []
    for bundle_root in (SPACE_DIR, HUB_DIR):
        for path in sorted(bundle_root.rglob("*")):
            if not path.is_file():
                continue
            if any(part in {".git", ".venv", "__pycache__", "upstream"} for part in path.parts):
                continue
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            blob = rel + "\n" + text
            folded = blob.casefold()

            for needle in FORBIDDEN:
                if needle in text:
                    offenders.append(f"{rel}: contains {needle}")
            for prefix in TOKEN_ASSIGNMENT:
                for line in text.splitlines():
                    stripped = line.strip()
                    if prefix in stripped and not stripped.endswith(prefix) and "must already" not in stripped:
                        after = stripped.split(prefix, 1)[1].strip().strip("\"'")
                        if after and after not in {"", "null"}:
                            offenders.append(f"{rel}: token assignment")
            if AGENT_NAME.search(blob):
                offenders.append(f"{rel}: agent name")
            for needle in INTERPRETABLE:
                if needle in folded:
                    offenders.append(f"{rel}: {needle}")
            if EMAIL_RE.search(text):
                offenders.append(f"{rel}: email match {EMAIL_RE.findall(text)[:3]}")
            for needle in ABS_PATH_NEEDLES:
                if needle in text:
                    offenders.append(f"{rel}: absolute path {needle}")
    assert offenders == []
