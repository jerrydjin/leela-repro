#!/usr/bin/env python3
"""Download pinned Figshare files for Leela repro (article 29959928)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ARTICLE_ID = 29959928
API = f"https://api.figshare.com/v2/articles/{ARTICLE_ID}"

# Pinned destinations and expected MD5 (supplied_md5 from Figshare API, 2026-11-30)
PINNED: list[tuple[str, str, str]] = [
    ("steering.tar.gz", "steering.tar.gz", "3be5a2e82640c0ba41d0c2bc897ccc33"),
    ("lc0-original.onnx", "lc0-original.onnx", "1243ff74b88e5a31b2e07b76af060d75"),
    ("puzzles.csv", "data/puzzles.csv", "25c0ed4842bd5ff5e507f00ca29b4d53"),
    ("puzzle_histories.csv", "data/puzzle_histories.csv", "3dd6d4a7346b66ac2ff70c70228da816"),
    (
        "forgotten_puzzles_without_corruptions.pkl",
        "forgotten_puzzles_without_corruptions.pkl",
        "8673da8f3f5d34cd31769c02e33a217c",
    ),
    ("puzzle_results.csv", "results/puzzle_results.csv", "4ec81e30d9dcca9032aec892eb87672b"),
]

USER_AGENT = "Mozilla/5.0 (compatible; leela-repro-hackathon/0.1)"


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=600) as resp, tmp.open("wb") as out:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)
    tmp.replace(dest)


def main() -> int:
    repo = Path(__file__).resolve().parents[1]
    log_dir = repo / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    log_path = log_dir / f"{ts}_fetch_figshare.log"
    lines: list[str] = []

    def log(msg: str) -> None:
        lines.append(msg)
        print(msg, flush=True)

    log(f"=== fetch_figshare {ts} ===")
    meta = fetch_json(API)
    by_name = {f["name"]: f for f in meta["files"]}

    failed = False
    for fig_name, rel_dest, expected_md5 in PINNED:
        final = repo / rel_dest
        if final.is_file() and md5_file(final) == expected_md5:
            log(f"OK skip (checksum): {rel_dest}")
            continue
        entry = by_name.get(fig_name)
        if not entry:
            log(f"ERROR missing API file: {fig_name}")
            failed = True
            continue
        url = entry["download_url"]
        api_md5 = entry.get("supplied_md5") or entry.get("computed_md5")
        if api_md5 and api_md5 != expected_md5:
            log(f"WARN MD5 drift {fig_name}: pinned {expected_md5} api {api_md5}")
        try:
            log(f"Downloading {fig_name} ({entry['size']:,} bytes) ...")
            download(url, final)
            got = md5_file(final)
            if got != expected_md5:
                log(f"ERROR MD5 {fig_name}: expected {expected_md5} got {got}")
                failed = True
            else:
                log(f"OK {rel_dest}")
        except Exception as e:
            log(f"ERROR download {fig_name}: {e}")
            failed = True

    steering_tgz = repo / "steering.tar.gz"
    sweep = repo / "results" / "steering" / "sweep.pkl.gz"
    if steering_tgz.is_file() and not sweep.is_file():
        import tarfile

        log("Extracting steering.tar.gz -> results/")
        repo.joinpath("results", "steering").mkdir(parents=True, exist_ok=True)
        with tarfile.open(steering_tgz, "r:gz") as tf:
            tf.extractall(repo / "results", filter="data")

    log_path.write_text("\n".join(lines) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())