from pathlib import Path
from tempfile import TemporaryDirectory
from difflib import unified_diff
import sys
import json
import shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="c44ebcd"


def award():
    source=HAND/"duty-reward-quality/quality.patch"
    old=[s[1:] for s in source.read_text(encoding="utf8").splitlines()[5:]]
    at=next(i for i,s in enumerate(old) if "[68856]=" in s)
    new=old[:at]+["        [68848]=new(4493,400,[],[]),"]+old[at:]
    target="src/Reimagined.Runs/QualityDuty.cs"
    lines=[f"diff --git a/{target} b/{target}",*unified_diff(old,new,"a/"+target,"b/"+target,n=3,lineterm="")]
    file=HERE/"amount.patch"
    body="\n".join(lines)+"\n"
    if file.exists():assert file.read_text(encoding="utf8")==body
    else:file.write_text(body,encoding="utf8",newline="\n")
    return file


def data():
    rc=read(HERE.parent/"68848-receiver/verified.json")
    intro=read(HERE.parent/"68848-intro/verified.json")
    g=rc["candidate"]
    assert g["definitionLevel"] is None and g["marker"]==8004087
    assert [g[k] for k in ("npc","level","area","slot","layer","layerSet","boundNpc","boundLevel","boundSlot")]==[
        1031669,8051701,816,18,242995,154387,1029166,7921806,19]
    assert rc["fieldCurrent"]["quest"]==0 and rc["nextQuest"]["distanceFromTarget"]<1
    q,=[r for r in read(HAND/"duty-receivers/verified.json")["open"] if r["quest"]==68848]
    assert q["definitionHash"]==g["definitionHash"] and q["reason"]=="marker-is-area" and q["gil"]==4493
    assert q["extra"]==q["mandatoryCount"]==q["optionalCount"]==0 and q["rewardPC"]==1133
    leg,=[r for r in batch.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==68848]
    assert [leg[k] for k in ("stage","cfc","zone","slot","area","areaSlot","content")]==[2,649,821,11,816,17,65]
    assert leg["obj"]==dict(zone=816,level=7929754,eobj=2009829,handler=853993,arraySlot=0,guide=1900746)
    assert leg["expected"]==dict(scene=8,method="LogMessageContentOpen",content=65,image=743)
    assert 68848 in read(HAND/"duty-aether/verified.json")["noLink"]
    tc=batch.module(HAND/"duty-stage-links").u.native("Quest",{68848},{"ExpFactor","OtherReward","GilReward"})
    assert tc[68848]==dict(ExpFactor=400,OtherReward=0,GilReward=4493)
    assert intro["layout"]["layerSet"]==154387 and intro["layout"]["lgbSha256"]==rc["layout"]["lgbSha256"]
    placed=intro["layout"]["placements"]
    for level,n,layer in [(8052484,1030535,242989),(7921804,1029162,242995),(7929754,2009829,242995),
                          (7929755,2009828,242995),(8004112,1029163,243022),(8004113,1029164,243022)]:
        spot=placed[str(level)]
        assert (spot["object"],spot["layer"])==(n,layer)
    door=intro["firstDoor"]
    assert [door[k] for k in ("stage","eobj","level","area","slot","sceneCandidate")]==[1,2009828,7929755,816,5,8]
    assert intro["gate"]["UI8AL"]==0 and intro["gate"]["bit1"] is False
    assert intro["duty"]["cfc"]==649 and intro["sideHints"]["issuer"]==1030838
    assert intro["issuers"][0]["definitionHash"]==g["definitionHash"]
    assert [p["callbacks"]["acceptedPC"] for p in intro["issuers"]]==[1167,68]
    def fmt(a):
        return "new("+",".join(map(json.dumps,a.values()))+")"
    casts=[]
    lines=[]
    for src in intro["issuers"]:
        q=src["quest"]
        assert src["minimumLevel"]==73 and src["category"]==142 and src["slot"] is None and src["prev"]==q-1
        assert (src["offerScene"],src["acceptedScene"])==(0,1)
        issuer=dict(id=src["npc"],level=src["level"],area=src["area"],slot=None)
        group=[dict(id=g["npc"],level=g["boundLevel"],area=src["area"],slot=g["slot"])
               for g in src["otherListeners"] if g["boundLevel"] is not None]
        casts.append(group)
        lines.append(f'        [{q}]=({fmt(issuer)},['+','.join(map(fmt,group))+f'],{q-1}),')
    assert [len(c) for c in casts]==[0,2]
    return casts,lines


def main():
    casts,rows=data()
    own=driver.patch(HERE,"seal.patch","SealJourney.cs.in",rows)
    prior=read(HAND/"contact-complete/verified.json")["patches"]
    flight=batch.module(HAND/"duty-turn-in")
    flight.BASE=scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        books={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        q=books[68848]
        assert q["receiver"]["territoryId"] is None and q["receiver"]["levelRow"] is None
        assert q["receiver"]["enpcBaseId"]==1031669 and q["requirements"]["previous"]==[68847]
        assert q["level"]==books[68849]["level"]==73 and books[68849]["requirements"]["previous"]==[68848]
        (tree/"seal-cast.json").write_text(json.dumps(casts),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/TestOnly.cs")
    original=HAND/"flight-currents/flight-currents.patch"
    stack=[WORK/p for p in prior]+[original,award(),own]
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as folder:
        flightPatch=flight.flight(Path(folder))
        result=driver.replay(HERE,BASE,[flightPatch if p==original else p for p in stack],setup,extra)
    assert result["following"]==68849 and result["gil"]==4493 and result["wind"]==0
    out=dict(base=BASE,live=False,registered=False,synthetic=True,patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
