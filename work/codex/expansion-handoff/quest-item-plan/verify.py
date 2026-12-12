"""One isolated replay. The patch adds only a disabled inventory preview, never a claim path."""
from pathlib import Path
import importlib.util
import json
import sys

HERE = Path(__file__).resolve().parent
HAND = HERE.parent
BASE = "519530f"
sys.dont_write_bytecode = True
sys.path.insert(0,str(HAND/"duty-service"))
import scope
from scope import driver,read

spec=importlib.util.spec_from_file_location("quality_audit",HAND/"quest-reward-quality-audit/verify.py")
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
scope.full.BASE = scope.BASE = BASE
EXPECTED = {14388,14389,14390,14391,14392,14393,14394,14395,14396,14397,14398,14399,14400,14401,20418,20419,
            38076,38077,38078,38079,38080}


def prepare():
    source=read(HAND/"quest-reward-quality-audit/verified.json")
    prop=audit.proposals()
    assert len(source["rows"])==713 and len(source["open"])==24
    cases=[r for r in source["rows"] if r["status"]=="items"]
    assert len(cases)==349
    ids={s["item"] for r in cases for key in ("items","optionalItems") for s in r[key]}
    fields=["Name","CanBeHq","DyeCount","IsUnique","StackSize","EquipSlotCategory","ItemUICategory",
            "ClassJobCategory","LevelEquip","LevelItem","ModelMain","ModelSub","Rarity","EquipRestriction",
            "IsUntradable","IsIndisposable"]
    native=audit.tc("Item",fields,ids)
    assert set(native)==ids
    categories={e["EquipSlotCategory"] for e in native.values()}-{0}
    cols=[f"Column{i}" for i in range(14)]
    masks=audit.u.native("EquipSlotCategory",categories,set(cols))
    assert set(masks)==categories
    def slots(it,flag):
        mask=masks.get(it["EquipSlotCategory"],{})
        return [i for i,col in enumerate(cols) if mask.get(col)==flag]
    def extra(i):
        it=native[i]
        assert it["StackSize"]==1 and not it["CanBeHq"] and slots(it,1)
        # The fallback object is local to the preview copy. No combat or equip logic uses it.
        parts=[i,it["Name"],it["ItemUICategory"],it["EquipSlotCategory"],slots(it,1),slots(it,-1),
               it["ClassJobCategory"],it["LevelEquip"],it["LevelItem"],it["StackSize"],
               it["ModelMain"]%(1<<64),it["ModelSub"]%(1<<64),it["Rarity"],it["EquipRestriction"],
               it["IsUnique"],it["IsUntradable"],it["IsIndisposable"]]
        return "new ItemRow("+",".join(json.dumps(v,ensure_ascii=False) for v in parts)+")"
    def render(values,raw,choice):
        assert len(values)==len(raw)
        lines=[]
        for s,v in zip(values,raw,strict=True):
            n=s["item"]
            it=native[n]
            assert it["Name"]==v["name"] and it["CanBeHq"]==s["canHq"] and it["DyeCount"]==s["dyeCount"]
            assert s["slot"]==len(lines) and s["stain"]==0 and s["count"]>0 and s["count"]<=it["StackSize"]
            assert (n,s["count"],s["hq"])==(v["itemId"],v["count"],v.get("hq",False))
            assert type(s["hq"]) is bool and (not s["hq"] or (choice and it["CanBeHq"]))
            assert choice or not it["CanBeHq"]
            s.update(firstSlot=next(iter(slots(it,1)),-1),unique=it["IsUnique"])
            info=(", "+extra(n)) if n in EXPECTED else ""
            lines.append("new(%d,%d,%s,%s,0%s)"%(n,s["count"],json.dumps(s["hq"]),json.dumps(it["CanBeHq"]),info))
        return "["+",".join(lines)+"]"
    lines=[]
    for r in cases:
        k=r["id"]
        q=prop[k][1]
        assert audit.links.digest(q)==r["definitionHash"] and r["type"]==1
        fixed=render(r["items"],q["rewards"]["items"],False)
        optional=render(r["optionalItems"],q["rewards"]["optionalItems"],True)
        lines.append(f'        [{k}]=new({q["receiver"]["enpcBaseId"]},{fixed},{optional}),')
    assert len({r["id"] for r in cases if any(s["item"] in EXPECTED for s in r["optionalItems"])})==5
    return lines,dict(rows=source["rows"],open=source["open"],missing=sorted(EXPECTED)),ids


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    lines,cases,ids=prepare()
    # Always rebuild locally to allow independent template review and a clean rerun.
    from tempfile import TemporaryDirectory
    from shutil import copyfile
    with TemporaryDirectory(dir=HERE) as build:
        out=Path(build)
        copyfile(HERE/"QuestItemPlan.cs.in",out/"QuestItemPlan.cs.in")
        generated=driver.patch(out,"preview.patch","QuestItemPlan.cs.in",lines)
        patch=HERE/"preview.patch"
        patch.write_bytes(generated.read_bytes())
    def setup(tree):
        scope.full.catalog(tree)
        items=read(tree/"data/original-client/items/items.json")["rows"]
        assert ids-{v["id"] for v in items}==EXPECTED
        (tree/"cases.json").write_bytes(json.dumps(cases).encode("utf8"))
    result=driver.replay(HERE,BASE,[patch],setup,["data/original-client/items/items.json",driver.BOOK/"quest-exp.json"])
    assert result["previews"]==1093 and result["full"]==1093 and result["options"]==969
    report=dict(base=BASE,live=False,registered=False,synthetic=True,previewOnly=True,missing=sorted(EXPECTED),result=result)
    (HERE/"verified.json").write_bytes((json.dumps(report,indent=2)+"\n").encode("utf8"))
    print(result)


if __name__=="__main__":
    main()
