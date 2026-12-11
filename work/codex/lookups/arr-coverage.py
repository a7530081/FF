import json,pathlib,sys,hashlib
root=pathlib.Path(__file__).resolve().parents[3]
r10=pathlib.Path("D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10")
out=root/"work/codex/lookups"
read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
sys.path.insert(0,str(root/"tools/job_audit"))
import local_excel as L
exd=pathlib.Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
s=read(r10/"legacy/r6/catalog/schema/TerritoryType.json")
assert hashlib.sha256((exd/"TerritoryType.exh").read_bytes()).hexdigest()==s["header_sha256"]
fields=[f for f in s["fields"] if f["name"] in {"Bg","ExVersion","TerritoryIntendedUse"}]
native=L.read_sheet(exd,"TerritoryType",source_columns={f["original_index"] for f in fields})
columns={c["sourceColumn"]:c for c in native.columns}
names={}
for f in fields:
    c=columns[f["original_index"]]
    assert c["offset"]==f["original_offset"] and c["type"]==f["original_type_code"]
    names[f["name"]]=c["name"]
selected={rid:row for rid,row in native.rows.items() if row[names["ExVersion"]]==0 and row[names["TerritoryIntendedUse"]] in (0,1) and row[names["Bg"]]}
prior=read(out/"06-event-objects.json")
counts={q["bg"]:q for q in prior["rows"]}
bank={}
for p in (root/"state/conversion-cache/territories").glob("*/scene/markers.json"):
    data=read(p)
    for tid in data.get("territoryTypes",[]):bank[tid]=(p.parent.parent.name,p)
result=[]
for tid,row in sorted(selected.items()):
    match=bank.get(tid)
    item={"territory":tid,"intendedUse":row[names["TerritoryIntendedUse"]],"nativeBg":row[names["Bg"]]}
    if match and match[0] in counts:
        c=counts[match[0]]
        item.update(bg=match[0],total=c["total"],popType1=c["popType1"],source=c["source"])
    else:
        item.update(total=None,popType1=None,status="OPEN: no checked marker-count dataset for this territory")
    result.append(item)
prior["all_arr_town_field_rows"]=result
prior["missing_marker_territories"]=[q["territory"] for q in result if q["total"] is None]
prior["territory_schema_header_sha256"]=s["header_sha256"]
prior["scope"]="All TerritoryType ExVersion=0 and intended use 0/1 rows with nonempty Bg; missing marker datasets retained explicitly."
(out/"06-event-objects.json").write_text(json.dumps(prior,ensure_ascii=False,indent=2),encoding="utf-8")
report=(out/"report.md").read_text(encoding="utf-8")
report+="\n## ARR 地圖涵蓋範圍補核\n"
report+=f"以同版 TerritoryType 的 ExVersion=0、用途0/1且Bg非空選出 {len(result)} 列；其餘變體不假裝有配置資料。缺少已核對markers的區域 {prior['missing_marker_territories']}。06 JSON保留每列與缺口，避免把22個已烘焙地圖當全部。\n"
(out/"report.md").write_text(report,encoding="utf-8")
print("ARR territory rows",len(result),"missing",prior["missing_marker_territories"])