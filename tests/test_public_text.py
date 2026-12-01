"""The public tree must not point at a private Origin host, a box path, or a token."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = (
    "origin." + "cursor.com",
    "/" + "cursor/stores",
    "/" + "workspace/modal-venv",
    "/" + "workspace/ml-intern-repro",
)
TOKEN_ASSIGNMENT = ("MODAL_TOKEN_ID" + "=", "MODAL_TOKEN_SECRET" + "=")


def test_tracked_text_has_no_private_origin_box_path_or_token_value() -> None:
    offenders: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {".git", ".venv", "__pycache__"} for part in path.parts):
            continue
        if path.suffix.lower() not in {".py", ".md", ".json", ".yml", ".yaml", ".toml", ".sh", ".txt"}:
            continue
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
