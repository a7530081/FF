"""Optional native callback preview for Quest 69987, stage 4. No dispatch or mutation."""
from dataclasses import dataclass


# ENpcBase -> (layout instance, exact effect symbol, last IsQuestEffect argument,
#              ToDo index, counter getter, bit query index)
ACTORS = {
    1039823: (8959091, "EFFECT0", False, 3, "GetQuestUI8BH", 1),
    1039825: (8959093, "EFFECT1", False, 4, "GetQuestUI8AL", 2),
    1039824: (8959092, "EFFECT0", False, None, None, None),
    1041252: (9061723, "EFFECT0", True, None, None, None),
    1041253: (9061724, "EFFECT0", True, None, None, None),
    1041254: (9061725, "EFFECT0", True, None, None, None),
    1039826: (8959094, "EFFECT1", False, None, None, None),
    1041255: (9061726, "EFFECT1", True, None, None, None),
    1041256: (9061750, "EFFECT1", True, None, None, None),
}


@dataclass(frozen=True)
class Scope:
    character: str
    acceptance: str
    revision: int
    quest: int
    sequence: int
    territory: int


@dataclass(frozen=True)
class Observation:
    scope: Scope
    # Results for exact native calls, supplied by the authoritative host.
    effect: tuple | None = None    # (symbol, last argument, bool result)
    counter: tuple | None = None   # (getter, int result)
    bit: tuple | None = None       # (index, bool result)
    seq_zero: int | None = None


@dataclass(frozen=True)
class Preview:
    accept_event: bool | None
    announce: bool | None
    todo: int | None
    args: tuple | None
    checked: bool | None
    visible: None = None
    scene: None = None
    credit: None = None

    def __bool__(self):
        raise TypeError("Only a callback preview; it cannot authorize a game operation.")


def preview(scope,npc,level,readings,*,enabled=False):
    if (enabled is not True or type(scope) is not Scope or type(readings) is not Observation
            or type(readings.scope) is not Scope or readings.scope!=scope
            or type(npc) is not int or npc not in ACTORS or type(level) is not int):
        return None
    for s in (scope,readings.scope):
        if (type(s.character) is not str or not s.character.strip() or type(s.acceptance) is not str
                or not s.acceptance.strip() or type(s.revision) is not int or s.revision<0
                or any(type(i) is not int for i in (s.quest,s.sequence,s.territory))
                or (s.quest,s.sequence,s.territory)!=(69987,4,962)):
            return None
    instance,key,mode,index,getter,number = ACTORS[npc]
    if level!=instance:
        return None
    result = count = bit = None
    e,c,b = readings.effect,readings.counter,readings.bit
    if type(e) is tuple and len(e)==3 and e[0]==key and e[1] is mode and type(e[2]) is bool:
        result=e[2]
    if index is None:
        return Preview(result,False,None,None,None)
    if type(c) is tuple and len(c)==2 and c[0]==getter and type(c[1]) is int and 0<=c[1]<=15:
        count=c[1]
    if type(b) is tuple and len(b)==2 and type(b[0]) is int and b[0]==number and type(b[1]) is bool:
        bit=b[1]
    # Preserve native short-circuits. Do not turn a missing read into zero or a missing flag into false.
    accept = None
    if result is False:
        accept = False
    elif result is True and count is not None:
        if count>=1:
            accept = False
        elif bit is not None:
            accept = bit is False
    args = checked = None
    if type(readings.seq_zero) is int and 0<=readings.seq_zero<=255:
        if readings.seq_zero==scope.sequence:
            args,checked=(0,0),False
        elif count is not None:
            args,checked=(count,0),count>=1
    return Preview(accept,accept,index,args,checked)
