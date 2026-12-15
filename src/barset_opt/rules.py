"""Barset specs and the rules for flying one spec on a flight that needs another.

Hard rules (never allowed):
  * bonded and duty-paid stock never mix
  * no swaps between airlines
Soft rules (allowed at a cost):
  * different spec, same equipment  -> contents change
  * different spec, other equipment -> equipment change (slower, dearer)
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Spec:
    spec_id: str
    airline: str
    bonded: bool
    equipment: str


SPECS: dict[str, Spec] = {
    # Main airline: one spec
    "XQ-STD": Spec("XQ-STD", "XQ", bonded=True, equipment="ATLAS-FULL"),
    # Week 3 scenario: an airline with three specs
    "ZB-DOM": Spec("ZB-DOM", "ZB", bonded=False, equipment="ATLAS-FULL"),
    "ZB-EU": Spec("ZB-EU", "ZB", bonded=True, equipment="ATLAS-FULL"),
    "ZB-LH": Spec("ZB-LH", "ZB", bonded=True, equipment="ATLAS-HALF"),
}

CONTENTS_CHANGE_MIN = 30
EQUIPMENT_CHANGE_MIN = 60
COST_PER_EXTRA_MIN_GBP = 0.25  # placeholder labour cost, tune later


def swap_allowed(supplied: str, required: str) -> bool:
    """Can a bar of spec `supplied` fly on a flight that needs `required`?"""
    s, r = SPECS[supplied], SPECS[required]
    if s.airline != r.airline:
        return False
    if s.bonded != r.bonded:
        return False
    return True


def swap_extra_minutes(supplied: str, required: str) -> int:
    """Extra packing minutes to turn a `supplied` bar into a `required` one."""
    if not swap_allowed(supplied, required):
        raise ValueError(f"Swap {supplied} -> {required} is not allowed")
    if supplied == required:
        return 0
    if SPECS[supplied].equipment != SPECS[required].equipment:
        return EQUIPMENT_CHANGE_MIN
    return CONTENTS_CHANGE_MIN


def swap_cost(supplied: str, required: str) -> float:
    return swap_extra_minutes(supplied, required) * COST_PER_EXTRA_MIN_GBP


def compatible_specs(required: str) -> list[str]:
    """All specs that may fly on a flight needing `required` (used by the MILP)."""
    return [k for k in SPECS if swap_allowed(k, required)]
