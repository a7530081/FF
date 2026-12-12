"""Distinguish Quest direction, Level, layout and battle invitation. No event execution."""
import gzip
from hashlib import sha256
from itertools import islice
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/"expansion-handoff/quest-link-markers"))
import collect as m


def lines(rel,first,last):
    with gzip.open(m.R10/rel,"rt",encoding="utf8") as fp:
        rows=list(map(json.loads,islice(fp,first-1,last)))
        assert len(rows)==last-first+1 and all(r["quest_id"]==65855 for r in rows)
        return rows


def match(steps,active,seq,territory,base,instance,enabled=False):
    if not enabled or active!=65855 or territory!=135:
        return None
    for s in steps:
        if (s["seq"],s["object"],s["instance"])==(seq,base,instance):
            return s["role"]
    return None


def audit():
    paths=lines("quests/data/route_steps.jsonl.gz",1829,1833)
    gates=lines("quest_execution/data/objective_gates.jsonl.gz",761,763)
    progress,=lines("quest_execution/data/quest_progress_execution.jsonl.gz",320,320)
    assert progress["official_server_progression_verified"] is False
    assert all(r["client_waypoint_is_not_server_trigger_volume"] is True and r["runtime_verified"] is False for r in paths)
    assert all(r["server_transition_proven"] is False for r in gates)
    assert all(t["native_server_mutation_commands"] is None for t in progress["steps"] if 3<=t["sequence"]<=6)
    assert paths[2]["step"]["InteractionType"]=="WalkTo" and "DataId" not in paths[2]["step"]
    assert [x["step"]["InteractionType"] for x in paths]==["Interact","Interact","WalkTo","Interact","SinglePlayerDuty"]
    by={r["sequence_value"]:(n,r["step"]) for n,r in enumerate(paths,1829) if r["step"].get("DataId")}
    assert set(by)=={3,4,5,6}
    fields=["Name"]+[f"QuestParams[{i}].{f}" for i in range(50) for f in ("ScriptInstruction","ScriptArg")]
    fields += [f"QuestListenerParams[{i}].{f}" for i in range(4,16)
               for f in ("Listener","ActorSpawnSeq","ActorDespawnSeq","ConditionType","ConditionValue")]
    fields += [f"TodoParams[{i}].ToDoLocation[0]" for i in range(3,7)]
    tc=m.rows("Quest",fields,{65855})[65855]
    args={tc[f"QuestParams[{i}].ScriptInstruction"]:tc[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    assert args["QUESTBATTLE0"]==28
    doc=m.read(ROOT/"data/story/scenes/65855.json")
    assert doc["name"]==progress["name_tc"]==tc["Name"]
    rawroot=ROOT.parent/"nj4h96"
    src=(rawroot/doc["source"]["raw"]).resolve()
    assert (rawroot/"raw/luac").resolve() in src.parents
    digest=sha256(src.read_bytes()).hexdigest()
    assert digest in progress["callback_source_hashes"]
    q,=[q for q in m.read(ROOT/"data/original-client/quests/definitions-e25d.json")["quests"] if q["questId"]==65855]
    stages={s["seq"]:s for s in q["steps"]}
    zone=m.tc("TerritoryType",{135},{"Column1"})[135]["Column1"]
    path="bg/"+zone.rsplit("/",1)[0]+"/planevent.lgb"
    raw,_=m.assets.read(path)
    group,=m.lgb(raw,objects=True)["groups"]
    ids={args[f"EOBJECT{i}"] for i in range(5)}
    names=m.rows("EObjName",["Singular"],ids)
    npc=m.read(ROOT/"data/original-client/npcs/135.json")
    found=[]
    for layer in group["layers"]:
        for ob in layer.get("objects",[]):
            if ob["type"]!=45:
                continue
            base=m.u32(raw,ob["at"]+48)
            if base not in ids:
                continue
            p,=[e for e in npc["eobjs"] if e["eobjBaseId"]==base and e["instanceId"]==ob["id"]]
            xyz=struct.unpack_from("<3f",raw,ob["at"]+12)
            assert math.dist(xyz,p["position"])<0.002
            found.append((base,ob["id"],layer["id"],xyz,ob["at"]))
    assert len(found)==len(ids)==5
    enemies=[args[f"ENEMY{i}"] for i in range(3)]
    locs=[tc[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(3,7)]
    level=m.rows("Level",["Object","Type","Territory"],set(enemies+locs+[p[1] for p in found]))
    assert all(level[n]==dict(Object=0,Type=51,Territory=135) for n in locs)
    def callback(hook,seq,actor,value):
        return [t["i"] for t in doc["hooks"][hook]["steps"] if f"== SEQ_{seq} " in (t.get("condition") or "")
                and t["condition"].endswith(" "+actor) and t["args"]==[value]]
    steps=[]
    for i in range(5):
        seq=min(i+3,6)
        key=f"EOBJECT{i}"
        base=args[key]
        index=[4,7,10,13,14][i]
        assert tc[f"QuestListenerParams[{index}].Listener"]==base
        assert tc[f"QuestListenerParams[{index}].ActorSpawnSeq"]==seq
        accept=callback("IsAcceptEvent",seq,key,True)
        assert len(accept)==1
        _,instance,layer,xyz,offset=next(x for x in found if x[0]==base)
        assert layer==81634
        row=level.get(instance)
        if i<4:
            assert row==dict(Object=base,Type=45,Territory=135)
        else:
            assert row is None
        n,way=by[seq]
        assert way["TerritoryId"]==135
        point=tuple(way["Position"][a] for a in "XYZ")
        delta=math.dist(point,xyz)
        if i<4:
            assert base==way["DataId"] and delta<0.15
        else:
            assert base!=way["DataId"] and delta>0.15
        action,=[x for x in stages[seq]["interactions"] if x["actorId"]==base]
        assert action["confidence"]=="order-dp"
        role=["investigate"]*3+["cart","battle-prompt-candidate"]
        info=dict(seq=seq,object=base,name=names[base]["Singular"],instance=instance,layer=layer,offset=offset,
             role=role[i],hasLevel=row is not None,listener=index,accept=accept,location=locs[seq-3],
             routeLine=n,routeDistance=round(delta,4),routeActorMatches=base==way["DataId"],
             projectedScenes=[x["scene"] for x in action["playPlan"]],allowAdvance=False)
        if i<3:
            assert callback("IsAnnounce",seq,key,True)
            assert gates[i]["sequence"]==seq and gates[i]["actor_id"]==base
            assert gates[i]["kind"]=="conversation_complete"
            assert action["completesStep"] is False
            enemy=enemies[i]
            pre=f"QuestListenerParams[{index+1}]."
            assert [tc[pre+f] for f in ("Listener","ActorSpawnSeq","ActorDespawnSeq","ConditionType","ConditionValue")]==[9,seq,255,3,enemy]
            rr,=[x for x in progress["raw_listeners"] if x["listener_raw"]==9 and x["actor_spawn_seq"]==seq]
            assert rr["condition_type"]==3 and rr["condition_value"]==enemy
            assert level[enemy]["Type"]==9 and level[enemy]["Territory"]==135 and level[enemy]["Object"]!=9
            assert callback("IsAcceptEvent",seq,f"ENEMY{i}",True) and callback("IsAnnounce",seq,f"ENEMY{i}",False)
            info.update(gateLine=761+i,conditionLevel=enemy,levelObject=level[enemy]["Object"],listenerValue=9,
                        legacyLevel=stages[seq]["kills"][0]["eventEnemy"]["levelRow"])
        elif i==4:
            assert action["startsQuestBattle"]["questBattleId"]==28 and info["projectedScenes"]==[17,19]
            prompts=[s["scene"] for s in doc["scenes"] if any(t["method"]=="YesNoQuestBattle" and
                         t["args"]==[{"define":"QUESTBATTLE0"}] for t in s["steps"])]
            assert prompts==[19]
            info.update(prompt=19,questBattle=28)
        steps.append(info)
    cart,extra=[next(p for p in found if p[0]==args[f"EOBJECT{i}"])[3] for i in (3,4)]
    tests=0
    for step in steps:
        a=(65855,step["seq"],135,step["object"],step["instance"])
        assert match(steps,*a) is None and match(steps,*a,True)==step["role"]
        tests+=2
        for i in range(5):
            bad=list(a)
            bad[i]=0
            assert match(steps,*bad,True) is None
            tests+=1
        for alt in steps:
            if alt==step:continue
            assert match(steps,*a[:4],alt["instance"],True) is None
            tests+=1
    return dict(base="8856b7e",quest=65855,live=False,registered=False,progressVerified=False,tests=tests,
        rawQuestSha256=digest,path=path,layoutSha256=sha256(raw).hexdigest(),pairDistance=round(math.dist(cart,extra),4),
        steps=steps)


if __name__=="__main__":
    result=audit()
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result["tests"],result["pairDistance"],[s["routeDistance"] for s in result["steps"]])
