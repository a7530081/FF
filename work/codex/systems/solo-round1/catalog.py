"""Verified column selection and real TC samples for eight solo rules."""
import json,hashlib,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
sys.path.insert(0,str(ROOT/"tools/job_audit"))
from local_excel import read_sheet
base=ROOT.parent/"FINAL FANTASY XIV TC"
exd=base/"素材提取/named_tables/exd"
ref=base/"FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"

def table(n,fields):
    meta=json.loads((ref/(n+".json")).read_bytes())
    assert hashlib.sha256((exd/(n+".exh")).read_bytes()).hexdigest()==meta["header_sha256"]
    selected={f["original_index"]:f["name"] for f in meta["fields"] if f["name"] in fields}
    assert set(selected.values())==set(fields)
    s=read_sheet(exd,n,source_columns=set(selected))
    return {k:{selected[c["sourceColumn"]]:row[c["name"]] for c in s.columns} for k,row in s.rows.items() if k}

specs={
 "achievement":("Achievement",["Name","Title","Item","Points"]),
 "weather":("WeatherRate",[f"{k}[{i}]" for k in ("Weather","Rate") for i in range(8)]),
 "buddy":("ChocoboTaxi",["Location","Fare","TimeRequired"]),
 "company":("GrandCompanyRank",["MaxSeals","RequiredSeals","Order","QuestFlames"]),
 "fates":("Fate",["Name","Objective","TurnInEventItem"]),
 "fishing":("FishingSpot",["TerritoryType"]+[f"Item[{i}]" for i in range(10)]),
 "glamour":("Stain",["Name","Color","IsMetallic"]),
 "leves":("Leve",["Name","AllowanceCost","ExpReward","GilReward","ClassJobLevel","CanCancel"])}
for slug,(n,keys) in specs.items():
    rows=table(n,keys)
    if slug=="achievement": good=lambda r:r["Name"] and r["Title"]
    elif slug=="weather":good=lambda r:sum(r[f"Rate[{i}]"] for i in range(8))==100
    elif slug=="buddy":good=lambda r:r["Location"] and r["Fare"]>0
    elif slug=="company":good=lambda r:r["MaxSeals"]>0
    elif slug=="fishing":good=lambda r:r["TerritoryType"] and r["Item[0]"]
    elif slug=="fates":good=lambda r:r["Name"] and r["TurnInEventItem"]
    elif slug=="leves":good=lambda r:r["Name"] and r["AllowanceCost"] and r["GilReward"]
    else:good=lambda r:r["Name"]
    sample=[dict(id=k,**v) for k,v in rows.items() if good(v)][:3]
    assert sample,slug
    directory=OUT/slug
    directory.mkdir(exist_ok=True)
    (directory/"sample.json").write_text(json.dumps(dict(table=n,totalRows=len(rows),examples=sample),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(slug,len(rows),sample[0])
