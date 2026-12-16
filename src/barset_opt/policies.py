"""Policies decide each day how much overtime to use and whom to call in.

A policy is a function (params, state) -> Decision, made at the start of the
shift. Today's packing is for tomorrow. The supervisor knows the bars left after
today's flights, tomorrow's scheduled flights, who turned up and the carts, but
not how productive the shift will be, so `normal_bars` assumes average speed.
"""
import math
from dataclasses import dataclass

from .config import Params


@dataclass(frozen=True)
class DayState:
    spares: int                # ready bars left after today's flights
    flights: int               # tomorrow's scheduled flights
    normal_bars: float         # what today's shift should pack in normal hours
    packers_present: int
    productivity: float
    carts: int                 # carts that can be packed today


@dataclass(frozen=True)
class Decision:
    overtime_hours: float = 0.0
    callins: int = 0


def no_overtime(params: Params, s: DayState) -> Decision:
    """Lower bound: never pay for extra hours."""
    return Decision()


def reactive(params: Params, s: DayState) -> Decision:
    """Today's way: only act when tomorrow's flights would go without a bar.
    Cover the gap with overtime first, then call people in. Never rebuild spares."""
    gap = s.flights - s.spares - s.normal_bars       # whole bars still to pack
    gap = min(gap, s.carts - s.normal_bars)          # no point paying to pack without carts
    if gap <= 1e-9:
        return Decision()
    bars_per_hour = s.productivity / params.hours_per_bar
    ot_hours = min(math.ceil(gap / bars_per_hour * 100) / 100,   # round up to 0.01 h
                   params.overtime_max_hours * s.packers_present)
    gap -= ot_hours * bars_per_hour
    callins = 0
    callin_bars = min(params.shift_hours, params.callin_max_hours) * bars_per_hour
    while gap > 1e-9 and callins < params.max_callins_per_day:
        callins += 1
        gap -= callin_bars
    return Decision(overtime_hours=ot_hours, callins=callins)



def buffer_rule(params: Params, s: DayState) -> Decision:
    """Reactive, plus: whenever spares for tomorrow would be below the target, use the
    rest of the overtime allowance to pack them back up. Call-ins are only for
    flights at risk; the buffer is rebuilt with overtime alone."""
    today = reactive(params, s)
    bars_per_hour = s.productivity / params.hours_per_bar
    callin_bars = today.callins * min(params.shift_hours, params.callin_max_hours) * bars_per_hour
    packable = min(s.flights + params.buffer_target - s.spares, s.carts)   # target, if carts allow
    short = packable - s.normal_bars - today.overtime_hours * bars_per_hour - callin_bars
    if short <= 1e-9:
        return today
    extra = math.ceil(short / bars_per_hour * 100) / 100
    ot = min(today.overtime_hours + extra, params.overtime_max_hours * s.packers_present)
    return Decision(overtime_hours=ot, callins=today.callins)


POLICIES = {"no_overtime": no_overtime, "reactive": reactive, "buffer_rule": buffer_rule}
