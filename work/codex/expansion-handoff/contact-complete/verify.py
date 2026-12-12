"""Verify four full service routes. No client calls, real saves or live events."""
from pathlib import Path
import json
import shutil
import sys
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="e16aa51"
contacts=batch.module(HAND/"contact-settlement")
entry=batch.module(HAND/"duty-physical-entry")


def cases():
    records,_=contacts.cases()
    doors,_=entry.inputs()
    raw=read(HAND/"contact-duty-intro/verified.json")
    first={r["quest"]:r for r in raw["quests"]}
    late=read(WORK/"dt-base/70907-start/verified.json")
    after={r["quest"]:r for r in read(HAND/"contact-receivers/verified.json")["rows"]}
    traces={r["cfc"]:r for r in batch.objective_cases(batch.module(HAND/"duty-service").bindings())}
    assert raw["rejectedMessage"]==dict(quest=68025,scene=4,content=20004,cfc=59,zone=292)
    assert late["quest"]==70907 and late["sha256"]==after[70907]["sha256"]
    assert [v["actor"] for n in ("1","8") for v in late["bindings"][n]]==[*range(1054570,1054576),*range(1054577,1054583)]
    assert [r["scene"] for r in late["opens"]]==[8,22]
    out=[]
    for r in records:
        if not r["ok"]:continue
        q=r["quest"]
        group=[v for v in doors if v["quest"]==q and v["located"]]
        if q==70907:
            p=late["accept"]
            head=dict(prior=p["previous"],levelRequired=p["minLevel"],start=p["actor"],startLevel=p["level"],startZone=p["zone"])
            for d,w in zip(group,late["entrances"],strict=True):
                assert (d["cfc"],d["obj"]["level"],d["obj"]["eobj"],d["obj"]["guide"])==(w["cfc"],w["level"],w["eobj"],w["instanceGuide"])
        else:
            p=first[q]
            assert p["sha256"]==after[q]["sha256"] and p["duty"]["cfc"]==r["cfc"]
            head=dict(prior=p["previous"],levelRequired=p["minimumLevel"],start=p["actor"],startLevel=p["issuerLevel"],startZone=p["territory"])
            # Choose the physical entry in the observed prologue zone. Leave the other 86 path available in the generic table.
            group=[v for v in group if v["obj"]["zone"]==p["steps"][str(r["stage"])]["territory"]]
            assert len(group)==1
        for door in group:
            proof=traces[door["cfc"]]
            door.update(candidate=proof["candidate"],todo=proof["todo"],texts=proof["texts"])
        assert group[-1]["stage"]==r["stage"]
        out.append(dict(**r,**head,legs=group))
    assert len(out)==4 and sum(len(r["legs"]) for r in out)==5
    return out


def main():
    records=cases()
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        contacts.data(tree,records)
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/PrerequisiteFixture.cs")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for r in records:
            q=book[r["quest"]]
            assert q["level"]==r["levelRequired"] and q["requirements"]["previous"]==[r["prior"]]
            assert q["issuer"]["enpcBaseId"]==r["start"]
    lines=(HERE/"ContactPrologue.cs.in").read_text(encoding="utf8").rstrip().splitlines()
    target="src/Reimagined.Runs/ContactPrologue.cs"
    patch=HERE/"prologue.patch"
    patch.write_text("\n".join([f"diff --git a/{target} b/{target}","new file mode 100644","--- /dev/null",
                "+++ b/"+target,f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])+"\n",encoding="utf8",newline="\n")
    stack=contacts.stack()+[HAND/"duty-physical-entry/physical.patch",HAND/"duty-evidence/objective-win.patch",
           HAND/"duty-admission/admission.patch",HAND/"duty-paired-evidence/paired-objective.patch",patch]
    result=driver.replay(HERE,BASE,stack,setup,contacts.extra())
    assert len(result["paths"])==8 and result["wins"]==9 and result["returns"]==9
    out=dict(base=BASE,live=False,registered=False,synthetic=True,patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
