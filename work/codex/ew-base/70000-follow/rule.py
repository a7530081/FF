"""Disabled observation queries for 70000. These never decide battle success or move a player."""
from dataclasses import dataclass

JOBS=frozenset(range(1,8)) | (frozenset(range(19,43))-{36})


def contact(quest,stage,actor,seq_zero,ui8al=None,flag1=None,*,enabled=False):
    """After host dispatch only. Returns (IsAcceptEvent, IsAnnounce)."""
    if enabled is not True or any(type(v) is not int for v in (quest,stage,actor,seq_zero)):
        return None
    if quest!=70000 or not 0<=seq_zero<=255 or seq_zero==stage:return None
    if stage==5 and actor==1041180:return (True,False)
    if type(ui8al) is not int or not 0<=ui8al<=255:return None
    if stage==4 and actor==1041180:return (ui8al<1,False)
    if stage!=5 or actor!=1041179:return None
    if ui8al>=1:return (False,False)
    if type(flag1) is not bool:return None
    return (not flag1,not flag1)


@dataclass(frozen=True)
class Prompt:
    owner: int
    attempt: int
    interaction: int
    actor: int
    level_row: int
    territory: int
    slot: int
    scene: int
    dispatched: bool
    answer: bool
    class_job: int
    class_level: int
    seq_zero: int
    ui8al: int
    flag1: bool


def request(owner,attempt,interaction,quest,stage,prompt,*,enabled=False):
    """A match permits passing the question to the existing solo-session checks only."""
    if enabled is not True or type(prompt) is not Prompt:return None
    p=prompt
    ints=(owner,attempt,interaction,p.owner,p.attempt,p.interaction,p.actor,p.level_row,p.territory,
          p.slot,p.scene,p.class_job,p.class_level)
    if any(type(v) is not int or v<=0 for v in ints) or type(p.answer) is not bool or p.dispatched is not True:
        return None
    if (p.owner,p.attempt,p.interaction)!=(owner,attempt,interaction):return False
    if (p.actor,p.level_row,p.territory,p.slot,p.scene)!=(1041179,8961301,1026,15,16):return False
    if p.class_job not in JOBS or p.class_level<90:return False
    valid=contact(quest,stage,p.actor,p.seq_zero,p.ui8al,p.flag1,enabled=True)
    if valid is None:return None
    return valid==(True,True) and p.answer
