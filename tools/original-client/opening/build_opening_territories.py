"""Opening territories of the three starting cities (E26-opening, switch OF_OPENING=1).

Output: data/original-client/opening/territories.json, read by
  * src/Reimagined.OriginalFront (OpeningData: registers the opening TerritoryType as its own map, new-career start point,
    the opening -> city move), and
  * work/original-client-run/chara_lobby.py (which TerritoryType is an opening territory).

Inputs (project files only; the install folder is not read):
  * data/territories/served-index.json   per bg pack: canonical (city) TerritoryType and `siblingUses`
                                          (TerritoryType.TerritoryIntendedUse per sibling row, local TC sheet). The opening
                                          territory of a city pack is its sibling with intended use 6 (the three rows 181/182/183
                                          are the only use-6 rows of the three city packs; cross-checked below against the Opening
                                          sheet defines and charamake-tc.json).
  * data/story/opening/<city>.json        Opening sheet defines resolved to Level rows (tools/story/build_opening_flow.py).
  * data/original-client/charamake-tc.json  Town -> openingTerritory (TerritoryType row), cross-check only.
  * state/conversion-cache/territories/<bg>/scene/markers.json (read-only, optional): PopRanges on the opening-only layers,
    recorded as alternates.

Start point (label INFERRED, adopted as implementation_choice): the Level row of the define POS_SEQ_1_CLOSED_RETURN_1. It is a
Level row of the opening TerritoryType itself, it is where the opening script puts the character back while the first quest is
not accepted yet (so it is inside the area the opening encloses and on walkable ground), and it exists for all three cities.
The true first-login spawn point is not in the data (docs/opening-flow.md: unknown). The Level row carries no usable yaw here,
so the facing looks at the first-quest NPC (ENPC_QUEST_OFFER): implementation_choice.

Run: work/original-client-study/venv/Scripts/python.exe -B tools/original-client/opening/build_opening_territories.py [--check]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
OUT = PROJECT / "data/original-client/opening/territories.json"
OPENING_USE = 6          # TerritoryIntendedUse of the three *_opening rows (served-index.json siblingUses)
CITIES = (("uldah", "w1t1"), ("gridania", "f1t1"), ("limsa", "s1t1"))
START_DEFINE = "POS_SEQ_1_CLOSED_RETURN_1"
OFFER_DEFINE = "ENPC_QUEST_OFFER"


def build() -> dict:
    served = json.loads((PROJECT / "data/territories/served-index.json").read_text("utf-8"))["territories"]
    chara = json.loads((PROJECT / "data/original-client/charamake-tc.json").read_text("utf-8"))["towns"]
    chara_opening = {t["openingTerritory"]["territoryType"]: t for t in chara.values()}
    towns = []
    for city, bg in CITIES:
        pack = served[bg]
        if pack["served"] != "town" or pack["city"] != city:
            raise SystemExit(f"{bg}: not a served town pack of {city}")
        opening = [int(k) for k, use in pack["siblingUses"].items() if use == OPENING_USE]
        if len(opening) != 1:
            raise SystemExit(f"{bg}: expected exactly one sibling with intended use {OPENING_USE}, got {opening}")
        oid, cid = opening[0], pack["territoryId"]
        flow = json.loads((PROJECT / f"data/story/opening/{city}.json").read_text("utf-8"))
        defines = flow["defines"]
        start, offer = defines[START_DEFINE], defines[OFFER_DEFINE]
        if start["territory"] != oid or offer["territory"] != oid:
            raise SystemExit(f"{city}: {START_DEFINE}/{OFFER_DEFINE} Level rows are not in territory {oid}")
        if oid not in chara_opening:
            raise SystemExit(f"{city}: charamake-tc.json names no town with opening territory {oid}")
        sx, sy, sz = start["position"]
        ox, _, oz = offer["position"]
        facing = round(math.atan2(ox - sx, oz - sz), 4)      # rules facing convention: atan2(x, z) (Territories.cs TerritoryPop)
        alternates = []
        markers = PROJECT / f"state/conversion-cache/territories/{bg}/scene/markers.json"
        if markers.exists():
            for pop in json.loads(markers.read_text("utf-8"))["markers"]["popRanges"]:
                if str(pop.get("layer", "")).startswith("EVT_OP_ONLY"):
                    alternates.append({"popRange": pop["InstanceId"], "layer": pop["layer"],
                                       "position": [round(v, 3) for v in pop["position"]],
                                       "source": f"state/conversion-cache/territories/{bg}/scene/markers.json popRanges (planevent.lgb)",
                                       "label": "INFERRED candidate, not used"})
        first = flow["firstQuest"]
        towns.append({
            "city": city, "town": chara_opening[oid]["town"], "townName": chara_opening[oid]["townName"], "bg": bg,
            "openingTerritory": oid, "openingName": chara_opening[oid]["openingTerritory"]["name"], "cityTerritory": cid,
            "openingSource": f"data/territories/served-index.json {bg}.siblingUses[{oid}] == {OPENING_USE} (TerritoryType.TerritoryIntendedUse, local TC sheet); "
                             f"same row as charamake-tc.json towns[{chara_opening[oid]['town']}].openingTerritory and the Level rows of data/story/opening/{city}.json",
            "firstQuest": first.get("questId", first.get("id")) if isinstance(first, dict) else first,
            "start": {
                "position": [sx, sy, sz], "facing": facing, "define": START_DEFINE, "levelRow": start["levelId"],
                "label": "INFERRED (implementation_choice)",
                "source": f"data/story/opening/{city}.json defines.{START_DEFINE} (Opening sheet define -> Level row {start['levelId']}, territory {oid})",
                "facingSource": f"implementation_choice: faces {OFFER_DEFINE} (Level row {offer['levelId']}, ENpc {offer['object']} {offer.get('npc', '')})",
                "offerNpc": {"enpcBaseId": offer["object"], "name": offer.get("npc"), "position": offer["position"]},
            },
            "alternates": alternates,
        })
    return {
        "schema": 1,
        "generatedBy": "tools/original-client/opening/build_opening_territories.py",
        "switch": "OF_OPENING=1 (rules host and front; default off)",
        "description": "Opening TerritoryType of each starting city, the city TerritoryType of the same bg pack, and the start point of a "
                       "new character. The opening territory is served as its own map (kind 'opening', no exits) sharing the city "
                       "pack's collision and markers. Start point label: INFERRED; the true first-login spawn is not in the data.",
        "towns": towns,
    }


def main() -> int:
    doc = build()
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text("utf-8") == text
        print("up to date" if same else "DIFFERENT from " + str(OUT))
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", OUT)
    for t in doc["towns"]:
        print(t["city"], t["openingTerritory"], "->", t["cityTerritory"], t["start"]["position"], t["start"]["facing"], len(t["alternates"]), "alternates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
