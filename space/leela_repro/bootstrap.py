"""Bootstrap confidence intervals over puzzle-level booleans."""

from __future__ import annotations

import numpy as np


def bootstrap_ci(
    successes: np.ndarray,
    n_resamples: int = 1000,
    ci: float = 0.95,
    seed: int = 0,
) -> tuple[float, float, float]:
    """Return (point_estimate, lo, hi) for mean of boolean array."""
    rng = np.random.default_rng(seed)
    x = successes.astype(np.float64)
    n = x.size
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    point = float(x.mean())
    idx = rng.integers(0, n, size=(n_resamples, n))
    means = x[idx].mean(axis=1)
    alpha = (1 - ci) / 2
    lo, hi = np.quantile(means, [alpha, 1 - alpha])
    return point, float(lo), float(hi)


def ci_across_vectors(per_vector_means: np.ndarray, ci: float = 0.95) -> tuple[float, float, float]:
    """Mean and normal-approx CI across random direction held-out means."""
    m = float(per_vector_means.mean())
    if per_vector_means.size < 2:
        return m, m, m
    # t-based margin on the mean of the per-direction held-out rates
    from scipy import stats

    sem = stats.sem(per_vector_means, ddof=1)
    half = stats.t.ppf((1 + ci) / 2, per_vector_means.size - 1) * sem
    return m, m - half, m + half