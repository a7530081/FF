"""Audit the six requested ARR definitions without reading saves; project unproven groups as unresolved."""
from collections import Counter, defaultdict
from copy import deepcopy
import gzip,hashlib,importlib.util,json,sqlite3,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CODEX=ROOT/"work/codex"
IDS={65589,65610,65613,65900,65904,65959}
SOURCE=ROOT/"data/original-client/quests/definitions-e25d.json"
TARGET="data/original-client/quests/proposals/arr-six-kill-definitions.json"
def read(p):return json.loads(p.read_bytes())
def save(p,v):p.write_text(json.dumps(v,indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
def build():
    spec=importlib.util.spec_from_file_location("battle_native",CODEX/"arr-base/quest-battle-coverage/audit.py")
    native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
    sys.path.insert(0,str(CODEX/"systems/solo-round2"))
    from native import rows
    original=read(SOURCE)["quests"]
    quests=[deepcopy(q) for q in original if q["questId"] in IDS]
    bad_quests={q["questId"] for q in original if any(k["bnpcNameId"] is None for s in q["steps"] for k in s["kills"])}
    native_quests=native.native("Quest",IDS)
    legacy10=read(CODEX/"arr-base/10-kill-binding/legacy-name-sync/audit.json")["rows"]
    missing=defaultdict(list);ids=set();zones=set()
    for q in quests:
        for s in q["steps"]:
            for k in s["kills"]:
                if k["bnpcNameId"] is None:
                    lv=k["eventEnemy"]["levelRow"];pl=k["eventEnemy"]["placement"]
                    ids.add(lv);zones.add(pl["territoryId"])
                    missing[q["questId"],s["seq"],lv,k["bnpcBaseId"],pl["territoryId"]].append(k)
    source_ids=set(ids)
    native_bindings={}
    for q,seq,lv,b,t in missing:
        nq=native_quests[q]
        slots={i:nq[f"QuestListenerParams[{i}].ConditionValue"] for i in range(64) if nq.get(f"QuestListenerParams[{i}].ActorSpawnSeq")==seq and nq.get(f"QuestListenerParams[{i}].Listener")==b}
        assert slots
        native_bindings[q,seq,b]=slots
        ids.update(slots.values())
    levels=native.native("Level",ids,{"Type","Object","Territory","X","Y","Z"})
    areas=rows("TerritoryType",["Bg"],zones)
    sq=ROOT.parent/"nj4h96"
    point_hits=defaultdict(list);lgb_hits=defaultdict(list);maps={}
    with sqlite3.connect((sq/"index/assets.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        for t,r in areas.items():
            doc=read(ROOT/f"data/original-client/spawns/{t}.json")
            assert doc["territory"]["territoryType"]==t
            for g in doc["separate"]["legacyQuest"]:
                for p in g["points"]:
                    if p["instanceId"] in ids:point_hits[t,p["instanceId"]].append([g["bnpcBase"]["value"],g["bnpcName"]["id"]["value"],g["groupKey"]])
            prefix="bg/"+r["Bg"].rsplit("/",1)[0]+"/"
            paths=db.execute("select game_path,json from scenes where game_path like ? and game_path like '%.lgb' order by game_path",(prefix+"%",)).fetchall()
            maps[t]=[gp for gp,_ in paths]
            for gp,rel in paths:
                for group in read(sq/rel)["groups"]:
                    for layer in group["layers"]:
                        for obj in layer["instances"]:
                            if obj["id"] in ids:lgb_hits[t,obj["id"]].append(dict(path=gp,layer=layer["name"],instance=obj))
    hintpath=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/enemies/data/spawn_candidates.jsonl.gz"
    rh=defaultdict(list)
    with gzip.open(hintpath,"rt",encoding="utf8") as f:
        for line_no,line in enumerate(f,1):
            hint=json.loads(line)
            if hint["instance_id"] in ids:rh[hint["instance_id"]].append([line_no,hint["bnpc_base_id"],hint["bnpc_name_id"]])
    details=[]
    for (q,seq,lv,b,t),occurrences in sorted(missing.items()):
        assert levels[lv]["Type"]==9 and levels[lv]["Object"]==b and levels[lv]["Territory"]==t
        nativeq=native_quests[q]
        slots=native_bindings[q,seq,b]
        for actual in slots.values():
            assert (levels[actual]["Type"],levels[actual]["Object"],levels[actual]["Territory"])==(9,b,t)
            assert not (point_hits[t,actual] or lgb_hits[t,actual] or rh[actual]),"Review new native slot match"
        existing=[x for x in legacy10 if (x["quest"],x["seq"],x["base"],x["level"])==(q,seq,b,lv)]
        points=point_hits[t,lv];lgb=lgb_hits[t,lv];hints=rh[lv]
        assert not(points or lgb or hints),"New instance-level evidence must be reviewed before generating"
        historical=read(ROOT/"work/e25d/out/kill-evidence.json")["rows"]
        pairs=[v for v in historical if (v["questId"],v["seq"],v["layoutLevelRow"],v["bnpcBaseId"])==(q,seq,lv,b)]
        assert len(pairs)==1
        details.append(dict(quest=q,seq=seq,level=lv,base=b,zone=t,copies=len(occurrences),nativeListenerSlots=slots,candidateNames=sorted(map(int,pairs[0]["pairs"])),
            prior10c=[v["decision"] for v in existing],exactLegacyPoints=points,exactLayoutObjects=lgb,exactR10Hints=hints))
    for q in quests:
        q["enabled"]=False
        for s in q["steps"]:
            if any(k["bnpcNameId"] is None for k in s["kills"]):
                assert s["type"]=="kill"
                s["unresolvedKillEvidence"]={"originalType":s["type"],"originalKills":s["kills"],"reason":"unbound native Level/Base to BNpcName; group cannot be credited"}
                s["type"]="unresolved";s["kills"]=[]
    assert (len(quests),len(missing),len(source_ids),sum(map(len,missing.values())),len({(q,s) for q,s,lv,b,t in missing}))==(6,10,9,15,7)
    return dict(registered=False,quests=quests),dict(scope=sorted(IDS),sourceSha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),totalSourceQuestsWithNullName=len(bad_quests),sourceQuestsWithNullNameOutsideScope=sorted(bad_quests-IDS),nativeDistinctLevels=len(ids),projectionDistinctLevels=len(source_ids),targets=details,layouts=maps)
def main():
    doc,audit=build();lines=json.dumps(doc,ensure_ascii=False,indent=1).splitlines()
    (HERE/"six-quests.patch").write_text(f"diff --git a/{TARGET} b/{TARGET}\nnew file mode 100644\n--- /dev/null\n+++ b/{TARGET}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines),encoding="utf8",newline="\n")
    save(HERE/"evidence.json",audit)
if __name__=="__main__":main()
