"""Served-territory index for the authority (src/Reimagined.Server/Territories.cs, TerritoryCatalog.Load).

For every bg pack in state/conversion-cache/territories (read-only) with collision/collision.rcol and scene/markers.json,
decide from data whether the server serves it as an open map and under which TerritoryType:

  * town   -> TerritoryIntendedUse 0 (town presence),
  * field  -> TerritoryIntendedUse 1 (overworld field world),
  * indoor -> bg under /evt/ or /twn/ with any other intended use except instances (town presence, warp-reached),
  * not served: dungeons/raids/trials/quest-battle variants (use 9 and the other instance uses), solo-duty '*fa' fields.

Canonical TerritoryType of a bg: the built transport index territory (data/territories/transports/index.json) when it has
one, else the lowest TerritoryType row with that bg and an open-map intended use (0, 1, then the indoor rule).

Inputs (all read-only): the local TC TerritoryType and PlaceName sheets (tools/story/_msq_schema.py reader, schema
state/test-work/story-schemas/TerritoryType.yml), data/territories/transports/index.json and unbuilt.json, the cache
directory listing. Output: data/territories/served-index.json.

Run: py -3 tools/server/build_served_index.py
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/story"))
import _msq_schema as S  # noqa: E402

CACHE = PROJECT / "state/conversion-cache/territories"
INSTALL = Path("D:/Download/FINAL FANTASY XIV TC")
EXD = INSTALL / "素材提取/named_tables/exd"
SCHEMA_TT = PROJECT / "state/test-work/story-schemas/TerritoryType.yml"
TRANSPORTS = PROJECT / "data/territories/transports"
OUT = PROJECT / "data/territories/served-index.json"

CITY = {"w1": "uldah", "s1": "limsa", "f1": "gridania"}
TOWN_USE, FIELD_USE = 0, 1


def bg_name(bg: str) -> str:
    return bg.split("/level/")[0].rsplit("/", 1)[-1] if "/level/" in bg else bg.rsplit("/", 1)[-1]


def bg_dir(bg: str) -> str:
    return bg.split("/level/")[0] if "/level/" in bg else bg


def main() -> int:
    tt = S.read(EXD, "TerritoryType", SCHEMA_TT)
    pn = S.read(EXD, "PlaceName", None, want={"Column0"})
    index = json.loads((TRANSPORTS / "index.json").read_text("utf-8"))["territories"]
    unbuilt = json.loads((TRANSPORTS / "unbuilt.json").read_text("utf-8"))["territories"]

    rows_by_bg: dict[str, list[int]] = {}
    for rid, row in tt.items():
        if row.get("Bg"):
            rows_by_bg.setdefault(bg_name(row["Bg"]), []).append(rid)

    entries = {}
    for pack in sorted(p for p in CACHE.iterdir() if p.is_dir()):
        bg = pack.name
        has_collision = (pack / "collision/collision.rcol").exists()
        has_markers = (pack / "scene/markers.json").exists()
        rows = sorted(rows_by_bg.get(bg, []))
        uses = {rid: tt[rid]["TerritoryIntendedUse"] for rid in rows}
        path = bg_dir(tt[rows[0]]["Bg"]) if rows else None
        indoor_bg = bool(path) and ("/evt/" in path or "/twn/" in path)
        # Canonical row: the transport index territory, else the lowest open-map row.
        canonical = index.get(bg, {}).get("territory")
        source = "data/territories/transports/index.json territory"
        if canonical is None:
            for want in (TOWN_USE, FIELD_USE):
                pick = [r for r in rows if uses[r] == want]
                if pick:
                    canonical, source = pick[0], f"lowest TerritoryType row with intended use {want}"
                    break
        if canonical is None and indoor_bg:
            # Indoor/event area: the lowest row (any use) whose bg is this pack; a later row is usually a quest variant.
            canonical, source = rows[0], "lowest TerritoryType row of an evt/twn bg"
        if canonical is None and rows:
            canonical, source = rows[0], "lowest TerritoryType row (not an open map)"
        use = uses.get(canonical, -1) if canonical is not None else -1
        reason = None
        if not (has_collision and has_markers):
            served = None
            reason = "collision or scene markers not baked"
        elif bg.endswith("fa"):
            served = None
            reason = "solo-duty field variant (*fa): an instance"
        elif use == TOWN_USE:
            served = "town"
        elif use == FIELD_USE:
            served = "field"
        elif indoor_bg:
            served = "indoor"
        else:
            served = None
            reason = f"intended use {use}: instance (dungeon/raid/trial/quest battle)"
        row = tt.get(canonical, {}) if canonical is not None else {}
        place = (pn.get(row.get("PlaceName", 0)) or {}).get("Column0", "") if row else ""
        prefix = bg[:2]
        entries[bg] = {
            "territoryId": canonical,
            "canonicalSource": source,
            "intendedUse": use,
            "bgPath": path,
            "placeName": place,
            "city": CITY.get(prefix),
            "served": served,
            "notServedReason": reason,
            "siblings": rows,
            "siblingUses": {str(r): uses[r] for r in rows},
            "collision": has_collision,
            "markers": has_markers,
            "spawns": (pack / "spawns/spawns.json").exists(),
            "music": (pack / "music/music.json").exists(),
            "transports": (TRANSPORTS / f"{bg}.json").exists(),
            "npcs": (PROJECT / f"data/territories/npcs/{bg}.json").exists(),
            "npcAppearance": (PROJECT / f"data/territories/npcs/{bg}.appearance.json").exists(),
            "unbuiltSheetRow": str(canonical) in unbuilt if canonical is not None else False,
        }

    doc = {
        "schema": 1,
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "generatedBy": "tools/server/build_served_index.py",
        "description": "Per baked bg pack: canonical TerritoryType, intended use, place name, city, and how the authority serves it "
                       "(town = intended use 0, field = 1, indoor = evt/twn bg of another open use; null = not served, with the reason). "
                       "Read by TerritoryCatalog.Load and tools/story/build_territory_demand.py.",
        "sources": {"TerritoryType": "local TC sheet via tools/story/_msq_schema.py + state/test-work/story-schemas/TerritoryType.yml",
                    "PlaceName": "local TC sheet", "transports": "data/territories/transports/index.json, unbuilt.json",
                    "packs": "state/conversion-cache/territories directory listing"},
        "territories": entries,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT)
    for bg, e in entries.items():
        print(f"{bg:6} {str(e['territoryId']):>5} use={e['intendedUse']:>3} {str(e['served']):7} {e['city'] or '-':9} {e['placeName']} {e['notServedReason'] or ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
