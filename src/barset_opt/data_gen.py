"""Clean synthetic data: the flight schedule, seasons and daily disruptions.

Everything is generated from a seed, so every policy can face exactly the same
days (common random numbers): call `make_replications` once, then hand the same
DataFrames to each policy.
"""
import numpy as np
import pandas as pd

from .config import Params


# ---------------------------------------------------------------- schedule
def make_schedule(params: Params, start: str, n_days: int,
                  spec: str = "XQ-STD") -> pd.DataFrame:
    """Published schedule: `flights_per_day` departures a day, one bar each."""
    dates = pd.date_range(start, periods=n_days, freq="D")
    rows = [
        {"date": d, "flight_id": f"XQ{100 + i:03d}", "spec_required": spec}
        for d in dates for i in range(params.flights_per_day)
    ]
    return pd.DataFrame(rows)


def pipeline_days(params: Params, dates: pd.DatetimeIndex) -> np.ndarray:
    """Days from return to flight for each date: shorter in peak season."""
    peak = np.isin(dates.month, params.peak_months)
    return np.where(peak, params.pipeline_days_peak, params.pipeline_days_offpeak)


# ------------------------------------------------------------- disruptions
def sample_holidays(params: Params, n_days: int, rng: np.random.Generator) -> np.ndarray:
    """Packers on holiday each day. Each packer takes `holiday_days_per_year` in
    blocks of `holiday_block_days`; a block that would put more than
    `max_on_holiday` packers off at once is pushed back to the first day it fits."""
    n, block = params.n_packers, params.holiday_block_days
    if params.holiday_days_per_year <= 0 or block <= 0:
        return np.zeros(n_days, dtype=int)
    # chance an available packer starts a block today: the average gap between
    # blocks is (365 - holiday days) / blocks per year, so the yearly total is right
    blocks_per_year = params.holiday_days_per_year / block
    gap = (365 - params.holiday_days_per_year) / blocks_per_year
    p_start = 1 / (gap + 1)
    # warm-up so day 0 already has holidays in progress
    warm = 3 * block
    total = n_days + warm + block
    off = np.zeros(total, dtype=int)
    back_on = np.zeros(n, dtype=int)          # day each packer is next available
    waiting = []                               # packers whose block has been pushed back
    for t in range(total - block):
        starters = waiting + [k for k in range(n)
                              if back_on[k] <= t and k not in waiting
                              and rng.random() < p_start]
        waiting = []
        for k in starters:
            if off[t] < params.max_on_holiday:
                off[t:t + block] += 1
                back_on[k] = t + block
            else:
                waiting.append(k)
    return np.minimum(off[warm:warm + n_days], n)


def sample_disruptions(params: Params, start: str, n_days: int,
                       rng: np.random.Generator) -> pd.DataFrame:
    """One row per day of everything that can go wrong. All counts are whole numbers."""
    dates = pd.date_range(start, periods=n_days, freq="D")
    n, f = params.n_packers, params.flights_per_day

    # Booked holidays first (known in advance), then sickness among the rest
    holiday = sample_holidays(params, n_days, rng)
    sick = rng.binomial(n - holiday, params.absence_prob)

    productivity = np.clip(rng.normal(1.0, params.productivity_sd, n_days), 0.85, 1.10)

    # Flights moved to an adjacent day: out of day d, into d-1 or d+1
    moved_out = rng.binomial(f, params.move_prob, n_days)
    moved_in = np.zeros(n_days, dtype=int)
    for d, k in enumerate(moved_out):
        for _ in range(k):
            target = d + rng.choice([-1, 1])
            target = min(max(target, 0), n_days - 1)   # keep inside the horizon
            if target == d:                            # edge case: bounce the other way
                target = d + 1 if d == 0 else d - 1
            moved_in[target] += 1

    adhoc = rng.poisson(params.adhoc_per_day, n_days)
    cancelled = rng.binomial(f - moved_out, params.cancel_prob)
    late_returns = rng.binomial(f, params.late_return_prob, n_days)

    df = pd.DataFrame({
        "date": dates,
        "pipeline_days": pipeline_days(params, dates),
        "holiday_packers": holiday,
        "holiday_booked_on": dates - pd.Timedelta(days=params.holiday_notice_days),
        "sick_packers": sick,
        "productivity": productivity.round(3),
        "flights_moved_out": moved_out,
        "flights_moved_in": moved_in,
        "adhoc_flights": adhoc,
        "cancelled_flights": cancelled,
        "late_returns": late_returns,
    })
    df["packers_present"] = n - df["holiday_packers"] - df["sick_packers"]
    df["flights_actual"] = (f - df["flights_moved_out"] - df["cancelled_flights"]
                            + df["flights_moved_in"] + df["adhoc_flights"])
    df["capacity_bars"] = (df["packers_present"] * params.bars_per_shift * df["productivity"]).round(2)
    df["daily_balance"] = (df["capacity_bars"] - df["flights_actual"]).round(2)
    return df


def make_replications(params: Params, start: str, n_days: int,
                      n_reps: int) -> list[pd.DataFrame]:
    """Independent, reproducible disruption tables, one per replication."""
    seeds = np.random.SeedSequence(params.seed).spawn(n_reps)
    return [sample_disruptions(params, start, n_days, np.random.default_rng(s))
            for s in seeds]


def save_csvs(params: Params, start: str, n_days: int, out_dir="data") -> None:
    """Write one schedule and one disruption table so you can eyeball them."""
    from pathlib import Path
    out = Path(out_dir)
    out.mkdir(exist_ok=True)
    make_schedule(params, start, n_days).to_csv(out / "schedule.csv", index=False)
    make_replications(params, start, n_days, 1)[0].to_csv(out / "disruptions.csv", index=False)
