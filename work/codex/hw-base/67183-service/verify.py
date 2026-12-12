from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"hw-base/67183-service"))
from single import prepare,read,run,spot


def route():
    src=read(HERE.parent/"67183-intro/verified.json")
    assert src["report"]["wind"]["questReward"]==2818108
    d=prepare(67183,67184,"Key",
        spot([1014570,5927822,401,None],1),
        [spot([1012064,5814369,401,1],3,[[1014569,5931637,401,2]]),
         spot([1013386,5883615,401,4],6,[[1013099,5859379,401,6]]),
         spot([1013387,5883616,401,9],11,ask=True)],21,
        spot([1014575,5932917,401,26],27,gate=False),
        spot([1014575,5932917,401,None],1))
    assert d["movies"]==[867,868,869,870] and d["wind"]==401 and d["gil"]==5000
    assert d["door"]["guide"]==1900619 and d["steps"][-1]["prompt"]["image"]==314
    return d


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"eb92bff")
