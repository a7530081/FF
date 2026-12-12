"""Exercise 13 conversations in an offline, unregistered copy with real catalogs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
SERVICE=HAND/"duty-service"
BASE="f383b35"
sys.path.insert(0,str(SERVICE))
import scope
from scope import driver,read
scope.full.BASE=BASE
spec=importlib.util.spec_from_file_location("duty_binding",SERVICE/"verify.py")
svc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(svc)


def build():
    rows=read(HAND/"duty-post-talk/verified.json")["rows"]
    links={r["quest"]:r for r in svc.bindings() if r["afterType"]=="talk"}
    assert len(links)==len(rows)==13
    gates=[]
    cases=[]
    for r in rows:
        q=r["quest"]
        b=links.pop(q)
        assert (r["stage"],r["cfc"],r["previousArea"])==(b["after"],b["cfc"],b["area"])
        sc=r["scene"]
        guests=[dict(binding=int(name.split("_")[-1]),level=l,npc=n,slot=s)
                for name,l,n,s in r["extra"].get("bindings",[])]
        candidate=r["listener"]["condition"] and sc["mode"]!="cutsceneOnly"
        assert candidate==(q not in (67176,70415,69190))
        row=dict(**b,npc=r["npc"],level=r["level"],place=r["zone"],contact=r["listener"]["slot"],
                 scene=sc["number"],needsZero=r["needsSeqZero"],choice=r["extra"].get("choice",False),
                 speaker=r["extra"].get("sceneActor"),guests=guests,following=r["nextStage"],
                 kind=r["nextKind"],candidate=candidate)
        if candidate:
            assert r["accept"]["pc"] and r["announce"]["pc"] and not r["directReward"]
            fields="stage cfc content zone after following npc level place contact scene needsZero choice speaker"
            group="["+",".join("new("+",".join(map(str,g.values()))+")" for g in guests)+"]"
            gates.append(f'        [{q}]=new('+','.join(json.dumps(row[k]) for k in fields.split())+','+group+'),')
        cases.append(row)
    assert not links and len(gates)==10
    return cases,gates


def main():
    cases,gates=build()
    def setup(tree):
        assert scope.extract(tree)==read(SERVICE/"scope.json")
        pred=tree/"tools/quest_post_talk/post_talk.py"
        assert pred.is_file()
        spec=importlib.util.spec_from_file_location("post_predicate",pred)
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for r in cases:
            v=mod.accepts(r["quest"],r["after"],r["npc"],r["level"],r["place"],r["contact"],0,False,
                          enabled=True,seq_zero=0)
            assert (v is True)==(r["quest"] not in (67176,70415))
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/ContactFixture.cs")
    patch=driver.patch(HERE,"contact.patch","DutyContact.cs.in",gates)
    result=driver.replay(HERE,BASE,[SERVICE/"duty-service.patch",HAND/"duty-post-talk/post-talk.patch",patch],
                         setup,["data/jobs",driver.BOOK/"quest-exp.json"])
    assert result["moved"]==10 and result["blocked"]==3
    data=dict(base=BASE,registered=False,live=False,synthetic=True,result=result)
    (HERE/"verified.json").write_text(json.dumps(data,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    main()
