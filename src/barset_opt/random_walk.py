"""Back-of-envelope: how fast does a zero-slack buffer drain?

Each day, every packer is absent with probability p. Each absence loses
`bars_per_shift` bars. Normal days add nothing back, because capacity
equals demand. Overtime (bars per day) is the only way to refill.
"""
import numpy as np

from .config import Params


def buffer_paths(params: Params, n_paths: int = 50, n_days: int = 28,
                 overtime_bars_per_day: float = 0.0,
                 rng: np.random.Generator | None = None) -> np.ndarray:
    """Return an (n_paths, n_days + 1) array of spare bars at the start of each day.

    Values below zero mean flights relying on reallocation or going without.
    The buffer is capped at its target: you would not pack spares beyond it.
    """
    rng = rng or np.random.default_rng(params.seed)
    absences = rng.binomial(params.n_packers, params.absence_prob, size=(n_paths, n_days))
    lost = absences * params.bars_per_shift
    paths = np.empty((n_paths, n_days + 1))
    paths[:, 0] = params.buffer_target
    for d in range(n_days):
        paths[:, d + 1] = np.minimum(
            paths[:, d] - lost[:, d] + overtime_bars_per_day + params.slack,
            params.buffer_target,
        )
    return paths


def first_day_below_zero(paths: np.ndarray) -> np.ndarray:
    """Day each path first drops below zero spares (NaN if it never does)."""
    below = paths < 0
    first = below.argmax(axis=1).astype(float)
    first[~below.any(axis=1)] = np.nan
    return first


def expected_daily_loss(params: Params) -> float:
    return params.n_packers * params.absence_prob * params.bars_per_shift
