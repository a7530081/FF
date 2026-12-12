from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"hw-base/67183-service"))
from single import prepare,read,run,spot


def route():
    src=read(HERE.parent/"68500-intro/verified.json")
    assert [(s["eobj"],s["actionParam"]) for s in src["submerged"]]==[(2009052,50),(2009054,32)]
    d=prepare(68500,68501,"Salt",
        spot([1024104,7074634,621,None],1,[[1024103,7074633,621,0]]),
        [spot([1024134,7074910,621,1],3,created=[1019537,1019537]),
         spot([2009052,7074913,621,3],6,action=50,gate=False),
         spot([2009054,7074927,621,4],8,action=32,gate=False)],9,
        spot([1024104,7074634,621,7],10,[[1024103,7074633,621,8],[1045946,10079265,621,None]],gate=False),
        spot([1024103,7074633,621,None],1,[[1024104,7074634,621,0],[1045946,10079265,621,None]]))
    assert d["movies"]==[1619] and d["wind"]==0 and d["gil"]==4325
    assert d["door"]["eobj"]==2009053 and d["steps"][-1]["prompt"]["image"]==544
    return d


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"eb92bff")
