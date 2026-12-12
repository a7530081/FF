"""Observation predicates only. No progress, battle generation, reward or scene selection."""
from dataclasses import dataclass
import json
from pathlib import Path

BINDINGS = json.loads(Path(__file__).with_name("bindings.json").read_bytes())
POINTS = {row["level"]:(row["slot"],row["base"]) for row in BINDINGS["points"]}


@dataclass(frozen=True)
class Defeat:
    owner: int
    attempt: int
    quest: int
    stage: int
    territory: int
    slot: int
    base: int
    level: int
    defeated: bool
    owned: bool


def verified_placements(owner,attempt,records,*,enabled=False):
    """Strict candidate subset. A valid prefix alone never authorizes a stage change."""
    if enabled is not True or type(records) not in (list,tuple) or len(records)>6:
        return None
    if any(type(v) is not int or v<=0 for v in (owner,attempt)):
        return None
    seen=set()
    for e in records:
        if type(e) is not Defeat or e.owned is not True or e.defeated is not True:
            return None
        values=(e.owner,e.attempt,e.quest,e.stage,e.territory,e.slot,e.base,e.level)
        if any(type(v) is not int for v in values) or values[:5]!=(owner,attempt,67205,1,402):
            return None
        if e.level in seen or POINTS.get(e.level)!=(e.slot,e.base):
            return None
        seen.add(e.level)
    return len(seen)


def event(quest,stage,source,level,*,flag1=None,al=None,announce=False,enabled=False):
    """Player-side callback projection for the observed keys. Unknown inputs return None."""
    if enabled is not True or any(type(v) is not int for v in (quest,stage,source,level)) or quest!=67205:
        return None
    if type(announce) is not bool:
        return None
    if stage==2:
        # Neither decoded callback has a SEQ_2 arm. The host's default dispatch remains unknown.
        return False
    if stage==1:
        if source==1012850:
            return not flag1 if type(flag1) is bool else None
        if level in POINTS:
            return al<6 if type(al) is int and 0<=al<256 else None
        if source==2006358:
            return not announce
        return False
    if stage==255 and source==1012857:
        return True
    return None


def endpoint(quest,stage,npc,territory,level,scene,*,observed=False,accepted=False,completed=False,enabled=False):
    """Host-confirmed scene candidates. Caller checks owner, session, prerequisites and eligibility."""
    if enabled is not True or observed is not True or accepted is not True:
        return None
    if any(type(x) is not int for x in (quest,stage,npc,territory,level,scene)) or quest!=67205:
        return None
    if stage==0:
        return (npc,territory,level,scene)==(1012848,402,5867844,1) and completed is False
    if stage==255:
        return (npc,territory,level,scene)==(1012857,433,5912493,19) and completed is True
    return None
