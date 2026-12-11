"""Bounded native Quest/Level recheck of the 09 candidate/group and 10 tuple domains."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(ROOT/"tools/job_audit"))
from local_excel import read_sheet

def load(path):
    return json.loads(path.read_bytes())

assets = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
layout = Path("D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema/Quest.json")
raw_path = ROOT/"work/quest-data/cache/records.json"
raw=raw_path.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="d45e3f7e537a68496a570a75d60b4f0e59949885bbcd3175f613adc73a74530c"
records=json.loads(raw)
nine=load(HERE.parent/"09-event-enemy/group-audit.json")
ten=load(HERE/"tuple-map.json")
keys=defaultdict(set)
for g in nine["ordinary_and_field"]:
    for base in g["base"]:
        keys[g["quest"],g["seq"],base].add("ordinary-or-field")
for q in nine["draft_candidates"]:
    for s in q["steps"]:
        for m in s["members"]:
            keys[q["quest"],s["seq"],m["base"]].add("draft04")
for q in ten["quests"]:
    for t in q["tuples"]:
        keys[q["id"],t["seq"],t["base"]].add("candidate-binding")

schema=load(layout)
assert hashlib.sha256((assets/"Quest.exh").read_bytes()).hexdigest()==schema["header_sha256"]
field_names={"Listener","ConditionValue","ConditionType","ActorSpawnSeq","ActorDespawnSeq","QuestUInt8A","Behavior"}
fields=[f for f in schema["fields"] if f["name"].startswith("QuestListenerParams[") and f["name"].split(".")[-1] in field_names]
qids={qid for qid,_,_ in keys}
quest=read_sheet(assets,"Quest",row_ids=qids,source_columns={f["original_index"] for f in fields})
physical={c["sourceColumn"]:c for c in quest.columns}
field={}
for f in fields:
    c=physical[f["original_index"]]
    assert (c["offset"],c["type"])==(f["original_offset"],f["original_type_code"])
    field[f["name"]]=c["name"]
def slots(qid,base):
    row=quest.rows[qid]
    out=[]
    for i in range(64):
        prefix=f"QuestListenerParams[{i}]."
        if row[field[prefix+"Listener"]]!=base or row[field[prefix+"ConditionType"]]!=3: continue
        out.append({"index":i,**{k:row[field[prefix+k]] for k in sorted(field_names)}})
    return out
by_key={k:slots(k[0],k[2]) for k in keys}
level_ids={r["ConditionValue"] for rows in by_key.values() for r in rows}
lev=read_sheet(assets,"Level",ROOT/"tools/engine_route/town_schemas",row_ids=level_ids)
name_ids=set()
data=[]
for (qid,seq,base),scopes in sorted(keys.items()):
    rec=records[str(qid)]
    st=next(s for s in rec["steps"] if s.get("seq")==seq)
    kills=[k for k in st["kill"] if k["bnpcBaseId"]==base]
    raw_native=by_key[qid,seq,base]
    raw_cache={r["index"]:r for k in kills for r in k["rawListenerRows"] if r["conditionType"]==3}
    for slot in raw_native:
        c=raw_cache[slot["index"]]
        assert all(c[n[0].lower()+n[1:]]==slot[n] for n in field_names)
    assert len(raw_cache)==len(raw_native)
    name_candidates=sorted({k["bnpcNameId"] for k in kills if k.get("bnpcNameId")}
             | {g["name_id"] for g in nine["ordinary_and_field"] if g["quest"]==qid and g["seq"]==seq and base in g["base"]}
             | {m["name_id"] for q in nine["draft_candidates"] if q["quest"]==qid for step in q["steps"] if step["seq"]==seq
                for m in step["members"] if m["base"]==base})
    name_ids.update(name_candidates)
    picked=sorted({k["layoutLevelRow"] for k in kills if k.get("layoutLevelRow")})
    allrows={row["ConditionValue"] for row in raw_native}
    raw_here=[row for row in raw_native if row["ActorSpawnSeq"]==seq]
    data.append({"quest":qid,"seq":seq,"base":base,"domains":sorted(scopes),"flattened_in_records":picked,
                 "record_names":name_candidates,"same_seq_visibility_slots":[row["index"] for row in raw_here],
                 "added_condition_values":sorted(allrows-set(picked)),
                 "todo":[{"index":k["todoIndex"],"qty":k.get("toDoQty")} for k in kills],
                 "slots":[dict(slot,level=lev.rows.get(slot["ConditionValue"]),
                               type_base_match=bool(lev.rows.get(slot["ConditionValue"],{}).get("Object")==base
                                                    and lev.rows[slot["ConditionValue"]]["Type"]==9)) for slot in raw_native]})
names=read_sheet(assets,"BNpcName",row_ids=name_ids,source_columns={0})
def proof(sheet):
    return [{"file":Path(x["path"]).name,"sha256":x["sha256"]} for x in sheet.sources]
result={"scope":"All 15+1 ordinary groups, 35 draft candidate event groups and 59 historic binding tuples, collapsed by (quest,seq,base). All same-base ConditionType3 slots of those quests retained, including off-stage windows.",
        "quest_rows":len(qids),"groups":len(data),"distinct_level_ids_read":len(level_ids),"level_missing":sorted(level_ids-set(lev.rows)),
        "names":{n:names.rows[n]["Column0"] for n in sorted(name_ids)},
        "sources":{"Quest":proof(quest),"Level":proof(lev),"BNpcName":proof(names)},
        "level_semantics":"Type9+Object==base verifies placement's BNpcBase. No BNpcName field on Level. Visibility window is not server-side activation, death count, ToDo membership or respawn.",
        "rows":data}
(HERE/"native-levels.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print("quests/groups/level IDs:",len(qids),len(data),len(level_ids),"missing",result["level_missing"])
for d in data:
    if d["quest"] in (65855,65797,65798,65824,65843,65917,65977):
        print(d["quest"],d["seq"],d["base"],[(x["ConditionValue"],x["level"]["Object"],x["level"]["Territory"],x["ActorSpawnSeq"]) for x in d["slots"]])

