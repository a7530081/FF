"""Build disabled optional quest definitions from local sources. No network or source-code execution from R10."""
from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/"systems/solo-round2"))
from native import rows
sys.path.insert(0,str(WORK/"sb-base/tools"))
from routes import scan

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

def read(path):
    return json.loads(path.read_bytes())

def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")

jobs=module("prior_job_generator",WORK/"expansion-handoff/job-quests/generate.py")

def fields():
    out=["Name","Id","Expansion","IssuerStart","TargetEnd","PreviousQuestJoin","GilReward","ExpFactor","ItemRewardType","ClassJobLevel[0]","ClassJobLevel[1]","ClassJobCategory0","ClassJobCategory1","ClassJobUnlock","ClassJobRequired","GrandCompany","GrandCompanyRank","CurrencyReward","CurrencyRewardCount","GCTypeReward","OtherReward","EmoteReward","ActionReward","InstanceContentUnlock"]
    for name,n in (("PreviousQuest",3),("QuestLock",2),("Reward",7),("ItemCountReward",7),("RewardStain",7),("OptionalItemReward",5),("OptionalItemCountReward",5),("OptionalItemIsHQReward",5),("OptionalItemStainReward",5),("SystemReward",2),("GeneralActionReward",2)):
        out.extend(f"{name}[{i}]" for i in range(n))
    for i in range(50):
        out.extend(f"QuestParams[{i}].{k}" for k in ("ScriptInstruction","ScriptArg"))
    out.extend(f"Unknown{i}" for i in range(7))
    for i in range(64):
        out.extend(f"QuestListenerParams[{i}].{key}" for key in ("Listener","ActorSpawnSeq","ActorDespawnSeq","QuestUInt8A"))
    for i in range(24):
        out.extend(f"TodoParams[{i}].{key}" for key in ("ToDoCompleteSeq","ToDoQty","CountableNum",*(f"ToDoLocation[{j}]" for j in range(8))))
    return out

def existing():
    catalogs=jobs.existing_catalogs()
    for row in read(WORK/"expansion-handoff/job-quests/scope.json"):
        if not row["sources"]:
            catalogs[row["quest"]].add("expansion-handoff/job-quests/job-quests.patch")
    return catalogs

def check_and_project(q,raw,n):
    req=raw["requirements"];rw=raw["rewards"]
    assert (raw["issuer"]["id"],raw["target"]["id"])==(n["IssuerStart"],n["TargetEnd"])
    accept_checks=[(n[f"QuestParams[{i}].ScriptInstruction"],n[f"QuestParams[{i}].ScriptArg"]) for i in range(50) if n[f"QuestParams[{i}].ScriptInstruction"].startswith("QST_ACCEPT_CHECK")]
    assert accept_checks==[(r["instruction"],r["questId"]) for r in req["acceptChecks"]]
    prev=[n[f"PreviousQuest[{i}]"] for i in range(3) if n[f"PreviousQuest[{i}]"]]
    assert prev==[v["id"] for v in req["previousQuests"]] and n["PreviousQuestJoin"]==req["previousQuestJoin"]
    assert (n["Name"],n["Id"],n["Expansion"])==(raw["name"],raw["nativeId"],raw["expansion"]["id"])
    assert [n["ClassJobLevel[0]"],n["ClassJobLevel[1]"],n["ClassJobCategory0"],n["ClassJobCategory1"]]==[req["classJobLevel"],req["classJobLevel2"],req["classJobCategory"]["id"],(req["classJobCategory1"] or {}).get("id",0)]
    assert [n[f"QuestLock[{i}]"] for i in range(2) if n[f"QuestLock[{i}]"]]==req["questLock"]
    assert n["ClassJobUnlock"]==(req["startClassVariant"] or {}).get("classJobId",0)
    assert n["ClassJobRequired"]==(req["classJobRequired"] or 0)
    assert n["GrandCompany"]==(req["grandCompany"] or {}).get("id",0) and n["GrandCompanyRank"]==(req["grandCompanyRank"] or 0)
    assert [n[f"GeneralActionReward[{i}]"] for i in range(2) if n[f"GeneralActionReward[{i}]"]]==[a["id"] for a in rw["generalActions"]]
    assert [n[f"SystemReward[{i}]"] for i in range(2) if n[f"SystemReward[{i}]"]]==rw["systemReward"]
    assert (n["GilReward"],n["ExpFactor"])==(rw["gil"],rw["expFactor"])
    assert (n["CurrencyReward"],n["CurrencyRewardCount"])==tuple((rw["currency"] or {}).get(k,0) for k in ("itemId","count")) or (not n["CurrencyReward"] and not rw["currency"])
    for col,k,attr in [("OtherReward","otherReward","id"),("ActionReward","action","id"),("EmoteReward","emote","id"),("InstanceContentUnlock","instanceContentUnlock","instanceContentId")]:
        assert n[col]==(rw[k] or {}).get(attr,0)
    assert (rw["gcTypeReward"] or 0)==n["GCTypeReward"]
    itemtype=n["ItemRewardType"]
    rewards={"gil":rw["gil"],"expFactor":rw["expFactor"],"items":[],"optionalItems":[]}
    conditions=[]
    native_slots=[]
    for optional,count in ((False,7),(True,5)):
        src=rw["optionalItems" if optional else "items"]
        used=0
        for i in range(count):
            item=n[f"OptionalItemReward[{i}]" if optional else f"Reward[{i}]"]
            qty=n[f"OptionalItemCountReward[{i}]" if optional else f"ItemCountReward[{i}]"]
            hq=n[f"OptionalItemIsHQReward[{i}]" if optional else f"Unknown{i}"]
            stain=n[f"OptionalItemStainReward[{i}]" if optional else f"RewardStain[{i}]"]
            if not (item or qty or stain or hq):continue
            entry=dict(slot=i,optional=optional,link=item,count=qty,qualityBit=hq,stain=stain)
            native_slots.append(entry)
            if not item:
                conditions.append("empty-slot-with-metadata")
                continue
            projected=src[used];used+=1
            assert projected["count"]==qty
            if not optional and itemtype not in (1,3,5):
                assert (projected["linkType"],projected["id"])==(itemtype,item)
                conditions.append("indirect-fixed-reward")
                continue
            assert projected["itemId"]==item
            if optional:assert projected["hq"]==hq
            else:assert projected["stain"]==stain
            if qty<=0:conditions.append("zero-item-count")
            if not optional and itemtype!=1:
                conditions.append("conditional-fixed-reward")
                continue
            rewards["optionalItems" if optional else "items"].append(dict(itemId=item,count=qty,name=projected["name"]))
        assert used==len(src)
    seqs=defaultdict(list)
    for i in range(64):
        p=f"QuestListenerParams[{i}]."
        if n[p+"Listener"]:seqs[n[p+"ActorSpawnSeq"]].append([n[p+"Listener"],n[p+"ActorDespawnSeq"],n[p+"QuestUInt8A"]])
    projected={r["seq"]:[[v["id"],v["todoIndex"],v["uint8A"]] for v in r["listeners"]] for r in raw["objectives"]["sequences"]}
    assert dict(seqs)==projected,(q,"listener")
    native_todos={}
    for i in range(24):
        p=f"TodoParams[{i}]."
        levels=[n[p+f"ToDoLocation[{j}]"] for j in range(8) if n[p+f"ToDoLocation[{j}]"]]
        seq=n[p+"ToDoCompleteSeq"]
        if seq or levels:native_todos[i]=[seq,n[p+"ToDoQty"],n[p+"CountableNum"],levels]
    todos=raw["objectives"]["todos"]
    assert {t["index"]:[t["completesSeq"],t["qty"],t["countableNum"],t["levels"]] for t in todos if t["completesSeq"] is not None}==native_todos,(q,"todos")
    endpoints=[jobs.npc(raw[k]) for k in ("issuer","target")]
    # The host model expects NPC IDs. Preserve non-NPC endpoint identity separately, never dispatch it as an NPC.
    for idx,k in enumerate(("issuer","target")):
        if raw[k]["kind"]!="ENpcResident":
            endpoints[idx]={"enpcBaseId":0,"nativeId":raw[k]["id"],"nativeKind":raw[k]["kind"]}
            conditions.append("non-NPC-"+k)
    steps=[]
    for seq in sorted({0,255}|seqs.keys()|{t[0] for t in native_todos.values()}):
        assigned=[t for t in todos if t["completesSeq"]==seq]
        step=dict(seq=seq,type="unresolved",targetEnpc=[],targetEobj=[],kills=[],scenes=[],interactions=[],
                  todos=[dict(index=t["index"],qty=t["qty"],levels=t["levels"]) for t in assigned],listeners=seqs.get(seq,[]))
        if seq in (0,255):
            endpoint=endpoints[0 if seq==0 else 1]
            if endpoint["enpcBaseId"]:
                step.update(type="accept" if seq==0 else "report",targetEnpc=[endpoint])
        steps.append(step)
    requirements=dict(req,previous=prev,previousJoin=req["previousQuestJoinMeaning"],categoryName=req["classJobCategory"]["name"],
                      categoryId=req["classJobCategory"]["id"],startClassJobId=(req["startClassVariant"] or {}).get("classJobId"))
    out=dict(questId=q,name=n["Name"],nativeId=n["Id"],level=n["ClassJobLevel[0]"],requirements=requirements,
             enabled=False,clientEvidenceComplete=False,capabilities=["unverified-optional-quest"],issuer=endpoints[0],receiver=endpoints[1],rewards=rewards,steps=steps,
             instances=raw["content"]["instanceContent"],questBattles=raw["content"]["questBattles"],nativeItemRewardType=itemtype,
             nativeRewardSlots=native_slots,additionalRewardFields={k:v for k,v in rw.items() if k not in ("items","optionalItems","gil","expFactor")},
             openReasons=sorted(set(conditions)|{"no-verified-scene-dispatch","no-verified-completion"}),unassignedTodos=[t["index"] for t in todos if t["completesSeq"] is None])
    return out

def build(version=1,tag="hw"):
    status=read(WORK/f"{tag}-base/quest-status.json")
    scope={r["id"]:r for r in status}
    named={q:name for q,(name,ex) in scan("Quest",[0,2]) if name and ex==version}
    assert scope.keys()==named.keys() and len(status)==len(scope)
    claimed=existing()
    todo=sorted(named.keys()-claimed.keys())
    native=rows("Quest",fields(),set(todo))
    projected=[];record={}
    for q in todo:
        raw=read(ROOT/f"data/story/quests/quests/{q}.json")
        row=check_and_project(q,raw,native[q])
        assert row["name"]==scope[q]["name"] and row["requirements"]["previous"]==scope[q]["previous"]
        projected.append(row)
        record[q]=dict(group=scope[q]["group"],steps=len(row["steps"]),nativeRewardType=row["nativeItemRewardType"],
                       open=row["openReasons"],unresolved=sum(s["type"]=="unresolved" for s in row["steps"]))
    item_ids={i["itemId"] for r in projected for k in ("items","optionalItems") for i in r["rewards"][k]}
    names=rows("Item",["Name"],item_ids)
    for r in projected:
        for k in ("items","optionalItems"):
            assert all(i["name"]==names[i["itemId"]]["Name"] for i in r["rewards"][k])
    excluded={q:sorted(claimed[q]) for q in sorted(named.keys()&claimed.keys())}
    return dict(registered=False,count=len(projected),quests=projected),record,excluded
