"""All operating assumptions in one place. Change numbers here, never in code."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # Confirmed operating facts
    n_packers: int = 8               # packers rostered each day (holidays planned around this)
    bars_per_shift: float = 3.5      # packer KPI per 10-hour shift
    shift_hours: float = 10.0        # 06:00 to 16:00, everyone together
    flights_per_day: int = 28        # one barset per flight
    buffer_target: int = 4           # overtime keeps at least this many spares (buffer rule)
    holding_capacity: int = 40       # ready bars the holding area can store
    spillover_capacity: int = 10     # extra space if needed (not used by default)

    # Assumptions (state these in the README)
    absence_prob: float = 0.02       # chance a packer is off sick on a given day
    overtime_max_hours: float = 2.0  # extra hours per packer already on shift
    callin_max_hours: float = 10.0   # a packer called in on a day off works one shift
    max_callins_per_day: int = 2     # packers who can be called in on their day off (assumption)
    horizon_days: int = 14           # rolling MILP horizon
    seed: int = 42

    # Pipeline: return day 1 -> pack -> fly. Length depends on season (assumption: which months)
    peak_months: tuple[int, ...] = (6, 7, 8, 9)
    pipeline_days_peak: int = 3
    pipeline_days_offpeak: int = 4

    # Rota: holidays are planned into the rota, so they cost headcount, not daily packers
    shifts_per_week: int = 4             # each packer works 4 days in 7
    holiday_days_per_year: float = 28.0  # per packer, about 1 every 2 weeks
    headcount_employed: int = 17         # packers on the books (assumption)

    # Disruption rates (assumptions)
    productivity_sd: float = 0.05
    move_prob: float = 0.02              # flight moved to the day before or after
    adhoc_per_day: float = 1 / 14        # extra flights
    cancel_prob: float = 0.01
    late_return_prob: float = 0.05       # cart packable a day later than planned

    @property
    def max_spares(self) -> int:
        """Ready bars that fit beyond a normal day's flights."""
        return self.holding_capacity - self.flights_per_day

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
