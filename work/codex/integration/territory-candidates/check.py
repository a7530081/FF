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
from math import dist, isfinite
from pathlib import Path
import sys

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


def clip_review(plan, lane):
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
            require(n in declared and n not in unused, f"unmarked cutscene {q}/{n}")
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
    return dict(schema=1,control=control(),limits="static-only",regions=regions,links=list(legs.values()),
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
    return n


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
    print(f"regions={len(snapshot['regions'])} exits={len(snapshot['links'])} rejected={cases}")
    for kind in ("single","double","comparison"):
        rows=snapshot[kind]
        print(kind,len(rows),"unplanned-cuts",[r["id"] for r in rows if r["unplannedCuts"]])


if __name__=="__main__":
    main()
