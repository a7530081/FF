"""Observe a player's territory IsAcceptEvent. None means the rule cannot answer."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def rules():
    rows = json.loads(Path(__file__).with_name("territories.json").read_bytes())
    return {(q, seq): (territory, bit) for q, seq, territory, bit in rows}


def player_accept(quest, stage, source_base, kind, territory=None, flags=None, *, enabled=False):
    """Flags must come from the same player's quest. This function never awards progress."""
    if enabled is not True or any(type(x) is not int for x in (quest,stage,source_base,kind)):
        return None
    if source_base != 5020000 or kind != 1:
        return None
    rule = rules().get((quest,stage))
    if rule is None:
        return None
    required, bit = rule
    if required is None:
        return True
    if type(territory) is not int or territory <= 0:
        return None
    if territory != required:
        return False
    if not isinstance(flags,dict) or type(flags.get(bit)) is not bool:
        return None
    return not flags[bit]

