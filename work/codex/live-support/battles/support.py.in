"""Review trusted station observations. No live routing, scene dispatch, movement, reward or combat."""
from copy import deepcopy
import json
from pathlib import Path


def load_catalog():
    path=Path(__file__).resolve().parents[3]/"data/original-client/quests/station-battle-observations.json"
    return json.loads(path.read_bytes())


def placement(doc,quest,seq,*,active=None,enabled=False):
    """In-memory copy of the 148 table for a single confirmed step. Rebuild from the original on each change."""
    if (enabled is not True or active is not True or quest!=65981 or seq not in (1,3) or type(seq)!=int or
        doc.get("territory")!=148 or doc.get("bg")!="f1f1" or doc.get("schema")!="original-client-npcs/1"):
        return None
    rows=doc["eobjs"]
    if len(rows)!=doc["counts"]["eobjs"] or any(
        v["instanceId"] in (3802075,4202446) or v["eobjBaseId"] in (2000953,2001194) for v in rows):
        return None
    match=[v for v in load_catalog()["swords"] if v["questUses"]==[dict(questId=quest,seq=seq,role="target")]]
    if len(match)!=1:return None
    result=deepcopy(doc)
    result["eobjs"].append(match[0])
    result["counts"]["eobjs"]+=1
    result["counts"]["eobjsNamed"]+=1
    return result


def assess(route,events,*,enabled=False):
    """All tuples concern one host-observed attempt. No side effects, no interpretation of raw replies."""
    if enabled is not True or type(route)!=tuple or len(route)!=4 or not events:return None
    actor,attempt,quest,stage=route
    if type(actor)!=str or not actor.strip() or any(type(i)!=int or i<=0 for i in (attempt,quest,stage)):return None
    data=load_catalog()
    pool={r["actor"]:r for r in data["routes"] if (r["quest"],r["stage"])==(quest,stage)}
    if not pool:return None
    seen=set()
    previous=0
    for e in events:
        row=pool.get(e.get("actor"))
        if not row or row["actor"] in seen or e.get("route")!=route:return None
        if type(e.get("serial"))!=int or e["serial"]<=previous:return None
        previous=e["serial"]
        if not all(e.get(field) is True for field in ("inReach","hostAccepted","dispatched","finished")):return None
        if e.get("cancelled") is not False:return None
        if any(type(e.get(f))!=int or e[f]!=row[f] for f in ("area","level","slot","actor")):return None
        if e.get("scenes")!=row["scenes"] or e.get("prompt")!=row.get("prompt"):return None
        if row.get("gate"):
            var,limit,bit=row["gate"]
            if e.get("var")!=var or type(e.get("value"))!=int or not 0<=e["value"]<limit:return None
            if e.get("bit")!=bit or e.get("priorBit") is not False:return None
        if row.get("trade"):
            if e.get("trade")!=row["trade"] or e.get("eventMode") is not True:return None
            if type(e.get("tradeResult"))!=int or e["tradeResult"]!=1 or e.get("itemSettled") is not True:return None
        if row.get("prompt") and e.get("answer") is not True:return None
        seen.add(row["actor"])
    if seen!=set(pool):return None
    return dict(observed=len(seen),prompt=row.get("prompt"),progress=False,entry=False,victory=False,
                result="observed-only",needsLive=True)
