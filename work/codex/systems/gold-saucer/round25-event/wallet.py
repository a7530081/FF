"""Pure proposal. Persist the next wallet and its receipt atomically on the trusted host."""
from dataclasses import dataclass,replace
import json
from pathlib import Path
from arcade import award

DATA=json.loads(Path(__file__).with_name("arcade-bindings.json").read_bytes())


@dataclass(frozen=True)
class Visit:
    actor: int
    token: int
    zone: int
    placement: int
    object_id: int
    machine: int
    fee: int


@dataclass(frozen=True)
class Request:
    operation: int
    kind: str
    visit: Visit
    confirmed: bool
    value: int | str | None=None


@dataclass(frozen=True)
class Wallet:
    actor: int
    gil: int
    mgp: int
    active: Visit | None=None
    receipts: tuple=()


def positive(*values):
    return all(type(x) is int and x>0 for x in values)


def transition(wallet,request,*,enabled=False):
    """Host-only request. None refuses; retries return the same receipt and current state."""
    if enabled is not True or type(wallet) is not Wallet or type(request) is not Request:
        return None
    v=request.visit
    if type(v) is not Visit or type(request.kind) is not str or request.confirmed is not True:
        return None
    if not positive(wallet.actor,v.actor,v.zone,v.placement,v.object_id,v.token,request.operation):
        return None
    if any(type(x) is not int or x<0 for x in (wallet.gil,wallet.mgp,v.machine,v.fee)):
        return None
    if wallet.gil>DATA["maxGil"] or wallet.mgp>DATA["maxMgp"] or wallet.actor!=v.actor or v.zone!=144:
        return None
    if type(request.value) not in (str,int,type(None)):
        return None
    for original,receipt in wallet.receipts:
        if original.operation==request.operation:
            return (wallet,receipt) if original==request else None
    old_token=any(r.visit.token==v.token for r,_ in wallet.receipts)
    dg=dm=0
    active=wallet.active
    if request.kind=="exchange":
        if active is not None or old_token or (v.placement,v.object_id,v.machine,v.fee)!=(5580999,1011038,0,0):
            return None
        if not positive(request.value) or wallet.mgp+request.value>DATA["exchangeLimit"]:
            return None
        dm=request.value
        dg=-DATA["rate"]*dm
    else:
        machine=DATA["machines"].get(str(v.machine))
        if not machine or machine["object"]!=v.object_id or v.placement not in machine["placements"]:
            return None
        if request.kind=="admit":
            if active is not None or old_token or request.value is not None:
                return None
            dm=-v.fee
            active=v
        elif request.kind in ("cancel","finish"):
            if not old_token or active!=v:
                return None
            if request.kind=="cancel":
                if request.value is not None:
                    return None
            else:
                try:
                    dm=award(machine["name"],request.value)
                except (KeyError,ValueError):
                    return None
            active=None
        else:
            return None
    if not 0<=wallet.gil+dg<=DATA["maxGil"] or not 0<=wallet.mgp+dm<=DATA["maxMgp"]:
        return None
    receipt=(request.operation,request.kind,v.actor,v.token,dg,dm)
    return replace(wallet,gil=wallet.gil+dg,mgp=wallet.mgp+dm,active=active,
                   receipts=wallet.receipts+((request,receipt),)),receipt


def restore(snapshot):
    """Rehydrate a trusted synthetic host snapshot, not user input."""
    a=snapshot["active"]
    return Wallet(snapshot["actor"],snapshot["gil"],snapshot["mgp"],Visit(**a) if a else None,
        tuple((Request(**{**r,"visit":Visit(**r["visit"])}),tuple(rc)) for r,rc in snapshot["receipts"]))
