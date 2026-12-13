"""Pure calculations on a locked stack snapshot; do not write the caller's inventory."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RepairChange:
    condition: int
    gil_cost: int = 0
    material: int = 0


def npc(condition, fee, gil):
    if type(condition) is not int or not 0<=condition<30000:
        raise ValueError("Not eligible for NPC restoration")
    if type(fee) is not int or not 0<=fee<=gil:
        raise ValueError("Missing verified fee or insufficient gil")
    return RepairChange(30000,gil_cost=fee)


def personal(condition, gear, job_levels, required_level, stock, target):
    if type(required_level) is not int or required_level<1:
        raise ValueError("Repair level must be verified")
    if job_levels.get(gear["job"],0)<required_level or stock.get(gear["material"],0)<1:
        raise ValueError("Missing job level or material")
    if type(condition) is not int or not 0<=condition<30000:
        raise ValueError("Outside modeled personal repair range")
    if type(target) is not int or not condition<target<=65535:
        raise ValueError("Need a verified improved target in ItemInfo range")
    return RepairChange(target,material=gear["material"])


def regular_slot(gear, occupied, stone, known_stones):
    """Capacity only. No stat compatibility, unlock, consumption or award."""
    capacity = gear["slots"]
    if any(type(i) is not int or not 0<=i<capacity for i in occupied):
        raise ValueError("Invalid regular slot index")
    if stone not in known_stones:
        raise ValueError("Unknown materia")
    for idx in range(capacity):
        if idx not in occupied:
            return idx
    raise ValueError("No available regular slot")
