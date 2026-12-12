"""Offline evidence only. No scene selection, transition, or quest completion."""
from pathlib import Path
import json

_ROWS=json.loads(Path(__file__).with_name("targets.json").read_text(encoding="utf8"))


def accepts(quest,stage,npc,level,zone,slot,ui8al,flag1,*,enabled=False,seq_zero=None):
    """Return the verified predicate, or None for unknown targets or missing evidence."""
    if enabled is not True:
        return None
    if not all(type(n) is int for n in (quest,stage,npc,level,zone,slot,ui8al)):
        return None
    if not 0<=ui8al<=255 or type(flag1) is not bool:
        return None
    row=_ROWS.get(str(quest))
    if not row or row[:5]!=[stage,npc,level,zone,slot]:
        return None
    if row[5] and (type(seq_zero) is not int or not 0<=seq_zero<=255 or seq_zero==stage):
        return None
    return ui8al<1 and flag1 is False
