"""Trace native city NPC placements to TC resident names, customization and worn models."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "job_audit"))
from local_excel import read_sheet

CENTERS = {"uldah": (130, [-47, 4, -141]), "gridania": (132, [33, 1.2, 30]),
           "limsa": (128, [-230.5, 8, -115])}
SCHEMA_COMMIT = "83e965d091116f895d5b17573cc5d12909a5f407"
STATIONS = {"uldah": {"quest": 1001353, "gear": 1001975, "route": 1004433},
            "gridania": {"quest": 1000100, "gear": 1000153, "route": 1000136},
            "limsa": {"quest": 1002697, "gear": 1001000, "route": 1000926}}


def expanded_schema(root):
    folder = root / "resident-schema"
    folder.mkdir(exist_ok=True)
    for sheet in ("Level", "ENpcBase", "ENpcResident", "NpcEquip"):
        source = Path(__file__).with_name("town_schemas") / (sheet + ".yml")
        fields = []
        for block in re.split(r"^  - name: ", source.read_text(encoding="utf-8"), flags=re.M)[1:]:
            name = block.splitlines()[0]
            count = re.search(r"^    count: (\d+)", block, re.M)
            fields.extend([name + str(i) for i in range(int(count[1]))] if count else [name])
        (folder / (sheet + ".yml")).write_text("\n".join("  - name: "+name for name in fields)+"\n", encoding="utf-8")
    return folder


def read_candidates(native, root):
    schema = expanded_schema(root)
    level = read_sheet(native, "Level", schema)
    placements = {}
    for city, (territory, center) in CENTERS.items():
        locations = {}
        for row_id, entry in level.rows.items():
            if entry["Type"] != 8 or entry["Territory"] != territory:
                continue
            pos = [entry[key] for key in ("X","Y","Z")]
            locations.setdefault(entry["Object"], []).append({"levelRow": row_id, "position": pos, "territory": territory})
        scene = json.loads((root / city / "npc-planevent.json").read_text(encoding="utf-8"))
        for m in scene["markers"]:
            if m["type"] != "EventNPC":
                continue
            base = m["nativeData"]["ParentData"]["ParentData"]["BaseId"]
            locations.setdefault(base, []).append({"instance": m["id"], "position": m["position"], "territory": territory})
        for entries in locations.values():
            entries.sort(key=lambda entry: math.dist(center, entry["position"]))
        placements[city] = locations
    ids = set().union(*(set(entries) for entries in placements.values()))
    bases = read_sheet(native, "ENpcBase", schema, row_ids=ids)
    names = read_sheet(native, "ENpcResident", schema, row_ids=ids)
    gear = read_sheet(native, "NpcEquip", schema, row_ids={b["NpcEquip"] for b in bases.rows.values()})
    result = {}
    for city, entries in placements.items():
        rows = []
        for base_id, locations in entries.items():
            b = bases.rows.get(base_id, {})
            r = names.rows.get(base_id, {})
            if not r.get("Singular") or not b.get("Race"):
                continue
            via_equip = b["NpcEquip"] != 0 and b["ModelBody"] == 0 and b["ModelLegs"] == 0
            equipment = gear.rows.get(b["NpcEquip"], {}) if via_equip else b
            if not equipment:
                continue
            values = {k: v for k,v in b.items() if not k.startswith("ENpcData")}
            rows.append({"baseId": base_id, "residentName": r["Singular"], "title":r["Title"],
                         "loc": locations[0], "placements": locations, "base": values,
                         "equipmentSource": f"NpcEquip/{b['NpcEquip']}" if via_equip else f"ENpcBase/{base_id}",
                         "equipment": {k:v for k,v in equipment.items() if k.startswith(("Model", "Dye"))},
                         "distance": round(math.dist(CENTERS[city][1], locations[0]["position"]))})
        result[city] = sorted(rows, key=lambda row: (row["baseId"] >= 1006000, row["distance"]))
    (root/"all-resident-candidates.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    stations = {city: {station: next(row for row in result[city] if row["baseId"] == base)
                       for station, base in selected.items()} for city, selected in STATIONS.items()}
    evidence = Path("evidence/towns")
    evidence.mkdir(exist_ok=True, parents=True)
    data = {"schemaSource": "https://github.com/xivdev/EXDSchema/tree/"+SCHEMA_COMMIT,
            "gearResolutionReference": "https://github.com/Ottermandias/Glamourer/blob/testing/Glamourer/GameData/NpcCustomizeSet.cs",
            "sourceTables": {s.name:s.sources for s in (level,bases,names,gear)}, "towns": stations,
            "stationUse": "Authored station assignment. Positions refer to the source residents; display placements are in starter districts."}
    (evidence/"resident-sources.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tables", type=Path)
    p.add_argument("--cache", type=Path, default=Path("state/conversion-cache/towns"))
    a = p.parse_args()
    results = read_candidates(a.tables, a.cache)
    print({city: len(rows) for city,rows in results.items()})
