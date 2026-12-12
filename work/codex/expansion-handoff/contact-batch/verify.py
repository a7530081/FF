"""A single build of the approved proposals, using only synthetic offline identities."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="6acba15"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
SUITES=[*batch.SUITES,*[HAND/n for n in ("duty-paired-evidence","duty-reward-quality","duty-physical-entry",
                                         "contact-settlement","contact-complete")]]
PATCHES=[*batch.PATCHES,*[HAND/n for n in ("duty-paired-evidence/paired-objective.patch","duty-reward-quality/quality.patch",
         "duty-physical-entry/physical.patch","contact-settlement/settle.patch","contact-complete/prologue.patch")]]


def render():
    original=batch.SUITES
    try:
        batch.SUITES=SUITES
        first,sep,rest=batch.wrap().partition("namespace Suite8 {")
    finally:
        batch.SUITES=original
    assert sep and first.count(".StoryDutyReward(")>=12 and rest.count(".StoryDutyReward(")==1
    first=first.replace(".StoryDutyReward(",".QualityDutyReward(")
    before="var next=svc.QuestAccept(Op(),70285,1045674);"
    assert first.count(before)==1
    first=first.replace(before,"""var gear=svc.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==wanted.ItemId).ToArray();
        Check(gear.Sum(s=>s.Quantity)==wanted.Count && gear.All(s=>s.Hq==(pick<3)),"70284 reopened quality");
        """+before)
    assert rest.count('File.ReadAllBytes("contacts.json")')==2
    a,b=rest.rsplit('File.ReadAllBytes("contacts.json")',1)
    return first+sep+a+'File.ReadAllBytes("through.json")'+b


def inputs():
    bindings=batch.module(batch.S).bindings()
    paired=batch.module(HAND/"duty-double").pairs()
    contacts=batch.module(HAND/"duty-talk-service").build()[0]
    rewards=batch.module(HAND/"duty-turn-in")
    quality=batch.module(SUITES[9])
    awards=quality.audit()
    assert awards==read(SUITES[9]/"verified.json")["rows"]
    assert next(r["optionalItems"] for r in awards if r["id"]==70284)==[
        dict(item=n,count=2 if i<3 else 3,hq=i<3) for i,n in enumerate([39872,39873,39874,5825])]
    doors=batch.module(SUITES[10]).inputs()[0]
    settle=batch.module(SUITES[11]).cases()[0]
    routes=batch.module(SUITES[12]).cases()
    rewards.BASE=scope.BASE=scope.full.BASE=BASE
    reports=rewards.build()[0]
    cases=batch.objective_cases(bindings)
    traces={r["cfc"]:r for r in cases}
    pairs=[dict(first=traces[p["first"]["cfc"]],second=traces[p["second"]["cfc"]]) for p in paired]
    assert len(reports)==49 and len(doors)==76 and len(settle)==5 and len(routes)==4
    scope.BASE=scope.full.BASE=BASE
    return rewards,{"bindings":bindings,"paired":paired,"cases-1":cases,"cases-4":contacts,"cases-5":reports,
                    "matches":pairs,"cases-9":reports,"rewards":awards,"entries":doors,"contacts":settle,"through":routes}


def run():
    rewards,data=inputs()
    def setup(tree):
        assert scope.extract(tree)==read(batch.S/"scope.json")
        for name,obj in data.items():
            (tree/(name+".json")).write_text(json.dumps(obj),encoding="utf8")
        fixtures=[HAND/"duty-finish/Fixture.cs.in",WORK/"ew-base/70284-service/BeforeChain.cs.in",
                  HAND/"duty-reward-quality/Blocked.cs.in",HAND/"contact-settlement/Fixture.cs.in"]
        for i,path in enumerate(fixtures):
            shutil.copyfile(path,tree/f"src/Reimagined.Runs/TestOnly{i}.cs")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for r in data["through"]:
            q=book[r["quest"]]
            assert q["level"]==r["levelRequired"] and q["requirements"]["previous"]==[r["prior"]]
            assert q["issuer"]["enpcBaseId"]==r["start"]
        prefix=read(WORK/"sb-base/68610-start/verified.json")
        suffix=read(WORK/"sb-base/68610-follow/verified.json")
        assert prefix["quest"]==suffix["quest"]==68610 and prefix["definitionSha256"]==suffix["definitionHash"]
        assert prefix["sha256"]==suffix["sha256"] and prefix["boat"]["sceneCandidate"]==6
        assert [guest["slot"] for guest in prefix["sceneBindings"]["6"]]==[9,7,5,8,6]
        assert prefix["stopBeforeDuty"]["content"]==20055
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as temp:
        root=Path(temp)
        (root/"Probe.cs").write_text(render(),encoding="utf8")
        stack=PATCHES.copy()
        stack[2]=rewards.flight(root)
        result=driver.replay(root,BASE,stack,setup,extra)
    assert list(result)==[s.name for s in SUITES]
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
    record=dict(base=BASE,live=False,registered=False,book=5239,synthetic=True,patches=plans,suites=details,
                reward="QualityDutyReward",legacyControl=result["duty-reward-quality"]["wrongBefore"],
                checks=sum(r["checks"] for r in details))
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(BASE,"patches",len(plans),"suites",len(details),"checks",record["checks"])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
