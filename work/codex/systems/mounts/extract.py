"""Export TC Mount named fields and the first physical Companion text column."""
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
summary={}
for name,schema,fields in (("Mount",ROOT/"tools/engine_route/travel_schemas/Mount.yml",{"Singular","Order","ExtraSeats","IsAirborne","ModelChara"}),("Companion",None,{"Column0"})):
    exd.MISSING_PAGES.clear()
    rows=exd.read(native,name,schema,want=fields)
    assert rows and not exd.MISSING_PAGES and fields<=set(next(iter(rows.values())))
    candidates=[(i,r) for i,r in rows.items() if i and r.get("Singular",r.get("Column0"))]
    sample=[{"id":i,"row":r} for i,r in candidates[:2]]
    summary[name]={"rows":len(rows),"sample":sample}
    (out/(name+".json")).write_text(json.dumps(rows,ensure_ascii=False),encoding="utf8")
(out/"sample.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print({k:v["rows"] for k,v in summary.items()})
