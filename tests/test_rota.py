from barset_opt.config import Params
from barset_opt.rota import packers_per_day, plan_rota, rota_advice


def test_todays_numbers_need_8_a_day_and_17_employed():
    plan = plan_rota(Params())
    assert plan.packers_per_day == 8
    assert plan.shifts_needed_per_week == 56
    assert plan.headcount_needed == 17          # 56 / (4 - 28/52) = 16.2
    assert plan.gap == 0


def test_without_holidays_14_would_do():
    assert plan_rota(Params(holiday_days_per_year=0)).headcount_needed == 14


def test_more_flights_suggests_more_packers():
    p = Params(flights_per_day=32)
    assert packers_per_day(p) == 10
    assert plan_rota(p).gap > 0
    advice = rota_advice(p)
    assert "Change n_packers from 8 to 10" in advice and "Short by" in advice


def test_lower_kpi_suggests_more_packers():
    p = Params(bars_per_shift=3.0)
    assert packers_per_day(p) == 10
    assert plan_rota(p).headcount_needed > 17


def test_overstaffing_is_flagged():
    assert "more than needed" in rota_advice(Params(headcount_employed=20))
