"""Read one native check over immutable values captured by the host at one character's quest tick."""
from dataclasses import dataclass
import json
from pathlib import Path
from types import MappingProxyType

TABLE=json.loads(Path(__file__).with_name("optional-checks.json").read_bytes())

@dataclass(frozen=True)
class Snapshot:
    character: int
    tick: int
    quest: int
    sequence: int
    reads: object

    def __post_init__(self):
        if any(type(k) is not int for k in (self.character,self.tick,self.quest,self.sequence)) or self.character<=0 or self.tick<0 or self.quest<=0 or not 0<=self.sequence<=255:
            raise ValueError("invalid quest snapshot identity")
        # Python True==1 and False==0; preserve query argument types as part of the lookup identity.
        frozen={}
        for sig,value in self.reads.items():
            if type(sig) is not tuple or not sig or type(sig[0]) is not str:continue
            frozen[tuple((type(x),x) for x in sig)]=value
        object.__setattr__(self,"reads",MappingProxyType(frozen))

    def query(self,*signature):
        return self.reads.get(tuple((type(x),x) for x in signature))

def checked(character,tick,quest,sequence,objective,snapshot,*,seq_zero=None,enabled=False):
    if enabled is not True or not isinstance(snapshot,Snapshot) or any(type(v) is not int for v in (character,tick,quest,sequence,objective)):
        return None
    if (character,tick,quest,sequence)!=(snapshot.character,snapshot.tick,snapshot.quest,snapshot.sequence):return None
    rule=TABLE.get(str(quest),{}).get(str(objective))
    if rule is None:return None
    if rule==["unconditional-false"]:return False
    if type(seq_zero) is not int or not 0<=seq_zero<=255:return None
    if sequence==seq_zero or rule is False:return False
    kind=rule[0]
    def integer(key,maximum,*args):
        val=snapshot.query(key,*args)
        return val if type(val) is int and 0<=val<=maximum else None
    if kind in ("bit","bit16"):
        value=snapshot.query("GetQuestBitFlag8" if kind=="bit" else "GetQuestBitFlag16",rule[1])
        return value if type(value) is bool else None
    if kind=="packed-at-least":
        low=integer("GetQuestUI8AL",15);high=integer("GetQuestUI8BH",15)
        return low+16*high>=rule[1] if low is not None and high is not None else None
    if kind=="daily-supply":
        points=integer("GetQuestUI16A",65535);needed=integer("GetNeedDailySupplyPoint",0x7fffffff)
        return points>=needed if points is not None and needed is not None else None
    if kind=="item-count":
        count=integer("GetNumOfItems",0x7fffffff,*rule[1])
        return count>=rule[2] if count is not None else None
    value=integer("GetQuestUI8"+kind,15)
    return value>=rule[1] if value is not None else None
