"""Exercise 49 report-stage paths in an offline, unregistered copy with real catalogs."""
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
BASE="e65c1ab"
sys.path.insert(0,str(SERVICE))
import scope
from scope import driver,read
scope.full.BASE=BASE
spec=importlib.util.spec_from_file_location("duty_binding",SERVICE/"verify.py")
svc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(svc)


def build():
    incoming=read(HAND/"duty-receivers/verified.json")
    wind=read(HAND/"duty-aether/verified.json")
    gains={r["quest"]:r for r in wind["rows"]+wind["open"]}
    links={r["quest"]:r for r in svc.bindings() if r["afterType"]=="report"}
    eligible={r["quest"] for r in incoming["rows"]}
    assert len(eligible)==42 and len(links)==49 and len(gains)==11
    rows=[]
    cases=[]
    for row in incoming["rows"]+incoming["open"]:
        q=row["quest"]
        b=links.pop(q)
        assert (b["stage"],b["cfc"],b["after"])==(row["sourceSeq"],row["cfc"],255)
        assert (row["extra"]==2)==(q in gains)
        gain=gains.get(q,{})
        ok=q in eligible
        if ok:
            fields=[b[k] for k in ("stage","cfc","content","zone")]
            fields+=[row[k] for k in ("slot","npc","area","level","scene","needsZero","gil","mandatoryCount","optionalCount")]
            rows.append(f'        [{q}]=new('+','.join(map(json.dumps,fields))+'),')
        cases.append(dict(**b,npc=row["npc"],receiverSlot=row["slot"],receiverArea=row["area"],
                          level=row["level"] or 0,scene=row.get("scene") or 0,needsZero=row["needsZero"],
                          wind=gain.get("zone",0),required=gain.get("required",0),eligible=ok))
    assert not links
    return cases,rows


def flight(tmp):
    # The original ClientTravel checkout can have CRLF. Preserve its hunk context.
    target="src/Reimagined.Runs/ClientTravel.cs"
    with zipfile.ZipFile(io.BytesIO(subprocess.check_output(
          ["git","archive","--format=zip",BASE,target],cwd=driver.ROOT))) as z:
        crlf=b"\r\n" in z.read(target)
    content=(HAND/"flight-currents/flight-currents.patch").read_bytes().replace(b"\r\n",b"\n")
    at=content.index(b"diff --git ",10)
    hunk=content[:at]
    if crlf:
        hunk=b"".join(line.replace(b"\n",b"\r\n") if line[:1] in (b"+",b"-",b" ") and
                      not line.startswith((b"+++",b"---")) else line for line in hunk.splitlines(keepends=True))
    path=Path(tmp)/"flight.patch"
    path.write_bytes(hunk+content[at:])
    return path


def main():
    cases,rows=build()
    def setup(tree):
        assert scope.extract(tree)==read(SERVICE/"scope.json")
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/TurnInFixture.cs")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    patch=driver.patch(HERE,"turn-in.patch","DutyTurnIn.cs.in",rows)
    with TemporaryDirectory(dir=HERE) as tmp:
        r=driver.replay(HERE,BASE,[SERVICE/"duty-service.patch",patch,flight(tmp)],setup,extra)
    assert len({p["id"] for p in r["paths"] if p["paid"]})==42 and r["held"]==7 and r["winds"]==9
    proof=dict(base=BASE,live=False,synthetic=True,registered=False,bookRows=5239,result=r)
    (HERE/"verified.json").write_text(json.dumps(proof,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in r.items() if k!="paths"})


if __name__=="__main__":
    main()
