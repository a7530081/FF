"""Display a supported native objective check over host-supplied read-only quest state."""
import json
from pathlib import Path

_TABLE = json.loads(Path(__file__).with_name("checks.json").read_bytes())

def checked(quest, sequence, objective, state, *, seq_zero=None, enabled=False):
    if enabled is not True or any(type(v) is not int for v in (quest,sequence,objective)):
        return None
    arm = _TABLE.get(str(quest), {}).get(str(objective))
    if arm is None or not 0 <= sequence <= 255 or type(seq_zero) is not int or not 0 <= seq_zero <= 255:
        return None
    if sequence == seq_zero or arm is False:
        return False
    field, minimum = arm
    value = state.get(field)
    if type(value) is not int or not 0 <= value <= 255:
        return None
    return value >= minimum
