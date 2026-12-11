import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tools/store"))
from exdio import Exh, EXD, load_page, read_col


def read(sheet, columns):
    h = Exh(sheet)
    for i,kind,offset in columns:
        if h.cols[i] != (kind,offset):
            raise ValueError(f"{sheet}: column {i} changed")
    result = {}
    for start,_ in h.pages:
        for k,_,_,count,body in load_page(sheet,start)[3]:
            if h.variant != 1 or count != 1:
                raise ValueError(sheet)
            result[k] = [read_col(h,body,i) for i,_,_ in columns]
    return result


def export():
    items = read("Item", [(9,0,12),(34,6,128),(33,3,158),(86,3,103)])
    resources = read("ItemRepairResource", [(0,7,0)])
    prices = read("ItemRepairPrice", [(0,5,0)])
    materia = read("Materia", [(i,6,i*4) for i in range(16)])
    jobs = read("ClassJob", [(0,0,0)])
    gears = {}
    unresolved = []
    for item,(name,resource,job,slots) in items.items():
        if not resource:
            continue
        material = resources.get(resource,[0])[0]
        if not material or material not in items or not job or job not in jobs:
            unresolved.append(item)
            continue
        gears[item] = dict(name=name,resource=resource,material=material,materialName=items[material][0],
                           job=job,jobName=jobs[job][0],slots=slots)
    stones = [{"row":k,"gradeIndex":idx,"item":item,"name":items[item][0]} for k,row in materia.items()
              for idx,item in enumerate(row) if item>0 and item in items]
    out = HERE/"out"
    out.mkdir(exist_ok=True)
    data = dict(gear=gears,stones=stones,priceRaw=prices)
    (out/"catalog.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
    print(json.dumps({"rows":{s:Exh(s).rows for s in ("Item","ClassJob","ItemRepairResource","ItemRepairPrice","Materia")},
                      "linkedGear":len(gears),"unresolvedNonzeroResources":len(unresolved),
                      "linkedMateriaCells":len(stones),"gearSample":[[k,v] for k,v in gears.items() if v["slots"]][:2],
                      "materiaSample":stones[:2],"rawPriceSamples":list(prices.items())[:3],
                      "hashes":{s:hashlib.sha256((EXD/(s+".exh")).read_bytes()).hexdigest() for s in
                                ("Item","Materia","ItemRepairResource","ItemRepairPrice")}},indent=2,ensure_ascii=False))


if __name__=="__main__":
    export()
