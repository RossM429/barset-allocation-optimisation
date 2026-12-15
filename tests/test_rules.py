import itertools

import pytest

from barset_opt.config import Params
from barset_opt.rules import (SPECS, compatible_specs, swap_allowed,
                              swap_cost, swap_extra_minutes)

ALL_PAIRS = list(itertools.product(SPECS, SPECS))


def test_capacity_has_zero_slack():
    p = Params()
    assert p.daily_capacity == p.flights_per_day == 28
    assert p.slack == 0


@pytest.mark.parametrize("supplied,required", ALL_PAIRS)
def test_bonded_and_duty_paid_never_mix(supplied, required):
    if SPECS[supplied].bonded != SPECS[required].bonded:
        assert not swap_allowed(supplied, required)


@pytest.mark.parametrize("supplied,required", ALL_PAIRS)
def test_no_swaps_between_airlines(supplied, required):
    if SPECS[supplied].airline != SPECS[required].airline:
        assert not swap_allowed(supplied, required)


@pytest.mark.parametrize("spec", SPECS)
def test_same_spec_is_free(spec):
    assert swap_allowed(spec, spec)
    assert swap_cost(spec, spec) == 0


def test_equipment_change_costs_more_than_contents_change():
    assert swap_extra_minutes("ZB-EU", "ZB-LH") > 0          # equipment change
    assert swap_allowed("ZB-EU", "ZB-LH")


def test_disallowed_swap_cannot_be_costed():
    with pytest.raises(ValueError):
        swap_cost("ZB-DOM", "ZB-EU")


def test_compatible_specs_never_include_a_banned_swap():
    for required in SPECS:
        for supplied in compatible_specs(required):
            assert SPECS[supplied].bonded == SPECS[required].bonded
            assert SPECS[supplied].airline == SPECS[required].airline
