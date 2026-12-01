"""B2: random directions from layer-13 activation covariance (pre-registered arm)."""

from __future__ import annotations

import numpy as np


def sample_covariance_unit_vectors(
    cov: np.ndarray,
    n_vectors: int,
    seed: int,
) -> list[np.ndarray]:
    """Draw n unit vectors from N(0, cov), matching upstream L2 normalization."""
    rng = np.random.default_rng(seed)
    cov = np.asarray(cov, dtype=np.float64)
    cov = 0.5 * (cov + cov.T)
    jitter = 1e-6 * np.trace(cov) / cov.shape[0]
    cov = cov + jitter * np.eye(cov.shape[0])
    vectors = []
    for _ in range(n_vectors):
        v = rng.multivariate_normal(np.zeros(cov.shape[0]), cov)
        norm = np.linalg.norm(v)
        if norm < 1e-12:
            v = rng.standard_normal(cov.shape[0])
            norm = np.linalg.norm(v)
        vectors.append((v / norm).astype(np.float32))
    return vectors