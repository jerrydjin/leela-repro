"""Pre-registered verdict lines (PREREGISTRATION.md)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class VerdictInput:
    b0_mean: float
    m_mean: float
    b1_mean: float
    b2_mean: float
    m_ci: tuple[float, float]
    b1_ci: tuple[float, float]
    b2_ci: tuple[float, float]
    forgotten_recovery_pct: float | None


def _intervals_overlap(left: tuple[float, float], right: tuple[float, float]) -> bool:
    """Closed intervals overlap, including a shared endpoint."""
    return not (left[1] < right[0] or left[0] > right[1])


def evaluate_verdict(v: VerdictInput) -> str:
    """Return one verdict label. Thresholds are the fixed lines in PREREGISTRATION.md.

    Reproduced is reported first when it applies. Otherwise the label is
    falsified-as-stated, claim-holds, or inconclusive. Falsified compares M
    with the better of B1 and B2. Claim-holds requires both controls to be
    beaten by at least 2 points with non-overlapping 95% CIs.
    """
    reproduced = abs(v.b0_mean - 88.6) <= 0.5 and abs(v.m_mean - 92.43) <= 1.0
    if reproduced:
        return "reproduced"

    b1_overlap = _intervals_overlap(v.m_ci, v.b1_ci)
    b2_overlap = _intervals_overlap(v.m_ci, v.b2_ci)
    best_is_b1 = v.b1_mean >= v.b2_mean
    best_mean = v.b1_mean if best_is_b1 else v.b2_mean
    best_overlap = b1_overlap if best_is_b1 else b2_overlap
    forgotten = v.forgotten_recovery_pct
    falsified = (
        (v.m_mean - best_mean) <= 1.0
        or best_overlap
        or (forgotten is not None and forgotten < 50.0)
    )
    if falsified:
        return "falsified-as-stated"

    claim_holds = (
        (v.m_mean - v.b1_mean) >= 2.0
        and (v.m_mean - v.b2_mean) >= 2.0
        and not b1_overlap
        and not b2_overlap
        and forgotten is not None
        and forgotten >= 60.0
    )
    if claim_holds:
        return "claim-holds"

    return "inconclusive"