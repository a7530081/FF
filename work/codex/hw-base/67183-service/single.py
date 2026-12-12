"""The single quest harness excludes the earlier paired admission fixture."""
from pathlib import Path
import sys
import shutil
import json
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"67153-service"))
import walking
from walking import HAND,WORK,scope,read,driver,flight,prior,prepare,spot


def program(d):
    assert d["quest"]!=67153
    src=walking.program(d)
    for alias in ("B=Reimagined.Runs.PairedAdmission","M=Reimagined.Runs.ContactPrologue"):
        line="using "+alias+";\n"
        assert src.count(line)==1
        src=src.replace(line,"")
    return src


def run(here,d,baseline):
    plan=walking.make(here,d)
    scope.BASE=scope.full.BASE=flight.BASE=baseline
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]
    original=HAND/"flight-currents/flight-currents.patch"
    stack+=[original,walking.HERE/"walk.patch",plan]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"walk.json").write_text(json.dumps(d),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/TestOnly.cs")
    extra=prior.contacts.extra()+["data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=here) as tmp:
        root=Path(tmp)
        (root/"Probe.cs").write_text(program(d),encoding="utf8")
        flightPatch=flight.flight(root)
        result=driver.replay(root,baseline,[flightPatch if p==original else p for p in stack],setup,extra)
    assert result["wins"]==result["returns"]==1
    assert result["next"]==d["following"] and result["gil"]==d["gil"] and result["credit"]==int(d["wind"]!=0)
    assert result["tradeGuards"]==(12 if d["trade"] else 0)
    assert result["actions"]==sum(s["action"]!=None for s in d["steps"])
    assert result["questions"]==sum(s["ask"] for s in d["steps"])
    out=dict(base=baseline,live=False,registered=False,synthetic=True,
             patches=[p.relative_to(WORK).as_posix() for p in stack],itinerary=d,result=result)
    (here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
