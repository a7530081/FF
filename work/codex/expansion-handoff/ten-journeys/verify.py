"""Build one isolated project and verify both new journeys against the existing sixteen suites."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import shutil
import subprocess
import sys
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="5a2e1b3"
SB=WORK/"sb-base/68089-combined"
SH=WORK/"shb-base/68848-service"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read


def child(tree):
    # Avoid the two route and duty table modules named audit sharing a module cache.
    assert tree.is_relative_to(HERE) and (tree/"src/Reimagined.Runs").is_dir()
    red=batch.module(SB)
    red.BASE=red.prior.BASE=BASE
    legs=red.join(tree)
    assert legs==read(SB/"verified.json")["legs"]
    (tree/"group-probe.txt").write_text(red.probe(),encoding="utf8")


def wrap(program,i,name,code):
    split="Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(results));"
    assert program.count(split)==1
    a,b=program.split(split)
    parts=code.removeprefix("#nullable enable\n").splitlines()
    imports=[]
    while parts[0].startswith("using ") and parts[0].endswith(";"):
        imports.append(parts.pop(0))
    body,sep,records="\n".join(parts).partition("\nrecord ")
    assert imports and "Console.WriteLine(" in body
    a+=f'Replay("{name}",Suite{i}.Test.Run);\n'
    return a+split+b+"\n"+"\n".join([f"namespace Suite{i} {{",*imports,
        "static class Test { public static void Run(){",body,"}}",sep+records,"}"])


def run():
    prev=batch.module(HAND/"journey-batch")
    prev.previous.BASE=BASE
    old=read(HAND/"journey-batch/verified.json")
    suites=prev.SUITES+[SB,SH]
    layers=list(prev.PATCHES)
    for path in read(SB/"verified.json")["order"]+read(SH/"verified.json")["patches"]:
        if WORK/path not in layers:layers.append(WORK/path)
    assert len(layers)==37 and len(suites)==18
    rewards,data=prev.previous.inputs()
    data["later"]=batch.module(HAND/"contact-journey").prepare()[0]
    data["layout"]=read(WORK/"ew-base/69985-layout/verified.json")["layout"]
    data["seal-cast"]=batch.module(SH).data()[0]
    rewards.BASE=scope.BASE=scope.full.BASE=BASE
    program=prev.render()
    changed=[]
    with TemporaryDirectory(dir=HERE) as temp:
        root=Path(temp)
        def setup(tree):
            # The group quest needs the counters in the loaded catalog, not a second catalog.
            subprocess.run([sys.executable,"-B","-X","utf8",__file__,"--groups",str(tree)],check=True,cwd=tree)
            raw=read(tree/"whole/export/catalog.json")
            book=read(tree/driver.BOOK/"complete.json")
            assert len(book["quests"])==5239 and book["registered"] is False
            for x,y in zip(raw["quests"],book["quests"],strict=True):
                assert x["questId"]==y["questId"]
                if x!=y:changed.append(y["questId"])
            assert 68089 in changed and len(changed)==8
            by_id={q["questId"]:q for q in book["quests"]}
            original={q["questId"]:q for q in raw["quests"]}
            for r in read(HAND/"duty-service/scope.json"):
                q=r["quest"]
                assert sha256(json.dumps(original[q],sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()==r["sha256"]
                assert by_id[q]["enabled"] is False
            for name,obj in data.items():
                (tree/(name+".json")).write_text(json.dumps(obj),encoding="utf8")
            fixtures=[HAND/"duty-finish/Fixture.cs.in",WORK/"ew-base/70284-service/BeforeChain.cs.in",
                      HAND/"duty-reward-quality/Blocked.cs.in",HAND/"contact-settlement/Fixture.cs.in"]
            for i,path in enumerate(fixtures):
                shutil.copyfile(path,tree/f"src/Reimagined.Runs/TestOnly{i}.cs")
            bridge=(tree/"group-probe.txt").read_text(encoding="utf8")
            code=wrap(program,16,SB.name,bridge)
            code=wrap(code,17,SH.name,(SH/"Probe.cs").read_text(encoding="utf8"))
            (root/"Probe.cs").write_text(code,encoding="utf8")
        stack=layers.copy()
        stack[2]=rewards.flight(root)
        extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
               driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
        result=driver.replay(root,BASE,stack,setup,extra)
    assert list(result)==[d.name for d in suites]
    details=[]
    for d in suites:
        expected=read(d/"verified.json")["result"]
        additional=4 if d.name=="70284-service" else 0
        expected["checks"]+=additional
        seen=result[d.name]
        assert seen==expected,(d.name,[k for k in seen if seen[k]!=expected.get(k)])
        details.append(dict(directory=d.relative_to(WORK).as_posix(),checks=seen["checks"],extraChecks=additional,
                       resultDigest=sha256(json.dumps(seen,sort_keys=True).encode()).hexdigest()))
    plans=[dict(patch=p.relative_to(WORK).as_posix(),sha256LF=sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
           for p in layers]
    assert old["patches"]==plans[:21] and old["suites"]==details[:16]
    record=dict(base=BASE,live=False,registered=False,book=5239,synthetic=True,patches=plans,suites=details,
                counters=sorted(changed),checks=sum(r["checks"] for r in details))
    assert record["checks"]==27621
    prior=read(HAND/"journey-batch/coverage.json")["rows"]
    for r in prior:
        if r["id"] in (68089,68848):
            proof=result[SB.name if r["id"]==68089 else SH.name]
            assert r["status"]=="open" and proof["following"]==(68498 if r["id"]==68089 else 68849)
            r.update(next=proof["following"],status="full",detail=f'接取至另接 {proof["following"]}（1 條）')
    record["totals"]={k:sum(r["status"]==k for r in prior) for k in ("full","end","open")}
    assert record["totals"]==dict(full=10,end=41,open=11) and sum(len(r["duties"]) for r in prior)==73
    record["quests"]=prior
    (HERE/"verified.json").write_text(json.dumps(record,indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    print(BASE,len(plans),len(details),record["checks"],record["totals"],record["counters"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    if len(sys.argv)==3 and sys.argv[1]=="--groups":child(Path(sys.argv[2]).resolve())
    else:run()
