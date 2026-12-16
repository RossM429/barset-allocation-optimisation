"""The daily loop: bars packed today fly tomorrow.

Each day:
  1. Today's flights take bars from stock packed on earlier days. A flight with
     no bar is late.
  2. At the start of the shift the policy sees who turned up and picks overtime
     and call-ins for packing tomorrow's bars. Tomorrow's flights are known
     (ad-hoc flights are booked well ahead and schedule changes come at least a
     day before), but not how productive the shift will be, so it plans on
     average speed.
  3. Packers pack whole bars at the day's real productivity. Unfinished work
     carries to tomorrow. Normal hours keep packing until the holding area is
     full (`holding_capacity`); `buffer_target` only drives overtime.

Carts: a cart returned late can only be packed the next day. Otherwise carts
are there for whatever storage allows (the cart pool is sized in Week 4).
"""
import math

import pandas as pd

from .config import Params
from .policies import DayState, POLICIES


def run(params: Params, days: pd.DataFrame, policy="reactive") -> pd.DataFrame:
    """Run one replication (one disruption table from data_gen) under one policy."""
    decide = POLICIES[policy] if isinstance(policy, str) else policy
    flights_next = list(days["flights_actual"].iloc[1:].astype(int)) + [params.flights_per_day]
    stock = int(days["flights_actual"].iloc[0]) + params.buffer_target   # first morning
    partial, late_yesterday = 0.0, 0
    rows = []
    for day, tomorrow in zip(days.itertuples(index=False), flights_next):
        # 1. Fly today's flights from stock
        flights = int(day.flights_actual)
        flown = min(flights, stock)
        left = stock - flown

        # 2. Plan tomorrow's packing at the start of the shift
        room = max(params.holding_capacity - left, 0)          # storage limit
        carts = max(room - int(day.late_returns) + late_yesterday, 0)
        present = int(day.packers_present)
        expected = min(present * params.bars_per_shift + partial, carts)
        dec = decide(params, DayState(left, tomorrow, expected, present, 1.0, carts))

        # 3. Pack at the day's real speed
        bars_per_hour = day.productivity / params.hours_per_bar
        callin_hours = dec.callins * min(params.shift_hours, params.callin_max_hours)
        work = day.capacity_bars + partial + (dec.overtime_hours + callin_hours) * bars_per_hour
        packed = min(math.floor(work + 1e-9), carts, room)
        partial = min(work - packed, 0.999) if packed < room else 0.0   # storage full: stop

        stock = left + packed
        rows.append({
            "date": day.date, "stock_start": left + flown, "flights": flights,
            "flights_on_time": flown, "late_flights": flights - flown,
            "packers_present": present, "carts": carts,
            "overtime_hours": dec.overtime_hours, "callins": dec.callins,
            "bars_packed": packed, "stock_end": stock, "spares_end": stock - tomorrow,
        })
        late_yesterday = int(day.late_returns)
    return pd.DataFrame(rows)


def summarise(results: pd.DataFrame) -> dict:
    """Headline numbers for one or many runs stacked together."""
    weeks = len(results) / 7
    return {
        "on_time_pct": 100 * results["flights_on_time"].sum() / results["flights"].sum(),
        "late_flights_per_week": results["late_flights"].sum() / weeks,
        "overtime_hours_per_week": results["overtime_hours"].sum() / weeks,
        "callins_per_week": results["callins"].sum() / weeks,
        "days_with_no_spares_pct": 100 * (results["spares_end"] <= 0).mean(),
    }


def run_many(params: Params, replications: list[pd.DataFrame], policy="reactive") -> pd.DataFrame:
    """Same days for every policy: pass the same replications each time."""
    out = []
    for i, days in enumerate(replications):
        r = run(params, days, policy)
        r.insert(0, "rep", i)
        out.append(r)
    return pd.concat(out, ignore_index=True)
