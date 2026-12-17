"""Audit the selected expansion entrances without opening a game, service or character.

All paths relative to this checkout. Only --write can write the sibling report.
--backup-metadata only stats the same missing filenames in the original archive.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from copy import deepcopy
from importlib import util
import json
import os
from types import SimpleNamespace
from math import dist, isfinite
from pathlib import Path
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data"
CLIENT = DATA / "original-client"
TERR = DATA / "territories"
FRONT = ROOT / "work/original-client-run"
CACHE = Path("state/conversion-cache/territories")
FILES = ("collision/collision.rcol", "scene/markers.json")
REPORT = HERE / "evidence.json"
# Pin the candidate identities independently of the rotating "not yet served" list.
SINGLE = {635: [67984, 67985], 612: [67988, 68063, 68067], 620: [67992, 68075, 68077, 68081],
          614: [68057], 622: [68053], 628: [68007], 817: [68877], 959: [69937],
          1185: [70446], 1188: [70416], 1190: [70454]}
DOUBLE = {67990: [612, 635], 67998: [612, 635], 68054: [614, 622], 69158: [815, 819],
          69298: [621, 844], 70287: [962, 963], 70413: [1185, 1187]}
CODES = {635:"g3t1", 612:"g3f1", 620:"g3f2", 614:"e3f2", 622:"e3f3", 628:"e3t1",
         817:"n4f5", 959:"u5f1", 1185:"y6t1", 1188:"y6f2", 1190:"x6f1", 621:"g3f3",
         815:"n4f3", 819:"n4t1", 844:"n4e1", 962:"k5t1", 963:"m5t1", 1187:"y6f1"}
SAMPLE = (67125,67127,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062,67122,67129,67121,67128)
# Explicitly import only the repository's static checker and its two shape readers.
spec = util.spec_from_file_location("expansion_gap", HERE.parent / "expansion-gaps/scan.py")
gap = util.module_from_spec(spec)
proof_spec = util.spec_from_file_location("expansion_scene_proof", FRONT / "expansion_scene_proof.py")
proof_module = util.module_from_spec(proof_spec)
proof_spec.loader.exec_module(proof_module)
with patch.dict(sys.modules, expansion_scene_proof=proof_module):
    spec.loader.exec_module(gap)
read = gap.doc


def require(ok, label):
    if not ok:
        raise ValueError(label)


def unique(entries):
    first, = entries
    return first


def matching(a, b):
    return (isinstance(a, list) and isinstance(b, list) and len(a)==len(b)==3 and
            all(type(v) in (float, int) and isfinite(v) for v in a+b) and dist(a,b) <= .002)


def stat_pair(root, bg):
    require(bg in {*CODES.values(), "d2f1", "r2f1"}, "unexpected folder")
    def nonempty(path):
        # Never open a backup file or inspect any other parent such as original-client.
        return not path.is_symlink() and path.is_file() and path.stat().st_size > 0
    return [nonempty(root / CACHE / bg / rel) for rel in FILES]


def control():
    # This checks a known pair of real scene markers only. Ground is tested by the C# host.
    control_files = {}
    for z,bg in ((397,"r2f1"),(398,"d2f1")):
        require(all(stat_pair(ROOT,bg)), f"reference pair {z}")
        path = ROOT / CACHE / bg / FILES[1]
        require(path.resolve(strict=True)==path and path.stat().st_size < 4_000_000,f"control path {z}")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        require(z in data["territoryTypes"] and data["bg"].endswith("/"+bg), f"marker identity {z}")
        control_files[z] = data["markers"]
    main = read(TERR / "served-index.json")["territories"]
    expected = read(CLIENT / "e27-xter-hw/served-expected.json")["territories"]["d2f1"]
    require(main["r2f1"]["served"]=="field" and main["d2f1"]["served"] is None and
            expected["served"]=="field" and expected["markers"] and expected["collision"] and
            all(main["d2f1"][key]==expected[key] for key in ("territoryId","intendedUse","bgPath","city")),
            "398 index reference")
    result=[]
    for z,t,e,p,back in [(397,398,5851147,5851120,5851114),(398,397,5851122,5851114,5851120)]:
        line = unique(a for a in control_files[z]["exits"] if a["InstanceId"]==e)
        dest = line["destination"]
        point = unique(a for a in control_files[t]["popRanges"] if a["InstanceId"]==p)
        require(line["trigger"]["enabled"] and dest["paired"] and
                (dest["territoryType"],dest["destInstanceId"],dest["returnInstanceId"])==(t,p,back) and
                matching(point["position"],dest["popRange"]["position"]), f"reference link {e}")
        result.append([z,e,t,p,back])
    return result


def entry(source, row):
    dest = row["destTerritory"]
    key = (row["territory"],row["exitInstanceId"])
    require(type(key[0]) is int and type(key[1]) is int and min(key)>0 and
            row["exitType"]==1 and dest>0 and key[0]!=dest and row["paired"] is True and
            row["destInstanceId"]>0 and row["returnInstanceId"]>0 and
            matching(row["position"],row["position"]) and matching(row["destPosition"],row["destPosition"]),
            f"invalid exit {key}")
    if key[0] in CODES:
        require(row["bg"]==CODES[key[0]],f"exit location {key}")
    if key in source:
        old=source[key]
        require(all(old[f]==row[f] for f in ("bg","destTerritory","destInstanceId","returnInstanceId")) and
                matching(old["position"],row["position"]) and matching(old["destPosition"],row["destPosition"]),
                f"conflicting metadata {key}")
    else:
        source[key] = row


def reverse(a,b):
    return (a["territory"]==b["destTerritory"] and a["destTerritory"]==b["territory"] and
            a["destInstanceId"]==b["returnInstanceId"] and a["returnInstanceId"]==b["destInstanceId"])


def lines():
    source={}
    copies=defaultdict(list)
    for suffix in ("","-sb","-shb","-ew","-dt"):
        name=f"zone-lines{suffix}.json"
        for row in read(CLIENT / "travel" / name)["zoneLines"]:
            if row["exitType"]!=1 or not {row["territory"],row["destTerritory"]}.intersection(CODES):
                continue
            entry(source,row)
            copies[row["territory"],row["exitInstanceId"]].append(name)
    result={}
    for key,row in sorted(source.items()):
        z,e=key
        to=row["destTerritory"]
        back=[other for other in source.values() if other["territory"]==to and other["destTerritory"]==z]
        exact=[k["exitInstanceId"] for k in back if reverse(row,k)]
        require(len(exact)<=1,f"ambiguous return {e}")
        result[key]=dict(origin=z,exit=e,destination=to,pop=row["destInstanceId"],
                         returnPop=row["returnInstanceId"],reverseExits=[k["exitInstanceId"] for k in back],
                         symmetricExit=exact[0] if exact else None,indices=copies[key])
    return result

def zone(z, bg, main, served, records, legs):
    table=read(CLIENT / "npcs" / f"{z}.json")
    require(table["territory"]==z and table["bg"]==bg and table["npcs"],f"NPC table {z}")
    use=records[z][0]["type"]
    require(all(rec["bg"]==bg and rec["type"]==use for rec in records[z]),f"conflicting map identity {z}")
    # The small subset of markers under data/territories is not a baked map.
    lite=TERR / "dt-markers" / f"{bg}.json"
    if lite.is_file():
        doc=read(lite)
        require(doc["bg"].endswith("/"+bg) and z in doc["territoryTypes"] and
                set(doc["subset"])=={"exits","popRanges","aetherytes"},f"marker subset {bg}")
        for e in doc["markers"]["exits"]:
            dest=e["destination"]
            if dest["exitType"]!=1:
                continue
            leg=legs[z,e["InstanceId"]]
            require((dest["territoryType"],dest["destInstanceId"],dest["returnInstanceId"])==
                    (leg["destination"],leg["pop"],leg["returnPop"]),f"marker subset exit {bg}")
    collision,markers=stat_pair(ROOT,bg)
    outgoing=[x for x in legs.values() if x["origin"]==z]
    incoming=[x for x in legs.values() if x["destination"]==z]
    trusted=[e["exit"] for e in outgoing if e["destination"] in served and e["symmetricExit"]]
    reasons=[]
    if bg not in main:
        reasons.append("main-row-absent")
    if z not in served:
        reasons.append("unserved")
    if not any(row["markers"] and row["collision"] for row in records[z]):
        reasons.append("no-index-pair")
    if not collision:
        reasons.append("missing-collision")
    if not markers:
        reasons.append("missing-markers")
    if not trusted:
        reasons.append("no-exact-return-to-served")
    if use!="field":
        reasons.append("not-field")
    return dict(territory=z,bg=bg,kind=use,sources=[r["source"] for r in records[z]],
                collision=collision,markers=markers,liteSubset=lite.is_file(),npcRows=len(table["npcs"]),
                one=SINGLE.get(z,[]),two=[q for q,t in DOUBLE.items() if z in t],
                arrivals=sorted({e["origin"] for e in incoming}),departures=sorted({e["destination"] for e in outgoing}),
                indexedNeighbors=sorted(({e["origin"] for e in incoming}|{e["destination"] for e in outgoing}) & served),
                exactReturnToServed=trusted,blockersFor398Procedure=reasons)


def clip_review(plan, lane, approved=()):
    q=plan["questId"]
    original=read(DATA / f"story/scenes/{q}.json")
    dispatch=read(CLIENT / f"quests/e28-xdef-{lane}/scenes/{q}.json")
    require(original["questId"]==dispatch["questId"]==q,f"scene id {q}")
    unused={s["scene"] for s in dispatch["unusedScenes"]}
    selected=[n for r in plan["steps"] for n in r["scenes"]]
    declared=[n for r in plan["steps"] for n in r["cutscenes"]]
    seen=set()
    omitted=[]
    for scene in original["scenes"]:
        n=scene["scene"]
        calls=[step for step in scene["steps"] if step.get("kind")=="cutscene" or step.get("method")=="PlayCutScene"]
        if not calls:
            continue
        clips=[i for call in calls for i in call.get("cutsceneIds",[])]
        require(clips and all(type(i) is int and i>0 for i in clips), f"cutscene metadata {q}/{n}")
        if n not in selected:
            omitted.append(dict(scene=n,clips=clips,dispatch="unused" if n in unused else "outside-plan"))
        else:
            require(n in declared and (n not in unused or n in approved), f"unmarked cutscene {q}/{n}")
            seen.add(n)
    require(set(declared)==seen, f"unverified planned clip {q}")
    return omitted


def quest(q,missing,row):
    require(row["route"]=="shape-checked" and sorted(row["missing"])==sorted(missing),f"scope drift {q}")
    plan=gap.planner.candidate(q,row["lane"])
    x,dispatch=gap.front._load(plan)
    require(plan["questId"]==x["questId"]==dispatch["questId"]==q and plan["previous"]==row["previous"],
            f"plan identity {q}")
    steps=[]
    for r in plan["steps"]:
        z=r["territory"]
        npc=gap.actors(z)[r["instance"]]
        require(npc and gap.front._linked(npc,plan,r), f"NPC handler {q}")
        target=dict(territoryId=z,levelRow=r["instance"],enpcBaseId=r["npc"],position=r["position"])
        role="report" if r["op"]=="complete" else r["op"]
        issue=gap.npc_issue(q,plan["level"],role,target,z in CODES)
        require(not issue, f"NPC evidence {q}/{issue}")
        steps.append(dict(seq=r["seq"],op=r["op"],territory=z,npc=r["npc"],instance=r["instance"],
                          scenes=r["scenes"],policy=npc["spawn"]["policy"]))
    return dict(id=q,lane=row["lane"],level=plan["level"],previous=row["previous"],missing=missing,
                choices=plan["optionalItems"],sites=steps,unplannedCuts=clip_review(plan,row["lane"]))


def edge_probes():
    # Explicitly prevent a nearby area row or a numeric scene predecessor from serving as completion.
    directory=CLIENT / "quests/e28-xdef-sb-1"
    x=read(directory / "67983.json")
    stage=unique(s for s in x["steps"] if s["seq"]==4)
    marker=unique(stage["areaRows"])
    target=unique(a for a in stage["interactions"] if a["actorId"]==5020000)
    require(not x["definition"]["complete"] and stage["type"]=="unknown" and not target["completesStep"] and
            target["scenes"]==[21] and marker["territoryId"]==635 and marker["levelRow"]==6843357,
            "67983 arrival needs review")
    proof={}
    for q,n,c in [(67983,21,1382),(67984,9,1383),(67986,4,1384)]:
        a=unique(s for s in read(DATA / f"story/scenes/{q}.json")["scenes"] if s["scene"]==n)
        require([p.get("cutsceneIds") for p in a["steps"] if p.get("kind")=="cutscene"]==[[c]],
                f"unverified scene {q}/{n}")
        proof[str(q)]=[n,c]
    return dict(arrivalArea=marker["levelRow"],arrivalListener=target["actorId"],
                arrivalProvesCompletion=False,sceneToClip=proof)


def alternate_travel():
    # Candidate landings without a source are not legitimate entry points to a journey.
    inbound=read(CLIENT / "travel/inbound-sb.json")
    travel=read(TERR / "travel-index-sb.json")
    rows=[]
    for z in (635,612,620):
        routes=[r for r in inbound["warps"] if r["destTerritory"]==z]
        crystals=[r for r in travel["aetherytes"] if r["territoryId"]==z]
        rows.append(dict(territory=z,
            inboundWarps=sorted(r["warpRow"] for r in routes),
            knownSources=sorted(r["warpRow"] for r in routes if r["sourceOfRowKnown"]),
            travelRegistered=sorted(r["warpRow"] for r in routes if r["inTravelIndexWarps"]),
            crystals=sorted(r["aetheryteId"] for r in crystals)))
    return rows



def projection(selected, proof=None, read_trace=None):
    switches = ("SCENES_NEW", "E27_EXPANSION_NPCS", "E27_HW_398", "QUEST_VARS", "QUEST_EMOTE",
                "QUEST_ITEM_RECEIPTS", "QUEST_ALLOW_HANDOVER", "HW_SUPPLY_397", "HW_PATROL_401",
                "QUEST_EOBJ", "QUEST_EOBJ_SPAWN", "QUEST_EVENT_ENEMIES")
    env = {"OF_"+k:"1" for k in switches}
    env["OF_EXPANSION_QUEST_TRIAL"]=",".join(map(str,selected))
    if proof is not None:
        env["OF_EXPANSION_SCENE_PROOF"]=proof
    registry={}
    plans=SimpleNamespace(scenes_new=True,get=registry.get,quests=registry)
    front=gap.front
    read_source=front._read
    def traced(path):
        if read_trace is not None and Path(path).name=="clips.json":
            read_trace.append(Path(path))
        return read_source(path)
    with patch.dict(os.environ,env,clear=True), patch.object(front,"_read",traced):
        enabled=front.ids()
        active=front.apply(plans,lambda _:None)
    require(tuple(active)==enabled and set(registry)==set(active), f"active scenes do not match selection {selected}")
    if not active:
        require(not hasattr(plans,"expansion_quests"),"unexpected live plans")
        return {},{}
    return plans.expansion_quests.routes,plans.expansion_quests.docs

# The three additions are candidate interactions only. An entry in unusedScenes
# cannot activate itself or be generalized to all other unmapped scenes.
CLIP_IDS=(69546,69550)
CHAINS={(69546,1):([3,4],4,2430), (69546,255):([8,9],9,2431), (69550,1):([4,5],5,2436)}
ADDED={69546:[4,8],69550:[5]}
CLIPS=HERE.parent/"scene-review-5x/clips.json"


def counts(routes):
    return dict(quests=len(routes),scenes=sum(len(s["scenes"]) for plan in routes.values() for s in plan["steps"]))


def scene_additions(q, before, after, document):
    require({k:v for k,v in before.items() if k!="steps"}=={k:v for k,v in after.items() if k!="steps"},
            f"quest contract changed {q}")
    require([r["seq"] for r in before["steps"]]==[r["seq"] for r in after["steps"]]==[0,1,255],
            f"quest stages changed {q}")
    additions=[]
    ordered=[]
    for old,new in zip(before["steps"],after["steps"]):
        seq=new["seq"]
        if (q,seq) not in CHAINS:
            require(new==old,f"unreviewed interaction changed {q}/{seq}")
            continue
        scenes,clip_scene,clip_id=CHAINS[q,seq]
        require(new["scenes"]==scenes and new["cutscenes"]==[clip_scene] and new["clipIds"]==[clip_id],
                f"proof chain {q}/{seq}")
        require(all(new[k]==old[k] for k in ("npc","instance","territory","position","op")),
                f"target changed {q}/{seq}")
        event=unique(it for it in document["interactions"] if it["sequence"]==seq)
        first,last=event["scenes"]
        require(event["actor"]["id"]==new["npc"] and event["completesStep"] and
                [first["scene"],last["scene"]]==scenes and first["role"]=="talk" and not first["isCutscene"] and
                last["role"]==("reward" if seq==255 else "cutscene") and last["isCutscene"] and
                [v["id"] for v in last["cutscenes"]]==[clip_id] and
                new["playPlan"]==event["playPlan"]==[dict(scene=scenes[0],playAfter=None,when=None),
                                                     dict(scene=scenes[1],playAfter=scenes[0],when=None)],
                f"play order {q}/{seq}")
        added=[s for s in scenes if s not in old["scenes"]]
        additions.extend(added)
        ordered.append(dict(quest=q,seq=seq,baseline=old["scenes"],candidate=scenes,additional=added,
                            clipScene=clip_scene,clipId=clip_id))
    raw=read(CLIENT / f"quests/{before['lane']}/scenes/{q}.json")
    unused={r["scene"] for r in raw["unusedScenes"]}
    require(additions==ADDED[q] and set(additions).issubset(unused), f"unapproved added scene {q}")
    return ordered


def scene_proof(trials):
    base={q:trials[q] for q in SAMPLE}
    unaffected={q:v for q,v in base.items() if q not in CLIP_IDS}
    off_trace,on_trace=[],[]
    off,_=projection(SAMPLE,None,off_trace)
    on,docs=projection(SAMPLE,"1",on_trace)
    require(off==unaffected and not off_trace and counts(off)==dict(quests=14,scenes=61),
            "missing switch must drop only two routes")
    require(counts(base)==dict(quests=16,scenes=69) and counts(on)==dict(quests=16,scenes=72) and
            set(on)==set(base) and all(on[q]==r for q,r in unaffected.items()) and on_trace==[CLIPS],
            "unexpected scene scope")
    require(gap.front._manifest()==trials,"base manifest changed")
    actions=[]
    for q in CLIP_IDS:
        actions.extend(scene_additions(q,base[q],on[q],docs[q]))
    for q,active in on.items():
        lane=active["lane"].removeprefix("e28-xdef-")
        require(not clip_review(active,lane,ADDED.get(q,())),f"uncovered projected clip {q}")
    return dict(baseline=counts(base),withoutProof=counts(off),withProof=counts(on),
                switch=gap.front.proof.SWITCH,clipsSha256=gap.front.proof.DIGEST,
                changedSteps=actions,observedPlayback=False,unverifiedServerDispatch=True)


def test_projection():
    # Only mutate copies and the current process's scoped test environment.
    tests=0
    def check(condition, message):
        nonlocal tests
        require(condition,message)
        tests+=1
    for value in (None,"","0","true","01","1 "):
        trace=[]
        result,_=projection((69546,69549,69550),value,trace)
        check(list(result)==[69549] and trace==[],f"unexpected proof switch {value}")
    for ask in ((69546,),(69550,),(69549,),CLIP_IDS,(),(69546,69546)):
        trace=[]
        actual,_=projection(ask,"1",trace)
        expected=ask if len(set(ask))==len(ask) else ()
        check(tuple(actual)==expected and trace==([CLIPS] if set(expected)&set(CLIP_IDS) else []),
              f"unrequested proof {ask}")
    active,docs=projection(CLIP_IDS,"1")
    proof=gap.front.proof
    manifest=gap.front._manifest()
    for (q,seq),(scenes,_,_) in CHAINS.items():
        row=unique(r for r in active[q]["steps"] if r["seq"]==seq)
        event=unique(it for it in docs[q]["interactions"] if it["sequence"]==seq)
        run=SimpleNamespace(outcome={},plan=deepcopy(row["playPlan"]),by_scene={s["scene"]:deepcopy(s) for s in event["scenes"]})
        check(all(proof.valid_scene(q,row,run,n) for n in scenes) and not run.outcome,"a schedule alone cannot issue proof")
        run.outcome["cutsceneDone"]=[scenes[-1]]
        check(not proof.valid_scene(q,row,run,scenes[0]),"pre-filled proof")
        run.outcome={}
        run.by_scene[scenes[-1]]["cutscenes"][0]["id"]+=1
        check(not proof.valid_scene(q,row,run,scenes[-1]),"wrong clip")
        for bad in (scenes[:1],scenes[::-1],scenes+[42]):
            changed=deepcopy(active[q])
            unique(r for r in changed["steps"] if r["seq"]==seq)["scenes"]=bad
            try:
                scene_additions(q,manifest[q],changed,docs[q])
            except ValueError:
                tests+=1
            else:
                raise ValueError("incomplete or out-of-scope scenes accepted")
    for q in CLIP_IDS:
        def bad_digest(path):
            raw=gap.front._read(path)
            return raw+b" " if path==CLIPS else raw
        try:
            proof.prepare({q:manifest[q]},{q:docs[q]},bad_digest)
        except ValueError:
            tests+=1
        else:
            raise ValueError("changed sidecar accepted")
    return tests

def report():
    require(__debug__, "planner uses assertions; omit -O")
    scoped=read(HERE.parent / "expansion-gaps/quests.json")
    rows={r["id"]:r for r in scoped["rows"]}
    require(SINGLE=={int(z):ids for z,ids in scoped["oneZone"].items()} and
            DOUBLE=={int(q):ids for q,ids in scoped["twoZones"].items()},"candidate set changed")
    require(set(CODES)==set(SINGLE).union(*(set(v) for v in DOUBLE.values())), "region set changed")
    main,served,records=gap.zone_catalog()
    legs=lines()
    regions=[zone(z,bg,main,served,records,legs) for z,bg in CODES.items()]
    trials={t["questId"]:t for t in read(HERE.parent / "expansion-quest/plans.json")["quests"]}
    single=[quest(q,[z],rows[q]) for z,ids in SINGLE.items() for q in ids]
    double=[quest(q,zs,rows[q]) for q,zs in DOUBLE.items()]
    sample=[dict(id=q,unplannedCuts=clip_review(trials[q],rows[q]["lane"])) for q in SAMPLE]
    return dict(schema=2,sceneProof=scene_proof(trials),control=control(),limits="static-only",regions=regions,links=list(legs.values()),
                travelSupplement=alternate_travel(),
                single=single,double=double,comparison=sample,neighboringProof=edge_probes())

def self_test(snapshot):
    """Only mutate in-memory copies of the same authoritative inputs."""
    n=0
    def deny(label, call):
        nonlocal n
        try:
            call()
        except ValueError:
            n+=1
            return
        raise ValueError("accepted bad input: "+label)

    rows=read(CLIENT / "travel/zone-lines-sb.json")["zoneLines"]
    a=unique(l for l in rows if l["exitInstanceId"]==6950776)
    b=unique(l for l in rows if l["exitInstanceId"]==6950806)
    require(reverse(a,b), "expected symmetric travel")
    for key,replacement in (("exitType",2),("territory",635),("bg","g3t1"),("paired",False),
                            ("destPosition",None),("position",[0,1,float("inf")]),("position",[True,2,3]),
                            ("returnInstanceId",0),("destInstanceId",-1),("exitInstanceId",0)):
        deny(key,lambda:entry({},dict(a,**{key:replacement})))
    for key,replacement in (("destTerritory",620),("destPosition",[0.,0.,0.]),("position",[0.,0.,0.]),
                            ("returnInstanceId",6950772),("destInstanceId",6913678)):
        cache={}
        entry(cache,a)
        deny(key,lambda:entry(cache,dict(a,**{key:replacement})))
    for key,replacement in (("territory",620),("destTerritory",620),("returnInstanceId",6950772),("destInstanceId",6913678)):
        require(not reverse(a,dict(b,**{key:replacement})),f"bad return {key}")
        n+=1
    deny("unexpected folder",lambda:stat_pair(ROOT,"../unknown"))
    for q in (67984,67985):
        route=gap.planner.candidate(q,"sb-1")
        for site in route["steps"]:
            role="report" if site["op"]=="complete" else site["op"]
            target=dict(territoryId=635,enpcBaseId=site["npc"],levelRow=site["instance"],position=site["position"])
            for key,replacement in (("territoryId",612),("levelRow",-1),("position",[0,0,0]),("enpcBaseId",101)):
                issue=gap.npc_issue(q,60,role,dict(target,**{key:replacement}),True)
                require(issue,f"weak site binding {q} {key}")
                n+=1
    source=read(HERE.parent / "expansion-quest/plans.json")["quests"]
    for plan in source:
        if plan["questId"] not in (67178,67778,69549,70062):
            continue
        changed=deepcopy(plan)
        t=next(x for x in changed["steps"] if x["cutscenes"])
        t["cutscenes"]=[]
        deny("dropped cutscene confirmation",lambda:clip_review(changed,plan["lane"].removeprefix("e28-xdef-")))
    evidence={r["id"]:r for r in snapshot["single"]}
    require(evidence[67984]["unplannedCuts"]==[dict(scene=9,clips=[1383],dispatch="unused")] and
            not evidence[67985]["unplannedCuts"] and evidence[67985]["previous"]==[67984],
            "review 635 before changing admission")
    return n+test_projection()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--write",action="store_true",help="Regenerate only evidence.json.")
    group.add_argument("--check",action="store_true",help="Compare the checked-in report (default).")
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--backup-metadata",action="store_true",help="Stat the corresponding absent files in the original checkout.")
    args=parser.parse_args()
    snapshot=report()
    cases=self_test(snapshot) if args.self_test else 0
    result=(json.dumps(snapshot,ensure_ascii=True,indent=2)+"\n").encode()
    require(not REPORT.is_symlink() and REPORT.resolve()==REPORT,"unexpected report location")
    if args.write:
        REPORT.write_bytes(result)
    else:
        require(REPORT.read_bytes().replace(b"\r\n",b"\n")==result,"candidate evidence changed; inspect before refreshing")
    if args.backup_metadata:
        backup=ROOT.parents[1] / "remake"
        if not (backup / CACHE).is_dir():
            raise SystemExit("backup cache unavailable, no conclusion about archived pairs")
        found=[]
        checked=0
        for rec in snapshot["regions"]:
            if not rec["markers"] or not rec["collision"]:
                flags=stat_pair(backup,rec["bg"])
                checked+=1
                found.extend((rec["bg"],name) for name,present in zip(FILES,flags) if present)
        print(f"backup metadata only: {checked} folders, {len(found)} non-empty files",found)
    print("scene-proof",*(snapshot["sceneProof"][k] for k in ("baseline","withoutProof","withProof")))
    print(f"regions={len(snapshot['regions'])} exits={len(snapshot['links'])} selfTests={cases}")
    for kind in ("single","double","comparison"):
        rows=snapshot[kind]
        print(kind,len(rows),"unplanned-cuts",[r["id"] for r in rows if r["unplannedCuts"]])


if __name__=="__main__":
    main()
