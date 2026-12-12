"""Rebuild an instance-by-instance audit for every null-name stage in the 518-quest ARR definition set."""
import hashlib,importlib.util,json
from collections import defaultdict,Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
WORK=ROOT/"work/codex"
SOURCE=ROOT/"data/original-client/quests/definitions-e25d.json"
def read(p):return json.loads(p.read_bytes())
def save(p,d):p.write_text(json.dumps(d,indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def build():
    native=module(WORK/"arr-base/quest-battle-coverage/audit.py","arr_native")
    original=read(SOURCE)["quests"]
    assert len(original)==518
    stages=[(q,s) for q in original for s in q["steps"] if any(k["bnpcNameId"] is None or not k.get("counter") and not (k.get("eventEnemy") or {}).get("levelRow") for k in s["kills"])]
    ids={q["questId"] for q,s in stages}
    qsheet=native.native("Quest",ids)
    info={};level_ids=set()
    for q,s in stages:
        qr=qsheet[q["questId"]]
        bases={k["bnpcBaseId"] for k in s["kills"]}
        members=[]
        for i in range(64):
            prefix=f"QuestListenerParams[{i}]."
            if qr[prefix+"ActorSpawnSeq"]==s["seq"] and qr[prefix+"Listener"] in bases:
                m=dict(slot=i,base=qr[prefix+"Listener"],argument=qr[prefix+"ConditionValue"],condition=qr[prefix+"ConditionType"])
                members.append(m)
                if m["argument"] and (m["condition"]==2 or any(k.get("eventEnemy") for k in s["kills"])):level_ids.add(m["argument"])
        info[q["questId"],s["seq"]]=members
    levels=native.native("Level",level_ids,{"Type","Object","Territory"})
    territories={r["Territory"] for r in levels.values()}
    points=defaultdict(list)
    for t in territories:
        p=ROOT/f"data/original-client/spawns/{t}.json"
        doc=read(p)
        assert doc["territory"]["territoryType"]==t
        for group in doc["separate"]["legacyQuest"]:
            for pt in group["points"]:
                if pt["instanceId"] in level_ids:
                    points[t,pt["instanceId"]].append((group["bnpcBase"]["value"],group["bnpcName"]["id"]["value"],group["groupKey"]))
    prior=read(WORK/"arr-base/10-kill-binding/legacy-name-sync/audit.json")["rows"]
    index={(r["quest"],r["seq"],r["base"]):r for r in prior}
    byid={q["questId"]:q for q in original}
    inherited=[]
    for old in prior:
        if old["decision"]!="inferred":continue
        q=byid[old["quest"]];stage=next(s for s in q["steps"] if s["seq"]==old["seq"])
        member=[k for k in stage["kills"] if k["bnpcBaseId"]==old["base"] and (k.get("eventEnemy") or {}).get("levelRow")==old["level"]]
        assert len(set(old["legacyNames"]))==1 and member and all(k["bnpcNameId"]==old["legacyNames"][0] for k in member)
        area=old["territories"]
        assert len(area)==1
        spawn=read(ROOT/f"data/original-client/spawns/{area[0]}.json")
        matches={(g["bnpcBase"]["value"],g["bnpcName"]["id"]["value"]) for g in spawn["separate"]["legacyQuest"] for pt in g["points"] if pt["instanceId"]==old["level"]}
        assert (old["base"],old["legacyNames"][0]) in matches
        inherited.append(dict(quest=old["quest"],seq=old["seq"],level=old["level"],base=old["base"],name=old["legacyNames"][0],territory=area[0]))
    delta=[]
    for q,s in stages:
        quest,seq=q["questId"],s["seq"]
        bad={k["bnpcBaseId"] for k in s["kills"] if k["bnpcNameId"] is None}
        members=info[quest,seq]
        assert bad<=set(m["base"] for m in members)
        for m in members:
            val=m["argument"]
            if not any(k.get("eventEnemy") for k in s["kills"]) and m["condition"]!=2:
                m["kind"]="name-condition" if m["condition"]==1 and val else "unbound-base"
                if m["kind"]=="name-condition":
                    assert val in [k["bnpcNameId"] for k in s["kills"] if k["bnpcBaseId"]==m["base"]]
                    m["name"]=val
                continue
            lvl=levels[val]
            if lvl["Type"]!=9 or lvl["Object"]!=m["base"]:
                m.update(kind="level-base-mismatch",nativeLevel=lvl);continue
            z=lvl["Territory"];m["territory"]=z
            matching=[(n,g) for b,n,g in points[z,val] if b==m["base"] and type(n) is int and n>1]
            exact=sorted({n for n,g in matching})
            m["kind"]="placement-candidate" if len(exact)==1 else "unresolved-placement"
            if len(exact)==1:
                m["name"]=exact[0];m["groups"]=sorted(g for n,g in matching)
            else:m["candidates"]=exact
        delta.append(dict(quest=quest,seq=seq,
            nullBases=sorted(bad),nativeMembers=members,
            prior10c={str(b):index[quest,seq,b]["decision"] for b in sorted(bad) if (quest,seq,b) in index},
            objectiveText=[t["text"] for t in s["todos"]],originalProjectedLevels=[(k.get("eventEnemy") or {}).get("levelRow") for k in s["kills"]]))
    named={m["name"] for r in delta for m in r["nativeMembers"] if "name" in m}|{r["name"] for r in inherited}
    dictionary=native.native("BNpcName",named,{"Column0"})
    for d in delta:
        for m in d["nativeMembers"]:
            if "name" in m:
                m["tcName"]=dictionary[m["name"]]["Column0"]
                assert m["tcName"]
    return dict(sourceNormalizedSha256=hashlib.sha256(SOURCE.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),stages=delta,inherited10c=inherited)
if __name__=="__main__":save(HERE/"delta.json",build())
