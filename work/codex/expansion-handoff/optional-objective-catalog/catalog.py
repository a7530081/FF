"""One read-only view of two independent native callbacks, using the existing proposal modules."""
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
import json
from types import MappingProxyType

def load(name):
    return import_module(name)

HW=load("hw_optional_objectives.display")
FIVE=load("optional_objective_args.display")
ARITY=load("hw_optional_objective_arity.display")
ITEM=load("optional_item_objectives.display")
CUSTOM=load("custom-todo-preview.display")
OTHER=load("optional_other_objectives.display")
CHECK=load("optional-objective-checks.optional_checks")

def metadata(module,name):
    return json.loads(Path(module.__file__).with_name(name).read_bytes())

def build_index():
    entries={}
    def extend(family,data):
        for q,slots in data.items():
            for slot,value in slots.items():
                key=int(q),int(slot)
                if key in entries:raise ValueError(f"two display definitions for {key}")
                entries[key]=(family,value)
    extend("hw",metadata(HW,"args.json"))
    extend("five",metadata(FIVE,"args.json"))
    extend("arity",{"69264":{"1":(5768,"NUM_OF_ITEMS_FILTER_NQ_OR_HQ",False,True)}})
    extend("item",ITEM._BINDINGS)
    extend("custom",{q:{r["objective"]:r} for q,r in CUSTOM.ROWS.items()})
    extend("other",OTHER._TABLE)
    return MappingProxyType(entries)

DISPLAYS=build_index()

@dataclass(frozen=True)
class View:
    # None = unknown. A tuple containing None preserves a known nil from Lua.
    display: tuple | None
    checked: bool | None

def scalar(v):
    return type(v) in (int,bool,str) or v is None

@dataclass(frozen=True)
class Snapshot:
    character: int
    tick: int
    quest: int
    sequence: int
    slot: int
    seq_zero: int | None
    observations: object

    def __post_init__(self):
        if (any(type(v) is not int for v in (self.character,self.tick,self.quest,self.sequence,self.slot))
                or self.character<=0 or self.quest<=0 or self.tick<0 or not 0<=self.sequence<=255 or self.slot<0):
            raise ValueError("invalid observation identity")
        if self.seq_zero is not None and (type(self.seq_zero) is not int or not 0<=self.seq_zero<=255):
            raise ValueError("invalid SEQ_0")
        obs={}
        for key,v in self.observations.items():
            if type(key) is not tuple or not key or type(key[0]) is not str or not all(scalar(x) for x in key):
                raise ValueError("expected a native method signature")
            if not scalar(v) and not (type(v) is tuple and all(scalar(x) for x in v)):
                raise ValueError("expected immutable native return values")
            obs[key]=v
        object.__setattr__(self,"observations",MappingProxyType(obs))

def evaluate(character,tick,quest,sequence,slot,snapshot,*,enabled=False):
    unknown=View(None,None)
    identity=(character,tick,quest,sequence,slot)
    if enabled is not True or not isinstance(snapshot,Snapshot) or any(type(v) is not int for v in identity):
        return unknown
    if identity!=(snapshot.character,snapshot.tick,snapshot.quest,snapshot.sequence,snapshot.slot):
        return unknown
    obs=snapshot.observations
    # The daily getter in GetTodoArgs returns its whole tail; IsTodoChecked consumes only its first result.
    check_reads=dict(obs)
    daily=obs.get(("GetNeedDailySupplyPoint",))
    if type(daily) is tuple:
        check_reads[("GetNeedDailySupplyPoint",)]=daily[0] if daily else None
    zero=snapshot.seq_zero
    check_snapshot=CHECK.Snapshot(character,tick,quest,sequence,check_reads)
    mark=CHECK.checked(character,tick,quest,sequence,slot,check_snapshot,seq_zero=zero,enabled=True)
    family,row=DISPLAYS.get((quest,slot),(None,None))
    if family is None:return View(None,mark)
    who=str(character)
    args=(who,quest,sequence,slot)
    counters={k[0][11:]:v for k,v in obs.items() if len(k)==1 and k[0].startswith("GetQuestUI8")}
    item_counts={k[1:]:v for k,v in obs.items() if k[0]=="GetNumOfItems"}
    if family in ("hw","five"):
        mod=HW if family=="hw" else FIVE
        snap=mod.Snapshot(who,quest,sequence,counters,zero,item_counts)
    elif family=="arity" or family=="item":
        mod=ARITY if family=="arity" else ITEM
        expected=tuple(row if family=="arity" else row["signature"])
        found=next(((sig,v) for sig,v in item_counts.items() if sig==expected and all(type(a) is type(b) for a,b in zip(sig,expected))),None)
        result=None
        if found:
            sig,value=found
            result=mod.CountResult(who,*sig,value) if family=="arity" else mod.Quantity(who,sig,value)
        snap=mod.Snapshot(who,quest,sequence,zero,result) if family=="arity" else mod.Snapshot(who,quest,sequence,slot,zero,result)
    elif family=="custom":
        mod=CUSTOM
        snap=dict(character=who,quest=quest,sequence=sequence,seqZero=zero,selfGetCustomTodoWork=obs.get(("GetCustomTodoWork","self")))
    else:
        mod=OTHER
        counters["UI16A"]=obs.get(("GetQuestUI16A",))
        snap=mod.Snapshot(who,quest,sequence,counters,zero,daily if type(daily) is tuple else None,obs.get(("GetCompletedCustomTodoCount",)))
    return View(mod.display(*args,snap,enabled=True),mark)
