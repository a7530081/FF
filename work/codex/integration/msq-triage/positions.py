"""Read-only placement evidence for the fixed 39-batch backlog. Never awards progress."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from paired import ROOT, msq_batch
from locate import volume, catalog, check
import ambient_expansion as tc


from functools import lru_cache


@lru_cache(maxsize=4)
def layout(zone):
    path=ROOT/"data"/"original-client"/"npcs"/f"{int(zone)}.json"
    if not path.is_file():
        return {}
    data=json.loads(path.read_bytes())
    idx=defaultdict(list)
    for kind,field,rows in (("npc","enpcBaseId","npcs"),("object","eobjBaseId","eobjs")):
        for row in data[rows]:
            idx[kind,row[field],row["instanceId"]].append(row)
    return idx


def from_layout(native,kind,actor,hints):
    prefix="QST_"+native.split("_")[0]
    for hint in hints:
        zone=hint.get("territoryId") or hint.get("territory")
        site=hint.get("instanceId")
        if not (zone and site and native):
            continue
        matches=layout(zone).get((kind,actor,site),[])
        if len(matches)!=1:
            continue
        row=matches[0]
        layer=row.get("layer") or ""
        if layer!=hint.get("layer") or not (layer==prefix or layer.startswith(prefix+"_")):
            continue
        if hint.get("position") and hint["position"]!=row["position"]:
            continue
        yield dict(levelRow=site,territoryId=zone,position=row["position"])


def extract(quest, step, native):
    seq=step["seq"]
    for t in step.get("targetEnpc",[]):
        hint=t.get("npcTable")
        pos=t
        if not t.get("levelRow") and isinstance(hint,dict) and hint.get("status")=="ok":
            pos=next(from_layout(native,"npc",t["enpcBaseId"],[hint]),t)
        yield (quest,seq,"npc",t["enpcBaseId"],pos)
    for t in step.get("targetEobj",[]):
        sites=t.get("levelRows") or list(from_layout(native,"object",t["eobjId"],t.get("rows",[])))
        for pos in sites or [{}]:
            yield (quest,seq,"object",t["eobjId"],pos)
    for t in step.get("kills",[]):
        for pos in t.get("placement",{}).get("levelRows",[]) or [t]:
            yield (quest,seq,"enemy",t["bnpcBaseId"],pos)
    for pos in step.get("areaRows",[]):
        yield (quest,seq,"area",None,dict(pos,levelRow=pos.get("levelRow") or pos.get("levelId")))


def classify(kind,actor,pos,level):
    if not level:
        return "missing"
    if pos.get("territoryId")!=level["Column9"]:
        return "zone-conflict"
    if level["Column5"]==51:
        return "area-only"
    xyz=pos.get("position") or []
    if len(xyz)!=3 or any(abs(level[f"Column{n}"]-x)>0.001 for n,x in enumerate(xyz)):
        return "position-conflict"
    if kind=="area":
        return "other-marker"
    if level["Column5"]!={"npc":8,"object":45,"enemy":9}[kind] or level["Column6"]!=actor:
        return "identity-conflict"
    return "exact"


def audit(pending):
    catalog_hash,versions=catalog()
    check(catalog_hash==json.loads((Path(__file__).parent/"offline.json").read_bytes())["catalog"],"refresh catalog")
    index={i:q for v in versions for i,q in volume(v).items()}
    refs={}
    batches={}
    stages=defaultdict(list)
    for n,b in enumerate(pending["marginalBatches"],1):
        for q in b["potential"]:
            check(q not in batches,"duplicate quest")
            batches[q]=n
            ctx=msq_batch.context(ROOT,q)
            start=pending["entryOnly"].get(str(q),0)
            for step in index[q]["steps"]:
                if not step["block"] or step["seq"]<start:
                    continue
                seq=step["seq"]
                raw,=[s for s in ctx["definition"]["steps"] if s["seq"]==seq]
                stages[q].append((seq,step["block"]))
                for _,_,kind,actor,pos in extract(q,raw,ctx["story"]["nativeId"]):
                    key=(q,seq,kind,actor,pos.get("levelRow"))
                    if key in refs:
                        check(all(refs[key].get(k)==pos.get(k) for k in ("territoryId","position")),"ambiguous local positions")
                    refs[key]=pos
    check(len(batches)==pending["remainingAfterSource"]==len(stages),"incomplete queue")
    levels=tc.tc.read(tc.EXD,"Level",rows={k[-1] for k in refs if k[-1]})
    counts=Counter()
    by_stage=defaultdict(Counter)
    issues=[]
    exact=defaultdict(list)
    for (q,seq,kind,actor,site),pos in refs.items():
        if classify(kind,actor,pos,levels.get(site))=="exact":
            exact[q,seq,kind,actor].append(site)
    filtered=Counter()
    resolved={}
    for (q,seq,kind,actor,site),pos in refs.items():
        status=classify(kind,actor,pos,levels.get(site))
        identity=q,seq,kind,actor
        # Some raw ToDos pool all NPC and object locations. Reject wrong
        # identities only when another row matches the requested actor.
        if status=="identity-conflict" and exact.get(identity):
            filtered[kind]+=1
            if len(exact[identity])==1:
                resolved[identity]=exact[identity][0]
            continue
        counts[status]+=1
        by_stage[q,seq][status]+=1
        if status not in ("exact","area-only","other-marker"):
            issues.append([q,seq,kind,actor,site,status])
    result=[]
    for n,b in enumerate(pending["marginalBatches"],1):
        items=[]
        for q in b["potential"]:
            items.append(dict(quest=q,stages=[[s,reason,by_stage[q,s]] for s,reason in stages[q]]))
        result.append(dict(batch=n,remaining=items))
    return dict(schema=1,claims=0,quests=len(stages),stages=sum(map(len,stages.values())),
                counts=counts,issues=issues,batches=result,filtered=filtered,
                uniqueAfterFilter=[[*k,v] for k,v in sorted(resolved.items())])


if __name__=="__main__":
    print(json.dumps(audit(json.loads(Path(__file__).with_name("remaining.json").read_bytes())),sort_keys=True))
