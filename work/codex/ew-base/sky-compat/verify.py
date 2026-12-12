"""Regenerate EW-only names and prove reversibility. No build, patch application or replay."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HW=WORK/"hw-base/67185-service"
EW=WORK/"ew-base/69945-service"
RENAMES={s:s.replace("Sky","EwSky") for s in (
    "SkyJourney","TakeSky","GiveSky","SkyArea","SkyArrived","SkyBack","SkyBrief","SkyBriefRequest",
    "SkyContact","SkyDoor","SkyObserved","SkyRequest","SkyReturned","SkySeen","SkyWait","SkyWon")}
RENAMES.update(HallDoor="EwHallDoor",HallSelected="EwHallSelected",DoorRequest="EwDoorRequest")
PIN={
    "hw":"da9f431e076634165e58bd31241e65e6d49ee129d130380fad0b4d97b3c25805",
    "ew":"3e1d448fbd7b12d0174a1057df7936006cf994a72c19c789ef81e43c9f4645ac",
    "probe":"73db9522478215a62050346fdcaee8a5af6d2cecc277093694ea90894ef44e9d"}
def read(path):
    return path.read_text(encoding="utf8")
def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()
def replace(text,mapping):
    return re.sub(r"\b[A-Za-z_]\w*\b",lambda m:mapping.get(m[0],m[0]),text)
def rename(text):
    renamed=replace(text,RENAMES)
    assert replace(renamed,{v:k for k,v in RENAMES.items()})==text
    assert re.findall(r'"[^"\n]*"',text)==re.findall(r'"[^"\n]*"',renamed)
    return renamed
def unpack(text,name):
    lines=text.splitlines(keepends=True)
    dest="src/Reimagined.Runs/"+name+".cs"
    assert [s.rstrip() for s in lines[:5]]==[
        f"diff --git a/{dest} b/{dest}","new file mode 100644","--- /dev/null","+++ b/"+dest,
        f"@@ -0,0 +1,{len(lines)-5} @@"]
    assert all(s.startswith("+") for s in lines[5:])
    return "".join(s[1:] for s in lines[5:])
def members(text):
    return set(re.findall(r"^    (?:public|private) (?:(?:static|sealed) )?(?:record|bool|object|void|QuestOutcome|S\.Ack) (\w+)\(",text,re.M))
def collect():
    hw=read(HW/"sky.patch")
    ew=read(EW/"sky.patch")
    probe=read(EW/"Probe.cs")
    assert dict(hw=sha(hw),ew=sha(ew),probe=sha(probe))==PIN,"review upstream changes before regeneration"
    old=unpack(ew,"SkyJourney")
    fixed=rename(ew)
    body=unpack(fixed,"EwSkyJourney")
    peer=unpack(hw,"SkyJourney")
    assert read(EW/"SkyJourney.cs.in")==old and read(HW/"SkyJourney.cs.in")==peer
    assert body==rename(old)
    assert members(peer)&members(old)=={"SkyContact","TakeSky"}
    assert not members(peer)&members(body)
    assert members(old)==set(RENAMES)-{"SkyJourney"}
    assert members(body)=={RENAMES[x] for x in members(old)}
    assert body.count("bool enabled=false")==7
    assert "public sealed record SkyContact(" in peer and "public QuestOutcome EwSkyContact(" in body
    cases=rename(probe)
    assert all(new in cases for new in ("TakeEwSky","EwSkyDoor","EwSkyArrived","EwSkyContact","EwSkyWon","EwSkyBack","GiveEwSky"))
    old_book=json.loads(read(EW/"verified.json"))
    hw_book=json.loads(read(HW/"verified.json"))
    assert not old_book["live"] and not hw_book["live"] and not old_book["registered"] and not hw_book["registered"]
    assert hw_book["patches"][:-1]==old_book["patches"][:-1]
    assert hw_book["patches"][-1]=="hw-base/67185-service/sky.patch"
    assert old_book["patches"][-1]=="ew-base/69945-service/sky.patch"
    result=dict(base="63e94e35",live=False,registered=False,replayed=False,staticOnly=True,
        patches=hw_book["patches"]+["ew-base/sky-compat/ew-sky.patch"],
        replaces=old_book["patches"][-1],renames=RENAMES,sourceSha256=PIN,
        outputSha256={"ew-sky.patch":sha(fixed),"Probe.cs":sha(cases)},
        contract=dict(identicalAfterInverseRename=True,unchangedStringLiterals=True,
                      defaultOffEntries=7,originalSharedNames=sorted(members(peer)&members(old)),
                      remainingSharedNames=sorted(members(peer)&members(body))),
        open=["combined-build","runtime-replay","external-callers","live"])
    return {"ew-sky.patch":fixed,"Probe.cs":cases,"verified.json":json.dumps(result,indent=1)+"\n"}

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    args=argparse.ArgumentParser()
    args.add_argument("--check",action="store_true",help="compare with committed outputs without writing")
    check=args.parse_args().check
    for file,content in collect().items():
        if check:
            assert read(HERE/file)==content,file
        else:
            (HERE/file).write_text(content,encoding="utf8",newline="\n")
        print(file,sha(content))
