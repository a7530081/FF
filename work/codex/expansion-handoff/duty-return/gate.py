"""Pure validation of observations. No duty registration, state writes or entry authority."""
from dataclasses import dataclass, fields
from functools import lru_cache
import json
from pathlib import Path


@dataclass(frozen=True)
class Ticket:
    actor: int
    attempt: int
    quest: int
    stage: int
    instance: int
    cfc: int
    content: int
    territory: int


@dataclass(frozen=True)
class Result:
    registered: Ticket
    entered: Ticket
    reported: Ticket
    family: str
    slot: int
    flag1: bool
    won: bool
    dispatched: bool


@dataclass(frozen=True)
class Arrival:
    actor: int
    attempt: int
    quest: int
    stage: int
    origin_instance: int
    slot: int
    source: int
    kind: int
    territory: int
    dispatched: bool
    flag1: bool
    seq_zero: int | None = None


@lru_cache(maxsize=1)
def _rules():
    rows=json.loads(Path(__file__).with_name("rules.json").read_bytes())
    return {(q,seq):(cfc,content,dungeon,slot,zone,area_slot,needs_zero)
            for q,seq,cfc,content,dungeon,slot,zone,area_slot,needs_zero in rows}


def _positive(*values):
    return all(type(x) is int and x>0 for x in values)


def _ticket(v):
    return type(v) is Ticket and _positive(*(getattr(v,f.name) for f in fields(Ticket)))


def victory(actor,attempt,quest,stage,active_instance,event,*,enabled=False):
    """Only for a trusted result in a known session. A true answer is not progression."""
    if enabled is not True or not _positive(actor,attempt,quest,stage,active_instance):
        return None
    binding=_rules().get((quest,stage))
    if binding is None or type(event) is not Result or event.dispatched is not True:
        return None
    if type(event.won) is not bool or type(event.flag1) is not bool:
        return None
    cfc,content,zone,slot,*_=binding
    expected=Ticket(actor,attempt,quest,stage,active_instance,cfc,content,zone)
    return (event.won and not event.flag1 and type(event.slot) is int and event.slot==slot
            and type(event.family) is str and event.family=="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"
            and all(_ticket(t) and t==expected for t in (event.registered,event.entered,event.reported)))


def returned(actor,attempt,quest,stage,origin_instance,receipt,event,*,enabled=False):
    """Stage is the separately observed current stage. Receipt must belong to the preceding stage."""
    if enabled is not True or not _positive(actor,attempt,quest,stage,origin_instance):
        return None
    rule=_rules().get((quest,stage-1))
    if not rule or rule[4] is None or type(event) is not Arrival or event.dispatched is not True:
        return None
    if victory(actor,attempt,quest,stage-1,origin_instance,receipt,enabled=True) is not True:
        return None
    zone,slot,needs_zero=rule[4:]
    if needs_zero and (type(event.seq_zero) is not int or not 0<=event.seq_zero<=255 or event.seq_zero==stage):
        return None
    if type(event.flag1) is not bool or type(event.slot) is not int:
        return None
    observed=(event.actor,event.attempt,event.quest,event.stage,event.origin_instance,event.source,event.kind,event.territory)
    return (_positive(*observed) and observed==(actor,attempt,quest,stage,origin_instance,5020000,1,zone)
            and event.slot==slot and not event.flag1)
