"""Six supplements: static two-step endpoint, condition and scene-role audit. No gameplay or loader."""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(WORK/"hw-base/optional-quests"))
import project as tc
from native import SCHEMA
idx = tc.module("source_locator",HERE.parent/"optional-callback-index/verify.py")
FOLDERS = ("arr-post","hw-base","sb-base","shb-base","ew-base","dt-base")
TITLES = ("新生","蒼天","紅蓮","漆黑","曉月","黃金")
ROLES = ("QuestOffer","QuestAccepted","QuestReward","QuestCompleted")
LISTENER = dict(Listener="listener_raw",ActorSpawnSeq="actor_spawn_seq",ActorDespawnSeq="actor_despawn_seq",
    ConditionValue="condition_value",ConditionType="condition_type",ConditionOperator="condition_operator",
    Behavior="behavior",VisibleBool="visible",ConditionBool="condition",ItemBool="item",
    AnnounceBool="announce",BehaviorBool="behavior_flag",AcceptBool="accept",
    QualifiedBool="qualified",CanTargetBool="can_target")
ORDINARY = {"IsTodoChecked","GetTodoArgs","GetGimmickState","IsAcceptEvent","IsAnnounce"}
LABELS = {
    "SOURCE":"腳本或 R10 回呼差異",
    "ENDPOINT":"端點或回報目標不足",
    "TRADE":"交付、查物或裝備",
    "CONTENT":"副本、任務戰或外部過場",
    "GATE":"額外資格、事件或重複限制",
    "SCENE":"場景分工或肯定分支待釐清",
    "REWARD":"其他報酬或解鎖",
    "DIRECT":"可優先比對 67747",
}


def scope():
    all_rows = {}
    counts = []
    for v,folder in enumerate(FOLDERS):
        book = tc.read(WORK/folder/"optional-quests/inventory.json")["new"]
        counts.append(len(book))
        for q,row in book.items():
            assert int(q) not in all_rows
            all_rows[int(q)] = (v,row["steps"])
    assert len(all_rows) == 3828
    selected = {q:v for q,(v,steps) in all_rows.items() if steps==2}
    assert [Counter(selected.values())[v] for v in range(6)] == [245,38,22,81,52,56]
    hw = tc.read(WORK/"hw-base/optional-talk-route/sources.json")
    delegated = sorted(int(q) for q,r in hw.items() if len(r["steps"])==2 and not r["nativeItemMethods"])
    assert len(delegated)==26 and all(selected[q]==1 for q in delegated)
    return counts,delegated,{q:v for q,v in selected.items() if q not in delegated}


def reference(selected):
    binds,contracts,progress = defaultdict(list),defaultdict(dict),{}
    for line,r in idx.records("quest_script_bindings"):
        if r["kind"]=="quest" and r["quest_id"] in selected:
            binds[r["quest_id"]].append((line,r["raw_sha256"],r["logical_path"]))
    hashes = {h for rows in binds.values() for _,h,_ in rows}
    for line,r in idx.records("quest_callback_contracts"):
        h = r["raw_sha256"]
        if h not in hashes:
            continue
        signature = (r["member"],r["function_prototype_path"].replace("/","."),
                     r["parameter_count"],r["instruction_count"],r["instruction_bytes_sha256"])
        contracts[h][signature] = line
    file = idx.R10.parents[1]/"quest_execution/data/quest_progress_execution.jsonl.gz"
    with gzip.open(file,"rt",encoding="utf8") as rows:
        for line,text in enumerate(rows,1):
            r = json.loads(text)
            if r["quest_id"] in selected:
                assert r["quest_id"] not in progress
                progress[r["quest_id"]] = (line,r)
    return binds,contracts,progress


def registered(raw):
    funcs = {f.path:f for f in idx.iter_protos(idx.parse(raw))}
    for parent in funcs.values():
        code = list(map(idx.decode_ins,parent.code))
        for closure,assign in zip(code,code[1:]):
            if closure[0]=="CLOSURE" and assign[0]=="SETTABLE" and assign[3]==closure[1] and assign[2]>=256:
                yield parent.consts[assign[2]-256],funcs[f"{parent.path}.{closure[2]}"]


def receiver_and_actor(ops,pc):
    reg=ops[pc][1]
    return (ops[pc][2]==0 and ops[pc+1:pc+3]==[("MOVE",reg+2,2,0),("MOVE",reg+3,1,0)])


def confirm_offer(f,ops,pc):
    reg=ops[pc][1]
    if not receiver_and_actor(ops,pc) or len(ops)<pc+10:
        return False
    if ops[pc+3:pc+6]!=[("CALL",reg,4,2),("TEST",reg,0,0),("JMP",0,3,0)]:
        return False
    for pos,want in ((pc+6,1),(pc+9,0)):
        if pos+1>=len(ops) or ops[pos][:2]!=("LOADK",reg) or f.consts[ops[pos][2]]!=want:
            return False
        if ops[pos+1]!=("RETURN",reg,2,0):
            return False
    return True


def positive(ops,start,end):
    # Only the direct equivalent of 67747: QuestReward call results tested, false jumps past completion.
    reg = ops[start][1]
    if not receiver_and_actor(ops,start) or end!=start+6 or ops[start+3][:3]!=("CALL",reg,4) or ops[start+3][3]<2:
        return False
    if ops[start+4]!=("TEST",reg,0,0) or ops[start+5][0]!="JMP":
        return False
    return (end+ops[start+5][2]>end+1 and end+1<len(ops)
            and ops[end+1][:3]==("CALL",ops[end][1],2))


def scenes(q,n,bindings,contracts,progress,ls):
    scene = tc.read(ROOT/f"data/story/scenes/{q}.json")
    assert (scene["questId"],scene["name"],scene["nativeId"])==(q,n["Name"],n["Id"])
    path = (idx.RAW.parents[1]/scene["source"]["raw"]).resolve()
    assert path.is_relative_to(idx.RAW)
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    line, = [i for i,h,p in bindings[q] if h==digest and Path(p).stem.lower()==n["Id"].lower()]
    source = dict(sha256=digest,binding=line)
    hints = []
    authoritative = False
    if q in progress:
        pos,r = progress[q]
        source.update(progress=pos,r10Steps=len(r["steps"]))
        official = r.get("official_server_progression_verified")
        authoritative = official is True
        if digest not in r["callback_source_hashes"]:
            hints.append("callback-source")
        left = [(i,*[row[k] for k in LISTENER]) for i,row in ls]
        right = [(b["slot"],*[b[k] for k in LISTENER.values()]) for b in r["raw_listeners"]]
        if left!=right:
            hints.append("listener")
    else:
        hints.append("progress")
    assert not authoritative
    roles = {k:[] for k in ROLES}
    hooks,seen,good,callbacks = set(),set(),[],{}
    offer,accepted = [],[]
    for method,f in registered(raw):
        signature = (method,f.path,f.nparams,len(f.code),sha256(struct.pack(f"<{len(f.code)}I",*f.code)).hexdigest())
        r10 = contracts[digest].get(signature)
        if not r10:
            hints.append("method:"+method)
        callbacks[method] = r10
        if not re.fullmatch(r"OnScene[0-9]+",method):
            hooks.add(method)
        ops = list(map(idx.decode_ins,f.code))
        if method=="OnInitialize" and ops==[("RETURN",0,1,0)]:
            hooks.discard(method)
        calls = [(pc,f.consts[c-256]) for pc,(op,a,b,c) in enumerate(ops) if op=="SELF" and c>=256]
        seen.update(name for _,name in calls)
        for pc,k in calls:
            if k in roles:
                roles[k].append([method,pc,r10])
            if k=="QuestOffer" and confirm_offer(f,ops,pc):
                offer.append(method)
            if k=="QuestAccepted" and ops[pc][2]==0 and ops[pc+1:pc+2]==[("CALL",ops[pc][1],2,1)]:
                accepted.append(method)
        for a,k in calls:
            if k=="QuestReward":
                for b,m in calls:
                    if m=="QuestCompleted" and b>a and positive(ops,a,b):
                        good.append(method)
    missing = {s["handler"] for s in scene["scenes"]}|set(scene["hooks"])
    missing -= callbacks.keys()
    if missing:
        hints.extend("not-registered:"+s for s in sorted(missing))
    source.update(callbacks=len(callbacks),differences=hints)
    exact = all(len(roles[k])==1 and roles[k][0][0]==f"OnScene{v:05d}" for k,v in zip(ROLES,(0,1,2,2)))
    source.update(offerBranch=offer,acceptCalls=accepted)
    return source,roles,good,exact,hooks,seen


def endpoint(key,obj,n,levels,names):
    kind,id_ = obj["kind"],obj["id"]
    p = obj.get("placement") or {}
    lid = p.get("levelId")
    level = levels.get(lid,{})
    valid = bool(kind=="ENpcResident" and lid and level.get("Type")==8 and level.get("Object")==id_
                 and level.get("Territory")==p["territoryId"] and p["territoryId"]
                 and names[id_]["Singular"]==obj["name"] and obj["name"])
    if key=="issuer":
        valid = valid and n["IssuerLocation"]==lid
    marker = p.get("sceneMarker") or {}
    mapped = bool(valid and marker.get("kind")=="eventNpcs" and marker.get("instanceId")==lid
                  and any(x["instanceId"]==lid and x["scene"]==marker["scene"] for x in obj["sceneInstances"]))
    actor = [n[f"QuestParams[{i}].ScriptInstruction"] for i in range(50)
             if n[f"QuestParams[{i}].ScriptArg"]==id_ and n[f"QuestParams[{i}].ScriptInstruction"].startswith("ACTOR")]
    return dict(id=id_,kind=kind,name=obj["name"],level=lid,territory=p.get("territoryId"),
                fieldMatch=valid,marker=mapped,actor=actor)


def classify(q,v,n,raw,levels,names,reference_rows):
    row = tc.check_and_project(q,raw,n)
    assert n["Expansion"]==v and [s["seq"] for s in row["steps"]]==[0,255]
    ls = [(i,{k:n[f"QuestListenerParams[{i}].{k}"] for k in LISTENER})
          for i in range(64) if n[f"QuestListenerParams[{i}].Listener"]]
    source,roles,good,exact,hooks,seen = scenes(q,n,*reference_rows,ls)
    start,end = [endpoint(k,raw[k],n,levels,names) for k in ("issuer","target")]
    arrival = [r for i,r in ls if r["Listener"]==end["id"] and r["ActorSpawnSeq"]==255]
    todo = row["steps"][1]["todos"]
    unique = bool(len(arrival)==1 and len(todo)==1 and todo[0]["levels"]==[end["level"]] and
                  todo[0]["qty"]==1 and todo[0]["index"]==arrival[0]["ActorDespawnSeq"]
                  and not row["unassignedTodos"] and not row["steps"][0]["todos"])
    matched = all(e["fieldMatch"] and e["marker"] and e["actor"] for e in (start,end)) and unique
    item = sorted(name for name in seen|hooks if re.search("Item|NpcTrade|EquipCheck",name))
    contents = {k:r for k,r in raw["content"].items() if k in ("instanceContent","questBattles") and r}
    if "PlayCutScene" in seen or raw["cutscenes"]:
        contents["cutscenes"] = len(raw["cutscenes"])
    condition = {k:n[k] for k in ("ClassJobLevel[1]","ClassJobCategory1","ClassJobRequired","ClassJobUnlock",
        "GrandCompany","GrandCompanyRank","MountRequired","BellStart","BellEnd","ClientBehavior","QuestClassJobSupply",
        "QuestLevelOffset","Festival","FestivalBegin","FestivalEnd","BeastTribe","BeastReputationRank",
        "SatisfactionNpc","SatisfactionLevel","DeliveryQuest","RepeatIntervalType","QuestRepeatFlag","Type",
        "LevelMax","DailyQuestPool","IsHouseRequired","IsRepeatable","HideOfferIcon","Unknown7","Unknown_70",
        "Unknown10","Unknown12","Unknown13") if n[k]}
    if not n["Introduction"]:
        condition["Introduction"]=False
    req = row["requirements"]
    for k in ("questLock","acceptChecks"):
        if req[k]:
            condition[k] = req[k]
    if hooks-ORDINARY:
        condition["otherHooks"] = sorted(hooks-ORDINARY)
    if any(r[k] for r in arrival for k in ("ConditionValue","ConditionType","Behavior","BehaviorBool","ItemBool","QualifiedBool")):
        condition["listener"] = arrival
    if not req["categoryId"] or not req["previousJoin"] in ("all","any"):
        condition["checkClassOrJoin"] = True
    if raw["enemies"]:
        condition["enemies"] = len(raw["enemies"])
    if raw["itemsUsed"]:
        condition["itemsUsed"] = len(raw["itemsUsed"])
    rewards = {k:value for k,value in raw["rewards"].items() if value and k not in ("gil","expFactor","expAmount")}
    for k in ("Tomestone","TomestoneReward","TomestoneCountReward","ReputationReward","QuestRewardOtherDisplay",
              "ItemCatalyst[0]","ItemCatalyst[1]","ItemCountCatalyst[0]","ItemCountCatalyst[1]"):
        if n[k]:
            rewards[k] = n[k]
    if raw["unlockParams"]:
        rewards["unlockParams"] = len(raw["unlockParams"])
    if row["nativeRewardSlots"]:
        rewards["itemSlots"] = len(row["nativeRewardSlots"])
    notes = dict(SOURCE=bool(source["differences"]),ENDPOINT=not matched,TRADE=bool(item),
                 CONTENT=bool(contents),GATE=bool(condition),SCENE=not (exact and good==["OnScene00002"] and
                 source["offerBranch"]==["OnScene00000"] and source["acceptCalls"]==["OnScene00001"]),
                 REWARD=bool(rewards))
    risks = [k for k,b in notes.items() if b]
    return dict(quest=q,version=v,name=n["Name"],symbol=n["Id"],group=risks[0] if risks else "DIRECT",
        risks=risks,canCancel=n["CanCancel"],source=source,issuer=start,target=end,oneTarget=unique,arrival=arrival,todo=todo,
        qualification=dict(level=row["level"],category=req["categoryId"],previous=req["previous"],join=req["previousJoin"]),
        gates=condition,content=contents,itemMethods=item,hooks=sorted(hooks),roles=roles,
        confirmedBranch=good,exactSceneNumbers=exact,gil=n["GilReward"],expFactor=n["ExpFactor"],
        rewardFields=sorted(rewards))


def build():
    counts,delegated,selected = scope()
    schema = tc.read(SCHEMA/"Quest.json")["fields"]
    fields = [f["name"] for f in schema]
    native = tc.rows("Quest",fields,set(selected))
    raw = {q:tc.read(ROOT/f"data/story/quests/quests/{q}.json") for q in selected}
    ends = [r[k] for r in raw.values() for k in ("issuer","target")]
    levels = tc.rows("Level",["Type","Object","Territory"],{r["placement"]["levelId"] for r in ends if r.get("placement")})
    names = tc.rows("ENpcResident",["Singular"],{r["id"] for r in ends if r["kind"]=="ENpcResident"})
    refs = reference(selected)
    results = [classify(q,v,native[q],raw[q],levels,names,refs) for q,v in sorted(selected.items(),key=lambda x:(x[1],x[0]))]
    return counts,delegated,results

def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    counts,delegated,rows = build()
    priorities = [r for r in rows if r["group"]=="DIRECT"]
    assert len(rows)+len(delegated)==494 and len({r["quest"] for r in rows})==len(rows)
    groups = {g:[r["quest"] for r in rows if r["group"]==g] for g in LABELS}
    def stats(subset):
        return dict(records=len(subset),group={g:sum(r["group"]==g for r in subset) for g in LABELS},
            overlaps=dict(sorted(Counter(k for r in subset for k in r["risks"]).items())),
            doubleNpc=sum(all(r[e]["fieldMatch"] for e in ("issuer","target")) for r in subset),
            doubleMarker=sum(all(r[e]["marker"] for e in ("issuer","target")) for r in subset),
            singleReceiver=sum(r["oneTarget"] for r in subset),
            exactScenes=sum(r["exactSceneNumbers"] for r in subset),
            unflaggedExceptLocation=[r["quest"] for r in subset if r["risks"]==["ENDPOINT"]
                and r["oneTarget"] and all(r[x]["fieldMatch"] and r[x]["actor"] for x in ("issuer","target"))],
            positiveBranch=sum(bool(r["confirmedBranch"]) for r in subset),
            exactWithoutSettlement=[r["quest"] for r in subset if r["risks"]==["REWARD"]],
            positiveOffer=sum(bool(r["source"]["offerBranch"]) for r in subset),
            positiveAccept=sum(bool(r["source"]["acceptCalls"]) for r in subset),
            r10RouteStepCounts=dict(Counter(str(r["source"].get("r10Steps","missing")) for r in subset)))
    matrix = []
    for v,title in enumerate(TITLES):
        sub = [r for r in rows if r["version"]==v]
        extra = len(delegated) if v==1 else 0
        matrix.append(dict(title=title,book=counts[v],twoStep=len(sub)+extra,delegated=extra,**stats(sub)))
    result = dict(mode="static",live="OPEN",registered=False,books=matrix,
                  delegatedHW=delegated,summary=stats(rows),groupIds=groups)
    (HERE/"summary.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    (HERE/"records.ndjson").write_bytes("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in rows).encode())
    lookup = {r["quest"]:i for i,r in enumerate(rows,1)}
    lines = ["# 兩站任務優先核對表","",
        f"INFERRED 可先沿用 67747 的分段驗法共 {len(priorities)} 筆，每筆須獨立補宿主選場與回報證據。下表報酬分列金錢及經驗係數。未驗經驗換算及取消途徑。角色欄為 NPC ID、區域、Level。回報為原生場景 2 的 QuestReward 與 QuestCompleted 指令位置。索引欄對應 records.ndjson 行號。","",
        "| 版本 | 任務 | 前置 | 等級／類別 | 接取 | 回報 | 回報 PC | 金錢／經驗係數 | 允許取消 | 索引 |",
        "|---|---|---|---|---|---|---|---|---|---:|"]
    def actor(e):
        return f'{e["name"]} {e["id"]}／{e["territory"]}／{e["level"]}'
    for r in priorities:
        q = r["quest"]
        a = r["qualification"]
        prev = ("、".join(map(str,a["previous"]))+" "+a["join"]) if a["previous"] else "無"
        pc = [r["roles"][role][0][1] for role in ROLES[2:]]
        lines.append(f'| {TITLES[r["version"]]} | {q} {r["name"]} | {prev} | {a["level"]}／{a["category"]} | {actor(r["issuer"])} | {actor(r["target"])} | {pc[0]}、{pc[1]} | {r["gil"]}／{r["expFactor"]} | {"是" if r["canCancel"] else "否"} | {lookup[q]} |')
    (HERE/"candidates.md").write_bytes(("\n".join(lines)+"\n").encode())
    print(result["summary"])


if __name__=="__main__":
    main()
