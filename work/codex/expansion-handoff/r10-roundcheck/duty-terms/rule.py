"""Project native duty terms for an exact host-supplied identity."""
import json
from pathlib import Path
from typing import NamedTuple


class DutyTerms(NamedTuple):
    time_limit_minutes: int
    instance_clear_gil: int
    new_player_bonus_gil: int


_ROWS = json.loads(Path(__file__).with_name("terms.json").read_bytes())


def duty_terms(cfc, territory, instance, *, enabled=False):
    if enabled is not True or any(type(value) is not int for value in (cfc, territory, instance)):
        return None
    row = _ROWS.get(str(cfc))
    if row is None or (territory, instance) != (row["territory"], row["instance"]):
        return None
    return DutyTerms(row["TimeLimitmin"], row["InstanceClearGil"], row["NewPlayerBonusGil"])
