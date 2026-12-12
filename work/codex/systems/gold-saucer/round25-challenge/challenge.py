"""Optional, trusted-host transitions sharing the existing arcade wallet and receipts."""
from dataclasses import dataclass,replace,asdict
import json
from pathlib import Path
from arcade import mining_attempts,logging_speed,exhausted_gauge
from arcade_wallet import Wallet,Visit,Request,DATA,positive

MACHINES=json.loads(Path(__file__).with_name("challenge-bindings.json").read_bytes())


@dataclass(frozen=True)
class Action:
    operation: int
    parent: int
    visit: Visit
    kind: str
    confirmed: bool
    difficulty: str | None=None
    gauge: int | None=None
    swings: int | None=None
    speed: str | None=None
    prize: int | None=None
    remaining: int | None=None
    higher: int | None=None
    may_continue: bool | None=None


def natural(*values):
    return all(type(n) is int and n>=0 for n in values)


def encoded(values):
    return json.dumps(values,separators=(",",":"),sort_keys=True,ensure_ascii=False)


def transition(wallet,action,*,enabled=False):
    """Host-only evidence. Caller saves the returned wallet and receipt together."""
    a=action
    if enabled is not True or type(wallet) is not Wallet or type(a) is not Action or a.confirmed is not True:
        return None
    v=a.visit
    if type(v) is not Visit or not positive(a.operation,v.token,v.actor,v.zone,v.object_id,v.placement,v.machine):
        return None
    if not natural(v.fee,a.parent,wallet.mgp,wallet.gil) or not positive(wallet.actor):
        return None
    if wallet.actor!=v.actor or wallet.mgp>DATA["maxMgp"] or wallet.gil>DATA["maxGil"] or v.zone!=388:
        return None
    machine=MACHINES.get(str(v.machine))
    if not machine or v.placement not in machine["placements"] or v.object_id!=machine["object"]:
        return None
    if type(a.kind) is not str or any(type(x) not in (str,int,bool,type(None)) for x in (
          a.difficulty,a.gauge,a.swings,a.speed,a.prize,a.remaining,a.higher,a.may_continue)):
        return None
    # Preserve the old Request wire format. The opaque value is a trusted snapshot plus the original action.
    payload=encoded(asdict(a))
    prev=None
    for old,rc in wallet.receipts:
        if old.operation==a.operation:
            if old.kind!="challenge:"+a.kind or old.visit!=v or old.confirmed is not True:
                return None
            return (wallet,rc) if json.loads(old.value)[0]==payload else None
        if old.visit.token==v.token:
            prev=old
    def plain():
        return all(x is None for x in (a.gauge,a.swings,a.speed,a.prize,a.remaining,a.higher,a.may_continue))
    def save(state,amount):
        if not 0<=wallet.mgp+amount<=DATA["maxMgp"]:
            return None
        event=Request(a.operation,"challenge:"+a.kind,v,True,encoded([payload,state]))
        receipt=(a.operation,event.kind,v.actor,v.token,0,amount)
        return replace(wallet,mgp=wallet.mgp+amount,active=v if state else None,
                       receipts=wallet.receipts+((event,receipt),)),receipt
    if a.kind=="admit":
        if prev is not None or wallet.active is not None or a.parent or a.difficulty is not None or not plain():
            return None
        return save(dict(phase="difficulty"),-v.fee)
    if wallet.active!=v or prev is None or prev.visit!=v or not prev.kind.startswith("challenge:"):
        return None
    if prev.operation!=a.parent:
        return None
    state=json.loads(prev.value)[1]
    if not state:
        return None
    phase=state["phase"]
    if a.kind=="leave":
        # Leaving before the first win forfeits only the already paid admission.
        if phase not in ("difficulty","first") or a.difficulty is not None or not plain():
            return None
        return save(None,0)
    if a.kind=="choose":
        if phase!="difficulty" or type(a.difficulty) is not str or not plain():
            return None
        try:
            if v.machine==2359301:
                limit=mining_attempts(a.difficulty)
            else:
                limit=logging_speed(a.difficulty)
        except KeyError:
            return None
        return save(dict(phase="first",difficulty=a.difficulty,limit=limit),0)
    if type(a.difficulty) is not str or a.difficulty!=state.get("difficulty"):
        return None
    if phase=="offer":
        if a.kind=="claim" and plain():
            return save(None,state["prize"])
        if a.kind!="risk" or a.may_continue is not True or not state["remaining"]:
            return None
        if any(x is not None for x in (a.gauge,a.swings,a.speed,a.prize,a.remaining,a.higher)):
            return None
        return save(dict(phase="risk",difficulty=a.difficulty,limit=state["limit"],
                         expected=state["higher"],remaining=state["remaining"]-1),0)
    if phase not in ("first","risk") or a.kind not in ("clear","lost"):
        return None
    if a.may_continue is not None or not natural(a.gauge):
        return None
    if v.machine==2359301:
        if not positive(a.swings) or a.swings>state["limit"] or a.speed is not None:
            return None
    elif a.speed!=state["limit"] or a.swings is not None:
        return None
    if a.kind=="lost":
        # The host must establish a terminal failure. A nonempty gauge alone is not a defeat.
        if phase!="risk" or exhausted_gauge(a.gauge) or any(x is not None for x in (a.prize,a.remaining,a.higher)):
            return None
        return save(None,0)
    if not exhausted_gauge(a.gauge) or not positive(a.prize) or not natural(a.remaining):
        return None
    if phase=="risk" and (a.prize!=state["expected"] or a.remaining!=state["remaining"]):
        return None
    if a.remaining:
        if not positive(a.higher) or a.higher<=a.prize:
            return None
    elif a.higher is not None:
        return None
    # An offer never pays. Only the subsequent claim credits MGP.
    return save(dict(phase="offer",difficulty=a.difficulty,limit=state["limit"],
                     prize=a.prize,remaining=a.remaining,higher=a.higher),0)
