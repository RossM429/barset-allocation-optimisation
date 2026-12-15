import numpy as np

from barset_opt.config import Params
from barset_opt.random_walk import (buffer_paths, expected_daily_loss,
                                    first_day_below_zero)


def test_no_absence_means_buffer_never_moves():
    paths = buffer_paths(Params(absence_prob=0.0), n_paths=10, n_days=30)
    assert np.all(paths == 4)


def test_buffer_never_exceeds_target():
    paths = buffer_paths(Params(), overtime_bars_per_day=10)
    assert paths.max() <= 4


def test_zero_slack_buffer_drains_on_average():
    paths = buffer_paths(Params(), n_paths=2000, n_days=28)
    assert paths[:, -1].mean() < 0


def test_expected_loss_matches_back_of_envelope():
    assert np.isclose(expected_daily_loss(Params()), 8 * Params().absence_prob * 3.5)


def test_first_day_below_zero_handles_paths_that_never_drop():
    paths = np.array([[4, 3, -1, -2], [4, 4, 4, 4]], dtype=float)
    first = first_day_below_zero(paths)
    assert first[0] == 2 and np.isnan(first[1])
