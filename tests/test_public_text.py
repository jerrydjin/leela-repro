"""The public tree must not point at a private Origin host, a box path, a token, or agent names."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = (
    "origin." + "cursor.com",
    "/" + "cursor/stores",
    "/" + "workspace/modal-venv",
    "/" + "workspace/ml-intern-repro",
)
TOKEN_ASSIGNMENT = ("MODAL_TOKEN_ID" + "=", "MODAL_TOKEN_SECRET" + "=")
_AGENT_NAMES = ("Mich" + "ael", "Je" + "ff", "And" + "rej", "Gr" + "ok")
AGENT_NAME = re.compile(r"(?i)(?<![A-Za-z])(" + "|".join(_AGENT_NAMES) + r")(?![A-Za-z])")
INTERPRETABLE = ("interpretable" + " intelligence", "interpretable" + "intelligence")
TEXT_SUFFIXES = {".py", ".md", ".json", ".yml", ".yaml", ".toml", ".sh", ".txt", ".html", ".log"}


def _tracked_text_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".git", ".venv", "__pycache__", "upstream"} for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield path


def test_tracked_text_has_no_private_origin_box_path_or_token_value() -> None:
    offenders: list[str] = []
    for path in _tracked_text_files():
        text = path.read_text(errors="replace")
        relative = path.relative_to(ROOT).as_posix()
        for needle in FORBIDDEN:
            if needle in text:
                offenders.append(f"{relative}: contains {needle}")
        for prefix in TOKEN_ASSIGNMENT:
            for line in text.splitlines():
                stripped = line.strip()
                if prefix in stripped and not stripped.endswith(prefix) and "must already" not in stripped:
                    # An assignment is a value only when something follows the equals sign.
                    after = stripped.split(prefix, 1)[1].strip().strip("\"'")
                    if after and after not in {"", "null"}:
                        offenders.append(f"{relative}: token assignment")
    assert offenders == []


def test_public_tree_has_no_agent_names_or_interpretable_intelligence() -> None:
    offenders: list[str] = []
    for path in _tracked_text_files():
        relative = path.relative_to(ROOT).as_posix()
        blob = relative + "\n" + path.read_text(errors="replace")
        folded = blob.casefold()
        if AGENT_NAME.search(blob):
            offenders.append(f"{relative}: agent name")
        for needle in INTERPRETABLE:
            if needle in folded:
                offenders.append(f"{relative}: {needle}")
    assert offenders == []


def test_readmes_declare_category_license_and_provenance() -> None:
    readme = (ROOT / "README.md").read_text()
    space = (ROOT / "space" / "README.md").read_text()
    for label, text in (("README.md", readme), ("space/README.md", space)):
        assert "Open artifact" in text, label
        assert "GPL-3.0" in text, label
        assert "Author's note" in text, label
        assert "ap-BQ74FY1OyJosYh2np8IcnU" in text, label
        assert "ap-jDRCmlY4f0rVbZc5wKYwca" in text, label
        assert "ran_ok" in text, label
        assert "does not report a dollar cost" in text, label
        assert "200 half-splits" in text, label
    # The Author's note heading must stay. Its body is Jerry's; a filled note passes.
