"""How many packers to employ so the daily roster is always full.

Holidays are planned ahead, so they don't reduce who turns up on the day: they
reduce how many shifts each packer can work in a week, which has to be covered
by employing more people. Change flights, KPI, shifts or holidays in config.py
and `rota_advice` says whether the headcount still works.
"""
import math
from dataclasses import dataclass

from .config import Params

WEEKS_PER_YEAR = 52


@dataclass(frozen=True)
class RotaPlan:
    packers_per_day: int        # rostered each day to pack every flight
    shifts_needed_per_week: int
    shifts_per_packer: float    # per week, after holidays
    headcount_needed: int
    headcount_employed: int

    @property
    def gap(self) -> int:
        """Positive: recruit this many. Negative: this many more than needed."""
        return self.headcount_needed - self.headcount_employed


def packers_per_day(params: Params) -> int:
    """Smallest daily roster whose KPI covers every flight."""
    return math.ceil(params.flights_per_day / params.bars_per_shift - 1e-9)


def shifts_per_packer(params: Params) -> float:
    """Shifts a packer actually works in an average week, after holidays."""
    return params.shifts_per_week - params.holiday_days_per_year / WEEKS_PER_YEAR


def plan_rota(params: Params) -> RotaPlan:
    daily = packers_per_day(params)
    shifts = daily * 7
    per_packer = shifts_per_packer(params)
    return RotaPlan(daily, shifts, per_packer,
                    math.ceil(shifts / per_packer - 1e-9), params.headcount_employed)


def rota_advice(params: Params) -> str:
    plan = plan_rota(params)
    lines = [
        f"{params.flights_per_day} flights / {params.bars_per_shift} bars per shift "
        f"-> {plan.packers_per_day} packers rostered a day",
        f"{plan.shifts_needed_per_week} shifts a week / {plan.shifts_per_packer:.2f} shifts "
        f"per packer after holidays -> {plan.headcount_needed} packers employed",
    ]
    if plan.packers_per_day != params.n_packers:
        lines.append(f"Change n_packers from {params.n_packers} to {plan.packers_per_day}.")
    if plan.gap > 0:
        lines.append(f"Short by {plan.gap}: employ {plan.headcount_needed}, "
                     f"not {plan.headcount_employed}.")
    elif plan.gap < 0:
        lines.append(f"{-plan.gap} more than needed: {plan.headcount_needed} would do.")
    else:
        lines.append(f"Headcount of {plan.headcount_employed} is right.")
    return "\n".join(lines)


if __name__ == "__main__":
    print(rota_advice(Params()))
