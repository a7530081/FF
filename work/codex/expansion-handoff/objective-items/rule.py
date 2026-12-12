"""Read paired objective values from one host-owned, character/quest/tick-bound snapshot."""
from dataclasses import dataclass
import json
from pathlib import Path
from types import MappingProxyType
from objective_args import objective_args
from objective_checks import checked

_SPECIAL=json.loads(Path(__file__).with_name("special.json").read_bytes())

@dataclass(frozen=True)
class Snapshot:
    character: int
    tick: int
    quest: int
    sequence: int
    counters: object
    flags: object
    item_counts: object

    def __post_init__(self):
        if (any(type(v) is not int for v in (self.character,self.tick,self.quest,self.sequence))
                or self.character<=0 or self.tick<0 or self.quest<=0 or not 0<=self.sequence<=255):
            raise ValueError("invalid observation identity")
        for key in ("counters","flags","item_counts"):
            object.__setattr__(self,key,MappingProxyType(dict(getattr(self,key))))

def paired_view(character,tick,quest,sequence,objective,snapshot,*,seq_zero=None,enabled=False):
    if (enabled is not True or not isinstance(snapshot,Snapshot)
            or any(type(v) is not int for v in (character,tick,quest,sequence,objective,seq_zero))
            or not 0<=seq_zero<=255 or (character,tick,quest,sequence)!=(snapshot.character,snapshot.tick,snapshot.quest,snapshot.sequence)):
        return None
    counters=dict(snapshot.counters)
    # Only consume valid host quest-work nibbles; filtering cannot convert an invalid value into zero.
    counters={k:v for k,v in counters.items() if type(v) is int and 0<=v<=15}
    args=objective_args(quest,sequence,objective,counters,seq_zero=seq_zero,enabled=True,item_counts=dict(snapshot.item_counts))
    spec=_SPECIAL.get(str(quest),{}).get(str(objective))
    if spec is None:
        mark=checked(quest,sequence,objective,counters,seq_zero=seq_zero,enabled=True)
    elif sequence==seq_zero:
        mark=False
    elif spec[0]=="bit":
        mark=next((v for k,v in snapshot.flags.items() if type(k) is int and k==spec[1] and type(v) is bool),None)
    else:
        low,high=counters.get("AL"),counters.get("BH")
        mark=low+16*high>=spec[1] if low is not None and high is not None else None
    return None if mark is None and args is None else (mark,args)
