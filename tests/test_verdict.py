"""CPU tests for pre-registered verdict labels and the recorded results table."""

from __future__ import annotations

import json
import re
from pathlib import Path

from leela_repro.verdict import VerdictInput, evaluate_verdict

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "PREREGISTRATION.md"
RESULTS_TABLE = ROOT / "results" / "modal_independent" / "results_table.json"


def _input(
    *,
    b0_mean: float = 80.0,
    m_mean: float = 95.0,
    b1_mean: float = 90.0,
    b2_mean: float = 88.0,
    m_ci: tuple[float, float] = (94.0, 96.0),
    b1_ci: tuple[float, float] = (89.0, 91.0),
    b2_ci: tuple[float, float] = (87.0, 89.0),
    forgotten_recovery_pct: float | None = 70.0,
) -> VerdictInput:
    return VerdictInput(
        b0_mean=b0_mean,
        m_mean=m_mean,
        b1_mean=b1_mean,
        b2_mean=b2_mean,
        m_ci=m_ci,
        b1_ci=b1_ci,
        b2_ci=b2_ci,
        forgotten_recovery_pct=forgotten_recovery_pct,
    )


def _thresholds(text: str) -> dict[str, float]:
    reproduced = re.search(
        r"B0 within ±(?P<b0_tol>\d+(?:\.\d+)?) of (?P<b0>\d+(?:\.\d+)?) "
        r"and M within ±(?P<m_tol>\d+(?:\.\d+)?) of (?P<m>\d+(?:\.\d+)?)",
        text,
    )
    falsified_margin = re.search(r"by ≤(?P<margin>[\d.]+) pt", text)
    falsified_forgotten = re.search(r"forgotten recovery &lt;(?P<pct>[\d.]+)%", text)
    claim_margin = re.search(r"by ≥(?P<margin>[\d.]+) pts", text)
    claim_forgotten = re.search(r"forgotten recovery ≥(?P<pct>[\d.]+)%", text)
    assert reproduced is not None
    assert falsified_margin is not None
    assert falsified_forgotten is not None
    assert claim_margin is not None
    assert claim_forgotten is not None
    return {
        "b0": float(reproduced.group("b0")),
        "b0_tol": float(reproduced.group("b0_tol")),
        "m": float(reproduced.group("m")),
        "m_tol": float(reproduced.group("m_tol")),
        "falsified_margin": float(falsified_margin.group("margin")),
        "falsified_forgotten": float(falsified_forgotten.group("pct")),
        "claim_margin": float(claim_margin.group("margin")),
        "claim_forgotten": float(claim_forgotten.group("pct")),
    }


def _overlap(left: list[float], right: list[float]) -> bool:
    return not (left[1] < right[0] or left[0] > right[1])


def test_reproduced_band_is_inclusive_and_reported_first() -> None:
    assert (
        evaluate_verdict(_input(b0_mean=88.6 + 0.5, m_mean=92.43 + 1.0, forgotten_recovery_pct=10.0))
        == "reproduced"
    )
    outside = _input(b0_mean=88.6 + 0.5 + 1e-6, m_mean=92.43 + 1.0, b1_mean=93.0, b2_mean=92.0)
    assert evaluate_verdict(outside) == "falsified-as-stated"


def test_falsified_by_margin_ci_overlap_or_forgotten() -> None:
    assert evaluate_verdict(_input(b1_mean=94.2, b2_mean=94.0)) == "falsified-as-stated"
    assert evaluate_verdict(_input(m_ci=(94.0, 96.0), b1_ci=(95.0, 97.0))) == "falsified-as-stated"
    assert evaluate_verdict(_input(forgotten_recovery_pct=49.9)) == "falsified-as-stated"
    touching = _input(m_ci=(90.0, 91.0), b1_ci=(91.0, 92.0), b1_mean=91.5, b2_mean=80.0, m_mean=95.0)
    assert evaluate_verdict(touching) == "falsified-as-stated"


def test_claim_holds_requires_both_controls_and_forgotten() -> None:
    assert evaluate_verdict(_input()) == "claim-holds"
    # Worse control's CI overlaps M. Margins are still >= 2 and the better CI is clear,
    # so this is not falsified-as-stated. It is also not claim-holds.
    overlapped_worse = _input(b2_mean=80.0, b2_ci=(94.5, 96.5))
    assert evaluate_verdict(overlapped_worse) == "inconclusive"
    assert evaluate_verdict(_input(forgotten_recovery_pct=59.9)) == "inconclusive"
    assert evaluate_verdict(_input(forgotten_recovery_pct=None)) == "inconclusive"


def test_inconclusive_when_margin_is_between_the_two_lines() -> None:
    assert evaluate_verdict(_input(b1_mean=93.5, b2_mean=93.0)) == "inconclusive"


def test_results_table_matches_preregistration_thresholds() -> None:
    text = PREREG.read_text()
    limits = _thresholds(text)
    assert "Inconclusive:** anything else." in text

    table = json.loads(RESULTS_TABLE.read_text())
    computed = table["computed"]
    verdicts = table["verdicts"]
    b0 = float(computed["B0_full_pct"])
    m_mean = float(computed["M_heldout_mean_pct"])
    b1 = float(computed["B1_mean_pct"])
    b2 = float(computed["B2_mean_pct"])
    m_ci = [float(x) for x in computed["M_ci_used_for_verdict_pct"]]
    b1_ci = [float(x) for x in computed["B1_ci_95_across_vectors_pct"]]
    b2_ci = [float(x) for x in computed["B2_ci_95_across_vectors_pct"]]
    forgotten = float(computed["forgotten_recovery_pct"])

    reproduced = abs(b0 - limits["b0"]) <= limits["b0_tol"] and abs(m_mean - limits["m"]) <= limits["m_tol"]
    best = max(b1, b2)
    best_ci = b1_ci if b1 >= b2 else b2_ci
    falsified = (
        (m_mean - best) <= limits["falsified_margin"]
        or _overlap(m_ci, best_ci)
        or forgotten < limits["falsified_forgotten"]
    )
    claim_holds = (
        (m_mean - b1) >= limits["claim_margin"]
        and (m_mean - b2) >= limits["claim_margin"]
        and not _overlap(m_ci, b1_ci)
        and not _overlap(m_ci, b2_ci)
        and forgotten >= limits["claim_forgotten"]
    )
    inconclusive = not (reproduced or falsified or claim_holds)

    assert verdicts["reproduced"] is True
    assert verdicts["reproduced"] is reproduced
    assert verdicts["falsified-as-stated"] is falsified
    assert verdicts["claim-holds"] is claim_holds
    assert verdicts["inconclusive"] is inconclusive
    assert evaluate_verdict(
        VerdictInput(
            b0_mean=b0,
            m_mean=m_mean,
            b1_mean=b1,
            b2_mean=b2,
            m_ci=(m_ci[0], m_ci[1]),
            b1_ci=(b1_ci[0], b1_ci[1]),
            b2_ci=(b2_ci[0], b2_ci[1]),
            forgotten_recovery_pct=forgotten,
        )
    ) == "reproduced"
