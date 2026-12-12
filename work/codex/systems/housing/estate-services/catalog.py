"""Build a native catalogue for offline land and estate-service proposals."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASE = ROOT.parent / "FINAL FANTASY XIV TC"
EXD = BASE / "素材提取/named_tables/exd"
SCHEMA = BASE / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet

def records(name):
    schema = json.loads((SCHEMA / (name + ".json")).read_bytes())
    header = (EXD / (name + ".exh")).read_bytes()
    assert hashlib.sha256(header).hexdigest() == schema["header_sha256"]
    fields = {f["original_index"]: f["name"] for f in schema["fields"]}
    if name == "HousingEmploymentNpcList":
        sys.path.insert(0,str(ROOT/"tools/store"))
        from exdio import Exh, load_page, read_col
        header = Exh(name)
        assert header.variant == 2
        result = {}
        for start,_ in header.pages:
            _,_,_,entries = load_page(name,start)
            for key,_,_,count,body in entries:
                for i in range(count):
                    offset = i * (2 + header.dsz)
                    sub = int.from_bytes(body[offset:offset+2],"big")
                    result[f"{key}/{sub}"] = {label:read_col(header,body,col,i) for col,label in fields.items()}
        return result
    sheet = read_sheet(EXD, name, source_columns=set(fields))
    return {i: {fields[c["sourceColumn"]]: row[c["name"]] for c in sheet.columns}
            for i,row in sheet.rows.items()}

plots = []
for group,row in records("HousingLandSet").items():
    for slot in range(60):
        prefix = f"LandSet[{slot}]."
        values = [row[prefix+k] for k in ("PlacardId","PlotSize","InitialPrice")]
        if all(x > 0 for x in (values[0], values[2])):
            plots.append(dict(group=group,slot=slot,placard=values[0],size=values[1],initialPrice=values[2]))
staff = [dict(row=i,race=r["Race"],male=r["MaleENpcBase"],female=r["FemaleENpcBase"])
         for i,r in records("HousingEmploymentNpcList").items() if r["MaleENpcBase"] or r["FemaleENpcBase"]]
poses = {i:r["ActionTimeline"] for i,r in records("HouseRetainerPose").items() if r["ActionTimeline"]}
assert plots and staff and poses
(HERE/"catalog.json").write_text(json.dumps(dict(plots=plots,staff=staff,retainerPoses=poses),ensure_ascii=False,indent=1)+"\n",encoding="utf8")
print(len(plots),len(staff),plots[:1],staff[:1])
