from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"hw-base/67183-service"))
from single import prepare,read,run,spot


def route():
    src=read(HERE.parent/"68060-intro/verified.json")
    assert [q["acceptedSelf"] for q in src["quests"]]==[197,1486] and src["quests"][1]["indirect"]
    assert src["wait"]["action"]==10 and src["wait"]["level"]==6851131
    def cast(index,scene):
        return [[r["npc"],r["level"],614,r["slot"]] for r in src["quests"][index]["binds"][str(scene)]]
    d=prepare(68060,68061,"DomaCastle",
        spot([1020524,6843953,614,None],1,cast(0,1)),
        [spot([2007932,6851131,614,1],4,action=10),
         spot([1020244,6851116,614,5],8,cast(0,8)),
         spot([1020247,6851119,614,8],11,cast(0,11))],21,
        spot([1020248,6851122,614,20],22,gate=False),
        spot([1020248,6851122,614,None],1,cast(1,1)))
    assert d["movies"]==[1456,1457] and d["wind"]==0 and d["gil"]==4583
    assert d["steps"][0]["cast"]["movies"]==[1452,1453,1454,1455]
    assert d["door"]["eobj"]==2007933 and d["steps"][-1]["prompt"]["image"]==494
    assert d["stage"]==4 and d["areaSlot"]==19 and d["area"]==614 and d["cfc"]==241
    return d


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"e9b4c57")
