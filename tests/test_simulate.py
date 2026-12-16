import numpy as np
import pandas as pd

from barset_opt.config import Params
from barset_opt.data_gen import make_replications, sample_disruptions
from barset_opt.policies import DayState, reactive
from barset_opt.simulate import run, run_many, summarise

P = Params()
START = "2026-01-05"
CALM = Params(absence_prob=0, productivity_sd=0, move_prob=0, adhoc_per_day=0,
              cancel_prob=0, late_return_prob=0)


def calm_days(n=14, **changes):
    d = sample_disruptions(CALM, START, n, np.random.default_rng(0))
    for col, (day, value) in changes.items():
        d.loc[day, col] = value
    d["capacity_bars"] = d["packers_present"] * CALM.bars_per_shift * d["productivity"]
    return d


def test_calm_days_need_nothing_and_keep_the_buffer():
    r = run(CALM, calm_days(), "reactive")
    assert r["late_flights"].sum() == 0
    assert r["overtime_hours"].sum() == 0
    assert r["spares_end"].eq(4).all()


def test_one_absence_uses_spares_and_no_overtime_never_recovers():
    r = run(CALM, calm_days(packers_present=(2, 7)), "no_overtime")
    # 24.5 bars packed on day 2 -> 24 whole bars, so all 4 spares go on 28 flights
    assert r.loc[2, "spares_end"] == 0
    assert r["late_flights"].sum() == 0
    assert r.loc[2:, "spares_end"].max() == 0   # zero slack: the buffer never refills


def test_reactive_waits_for_spares_to_run_out_then_uses_overtime():
    days = calm_days(packers_present=(2, 6))   # 7 bars short: more than the 4 spares
    r = run(CALM, days, "reactive")
    assert r.loc[2, "overtime_hours"] > 0
    assert r["late_flights"].sum() == 0
    assert r.loc[3:, "spares_end"].max() == 0  # reactive never rebuilds the buffer


def test_reactive_calls_in_when_overtime_is_not_enough():
    s = DayState(spares=0, flights=28, normal_bars=14, packers_present=4,
                 productivity=1.0, carts=28)
    d = reactive(P, s)
    assert d.overtime_hours == P.overtime_max_hours * 4
    assert d.callins >= 1


def test_reactive_does_not_pay_for_overtime_without_carts():
    s = DayState(spares=0, flights=28, normal_bars=26, packers_present=8,
                 productivity=1.0, carts=26)
    assert reactive(P, s).overtime_hours == 0


def test_spares_never_negative_and_flights_add_up():
    reps = make_replications(P, START, 84, 5)
    r = run_many(P, reps, "reactive")
    assert r["spares_end"].ge(0).all() and r["spares_end"].le(P.buffer_target).all()
    assert (r["flights_on_time"] + r["late_flights"]).eq(r["flights"]).all()


def test_reactive_beats_no_overtime_on_the_same_days():
    reps = make_replications(P, START, 84, 20)
    none = summarise(run_many(P, reps, "no_overtime"))
    react = summarise(run_many(P, reps, "reactive"))
    assert react["on_time_pct"] > none["on_time_pct"]
    assert react["overtime_hours_per_week"] > 0 == none["overtime_hours_per_week"]


# ------------------------------------------------------------- buffer rule
from barset_opt.policies import buffer_rule  # noqa: E402


def test_buffer_rule_rebuilds_spares_the_day_after_a_bad_day():
    days = calm_days(packers_present=(2, 6))
    r = run(CALM, days, "buffer_rule")
    assert r["late_flights"].sum() == 0
    # day 2 uses the full 12 h of overtime and still dips; day 3 tops spares back to 4
    assert r.loc[2, "overtime_hours"] == CALM.overtime_max_hours * 6
    assert r.loc[3:, "spares_end"].eq(4).all()


def test_buffer_rule_does_nothing_when_spares_are_full():
    s = DayState(spares=4, flights=28, normal_bars=28, packers_present=8,
                 productivity=1.0, carts=32)
    assert buffer_rule(P, s).overtime_hours == 0


def test_buffer_rule_rebuilds_with_overtime_not_call_ins():
    s = DayState(spares=0, flights=28, normal_bars=28, packers_present=8,
                 productivity=1.0, carts=32)
    d = buffer_rule(P, s)
    assert d.callins == 0 and 0 < d.overtime_hours <= P.overtime_max_hours * 8


def test_buffer_rule_respects_the_overtime_cap():
    s = DayState(spares=0, flights=28, normal_bars=20, packers_present=6,
                 productivity=1.0, carts=32)
    assert buffer_rule(P, s).overtime_hours <= P.overtime_max_hours * 6


def test_buffer_rule_keeps_far_more_days_with_spares_than_reactive():
    reps = make_replications(P, START, 84, 20)
    react = summarise(run_many(P, reps, "reactive"))
    buff = summarise(run_many(P, reps, "buffer_rule"))
    assert buff["days_with_no_spares_pct"] < react["days_with_no_spares_pct"] / 5
    assert buff["on_time_pct"] >= react["on_time_pct"] - 0.01
