"""Read-only split of route hints, attunements and observed quest conditions."""
from dataclasses import dataclass


@dataclass(frozen=True)
class FieldContact:
    actor: int
    territory: int
    eobj: int
    level: int
    current: int
    in_duty: bool
    in_range: bool
    attuned: bool


def field_current(actor, contact, *, enabled=False):
    """Check a trusted attunement observation. Does not confer a quest or flight right."""
    if enabled is not True or type(actor) is not int or actor<=0 or type(contact) is not FieldContact:
        return None
    keys=(contact.actor,contact.territory,contact.eobj,contact.level,contact.current)
    if any(type(v) is not int for v in keys):
        return None
    if any(type(v) is not bool for v in (contact.in_duty,contact.in_range,contact.attuned)):
        return None
    return (keys==(actor,1187,2013930,10509381,2818407) and not contact.in_duty
            and contact.in_range and contact.attuned)


def source_pair(completed, attuned, *, enabled=False):
    """Project these two independent sources for one character, never all 15 requirements."""
    if enabled is not True or any(type(ids) not in (set,frozenset) for ids in (completed,attuned)):
        return None
    if any(type(v) is not int or v<=0 for ids in (completed,attuned) for v in ids):
        return None
    return (2818407 in attuned,70431 in completed)


def step_four(quest, stage, base, seq_zero, *, enabled=False):
    """Only after verifying the active quest is 70430, stage 4. Return (accept, announce)."""
    if type(quest) is not int or type(stage) is not int or (quest,stage)!=(70430,4):
        return None
    if enabled is not True or type(base) is not int or base<=0:
        return None
    if type(seq_zero) is not int or not 0<=seq_zero<=255 or seq_zero==4:
        return None
    return (base==5010000 or 1046900<=base<=1046908,base==5010000)
