"""Use native Addon rows for service labels. They do not establish server-side fees or eligibility."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"tools/job_audit"))
from local_excel import read_sheet
ids={"npc":[8451,2888,2980,3480],"mail":[69,94,447,448,2182],"market":[6994]}
s=read_sheet(ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd","Addon",row_ids=set(sum(ids.values(),[])),source_columns={0})
guide=read_sheet(ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd","HowToPage",row_ids={40,800,830,2493},source_columns={4,5,6})
for key,values in ids.items():
    out=[dict(id=i,label=s.rows[i]["Column0"]) for i in values]
    assert all(r["label"] for r in out)
    (HERE/key/"sample.json").write_text(json.dumps(dict(table="Addon",examples=out,howTo={i:[v for n,v in guide.rows[i].items() if "RawHex" not in n and v] for i in ({"mail":[40],"market":[800,830,2493]}.get(key,[]))}),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
