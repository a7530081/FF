from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT/"work/codex/sb-base/tools"),str(ROOT/"tools/territory"),str(ROOT/"tools/scene_bridge")]
from routes import scan
import _spawn_native as native
from lgb_probe import parse,cstr

def j(data):
    return json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n"

def add(name,data):
    lines=data.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines)

def main():
    island=dict(scan("TerritoryType",[0,1]))[1055]
    assert island[0]=="h1m2"
    path="bg/"+island[1]
    lvb,_=native.read(path+".lvb")
    lgb=path.rsplit("/",1)[0]+"/planlive.lgb"
    assert lvb[:4]==b"LVB1" and lgb.encode()+b"\0" in lvb
    raw,_=native.read(lgb)
    layers=[l for g in parse(raw,True)["groups"] for l in g["layers"] if l["name"].endswith("_GATHERING")]
    placements={}
    ranges=[]
    for layer in layers:
        for obj in layer.get("objects",[]):
            if obj["type"]==6:
                asset=cstr(raw,obj["at"]+obj["next4"])
                assert asset=="bgcommon/mji/gath/common/asset/gth_f0_m0000.sgb"
                placements[obj["id"]]=dict(layer=layer["name"],position=obj["pos"])
            elif obj["type"]==40:
                ranges.append(obj)
    gather=dict(scan("MJIGathering",[0]))
    objects=dict(scan("MJIGatheringObject",[3]))
    eobj=dict(scan("EObjName",[0]))
    assert all(objects[r[0]][0] in eobj for r in gather.values())
    mats=dict(scan("MJIGatheringItem",[0,2,3,4,5]))
    pouch={r[0]:i for i,r in scan("MJIItemPouch",[0])}
    keys=dict(scan("MJIKeyItem",[0,1]))
    tools=dict(scan("MJIGatheringTool",[0]))
    assert all(not t or keys[k[0]][1]==t for t,k in tools.items())
    items=dict(scan("Item",[9,8]))
    assert dict(scan("MJIHudMode",[0,1]))[1]==["收穫","收穫模式"]
    mission=dict(scan("custom/007/CtsMjiMission_00791",[1]))
    for i,needle in [(6,"三種材料"),(20,"空手"),(26,"開拓用石斧"),(28,"收穫模式")]:
        assert needle in mission[i][0]
    progress=dict(scan("MJIProgress",[1,2]))
    assert "開拓用石斧" in progress[4][0] and "收穫模式" in progress[4][1]
    assert "開拓用石斧" in items[keys[1][0]][0]
    # Only the hand and basic hatchet subsets used by named tutorial/recipe flows are proposed.
    subset={1:"無人島棕櫚葉",2:"無人島蘋果",3:"無人島小樹枝",4:"無人島石材",10:"無人島原木",11:"無人島棕櫚原木"}
    materials={}
    for i,name in subset.items():
        item,tool,x,z,radius=mats[i]
        assert items[item][0]==name and tool==(0 if i in (1,3,4) else 1)
        candidates=[o for o in ranges if abs(o["pos"][0]-x)<1 and abs(o["pos"][2]-z)<1]
        anchor,=candidates
        materials[i]=dict(item=item,name=name,pouch=pouch[item],toolKey=tools[tool][0],
                          mapCenter=[x,z],radius=radius,areaMarker=anchor["id"])
    for key in (1,11):
        assert "棕櫚" in items[materials[key]["item"]][1]
        palm,=[o for o,r in objects.items() if eobj.get(r[0])==["棕櫚樹"]]
        materials[key]["confirmedObject"]=palm
    catalog=dict(placements=placements,gathering={i:r[0] for i,r in gather.items()},materials=materials)
    patch=HERE/"gather.patch"
    patch.write_text(add("island_gather.py",(HERE/"gather.py").read_text("utf-8-sig"))+add("island-gather.json",j(catalog)),encoding="utf8",newline="\n")
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    base=git("rev-parse","origin/main").decode().strip()
    out=[]
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy";git("clone","--quiet","--local","--shared","--no-checkout",ROOT,tree)
        git("read-tree",base,cwd=tree)
        for p in (HERE.parent/"system-round2/system.patch",patch):
            git("apply","--cached","--check",p,cwd=tree)
            git("apply","--cached",p,cwd=tree)
        prefix="tools/expansion-proposals/ew-native-system/"
        for dest,source in [("craft_rule.py",prefix+"rule.py"),("craft.json",prefix+"native.json"),("island_gather.py","island_gather.py"),("gather.json","island-gather.json")]:
            (tree/dest).write_bytes(git("show",":"+source,cwd=tree))
        sys.path.insert(0,str(tree))
        from island_gather import gather as collect
        from craft_rule import craft
        context=json.loads((tree/"gather.json").read_bytes())
        recipes=json.loads((tree/"craft.json").read_bytes())
        bag,held,seen={},set(),set()
        # Fixture pairs are attested by the simulated host, not inferred by matching row order.
        paired={1:4,3:3,4:7,2:5,11:4}
        def claim(i,qty):
            x,z=materials[i]["mapCenter"]
            anchor=min(placements,key=lambda k:(placements[k]["position"][0]-x)**2+(placements[k]["position"][2]-z)**2)
            gid=next(g for g,o in gather.items() if o[0]==paired[i])
            return dict(enabled=True,zone=1055,mode=1,unlocked=True,placement=anchor,gathering=gid,
                        material=i,confirmed_award=(1055,1,anchor,gid,i,qty),quantity=qty,receipt="fixture-"+str(i))
        def apply(i,quantity):
            nonlocal bag,seen
            opts=claim(i,quantity)
            before=(bag.copy(),seen.copy())
            if i in (1,11):
                wrong=next(g for g,o in gather.items() if o[0]==7)
                invalid=opts|{"gathering":wrong,"confirmed_award":(1055,1,opts["placement"],wrong,i,quantity)}
                assert collect(context,bag,held,seen,**invalid) is None
            for change in ({"enabled":False},{"zone":0},{"mode":0},{"unlocked":False},{"confirmed_award":None},
                           {"gathering":-1},{"placement":-1},{"quantity":0}):
                assert collect(context,bag,held,seen,**(opts|change)) is None
            result=collect(context,bag,held,seen,**opts)
            assert result is not None and before==(bag,seen)
            bag,seen=result
            assert collect(context,bag,held,seen,**opts) is None
            out.append(dict(material=i,pouch=materials[i]["pouch"],quantity=quantity,fixturePlacement=opts["placement"],
                            fixtureGathering=opts["gathering"]))
        assert collect(context,bag,held,seen,**claim(2,3)) is None
        for i,qty in [(1,3),(3,2),(4,2)]:
            apply(i,qty)
        assert craft(recipes,bag,held,enabled=True,recipe_id=0,unlocked=False) is None
        bag,held=craft(recipes,bag,held,enabled=True,recipe_id=0,unlocked=True)
        assert held=={1} and not any(bag.values())
        apply(11,1)
        apply(2,3)
        bag,held=craft(recipes,bag,held,enabled=True,recipe_id=8,unlocked=True)
        assert bag[materials[2]["pouch"]]==0
        recipe=next(r for r in recipes["recipes"] if r["recipe"]==8)
        assert bag[recipe["output"]]==3
    doc=dict(base=base,zone=1055,source=lgb,sha256=hashlib.sha256(raw).hexdigest(),
             placementsByLayer=Counter(p["layer"] for p in placements.values()),gatherRows=len(gather),
             distinctObjectRows=len({k[0] for k in gather.values()}),tools={t:k[0] for t,k in tools.items()},
             materials=materials,fixtures=out,completedRecipes=[0,8],pouch=bag,keyItems=sorted(held))
    (HERE/"verified.json").write_text(json.dumps(doc,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    print(base,len(placements),len(gather),bag,held)

if __name__=="__main__":
    main()
