"""Pure identification only. The caller must use a validated evidence catalog."""
from typing import NamedTuple


class Placement(NamedTuple):
    todo: int
    counter: str
    marker: int
    actor: str
    required_effect: str | None


def identify(catalog,quest,sequence,territory,npc,instance,*,enabled=False):
    """instance = observed layout instance, never a ToDo range, nearest actor, or scene."""
    if enabled is not True or any(type(v) is not int or v<=0 for v in (
            quest,sequence,territory,npc,instance)):
        return None
    key=quest,sequence,territory,npc,instance
    matches=[t for t in catalog["targets"] if (
        t["quest"],t["sequence"],t["territory"],t["npc"],t["instance"])==key]
    if len(matches)!=1:return None
    t=matches[0]
    return Placement(t["todo"],t["counter"],t["marker"],t["actor"],t["effect"])
