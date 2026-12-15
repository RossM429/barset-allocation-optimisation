import numpy as np
import pandas as pd

from barset_opt.config import Params
from barset_opt.data_gen import (make_replications, make_schedule,
                                 pipeline_days, sample_disruptions)

P = Params()
START, DAYS = "2026-01-05", 84


def test_schedule_has_28_flights_every_day():
    s = make_schedule(P, START, DAYS)
    assert len(s) == 28 * DAYS
    assert s.groupby("date").size().eq(28).all()


def test_pipeline_is_shorter_in_peak():
    dates = pd.to_datetime(["2026-01-15", "2026-07-15"])
    assert list(pipeline_days(P, dates)) == [4, 3]


def test_never_more_absent_than_packers():
    d = sample_disruptions(P, START, 2000, np.random.default_rng(1))
    assert (d["holiday_packers"] + d["sick_packers"]).le(8).all()
    assert d["packers_present"].ge(0).all()


def test_moved_flights_are_conserved():
    d = sample_disruptions(P, START, 500, np.random.default_rng(2))
    assert d["flights_moved_out"].sum() == d["flights_moved_in"].sum()


def test_no_disruption_means_perfect_balance():
    calm = Params(absence_prob=0, holiday_days_per_week=0, productivity_sd=0,
                  move_prob=0, adhoc_per_day=0, cancel_prob=0, late_return_prob=0)
    d = sample_disruptions(calm, START, 30, np.random.default_rng(3))
    assert np.allclose(d["daily_balance"], 0)


def test_absence_rate_matches_assumption():
    d = sample_disruptions(P, START, 20000, np.random.default_rng(4))
    rate = d["sick_packers"].sum() / (8 * len(d) - d["holiday_packers"].sum())
    assert abs(rate - P.absence_prob) < 0.005


def test_replications_are_reproducible_and_different():
    a = make_replications(P, START, DAYS, 3)
    b = make_replications(P, START, DAYS, 3)
    pd.testing.assert_frame_equal(a[0], b[0])
    assert not a[0].equals(a[1])
