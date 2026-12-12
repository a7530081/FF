"""Read-only player predicate. Caller supplies verified event binding and actual sequence definitions."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def catalog():
    rows = json.loads(Path(__file__).with_name("branches.json").read_bytes())
    return {(q,s):(slot,area,bit) for q,s,slot,area,bit in rows}


def player_accept(quest, stage, source_base, kind, territory=None, flags=None, *,
                  enabled=False, listener=None, seq_zero=None):
    """None means unknown. Never infer an event or award progress, even when returning True."""
    if enabled is not True or any(type(x) is not int for x in (quest,stage,source_base,kind,listener,seq_zero)):
        return None
    if source_base != 5020000 or kind != 1 or not 0 <= seq_zero <= 255 or seq_zero == stage:
        return None
    rule = catalog().get((quest,stage))
    if rule is None or listener != rule[0]:
        return None
    _, required, bit = rule
    if required is None:
        return True
    if type(territory) is not int or territory <= 0:
        return None
    if territory != required:
        return False
    if type(flags) is not dict or any(type(i) is not int or not 1 <= i <= 8 for i in flags):
        return None
    return not flags[bit] if type(flags.get(bit)) is bool else None
