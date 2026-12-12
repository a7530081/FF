"""Build one isolated project and verify 46 conditional duty quests, comparing the first 48 suites to the previous snapshot."""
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
BASE="cad0c9d"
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
    before=read(HAND/"ten-journeys/verified.json")
    direct=HAND/"direct-start"
    walks=[WORK/f"{exp}-base/{n}-service" for exp,n in (("hw",67153),("hw",67183),("hw",67196),("sb",68500))]
    sys.path.insert(0,str(walks[1]))
    import single
    import walking
    suites+=[direct,*walks]
    for d in [direct,*walks]:
        for p in read(d/"verified.json")["patches"]:
            if WORK/p not in layers:layers.append(WORK/p)
    prev16=read(HAND/"sixteen-journeys/verified.json")
    more=[WORK/f"hw-base/{n}-service" for n in (67205,67768)]
    for folder in more:
        for p in read(folder/"verified.json")["patches"]:
            if WORK/p not in layers:layers.append(WORK/p)
    suites+=more
    prev18=read(HAND/"eighteen-journeys/verified.json")
    dragon=WORK/"hw-base/67780-service"
    batch.module(dragon).prepare()
    for p in read(dragon/"verified.json")["patches"]:
        if WORK/p not in layers:layers.append(WORK/p)
    suites.append(dragon)
    assert len(layers)==46 and len(suites)==26
    prev20=read(HAND/"twenty-journeys/verified.json")
    extra_ids=[67878,67881,67890,68005,68060,68068,68080,68680]
    current=[WORK/f"{'hw' if n<68000 else 'sb'}-base/{n}-service" for n in extra_ids]
    suites+=current
    for d in current:
        record=read(d/"verified.json")
        assert record["live"] is record["registered"] is False and record["synthetic"] is True
        for p in record["patches"]:
            if WORK/p not in layers:layers.append(WORK/p)
    assert len(layers)==54 and len(suites)==34
    prev28=read(HAND/"twenty-eight-journeys/verified.json")
    prev34=read(HAND/"thirty-four-journeys/verified.json")
    prev36=read(HAND/"thirty-six-journeys/verified.json")
    prev40=read(HAND/"forty-journeys/verified.json")
    prev42=read(HAND/"forty-two-journeys/verified.json")
    added_ids=[68836,68856,68876,69157,69305,69314,69547,69598,69913,69945,70128,70133,70210,70278,70430,70445,70462,70782]
    added=[WORK/f"{'shb' if n<69913 else 'ew' if n<70430 else 'dt'}-base/{n}-service" for n in added_ids]
    suites+=added
    for d in added:
        record=read(d/"verified.json")
        assert record["live"] is record["registered"] is False and record["synthetic"] is True
        for p in record["patches"]:
            if WORK/p not in layers:layers.append(WORK/p)
    assert len(layers)==78 and len(suites)==52
    rewards,data=prev.previous.inputs()
    probes={}
    for d in added:
        if (d/"Probe.cs").exists():
            probes[d.name]=(d/"Probe.cs").read_text(encoding="utf8")
        else:
            mod=batch.module(d)
            spec=mod.route()
            assert spec==read(d/"verified.json")["itinerary"]
            data[d.name]=spec
            generate=mod.program if spec["quest"] in (69314,69547,70128,70133,70210,70430,70462) else mod.objectives.program
            probes[d.name]=generate(spec).replace('"walk.json"',f'"{d.name}.json"')
    city=WORK/"sb-base/68060-service"
    data[city.name]=batch.module(city).route()
    assert data[city.name]==read(city/"verified.json")["itinerary"]
    data["finale"]=batch.module(more[0]).prepare()[0]
    batch.module(more[1]).prepare()
    data["direct"]=batch.module(direct).prepare()[0]
    data["parent-walk"]=[r for r in walking.prior.cases() if r["quest"]==67152]
    for d in walks:
        spec=batch.module(d).route()
        assert spec==read(d/"verified.json")["itinerary"]
        data[d.name]=spec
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
                      HAND/"duty-reward-quality/Blocked.cs.in",HAND/"contact-settlement/Fixture.cs.in",
                      WORK/"shb-base/68836-service/Fixture.cs.in",WORK/"ew-base/69913-service/Fixture.cs.in"]
            for i,path in enumerate(fixtures):
                shutil.copyfile(path,tree/f"src/Reimagined.Runs/TestOnly{i}.cs")
            bridge=(tree/"group-probe.txt").read_text(encoding="utf8")
            code=wrap(program,16,SB.name,bridge)
            code=wrap(code,17,SH.name,(SH/"Probe.cs").read_text(encoding="utf8"))
            code=wrap(code,18,direct.name,(direct/"Probe.cs").read_text(encoding="utf8"))
            for i,d in enumerate(walks,19):
                generator=walking.program if i==19 else single.program
                probe=generator(data[d.name]).replace('"walk.json"',f'"{d.name}.json"')
                probe=probe.replace("complete-{id}-{pick}","parent-walk-{id}-{pick}").replace('"contacts.json"','"parent-walk.json"')
                code=wrap(code,i,d.name,probe)
            for i,d in enumerate(more,23):
                code=wrap(code,i,d.name,(d/"Probe.cs").read_text(encoding="utf8"))
            code=wrap(code,25,dragon.name,(dragon/"Probe.cs").read_text(encoding="utf8"))
            for i,d in enumerate(current,26):
                if d==city:
                    probe=single.program(data[d.name]).replace('"walk.json"',f'"{d.name}.json"')
                else:
                    probe=(d/"Probe.cs").read_text(encoding="utf8")
                code=wrap(code,i,d.name,probe)
            for i,d in enumerate(added,34):
                code=wrap(code,i,d.name,probes[d.name])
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
    assert prev20["patches"]==plans[:46] and prev20["suites"]==details[:26]
    assert prev20["checks"]==31311
    assert prev28["patches"]==plans[:54] and prev28["suites"]==details[:34] and prev28["checks"]==37865
    assert prev34["patches"]==plans[:61] and prev34["suites"]==details[:40] and prev34["checks"]==38896
    assert prev36["patches"]==plans[:64] and prev36["suites"]==details[:42] and prev36["checks"]==39626
    assert prev40["patches"]==plans[:70] and prev40["suites"]==details[:46] and prev40["checks"]==41632
    assert prev42["patches"]==plans[:72] and prev42["suites"]==details[:48] and prev42["checks"]==42808
    assert record["checks"]==prev28["checks"]+sum(read(d/"verified.json")["result"]["checks"] for d in added)
    assert prev18['patches']==plans[:45] and prev18['suites']==details[:25]
    assert prev16["patches"]==plans[:43] and prev16["suites"]==details[:23]
    assert before["patches"]==plans[:37] and before["suites"]==details[:18]
    prior=read(HAND/"journey-batch/coverage.json")["rows"]
    for r in prior:
        if r["id"] in (68089,68848):
            proof=result[SB.name if r["id"]==68089 else SH.name]
            assert r["status"]=="open" and proof["following"]==(68498 if r["id"]==68089 else 68849)
            r.update(next=proof["following"],status="full",detail=f'接取至另接 {proof["following"]}（1 條）')
    assert [r["status"] for r in prior]==[r["status"] for r in before["quests"]]
    paths=result[direct.name]["paths"]
    for row in prior:
        n=row["id"]
        related=[p for p in paths if p["id"]==n]
        if n in (67153,67183,67196,68500):
            seen=result[f"{n}-service"]
            assert seen["next"]==n+1 and seen["wins"]==seen["returns"]==(2 if n==67153 else 1)
            related=[dict(following=seen["next"])]
        if related:
            assert row["status"]=="end" and all(p["following"]==n+1 for p in related)
            row.update(next=n+1,status="full",detail=f'接取至另接 {n+1}（{len(related)} 條）')
    assert [r["status"] for r in prior]==[r["status"] for r in prev16["quests"]]
    for r in prior:
        n=r["id"]
        if n not in (67205,67768):continue
        new,paths=(67692,2) if n==67205 else (67769,3)
        assert r["status"]=="end" and result[f"{n}-service"]["following"]==paths
        r.update(next=new,status="full",detail=f"條件重播至另接 {new}（{paths} 條，缺實際受理）")
    assert len(prior)==len({r["id"] for r in prior})==62 and all(not r["live"] for r in prior)
    assert prior==prev18["quests"]
    assert result[dragon.name]["following"]==18 and result[dragon.name]["wins"]==36
    for r in prior:
        n=r["id"]
        if n not in (67780,67781):continue
        assert r["status"]=="end"
        r.update(next=n+1,status="full",detail=f"兩件連續條件重播至另接 {n+1}（18 組）")
    assert prior==prev20["quests"]
    paths={67878:1,67881:1,67890:2,68005:4,68060:1,68068:12,68080:20,68680:1}
    assert list(paths)==extra_ids
    for r in prior:
        n=r["id"]
        if n not in paths:continue
        count=paths[n]
        seen=result[f"{n}-service"]
        assert r["status"]=="end" and seen["checks"]>seen["denied"]>0
        if n==68060:
            assert seen["next"]==68061 and seen["wins"]==seen["returns"]==1 and seen["gil"]==4583
        else:
            assert seen["paid"]==count
            assert seen["following"]==(n+1 if n in (67878,68680) else count)
            if n in (67890,68080):assert seen["secondPaid"]==count
            if n in (67881,68068):assert seen["next"]==n+1
        r.update(next=n+1,status="full",detail=f"條件重播至另接 {n+1}（{count} 組）")
    assert prior==prev28["quests"]
    for r in prior:
        n=r["id"]
        if n not in added_ids:continue
        seen=result[f"{n}-service"]
        assert r["status"]=="end" and seen["checks"]>seen["denied"]>0
        count={69314:2,69598:3,69913:3,69945:4,70133:2,70210:3,70278:3,70782:6}.get(n,1)
        if n==68836:assert seen["following"]==68837 and seen["prior"]==2 and seen["paid"]==1
        elif n==69913:assert seen["paid"]==seen["following"]==seen["wins"]==seen["returned"]==3 and seen["targets"]==18
        elif n==69305:assert seen["wins"]==seen["paid"]==seen["returned"]==seen["following"]==1 and seen["targets"]==6
        elif n==70445:assert seen["paid"]==seen["following"]==seen["wins"]==seen["returned"]==1 and seen["current"]==2818429 and seen["targets"]==6 and seen["gil"]==1343
        elif n==70782:assert seen["paid"]==seen["following"]==seen["trades"]==seen["wins"]==6 and seen["grants"]==18 and len(set(seen["picks"]))==4 and sorted(seen["orders"])==["012","021","102","120","201","210"]
        else:assert seen["wins"]==seen["returns"]==count and seen["next"]==n+1
        if n==70430:assert seen["gil"]==4055 and seen["visited"]==[1,2,3,4,5,255]
        if n==70462:assert seen["gil"]==3000 and seen["actions"]==seen["questions"]==1 and seen["visited"]==[1,2,3,4,255]
        if n==69945:assert seen["prizes"]==[5765,5766,5770,5825] and seen["paid"]==seen["following"]==4
        if n==70210:assert seen["prizes"]==[44275,44276,44277] and seen["actions"]==3
        if n==70278:assert seen["prizes"]==[33918,33919,33920] and seen["following"]==seen["paid"]==3
        if n==70133:assert seen["visited"]==[1,2,3,4,255]*2 and seen["questions"]==2
        if n in (69547,70128):assert seen["visited"]==[1,2,3,4,5,255]
        if n==69598:assert seen["prizes"]==[26728,26729,26730] and seen["paid"]==seen["following"]==3
        r.update(next=n+1,status="full",detail=f"條件重播至另接 {n+1}（{count} 組）")
    for expected,observed in zip(prev42["quests"],prior,strict=True):
        if expected["id"] not in (70430,70445,70462,70782):assert observed==expected
        else:assert expected["status"]=="end" and observed["status"]=="full"
    record["byEra"]={k:{s:sum(r["status"]==s and r["era"]==k for r in prior)
                            for s in ("full","end","open")} for k in ("hw","sb","shb","ew","dt")}
    record["totals"]={k:sum(r["status"]==k for r in prior) for k in ("full","end","open")}
    assert record["totals"]==dict(full=46,end=5,open=11) and sum(len(r["duties"]) for r in prior)==73
    record["quests"]=prior
    names={"hw":"蒼天","sb":"紅蓮","shb":"漆黑","ew":"曉月","dt":"黃金"}
    categories={"full":"條件式整段","end":"只驗末段","open":"缺證"}
    lines=["# 62 件副本主線的逐件證據","",
           "一件任務可有多場副本。以下為合成宿主的離線驗證狀態，實機全數待驗。",
           "","|資料片|站|任務|CFC|進度|已核對或仍缺的條件|","|---|---:|---|---|---|---|"]
    for r in sorted(prior,key=lambda r:(list(names).index(r["era"]),r["station"])):
        cfcs="、".join(str(d["cfc"]) for d in r["duties"])
        lines.append(f'|{names[r["era"]]}|{r["station"]}|{r["id"]} {r["name"]}|{cfcs}|{categories[r["status"]]}|{r["detail"]}|')
    (HERE/"quests.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    (HERE/"verified.json").write_text(json.dumps(record,indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    print(BASE,len(plans),len(details),record["checks"],record["totals"],record["counters"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    if len(sys.argv)==3 and sys.argv[1]=="--groups":child(Path(sys.argv[2]).resolve())
    else:run()
