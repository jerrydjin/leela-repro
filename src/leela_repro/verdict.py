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


def evaluate_verdict(v: VerdictInput) -> str:
    """Return verdict label without inventing numbers."""
    reproduced = (
        abs(v.b0_mean - 88.6) <= 0.5
        and abs(v.m_mean - 92.43) <= 1.0
    )
    if reproduced:
        return "reproduced"

    best_random = max(v.b1_mean, v.b2_mean)
    best_random_ci = v.b1_ci if v.b1_mean >= v.b2_mean else v.b2_ci
    m_lo, m_hi = v.m_ci
    r_lo, r_hi = best_random_ci
    cis_overlap = not (m_hi < r_lo or m_lo > r_hi)
    falsified = (
        (v.m_mean - best_random) <= 1.0
        or cis_overlap
        or (v.forgotten_recovery_pct is not None and v.forgotten_recovery_pct < 50.0)
    )
    if falsified:
        return "falsified-as-stated"

    claim_holds = (
        (v.m_mean - v.b1_mean) >= 2.0
        and (v.m_mean - v.b2_mean) >= 2.0
        and not cis_overlap
        and v.forgotten_recovery_pct is not None
        and v.forgotten_recovery_pct >= 60.0
    )
    if claim_holds:
        return "claim-holds"

    return "inconclusive"