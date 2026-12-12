from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"hw-base/67183-service"))
from single import prepare,read,run,spot


def route():
    src=read(HERE.parent/"67196-intro/verified.json")
    assert [src["trade"][k] for k in ["item","count","expectedResult","tradeScene","rewardScene"]]==[2001575,1,1,25,26]
    d=prepare(67196,67197,"Paper",
        spot([1012138,5851082,463,None],1),
        [spot([1012138,5851082,463,3],5),
         spot([1012426,5860256,463,7],9,created=[1011887,1011889],hidden=[1012424,1012425]),
         spot([1012427,5860268,399,11],13)],21,
        spot([1012138,5851082,463,24],26,[[1012424,5860254,463,25],[1012425,5860255,463,26]],gate=False),
        spot([1012138,5851082,463,None],2),25,2001575)
    scenes=read(HERE.parents[3]/"data/story/scenes/67197.json")["scenes"]
    first,=[s["steps"] for s in scenes if s["scene"]==1]
    assert not d["follow"]["cast"]["movies"] and not any(t["kind"]=="quest_accepted" for t in first)
    d["follow"]["cast"]["movies"]=[a for t in first if t["kind"]=="cutscene" for a in t["cutsceneIds"]]
    assert d["movies"]==[884,885] and d["start"]["cast"]["movies"]==[883] and d["follow"]["cast"]["movies"]==[886]
    assert d["wind"]==399 and d["area"]==399 and d["door"]["guide"]==1900620 and d["gil"]==5000
    return d


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"eb92bff")
