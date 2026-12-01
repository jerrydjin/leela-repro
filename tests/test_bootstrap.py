"""CPU tests for puzzle-level and across-vector confidence intervals."""

from __future__ import annotations

import numpy as np
import pytest
from scipy import stats

from leela_repro.bootstrap import bootstrap_ci, ci_across_vectors


def test_bootstrap_ci_empty_is_nan() -> None:
    point, lo, hi = bootstrap_ci(np.array([]), n_resamples=10, seed=0)
    assert np.isnan(point)
    assert np.isnan(lo)
    assert np.isnan(hi)


def test_bootstrap_ci_constant_collapses() -> None:
    point, lo, hi = bootstrap_ci(np.ones(16), n_resamples=40, seed=0)
    assert point == 1.0
    assert lo == 1.0
    assert hi == 1.0


def test_bootstrap_ci_matches_sample_mean_and_is_reproducible() -> None:
    sample = np.linspace(0.0, 1.0, 40)
    first = bootstrap_ci(sample, n_resamples=500, ci=0.95, seed=0)
    second = bootstrap_ci(sample, n_resamples=500, ci=0.95, seed=0)
    other_seed = bootstrap_ci(sample, n_resamples=500, ci=0.95, seed=1)
    point, lo, hi = first
    assert first == second
    assert (lo, hi) != (other_seed[1], other_seed[2])
    assert point == pytest.approx(float(sample.mean()))
    assert lo < point < hi


def test_ci_across_vectors_single_direction_has_no_width() -> None:
    mean, lo, hi = ci_across_vectors(np.array([88.5]))
    assert (mean, lo, hi) == (88.5, 88.5, 88.5)


def test_ci_across_vectors_is_student_t_interval() -> None:
    values = np.array([88.0, 89.0, 90.0, 87.5, 88.5])
    mean, lo, hi = ci_across_vectors(values, ci=0.95)
    sem = float(np.std(values, ddof=1) / np.sqrt(values.size))
    half = float(stats.t.ppf(0.975, values.size - 1) * sem)
    center = float(values.mean())
    assert mean == pytest.approx(center)
    assert lo == pytest.approx(center - half)
    assert hi == pytest.approx(center + half)
    assert lo < mean < hi
