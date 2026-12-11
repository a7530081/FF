import hashlib
import json
import pathlib
import sqlite3
import sys
import time

project = pathlib.Path(__file__).resolve().parents[3]
output = project / "work/codex/lookups"
pack = pathlib.Path("D:/Download/nj4h96")
r10 = pathlib.Path("D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10")
sys.path.insert(0, str(project / "tools/job_audit"))
import local_excel

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

schema = read_json(r10 / "legacy/r6/catalog/schema/EObj.json")
exd = pathlib.Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
assert hashlib.sha256((exd / "EObj.exh").read_bytes()).hexdigest() == schema["header_sha256"]
sheet = local_excel.read_sheet(exd, "EObj")
columns = {column["sourceColumn"]: column for column in sheet.columns}
pop_field = next(field for field in schema["fields"] if field["name"] == "PopType")
pop_column = columns[pop_field["original_index"]]
assert pop_column["offset"] == pop_field["original_offset"]
assert pop_column["type"] == pop_field["original_type_code"]

existing = read_json(output / "06-event-objects.json")
cached = {row["territory"]: row for row in existing["rows"]}
territories = existing["all_arr_town_field_rows"]
selected = [row for row in territories if "/fld/" in row["nativeBg"] or "/twn/" in row["nativeBg"]]
excluded = [row for row in territories if row not in selected]
connection = sqlite3.connect("file:D:/Download/nj4h96/index/assets.sqlite?mode=ro&immutable=1", uri=True)
deadline = time.monotonic() + 25
connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
results = []
try:
    for territory in selected:
        prefix = "bg/" + territory["nativeBg"].split("/level/")[0] + "/level/"
        sources = connection.execute(
            "select game_path,json from scenes where game_path like ? order by game_path",
            (prefix + "%",),
        ).fetchall()
        instances = []
        for game_path, relative in sources:
            path = pack / relative
            data = read_json(path)
            assert data["source"] == game_path
            for group in data.get("groups", []):
                for layer in group.get("layers", []):
                    for instance in layer.get("instances", []):
                        if instance.get("type") == "EventObject":
                            instances.append(instance)
        unknown = sorted({instance.get("baseId") for instance in instances if instance.get("baseId") not in sheet.rows}, key=str)
        pop_count = sum(
            sheet.rows.get(instance.get("baseId"), {}).get(pop_column["name"]) == 1
            for instance in instances
        )
        prior = cached.get(territory["territory"])
        results.append({
            "territory": territory["territory"],
            "nativeBg": territory["nativeBg"],
            "source_files": [{"game_path": path, "json": relative} for path, relative in sources],
            "total": len(instances) if sources else None,
            "popType1": pop_count if sources else None,
            "unknownBaseIds": unknown,
            "cachedTotal": prior["total"] if prior else None,
            "cachedComparisonMatches": len(instances) == prior["total"] if prior else None,
            "scope": "Direct LGB layer instances; nested SGB expansion is not included.",
        })
finally:
    connection.close()
payload = {
    "evidence": "MEASURED-static on the supplied asset pack; table physical layout matches pinned R10",
    "rows": results,
    "excluded_non_town_field_bg": excluded,
    "over40": [row["territory"] for row in results if isinstance(row["popType1"], int) and row["popType1"] > 40],
    "OPEN": "Direct LGB counts and baked counts are retained separately where they differ; do not infer active layer visibility or complete nested SGB counts.",
}
(output / "06-layout-counts-r10.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print("Town/field rows", len(results), "excluded housing/PvP", [row["territory"] for row in excluded])
print("Direct layouts over40", payload["over40"])
print("Baked comparison mismatches", [row["territory"] for row in results if row["cachedComparisonMatches"] is False])
print("Missing layouts", [row["territory"] for row in results if row["total"] is None])