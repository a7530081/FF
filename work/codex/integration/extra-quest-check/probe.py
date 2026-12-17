"""Offline candidate review. No production files or game resources are generated or edited."""
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
import hashlib
import json
import math
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TRIAL = HERE.parent / "expansion-quest"
OUT = ROOT / "work/e27/suite/extra-quest-check"
CLIENT = ROOT / "data/original-client"
XDEF = CLIENT / "quests"
MSQ = ROOT / "data/story/msq/quests"
CACHE = ROOT / "state/conversion-cache/territories"
ZONES = {398:"d2f1",399:"d2f2",400:"d2f3",402:"a2f2",478:"d2t1",428:"r2e3",463:"d2e3",636:"l1e3"}
DIGEST = "91d27a43241d5f4a9dce9143967154a30a408c97c7bb6e341e1c11d948ae3500"
BASELINE = "4fca5c8a4e3d886ef7dbf8b75fdd88edd7db2d7f5380213dbe2fd8a3ce1c3f17"

def read(p):
    return json.loads(p.read_bytes())

def text(p):
    return p.read_text(encoding="utf-8-sig")

def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def save(path, s):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(s.encode("utf-8"))

def try_cache(bg):
    assert re.fullmatch("[a-z0-9_]+",bg)
    files = [CACHE / bg / p for p in ("scene/markers.json","collision/collision.rcol")]
    return all(p.is_file() and p.stat().st_size > 0 for p in files)

def prepare():
    if not __debug__:
        raise RuntimeError("Do not run with assertions disabled")
    sys.dont_write_bytecode = True
    spec = spec_from_file_location("review",TRIAL/"verify_plans.py")
    planner = module_from_spec(spec)
    spec.loader.exec_module(planner)
    assert digest(planner.render()) == digest(text(TRIAL/"plans.json")) == BASELINE
    proposal = read(CLIENT/"e27-xter-hw/served-expected.json")["territories"]
    index = read(ROOT/"data/territories/served-index.json")["territories"]
    served = {x["territoryId"] for bg,x in index.items() if x["served"] and try_cache(bg)}
    reviewed = {}
    for zone,bg in ZONES.items():
        row = proposal[bg]
        assert row["territoryId"] == zone and row["served"] in ("town","field","indoor")
        assert try_cache(bg)
        marks = read(CACHE/bg/"scene/markers.json")
        assert zone in marks["territoryTypes"] and marks["bg"] == "bg/"+row["bgPath"]
        npcfile = CLIENT/"npcs"/f"{zone}.json"
        npcs = read(npcfile)
        assert npcs["territory"] == zone and npcs["bg"] == bg
        reviewed[zone] = dict(bg=bg,kind=row["served"],baseline=zone in served,
            npcs=len(npcs["npcs"]),markers=len(marks["markers"].get("eventNpcs",[])),references=0)
    issues = {}
    singles = {}
    extra = {}
    hits = {}
    audited = set()
    for p in sorted(XDEF.glob("e28-xdef-*/*.json")):
        if not p.stem.isnumeric():
            continue
        q = int(p.stem)
        x = read(p)
        assert x["questId"] == q and q not in audited
        audited.add(q)
        zones = {n["territoryId"] for s in x["steps"] for n in s.get("targetEnpc",[]) if n.get("territoryId")}
        for zone in zones & ZONES.keys():
            reviewed[zone]["references"] += 1
        if q in (67148,67149,67150):
            issues[q] = dict(complete=x["definition"]["complete"],capabilities=x["capabilities"],
                            steps=[s["type"] for s in x["steps"]],previous=x["requirements"]["previous"])
        if (q in planner.LANES and q!=67149) or q in (67116,67117,67118,67119):
            continue
        if x.get("capabilities") not in ([],["cutscene"]) or x.get("closedCapabilities"):
            continue
        if any(s["type"] not in ("accept","talk","report") for s in x["steps"]):
            continue
        try:
            route = planner.candidate(q,p.parent.name.removeprefix("e28-xdef-"))
        except (AssertionError,KeyError,ValueError,FileNotFoundError,TypeError,IndexError):
            continue
        assert {s["territory"] for s in route["steps"]} == zones
        missing = zones - served
        if zones & ZONES.keys():
            hits[q] = dict(zones=sorted(zones),absent=sorted(missing),remaining=sorted(missing-ZONES.keys()))
        if len(missing)==1:
            z, = missing
            bg = read(CLIENT/"npcs"/f"{z}.json")["bg"]
            row = singles.setdefault(z,dict(bg=bg,cached=try_cache(bg),candidates=[]))
            row["candidates"].append(q)
        if not missing - ZONES.keys():
            extra[q] = sorted(zones)
    print("XDEF",len(audited),"territory hits",hits,"newly plausible",extra)
    print("other cached single-zone groups", [z for z,item in singles.items() if item["cached"] and z not in ZONES])
    assert extra.get(67149)==[398]
    route = planner.candidate(67149,"hw-1")
    assert route["previous"]==[67148] and route["level"]==52
    assert route["optionalItems"]==[10983,11007,11031,11055,11079]
    assert [s["scenes"] for s in route["steps"]]==[[0,1],[4],[8]]
    marks = read(CACHE/"d2f1/scene/markers.json")["markers"]["eventNpcs"]
    for s in route["steps"]:
        r, = [m for m in marks if m["InstanceId"]==s["instance"]]
        assert r["nativeData"]["ParentData"]["ParentData"]["BaseId"]==s["npc"]
        assert math.dist(r["position"],s["position"]) < 0.02
        assert math.dist(r["matrix"][12:15],s["position"]) < 0.02
        assert r["effectiveFestivalId"]==0 and not r["effectiveTemporary"]
    report = dict(scanned=len(audited),zones=reviewed,hits=hits,extra=extra,chain=issues,singleMissing=singles)
    save(OUT/"candidates.json",json.dumps(report,indent=2)+"\n")
    assert route==next(r for r in read(TRIAL/"plans.json")["quests"] if r["questId"]==67149)
    x=XDEF/route["lane"]
    files=[x/"67149.json",x/"scenes/67149.json",MSQ/"67149.json"]
    assert digest("\0".join(map(text,files)))==DIGEST
    print("PASS 67149 sources, actor identities, layout and reviewed manifest")

if __name__=="__main__":
    prepare()
