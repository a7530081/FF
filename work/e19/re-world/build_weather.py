import sys, json
from pathlib import Path
sys.path.insert(0, "D:/Download/remake/tools/job_audit")
from local_excel import read_sheet, fingerprint
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")
TERR = [128,129,130,131,132,133,140,141,145,146,147,148,152,153,154,155,156,180,182]
tt0 = read_sheet(EXD, "TerritoryType", None, row_ids=set(TERR))
class _T: pass
tt=_T(); tt.rows={k:{"Name":v[[c["name"] for c in tt0.columns if c["sourceColumn"]==0][0]],"WeatherRate":v[[c["name"] for c in tt0.columns if c["sourceColumn"]==12][0]],"MountSpeed":v[[c["name"] for c in tt0.columns if c["sourceColumn"]==33][0]],"PlaceNameId":v[[c["name"] for c in tt0.columns if c["sourceColumn"]==5][0]]} for k,v in tt0.rows.items()}
wr = read_sheet(EXD, "WeatherRate", None)
we = read_sheet(EXD, "Weather", None)
ms = read_sheet(EXD, "MountSpeed", None)
def wname(i):
    r = we.rows.get(i)
    return bytes.fromhex(r["Column0RawHex"]).decode("utf-8") if r else None
# map by source column
wcols = {c["sourceColumn"]: c["name"] for c in wr.columns}
out = {}
for t in TERR:
    r = tt.rows.get(t)
    if r is None:
        out[str(t)] = None; continue
    rate = r["WeatherRate"]
    row = wr.rows[rate]
    entries = []
    for k in range(8):
        w = row[wcols[2*k]]; p = row[wcols[2*k+1]]
        if p == 0 and w == 0: continue
        entries.append((w, p))
    cum = 0; ent = []
    for w, p in entries:
        cum += p
        ent.append([w, cum, wname(w)])
    out[str(t)] = {"name": r["Name"], "weatherRate": rate, "mountSpeed": r["MountSpeed"], "entries": ent}
    print(t, r["Name"], rate, r["MountSpeed"], ent)
meta = {"_source": {"TerritoryType": fingerprint(EXD/"TerritoryType_1.exd"), "WeatherRate": fingerprint(EXD/"WeatherRate_0.exd"),
         "Weather": fingerprint(EXD/"Weather_0_tc.exd"), "schema": str(SCH/"TerritoryType.yml"),
         "territoryTypeColumns": "WeatherRate = source column 12 (u8, row offset 0x32); MountSpeed = source column 33 (u8, row offset 0x38); identified by physical layout (schema yml has 46 names vs 44 TC columns, so names are by position, INFERRED for MountSpeed, WeatherRate matches known rates 14/1/9/10/3/4/22)",
         "note": "TC 7.3 local sheets. WeatherRate source columns: even=Weather (int32), odd=Rate (uint8). entries=[weatherId, cumulative rate threshold (value < threshold selects), TC Weather name col0]. Forecast: value=calc(unix) in 0..99; pick first entry with value < cumulative."}}
meta.update(out)
Path("D:/Download/remake/work/e19/re-world/weather_rates.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
print("MountSpeed rows:")
for rid, r in ms.rows.items(): print(" ", rid, r)
