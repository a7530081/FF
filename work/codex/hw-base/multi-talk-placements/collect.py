"""Bounded reads of 10 TC LVBs, 10 LGBs and the previously audited 36 actor IDs."""
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
PREVIOUS=CODEX/"expansion-handoff/multi-talk-evidence/verified.json"
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quests/data/route_steps.jsonl.gz"
sys.path[:0]=[str(CODEX/p) for p in ("systems/solo-round2","sb-base/tools","arr-base/quest-battle-coverage")]
sys.path[:0]=[str(ROOT/p) for p in ("tools/territory","tools/scene_bridge","tools/story")]
from routes import scan
from native import rows
from audit import native as tc,params
import _spawn_native as archives
from lgb_probe import parse, u32, cstr

read=lambda path:json.loads(path.read_bytes())
digest=lambda data:hashlib.sha256(data).hexdigest()


def landmarks(zone,background,wanted,hashes):
    def load(key):
        data,_=archives.read(key)
        hashes[key]=digest(data)
        return data

    path="bg/"+background
    lvb=load(path+".lvb")
    assert lvb[:4]==b"LVB1" and lvb[12:16]==b"SCN1"
    header=20+u32(lvb,32)
    first=header+u32(lvb,header)
    sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,header+4))}
    table=20+u32(lvb,40)
    files=[cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
    stem="planner" if zone==133 else "planevent"
    key=path.rsplit("/",1)[0]+"/"+stem+".lgb"
    assert key in files
    data=load(key)
    group,=parse(data,objects=True)["groups"]
    matches={}
    for layer in group["layers"]:
        for obj in layer.get("objects",[]):
            at=obj["at"]
            if obj["type"]!=8 or u32(data,at+48) not in wanted:continue
            base=layer["at"]
            ref=base+u32(data,base+20)
            mode,offset,count=struct.unpack_from("<3I",data,ref)
            assert mode==1 and offset==12 and count==1
            layer_set=u32(data,ref+offset)
            assert sets[layer_set]==zone
            npc=u32(data,at+48)
            assert npc not in matches and (u32(data,at),u32(data,at+4))==(8,obj["id"])
            matches[npc]={"path":key,"offset":at,"layer":layer["name"],"layerId":layer["id"],
                          "include":layer_set,"instance":obj["id"],"filterOffset":ref,
                          "position":list(struct.unpack_from("<3f",data,at+12))}
    assert set(matches)==wanted
    # Only check conversion-cache object identity and XYZ. LGB is the authority for Include keys.
    scene=ROOT/"state/conversion-cache/territories"/background.rsplit("/",1)[-1]/"scene"
    summary=scene/"markers.json"
    def markers(source,kind):
        if not source.exists():return {}
        rows=read(source)["markers"]
        if kind=="summary":rows=rows["eventNpcs"]
        return {m["id"]:m for m in rows if m.get("type")=="EventNPC"}
    aggregated=markers(summary,"summary")
    supplement=scene/"layers"/(stem+".json")
    extra=markers(supplement,"layer") if zone==133 else {}
    for npc,r in matches.items():
        token=f"{key}/{r['layerId']}/{r['instance']}"
        if token in aggregated:
            marker,source=aggregated[token],summary
        elif token in extra:
            marker,source=extra[token],supplement
        else:
            r["converted"]=None
            continue
        assert marker["nativeData"]["ParentData"]["ParentData"]["BaseId"]==npc
        assert math.dist(marker["position"],r["position"])<.001
        r["converted"]=source.relative_to(ROOT).as_posix()
    return matches


def waypoints(tasks,npcs):
    result={}
    with gzip.open(R10,"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            r=json.loads(s)
            q=r["quest_id"]
            if q not in tasks or r["sequence_value"]!=tasks[q]["seq"]:continue
            step=r["step"]
            npc=step.get("DataId")
            if npc not in npcs:continue
            assert step["InteractionType"]=="Interact" and r["runtime_verified"] is False
            assert r["client_waypoint_is_not_server_trigger_volume"] is True and (q,npc) not in result
            result[q,npc]=(line,step["TerritoryId"],[step["Position"][a] for a in "XYZ"])
    return result


def build():
    tasks={int(k):v for k,v in read(PREVIOUS)["results"].items()}
    people=[p for v in tasks.values() for p in v["people"]]
    npcs={p["npc"] for p in people}
    markers={p["level"] for p in people}
    assert len(tasks)==12 and len(npcs)==len(people)==36
    by_actor=defaultdict(list)
    levels={}
    # Scan only the seven fields required for a single global uniqueness check.
    for key,(zone,kind,base,x,y,z,radius) in scan("Level",[9,5,6,0,1,2,4]):
        if base not in npcs and key not in markers:continue
        levels[key]={"zone":zone,"type":kind,"base":base,"position":[x,y,z],"radius":radius}
        if kind==8 and base in npcs:by_actor[base].append(key)
    assert set(by_actor)==npcs and all(len(v)==1 for v in by_actor.values())
    by_zone=defaultdict(set)
    for actor,(level,) in by_actor.items():
        by_zone[levels[level]["zone"]].add(actor)
    zones=tc("TerritoryType",set(by_zone),{"Column1"})
    hashes={}
    layout={}
    for zone in sorted(by_zone):
        layout.update(landmarks(zone,zones[zone]["Column1"],by_zone[zone],hashes))
    labels={k:v[0] for k,v in scan("ENpcResident",[0]) if k in npcs}
    events=rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],npcs)
    refs=waypoints(tasks,npcs)
    assert len(refs)==36
    raw=tc("Quest",set(tasks))
    targets=[]
    for quest,t in tasks.items():
        q=raw[quest]
        seq=t["seq"]
        assert q["Name"]==t["name"]
        doc=read(ROOT/f"data/story/scenes/{quest}.json")
        assert digest((ROOT.parent/"nj4h96"/doc["source"]["raw"]).read_bytes())==t["digest"]
        constants=params(q,"QuestParams",50,"ScriptArg")
        for p in t["people"]:
            npc=p["npc"]
            index=p["todo"]
            marker=p["level"]
            listener,=p["listener"]
            prefix=f"QuestListenerParams[{listener}]."
            assert (q[prefix+"Listener"],q[prefix+"ActorSpawnSeq"],q[prefix+"ActorDespawnSeq"])==(npc,seq,index)
            assert constants[p["actor"]]==npc
            prefix=f"TodoParams[{index}]."
            assert (q[prefix+"ToDoLocation[0]"],q[prefix+"ToDoCompleteSeq"],q[prefix+"ToDoQty"])==(marker,seq,1)
            slot,=[k for k,v in events[npc].items() if v==quest]
            orig=levels[marker]
            loc=layout[npc]
            level,=by_actor[npc]
            player=levels[level]
            assert loc["instance"]==level and player["base"]==npc
            zone=player["zone"]
            assert p["layout"]["Territory"]==orig["zone"]==zone
            assert math.dist(loc["position"],player["position"])<.001
            area=None
            if orig["type"]==51:
                assert quest==67248 and orig["base"]==0 and marker!=level
                distances={o["npc"]:math.dist(levels[by_actor[o["npc"]][0]]["position"],orig["position"])
                           for o in t["people"]}
                area={"center":orig["position"],"radius":orig["radius"],"distance":distances[npc],
                      "withinRadius":sorted(k for k,d in distances.items() if d<=orig["radius"])}
                assert npc in area["withinRadius"]
            else:
                assert orig["type"]==8 and marker==level
            line,territory,point=refs[quest,npc]
            assert territory==zone
            targets.append(dict(quest=quest,name=q["Name"],sequence=seq,territory=zone,npc=npc,
                actor=p["actor"],npcName=labels[npc],marker=marker,markerType=orig["type"],instance=level,
                counter=p["counter"],todo=index,listener=listener,eventSlot=slot,effect=p["effect"],
                sceneCandidates=p["sceneCandidates"],levelPosition=player["position"],area=area,lgb=loc,
                r10Line=line,r10Distance=math.dist(point,player["position"])))
    focus=sorted((r for r in targets if r["quest"]==67248),key=lambda r:r["todo"])
    assert [r["instance"] for r in focus]==[5918719,5918720,5918721,5918722]
    assert [len(r["area"]["withinRadius"]) for r in focus]==[3,1,4,1]
    assert all(r["lgb"]["include"]==108858 and r["lgb"]["layerId"]==116948 for r in focus)
    return dict(registered=False,live=False,prior=digest(PREVIOUS.read_bytes()),sha256=hashes,targets=targets)
