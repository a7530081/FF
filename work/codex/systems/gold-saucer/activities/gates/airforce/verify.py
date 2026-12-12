"""Read TC sheets (including all EXD subrows) and one LVB/LGB, then verify three route replays."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
sys.path[:0] = [str(ROOT/"work/codex/sb-base/tools"),str(ROOT/"tools/territory"),str(ROOT/"tools/scene_bridge")]
from routes import EXD, Exh, load_page, read_col, scan
import _spawn_native as native
from lgb_probe import parse

def subrows(name):
    h = Exh(name)
    assert h.variant == 2
    result = {}
    for start,_ in h.pages:
        for key,_,_,count,blob in load_page(name,start)[3]:
            rows = []
            for j in range(count):
                sub = struct.unpack_from(">H",blob,j*(h.dsz+2))[0]
                assert sub == j
                rows.append([read_col(h,blob,c,j) for c in range(len(h.cols))])
            result[key] = rows
    assert sum(map(len,result.values())) == h.rows
    return result

def text(data):
    return json.dumps(data,ensure_ascii=False,indent=1)+"\n"

def addition(name, data):
    lines = data.splitlines()
    return (f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n"
            f"@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines))

def refuse(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("invalid event accepted")

def main():
    cfcs = {i:r for i,r in scan("ContentFinderCondition",[1,2,3,43]) if r[3]=="空軍裝甲駕駛員"}
    instances = dict(scan("InstanceContent",[2,8,62]))
    routes = dict(scan("RideShooting",[0,5]))
    g = dict(scan("GFateRideShooting",[0]))
    schedule = subrows("RideShootingScheduler")
    waves = subrows("RideShootingTargetScheduler")
    targets = {i:r for i,r in scan("RideShootingTarget",range(6)) if r[0]}
    types = {i:dict(eobj=r[0],score=r[1]) for i,r in scan("RideShootingTargetType",[0,1]) if i}
    eobjs = dict(scan("EObj",[0]))
    assert all(row["eobj"] in eobjs for row in types.values())
    texts = {i:r[0] for i,r in scan("RideShootingTextData",[0]) if r[0]}
    assert "獎勵時間" in texts[100] and "結束" in texts[101]
    guide = dict(scan("custom/002/CmnGscEstablishmentGuidance_00241",[1]))
    assert "分數等級" in guide[51][0] and "金碟幣" in guide[51][0]
    bg = "bg/"+dict(scan("TerritoryType",[1]))[832][0]
    lvb,_ = native.read(bg+".lvb")
    assert lvb[:4]==b"LVB1"
    path = bg.rsplit("/",1)[0]+"/planmap.lgb"
    assert path.encode()+b"\0" in lvb
    lgb,_ = native.read(path)
    objects = {}
    for group in parse(lgb,True)["groups"]:
        for layer in group["layers"]:
            for obj in layer.get("objects",[]):
                assert obj["id"] not in objects
                objects[obj["id"]] = (layer["name"],obj)
    placements = {}
    for tid,r in targets.items():
        layer,obj = objects[r[2]]
        assert r[0] in types and (r[1],obj["type"]) in ((1,40),(4,65))
        placements[tid] = dict(type=r[0],layout=r[2],layer=layer,layoutType=obj["type"],origin=obj["pos"])
    assert len({p["layout"] for p in placements.values()})==len(placements)
    catalog = dict(types=types, targets=placements, routes={})
    refs = set()
    for cfc,(zone,kind,ic,name) in cfcs.items():
        limit,back,route = instances[ic]
        assert zone==832 and kind==1 and back==cfc and routes[route]==[route,1] and g[route][0]
        steps = []
        bonus = False
        stages = []
        for j,r in enumerate(schedule[route]):
            if not any(r):
                continue
            step = dict(routeSubrow=j,command=r)
            if r[0] in (1,2):
                layer,obj = objects[r[1]]
                step["layout"] = dict(id=r[1],layer=layer,origin=obj["pos"],type=obj["type"])
            if r[0]==4:
                assert r[1] in (100,101) and bonus==(r[1]==101)
                step["text"] = r[1]
                bonus = r[1]==100
            steps.append(step)
            if r[0]!=3:
                continue
            stages.append(r[1])
            for sub,w in enumerate(waves[r[1]]):
                if not any(w):
                    continue
                ids = [k for k in w[4:] if k]
                assert all(k in placements for k in ids)
                refs.update(ids)
                steps.append(dict(routeSubrow=j,group=r[1],subrow=sub,command=w,candidates=ids))
        assert not bonus and sum(s.get("text")==100 for s in steps)==1 and len(stages)==5
        catalog["routes"][cfc] = dict(cfc=cfc,zone=zone,instance=ic,route=route,limitMinutes=limit,
                                      gfateScript=g[route][0],startText=1,groups=stages,steps=steps)
    patch=HERE/"airforce.patch"
    patch.write_text(addition("airforce.py",(HERE/"airforce.py").read_text("utf-8-sig"))+
                     addition("airforce-courses.json",text(catalog)),encoding="utf8",newline="\n")
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    base=git("rev-parse","origin/main").decode().strip()
    results=[]
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy"
        git("clone","--quiet","--local","--shared","--no-checkout",ROOT,tree)
        git("read-tree",base,cwd=tree)
        for p in (HERE.parent/"rules.patch",patch):
            git("apply","--cached","--check",p,cwd=tree)
            git("apply","--cached",p,cwd=tree)
        for name in ("gates.py","airforce.py","airforce-courses.json"):
            (tree/name).write_bytes(git("show",":"+name,cwd=tree))
        sys.path.insert(0,str(tree))
        from airforce import AirForceReplay
        source=json.loads((tree/"airforce-courses.json").read_bytes())
        for cfc in cfcs:
            refuse(lambda: AirForceReplay(source,cfc))
            for profile in ("no-hit","one-confirmed-per-step","negative-only"):
                game=AirForceReplay(source,cfc,enabled=True)
                refuse(game.result)
                chosen=set()
                phases=[]
                for i,step in enumerate(game.steps):
                    ids=step.get("candidates",[])
                    if profile=="no-hit":
                        hits=[]
                    elif profile=="negative-only":
                        hits=[k for k in ids if targets[k][0]==4][:1]
                    else:
                        hits=ids[:1]
                    refuse(lambda:game.advance(i,[-1]))
                    game.advance(i,hits+hits)
                    refuse(lambda:game.advance(i,hits))
                    chosen.update(hits)
                    if step.get("text"):
                        phases.append((step["text"],game.bonus))
                assert phases==[(100,True),(101,False)]
                outcome=game.result()
                assert outcome["destroyed"]==len(chosen)
                assert outcome["baseScore"]==sum(types[targets[k][0]]["score"] for k in chosen)
                assert outcome["mgp"] is None and outcome["liveScore"] is None
                results.append(dict(profile=profile,**outcome))
    sheets=["RideShooting","RideShootingScheduler","RideShootingTarget","RideShootingTargetScheduler",
            "RideShootingTargetType","RideShootingTextData","InstanceContent","ContentFinderCondition","GFateRideShooting"]
    doc=dict(base=base,tableHeaders={s:hashlib.sha256((EXD/(s+".exh")).read_bytes()).hexdigest() for s in sheets},
             lvb=bg+".lvb",planmap=path,planmapSha256=hashlib.sha256(lgb).hexdigest(),placed=len(placements),
             scheduleRefs=len(refs),unreferenced=len(placements)-len(refs),routes=[{k:v for k,v in r.items() if k!="steps"} for r in catalog["routes"].values()],
             outcomes=results)
    (HERE/"verified.json").write_text(text(doc),encoding="utf8")
    print(base,len(placements),len(refs),[(r["cfc"],r["baseScore"]) for r in results])

if __name__=="__main__":
    main()
