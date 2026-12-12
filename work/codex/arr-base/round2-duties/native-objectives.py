"""Read the boss and objective ranges from TC sheets for the 17 round-two duties."""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet

exd = ROOT.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"
order = [6,8,57,11,58,15,16,830,27,32,72,77,79,59,60,61,84]
catalog = json.loads((OUT.parent / "15-duty-coverage/coverage.json").read_bytes())["rows"]
instances = {r["cfc"]: r["instance"] for r in catalog}
sheet = read_sheet(exd, "InstanceContent", row_ids={instances[c] for c in order}, source_columns=set(range(11,16)))
assert [(c["sourceColumn"],c["type"],c["offset"]) for c in sheet.columns] == [(i,7,100+4*(i-11)) for i in range(11,16)]
rows = []
wanted = set()
for cfc in order:
    fields = [sheet.rows[instances[cfc]][c["name"]] for c in sheet.columns]
    ranges = [fields[:2], fields[3:]]
    for start,end in ranges:
        if start:
            assert start <= end and end-start < 1000
            wanted.update(range(start,end+1))
    rows.append(dict(cfc=cfc,instance=instances[cfc],rawBossColumn13=fields[2],ranges=ranges))
texts = read_sheet(exd, "InstanceContentTextData", row_ids=wanted,source_columns={0})
assert texts.columns[0]["type"] == 0
for row in rows:
    row["texts"] = {i:texts.rows[i]["Column0"] for start,end in row["ranges"] if start for i in range(start,end+1) if i in texts.rows}
result=dict(evidence="本機 TC 原生目標與台詞。目標名稱不識別死亡實例或多階段結算。",rows=rows,
            sources=[{"name":Path(s["path"]).name,"sha256":s["sha256"]} for s in sheet.sources+texts.sources])
(OUT/"native-objectives.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
