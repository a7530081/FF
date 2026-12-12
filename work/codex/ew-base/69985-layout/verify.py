"""Generate a disabled history matcher and replay once with the unchanged Level proposal."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="c55e86f"
sys.dont_write_bytecode=True
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,read


def inputs():
    gap=read(HERE.parent/"69985-gap/verified.json")
    ep=gap["entrance"]
    place=gap["placements"]["9062515"]
    layout=gap["files"]["956"]
    fields=("quest","stage","cfc","content","instanceZone","slot","handler","arraySlot","guide","eobj")
    assert tuple(ep[k] for k in fields)==(69985,2,786,81,978,17,854520,0,1900790,2012742)
    assert ep["source"]=="LGB" and ep["admit"] is False and ep["runtime"]=="OPEN"
    assert ep["level"] is None and place["level"] is None and not gap["levelHits"]
    assert (place["instance"],place["zone"],place["layer"],place["layerSet"],place["kind"],place["object"]) == (
        9062515,956,263336,257097,45,2012742)
    assert all(ep[k]==place[k] for k in ("instance","zone","layer","layerSet","position"))
    assert place["layerName"]=="QST_AktKmf111_001" and place["entryIndex"]==23 and place["objectOffset"]==67724
    assert gap["receiver"]["status"]=="OPEN"
    assert layout["lgb"]=="bg/ex4/03_kld_k5/fld/k5f1/level/planevent.lgb"
    assert layout["lgbSha256"]=="dfcc4f46e33604c395c9618f47c041a5e6079d6aa40c0d78c6238e65efb2f610"
    assert layout["layerSet"]==place["layerSet"]
    assert place["position"]==[-238.25830078125,-221.5126953125,341.30621337890625]
    dawn=read(HAND/"duty-dawn-bindings/verified.json")
    old,=[r for r in dawn["chains"] if not r["located"]]
    assert old["level"] is None and old["zone"] is None and all(old[k]==ep[k] for k in fields)
    physical=batch.module(HAND/"duty-physical-entry")
    entries,lines=physical.inputs()
    assert len(entries)==76 and sum(e["located"] for e in entries)==75
    original=(HAND/"duty-physical-entry/physical.patch").read_text(encoding="utf8")
    assert all("+"+line+"\n" in original for line in lines)
    assert "9062515" not in original and "2012742" not in original
    x,y,z=place["position"]
    obj=dict(path=layout["lgb"],sha256=layout["lgbSha256"],territory=place["zone"],
             layerSet=place["layerSet"],layer=place["layer"],kind=place["kind"],
             instanceId=place["instance"],eObj=place["object"],x=x,y=y,z=z)
    def arg(v):
        return repr(v)+"f" if isinstance(v,float) else json.dumps(v)
    values=",".join(map(arg,obj.values()))
    line="    private static readonly Expected Known=new(69985,2,786,81,978,new("+values+"),new(854520,0,1900790));"
    return entries,obj,line


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    entries,obj,line=inputs()
    with TemporaryDirectory(dir=HERE) as td:
        out=Path(td)
        src="RecordedLayout69985.cs.in"
        copyfile(HERE/src,out/src)
        generated=driver.patch(out,"layout.patch",src,[line])
        patch=HERE/"layout.patch"
        patch.write_bytes(generated.read_bytes())
    stack=[HAND/"duty-service/duty-service.patch",HAND/"duty-physical-entry/physical.patch",patch]
    def setup(tree):
        (tree/"entries.json").write_bytes(json.dumps(entries).encode())
        (tree/"layout.json").write_bytes(json.dumps(obj).encode())
    result=driver.replay(HERE,BASE,stack,setup)
    assert result["matched"]==1 and result["levels"]==75 and result["missing"]==1
    assert result["legacyRejected"]==7 and result["mixed"]==76
    hashes={p.relative_to(WORK).as_posix():sha256(p.read_bytes()).hexdigest() for p in stack}
    report=dict(base=BASE,enabled=False,live=False,registered=False,synthetic=True,level=None,layout=obj,
                admits=False,progresses=False,activation="OPEN",actualEntry="OPEN",patches=hashes,result=result)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(result)


if __name__=="__main__":
    main()
