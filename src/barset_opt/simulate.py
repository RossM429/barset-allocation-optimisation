"""The daily loop: carry spare bars, partly packed work and late carts from day to day.

Each day:
  1. The morning state: spares on hand, flights due, who turned up, carts to pack.
  2. The policy picks overtime hours and call-ins.
  3. Packers pack whole bars. Unfinished work carries to tomorrow.
  4. Flights take bars. A flight with no bar is late; spares can't go below zero.
  5. Spares above the target aren't packed: the shift stops at the target.

Carts: a cart returned late can only be packed the next day. Carts for today's
flights and for topping spares back up are otherwise always there (the cart
pool is sized in Week 4).
"""
import math

import numpy as np
import pandas as pd

from .config import Params
from .policies import DayState, POLICIES


def run(params: Params, days: pd.DataFrame, policy="reactive") -> pd.DataFrame:
    """Run one replication (one disruption table from data_gen) under one policy."""
    decide = POLICIES[policy] if isinstance(policy, str) else policy
    spares, partial, late_yesterday = params.buffer_target, 0.0, 0
    rows = []
    for day in days.itertuples(index=False):
        flights = int(day.flights_actual)
        room = params.buffer_target - spares + flights          # bars worth packing today
        carts = max(room - int(day.late_returns) + late_yesterday, 0)
        normal = min(float(day.capacity_bars) + partial, carts)
        state = DayState(spares, flights, normal, int(day.packers_present),
                         float(day.productivity), carts)
        dec = decide(params, state)

        bars_per_hour = day.productivity / params.hours_per_bar
        callin_hours = dec.callins * min(params.shift_hours, params.callin_max_hours)
        work = day.capacity_bars + partial + (dec.overtime_hours + callin_hours) * bars_per_hour
        packed = min(math.floor(work + 1e-9), carts, room)
        partial = min(work - packed, 0.999) if packed < room else 0.0  # stop at target

        available = spares + packed
        flown = min(flights, available)
        rows.append({
            "date": day.date, "spares_start": spares, "flights": flights,
            "packers_present": int(day.packers_present), "carts": carts,
            "overtime_hours": dec.overtime_hours, "callins": dec.callins,
            "bars_packed": packed, "flights_on_time": flown,
            "late_flights": flights - flown, "spares_end": available - flown,
        })
        spares = available - flown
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
        "days_with_no_spares_pct": 100 * (results["spares_end"] == 0).mean(),
    }


def run_many(params: Params, replications: list[pd.DataFrame], policy="reactive") -> pd.DataFrame:
    """Same days for every policy: pass the same replications each time."""
    out = []
    for i, days in enumerate(replications):
        r = run(params, days, policy)
        r.insert(0, "rep", i)
        out.append(r)
    return pd.concat(out, ignore_index=True)
