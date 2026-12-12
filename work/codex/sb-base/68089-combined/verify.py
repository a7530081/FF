"""Re-use the existing isolated 68089 harness. Only the temporary probe joins these services."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
SB=HERE.parent
WORK=SB.parent
ROOT=WORK.parents[1]
HAND=WORK/"expansion-handoff"
OLD=SB/"68089-replay"
BASE="8f2b425d9d8008e2af69f78de9a62d5ba1f04ef9"
Q=68089
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("prior_replay",OLD/"verify.py")
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
prior.BASE=BASE
driver=prior.driver
read=prior.read


def join(tree):
    prior.prep(tree)
    import project
    raw=read(SB/"68089-route/verified.json")
    dawn=read(HAND/"duty-dawn-bindings/verified.json")
    openings=read(HAND/"duty-open-messages/verified.json")
    returns=read(HAND/"duty-return/verified.json")
    scopes=read(HAND/"duty-service/scope.json")
    talk,=[r for r in read(HAND/"duty-post-talk/verified.json")["rows"] if r["quest"]==Q]
    assert [(r["seq"],r["cfc"],[s["seq"] for s in r["steps"]]) for r in scopes if r["quest"]==Q]==[
        (1,247,[1,2,3]),(3,239,[3,4,5])]
    assert raw["sha256"]==talk["sha256"]
    events=raw["fixture"]
    assert [(e["actor"],e["attempt"],e["sequence"]) for e in events]==[(10,21,n) for n in range(1,6)]
    levels=project.rows("Level",["Territory","Object","Type"],{6998816,6954770})
    # Separate Python process because the route and table readers import different modules named audit.
    tables=json.loads(subprocess.check_output(
        [sys.executable,"-B","-X","utf8",str(HERE/"verify.py"),"--native-tables"],cwd=ROOT))
    handlers,arrays,guides=({int(k):v for k,v in sheet.items()} for sheet in tables)
    legs=[]
    def row(items,n,key="stage"):
        v,=[r for r in items if r["quest"]==Q and r[key]==n]
        return v
    for n in (1,3):
        a=row(dawn["chains"],n)
        hint=row(dawn["rows"],n)
        msg=row(openings["rows"],n)
        link=row(returns["bindings"],n,"sequence")
        ev,arrival=events[n-1:n+1]
        assert msg["sha256"]==link["sha256"]==raw["sha256"]
        assert ev["registered"]==ev["entered"]==ev["result"]
        assert (ev["registered"]["instance"],ev["registered"]["cfc"])==((301,247) if n==1 else (303,239))
        key=(ev["registered"]["cfc"],ev["content"],ev["registered"]["territory"])
        for ref in (a,link,hint):
            assert (ref["cfc"],ref["content"],ref["instanceZone"])==key
        assert msg["status"]=="sameContent"
        message=msg["message"]
        assert (message["displayCfc"],message["displayContent"],message["displayZone"])==key
        assert msg["director"]["pc"]==link["pc"] and link["listener"]["slot"]==a["slot"]
        area=link["area"]
        assert (area["stage"],area["territory"],area["bit"],area["needsSeqZero"])==(n+1,arrival["zone"],1,True)
        entrance={k:a[k] for k in ("zone","level","eobj","handler","arraySlot","guide")}
        assert a["zone"]==(621 if n==1 else events[1]["zone"])
        assert (hint["r10Zone"],hint["r10Enabled"],a["hintZoneMatch"])==(621,False,n==1)
        assert levels[a["level"]]==dict(Territory=a["zone"],Object=a["eobj"],Type=45)
        assert handlers[a["eobj"]]["Column9"]==a["handler"] and a["arraySlot"]==0
        assert arrays[a["handler"]]["Column0"]==a["guide"] and guides[a["guide"]]["Column0"]==ev["content"]
        display=dict(scene=message["scene"],method=message["method"],content=message["args"][0]["value"],
                     image=message["earlierScreen"]["args"][0]["value"])
        legs.append(dict(stage=n,entrance=entrance,message=display,family=ev["family"],
                         listener=a["slot"],slot=area["listener"]["slot"]))
    final=events[4]
    assert (talk["npc"],talk["level"],talk["zone"],talk["scene"]["number"])==(
        final["source"],final["layout"],final["zone"],final["scene"])
    assert (talk["cfc"],talk["previousArea"],talk["listener"]["slot"],talk["needsSeqZero"])==(239,621,15,True)
    assert talk["scene"]["serverSelection"]=="OPEN" and talk["nextKind"]=="four"
    group,=[x for x in read(tree/"plans.json") if x["quest"]==Q]
    assert (talk["nextStage"],group["seq"],group["after"],talk["extra"]["repeatStage"])==(6,6,7,7)
    assert len(group["members"])==4 and {(p["npc"],p["level"],p["territory"]) for p in group["members"]}=={
        (p["Object"],p["level"],p["Territory"]) for p in talk["nextPositions"]}
    project.write(tree/"legs.json",legs)
    return legs


def probe():
    source=(OLD/"Probe.cs").read_text(encoding="utf8")
    def replace(old,new):
        nonlocal source
        assert source.count(old)==1,old
        source=source.replace(old,new)
    replace("foreach(var e in events.Where(x=>x.Seq<=5))Advance(e);",
            (HERE/"bridge.cs.in").read_text(encoding="utf8"))
    replace("var ack=svc.GroupDialogueConfirmed(Op(),100+count,proof,true);",
            """var op=Op();
    var ack=svc.GroupDialogueConfirmed(op,100+count,proof,true);
    Test(svc.GroupDialogueConfirmed(op,100+count,proof,true).Accepted,"group retry");
    Reject(svc.GroupDialogueConfirmed(Op(),100+count,proof,true).Accepted,"duplicate objective");
    groupRetries++;""")
    replace("new {checks,bad,progress,", "new {checks,bad,combinedRejected,physical,returned,groupRetries,progress,")
    return """using S=Reimagined.Runs.StoryDuty;
using F=Reimagined.Runs.PhysicalDuty;
using D=Reimagined.Runs.DutyContact;
using P=Reimagined.Runs.PairedAdmission;
"""+source+"""
record Leg(int Stage,F.Entrance Entrance,F.Open Message,string Family,int Listener,int Slot);
"""


def main():
    previous=read(OLD/"verified.json")
    layers=[WORK/p for p in previous["order"]]+[
        HAND/"duty-service/duty-service.patch",HAND/"duty-admission/admission.patch",
        HAND/"duty-physical-entry/physical.patch",HAND/"duty-talk-service/contact.patch"]
    assert len(set(layers))==len(layers)==19
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    legs=[]
    def setup(tree):
        legs.extend(join(tree))
    with TemporaryDirectory(dir=HERE) as tmp:
        directory=Path(tmp)
        (directory/"Probe.cs").write_text(probe(),encoding="utf8",newline="\n")
        # Normalize only the existing ClientTravel hunk, matching the archived source bytes.
        original=HAND/"flight-currents/flight-currents.patch"
        target="src/Reimagined.Runs/ClientTravel.cs"
        with zipfile.ZipFile(io.BytesIO(subprocess.check_output(["git","archive","--format=zip",BASE,target],cwd=ROOT))) as z:
            crlf=b"\r\n" in z.read(target)
        cs=original.read_bytes().replace(b"\r\n",b"\n")
        boundary=cs.index(b"diff --git ",10)
        hunk=cs[:boundary]
        if crlf:
            hunk=b"".join(line.replace(b"\n",b"\r\n") if line[:1] in (b"+",b"-",b" ") and not line.startswith((b"+++",b"---")) else line
                          for line in hunk.splitlines(keepends=True))
        flight=directory/"local-flight.patch"
        flight.write_bytes(hunk+cs[boundary:])
        result=driver.replay(directory,BASE,[flight if x==original else x for x in layers],setup,extra)
    for key in ("bad","progress","change","following","zone","current","attuned","required"):
        assert result[key]==previous["result"][key],key
    assert result["physical"]==result["returned"]==2 and result["groupRetries"]==4
    assert result["combinedRejected"]>0
    data=dict(base=BASE,registered=False,live=False,synthetic=True,officialSelection="OPEN",
              realPartyVerified=False,order=[p.relative_to(WORK).as_posix() for p in layers],legs=legs,result=result)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if sys.argv[1:]==["--native-tables"]:
        native=prior.module("native_entrance",HAND/"duty-dawn-bindings/verify.py")
        print(json.dumps([native.tc("EObj",[9],{2008286,2008798}),
                          native.tc("ArrayEventHandler",[0],{853509,853510}),
                          native.tc("InstanceContentGuide",[0],{1900691,1900692})]))
    else:
        main()
