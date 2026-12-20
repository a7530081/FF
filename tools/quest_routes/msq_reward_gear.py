"""Verify missing MSQ choice gear from the supplied TC export. No files are changed."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/store"))
from exdio import Exh, load_page, read_col

TABLE = ROOT / "data/original-client/items/items.json"
QUESTS = (67773, 67774, 67775, 67776, 70282)
EXPECTED = {*range(14388, 14402), 20418, 20419, *range(38076, 38081)}
SAMPLES = {7219, 7218, 7171, 7220}   # sword, shield, ring, two-handed
COLUMNS = {
    "ui": 15, "slotCat": 17, "cjc": 43, "lvEquip": 40, "ilvl": 11, "stack": 20,
    "sell": 26, "buy": 25, "phys": 51, "mag": 52, "delayMs": 53, "blockRate": 55,
    "block": 56, "defPhys": 57, "defMag": 58, "materia": 86, "advMeld": 87,
    "unique": 21, "untradable": 22, "indisposable": 23, "canHq": 27, "icon": 10,
    "rarity": 12, "action": 30, "series": 45, "gc": 44, "restrict": 42, "glam": 90,
    "classJobUse": 49, "repairJob": 33, "desynth": 36, "baseParamModifier": 46,
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def sheet(name, keys, count, schema):
    h = Exh(name)
    records = json.loads((schema / (name + ".json")).read_bytes())["fields"]
    columns = {v["original_index"]: (v["original_type_code"], v["original_offset"]) for v in records}
    require(h.variant == 1 and len(columns) >= count and all(h.cols[i] == columns[i] for i in range(count)),
            "TC column mismatch: " + name)
    rows = {}
    for first, size in h.pages:
        if not any(first <= i < first + size for i in keys):
            continue
        for i, _, _, n, body in load_page(name, first)[3]:
            if i in keys:
                require(i not in rows and n == 1, f"ambiguous {name} {i}")
                rows[i] = [read_col(h, body, col) for col in range(count)]
    require(rows.keys() == keys, "missing " + name)
    return rows


def project(i, row, categories, table):
    require(row[20] == 1 and row[47] > 0 and not any(row[k] for k in (27, 41, 71, 72, 88))
            and not any(row[73:85]), f"unsupported item {i}")
    out = dict(id=i, name=row[9])
    out.update({k: row[j] for k, j in COLUMNS.items() if row[j]})
    slots = categories[row[17]]
    layout = {key:[j for j, s in enumerate(slots) if s == sign]
              for key, sign in (("slots", 1), ("blocked", -1))}
    require(layout == table["equipSlotCategories"][str(row[17])] and layout["slots"] and
            table["classJobCategories"][str(row[43])]["jobs"], f"equipment restriction {i}")
    out.update({k: v for k, v in layout.items() if v})
    for k, j in (("mainModel", 47), ("subModel", 48)):
        if row[j]:
            out[k] = str(row[j])
    params = [[row[k], row[k+1]] for k in range(59, 71, 2) if row[k]]
    if params:
        out["params"] = params
    return out


def projection(table, schema):
    existing = {v["id"]:v for v in table["rows"]}
    require(len(existing) == len(table["rows"]) and sorted(existing) == list(existing), "item order")
    names = {}
    for q in QUESTS:
        story = json.loads((ROOT / f"data/story/msq/quests/{q}.json").read_bytes())
        choices = story["rewards"]["optionalItems"]
        require(story["id"] == q and len(choices) == 5, f"choice count {q}")
        for v in choices:
            if v["itemId"] == 5825:
                require(v["count"] == 4 and existing[5825]["name"] == v["name"], f"coin {q}")
                continue
            require(v["hq"] is False and v["count"] == 1 and v["itemId"] not in names, f"bad choice {q}")
            names[v["itemId"]] = v["name"]
    require(names.keys() == EXPECTED, "unexpected MSQ gear")
    items = sheet("Item", EXPECTED | SAMPLES, 91, schema)
    categories = sheet("EquipSlotCategory", {r[17] for r in items.values()}, 14, schema)
    result = {}
    for i, row in items.items():
        value = project(i, row, categories, table)
        if i in SAMPLES or i in existing:
            require(value == existing[i], f"changed TC projection {i}")
        if i in EXPECTED:
            require(value["name"] == names[i] and (value["lvEquip"], value["ilvl"]) ==
                    ((90, 630) if i >= 38076 else (60, 240)), f"choice mismatch {i}")
            result[i] = value
    return result


def verify(schema):
    table = json.loads(TABLE.read_bytes())
    expected = projection(table, schema)
    require({r["id"]:r for r in table["rows"] if r["id"] in expected} == expected, "gear missing")
    g = json.loads((ROOT / "data/original-client/e27-sys-glamour/glamour-items.json").read_bytes())
    digest = hashlib.sha256(TABLE.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    require(g["source"]["itemsJsonSha256LF"] == digest, "cosmetics source mismatch")
    source = sheet("Item", EXPECTED, 91, schema)
    for i, row in source.items():
        channels = [j for j in (1, 2) if i in g[f"dyeCount{j}"]]
        require(channels == ([row[28]] if row[28] else []), f"dye count {i}")
        require((i not in g["notGlamorous"]) == row[90] and
                g["itemGlamourOther"].get(str(i), g["defaults"]["itemGlamour"]) == row[35],
                f"glamour data {i}")
    print(f"verified {len(expected)} quest gear rows and {len(SAMPLES)} controls")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
