"""Extend the 13-suite delivery with three independently authored probes, without changing any previous file."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="8f2b425"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read

previous=batch.module(HAND/"contact-batch")
EXTRA=[WORK/"ew-base/69985-layout",HAND/"contact-sequel",HAND/"contact-journey"]
SUITES=previous.SUITES+EXTRA
PATCHES=previous.PATCHES+[EXTRA[0]/"layout.patch",EXTRA[1]/"awards.patch",EXTRA[1]/"later.patch",EXTRA[2]/"journey.patch"]


def render():
    # The earlier wrapper keeps both the quality-aware handler and the legacy control.
    program=previous.render()
    split="Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(results));"
    assert program.count(split)==1
    before,after=program.split(split)
    for i,d in enumerate(EXTRA,len(previous.SUITES)):
        raw=(d/"Probe.cs").read_text(encoding="utf8")
        code=raw.removeprefix("#nullable enable\n")
        if i>13:
            assert code.count('File.ReadAllBytes("contacts.json")')==1
            code=code.replace('File.ReadAllBytes("contacts.json")','File.ReadAllBytes("later.json")')
        code=code.replace('Path.GetFullPath($"',f'Path.GetFullPath($"suite-{i}-')
        lines=code.splitlines()
        imports=[]
        while lines[0].startswith("using ") and lines[0].endswith(";"):
            imports.append(lines.pop(0))
        cmd,sep,defs="\n".join(lines).partition("\nrecord ")
        assert imports and sep and "Console.WriteLine(" in cmd
        before+=f'Replay("{d.name}",Suite{i}.Test.Run);\n'
        after+="\n"+"\n".join([f"namespace Suite{i} {{",*imports,"static class Test { public static void Run(){",
                              cmd,"}}",sep+defs,"}"])
    return before+split+after


def run():
    previous.BASE=BASE
    rewards,data=previous.inputs()
    later,rows=batch.module(EXTRA[2]).prepare()
    assert all("+"+s+"\n" in (EXTRA[2]/"journey.patch").read_text(encoding="utf8") for s in rows)
    layout=read(EXTRA[0]/"verified.json")
    assert layout["level"] is None and layout["admits"] is False and layout["progresses"] is False
    data.update(later=later,layout=layout["layout"])
    rewards.BASE=scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(batch.S/"scope.json")
        for name,obj in data.items():
            (tree/(name+".json")).write_text(json.dumps(obj),encoding="utf8")
        fixtures=[HAND/"duty-finish/Fixture.cs.in",WORK/"ew-base/70284-service/BeforeChain.cs.in",
                  HAND/"duty-reward-quality/Blocked.cs.in",HAND/"contact-settlement/Fixture.cs.in"]
        for i,path in enumerate(fixtures):
            shutil.copyfile(path,tree/f"src/Reimagined.Runs/TestOnly{i}.cs")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for r in data["through"]+data["later"]:
            q=book[r["quest"]]
            assert q["level"]==r["levelRequired"] and q["requirements"]["previous"]==[r["prior"]]
            assert q["issuer"]["enpcBaseId"]==(r["start"] if "start" in r else r["actions"][0]["person"]["npc"])
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as temp:
        root=Path(temp)
        (root/"Probe.cs").write_text(render(),encoding="utf8")
        stack=PATCHES.copy()
        stack[2]=rewards.flight(root)
        result=driver.replay(root,BASE,stack,setup,extra)
    assert list(result)==[d.name for d in SUITES]
    old=read(HAND/"contact-batch/verified.json")
    details=[]
    for d in SUITES:
        expected=read(d/"verified.json")["result"]
        additional=4 if d.name=="70284-service" else 0
        expected["checks"]+=additional
        observed=result[d.name]
        assert observed==expected,(d.name,[key for key in observed if observed[key]!=expected.get(key)])
        details.append(dict(directory=d.relative_to(WORK).as_posix(),checks=observed["checks"],extraChecks=additional,
                            resultDigest=sha256(json.dumps(observed,sort_keys=True).encode()).hexdigest()))
    plans=[dict(patch=p.relative_to(WORK).as_posix(),sha256LF=sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
           for p in PATCHES]
    assert old["patches"]==plans[:17] and old["suites"]==details[:13]
    record=dict(base=BASE,live=False,registered=False,book=5239,synthetic=True,patches=plans,suites=details,
                checks=sum(r["checks"] for r in details),archiveHits=result["contact-journey"]["archiveHits"])
    assert record["checks"]==27194 and record["archiveHits"]==7
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(BASE,"patches",len(plans),"suites",len(details),"checks",record["checks"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
