"""All operating assumptions in one place. Change numbers here, never in code."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # Confirmed operating facts
    n_packers: int = 8
    bars_per_shift: float = 3.5      # packer KPI per 10-hour shift
    shift_hours: float = 10.0        # 06:00 to 16:00, everyone together
    flights_per_day: int = 28        # one barset per flight
    buffer_target: int = 4           # spare ready bars, covers one absence

    # Assumptions (state these in the README)
    absence_prob: float = 0.04       # chance a packer is absent on a given day
    overtime_max_hours: float = 2.0  # per packer per day
    horizon_days: int = 14           # rolling MILP horizon
    seed: int = 42

    # Pipeline: return day 1 -> pack -> fly. Length depends on season (assumption: which months)
    peak_months: tuple[int, ...] = (6, 7, 8, 9)
    pipeline_days_peak: int = 3
    pipeline_days_offpeak: int = 4

    # Disruption rates (assumptions)
    holiday_days_per_week: float = 1.0   # packer-days of booked holiday
    holiday_notice_days: int = 14
    productivity_sd: float = 0.05
    move_prob: float = 0.02              # flight moved to the day before or after
    adhoc_per_day: float = 1 / 14        # extra flights
    cancel_prob: float = 0.01
    late_return_prob: float = 0.05       # cart packable a day later than planned

    @property
    def hours_per_bar(self) -> float:
        return self.shift_hours / self.bars_per_shift

    @property
    def daily_capacity(self) -> float:
        return self.n_packers * self.bars_per_shift

    @property
    def slack(self) -> float:
        """Spare packing capacity per day. Zero is the whole story."""
        return self.daily_capacity - self.flights_per_day
