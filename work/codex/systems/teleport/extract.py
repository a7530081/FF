"""Read TC Aetheryte and the Level rows referenced by its Level fields."""
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"tools/story"))
import _msq_schema as exd
native=ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"
out=HERE/"out"
out.mkdir(exist_ok=True)
exd.MISSING_PAGES.clear()
schema=ROOT/"tools/territory/transport/schemas_src/Aetheryte.yml"
fields={n for n,*_ in exd.named_columns(native,"Aetheryte",schema)[1] if n.startswith("Level[") or n in {"Territory","AethernetGroup","PlaceName","RequiredQuest"}}
assert {"Territory","AethernetGroup","PlaceName","RequiredQuest"} <= fields and any(n.startswith("Level[") for n in fields)
a=exd.read(native,"Aetheryte",schema,want=fields)
ids={v for r in a.values() for n,v in r.items() if n.startswith("Level[") and v}
level=exd.read(native,"Level",ROOT/"tools/engine_route/town_schemas/Level.yml",rows=ids,want={"Type","Object","Territory","X","Y","Z"})
assert a and level and not exd.MISSING_PAGES
sample=[]
for id,row in a.items():
    links={v for n,v in row.items() if n.startswith("Level[") and v in level}
    if id and links and row["Territory"] and row["AethernetGroup"]:
        sample.append({"aetheryte":id,"sheet":row,"level":{i:level[i] for i in sorted(links)}})
    if len(sample)==2:break
for name,data in (("Aetheryte",a),("Level-linked",level),("sample",{"rows":len(a),"levelReferences":len(ids),"levelResolved":len(level),"sample":sample})):
    (out/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(len(a),len(ids),len(level),len(sample))
