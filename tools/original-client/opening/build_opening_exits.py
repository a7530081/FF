"""Arrival points of the opening exit (E26-cutflags part B, switch OF_OPENING_EXIT=1 together with OF_OPENING=1).

Output: data/original-client/opening/exits.json, read by src/Reimagined.OriginalFront/OpeningExit.cs.

One row per quest of playable.json whose issuer stands in an opening territory and whose receiver stands in the city of the same
bg pack (the same data rule as OpeningRules.ExitCity; no quest id is written by hand). The row carries IDS ONLY: the PopRange
instance the character arrives at. Position and facing are resolved by the rules host from the city map's PopRanges
(Territories.cs reads state/conversion-cache/territories/<bg>/scene/markers.json; the yaw comes from the matrix, not from
transform.rotation[1]).

Where the PopRange id comes from:
  * Ul'dah / Gridania: the quest's own client Lua defines POPRANGE0 and TERRITORYTYPE0 (data/story/scenes/<quest>.json).
    MEASURED-static: the ids. INFERRED: that the server moves the character to POPRANGE0 after the accept scene
    (define SEQ_0_ACTOR0_LQ); no scene step references the defines.
  * Limsa (no such define): the only PopRange on a planevent layer named after the quest script (QST_<script>_*) of the city pack.
    INFERRED candidate: nothing says which step uses it or that Limsa changes territory on accept at all.

Inputs (project files only): data/original-client/opening/territories.json, data/original-client/quests/playable.json,
data/story/scenes/<quest>.json, state/conversion-cache/territories/<bg>/scene/markers.json (read-only).

Run: work/original-client-study/venv/Scripts/python.exe -B tools/original-client/opening/build_opening_exits.py [--check]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
OUT = PROJECT / "data/original-client/opening/exits.json"
TOWNS = PROJECT / "data/original-client/opening/territories.json"
PLAYABLE = PROJECT / "data/original-client/quests/playable.json"
STORY = PROJECT / "data/story/scenes"


def _markers(bg: str) -> list[dict]:
    p = PROJECT / f"state/conversion-cache/territories/{bg}/scene/markers.json"
    return json.loads(p.read_text("utf-8"))["markers"]["popRanges"] if p.is_file() else []


def build() -> dict:
    towns = json.loads(TOWNS.read_text("utf-8"))["towns"]
    quests = json.loads(PLAYABLE.read_text("utf-8"))["quests"]
    rows = []
    for t in towns:
        oid, cid, bg = t["openingTerritory"], t["cityTerritory"], t["bg"]
        pops = _markers(bg)
        by_id = {p["InstanceId"]: p for p in pops}
        for q in sorted(quests, key=lambda x: x["questId"]):
            if q["issuer"].get("territoryId") != oid or q["receiver"].get("territoryId") != cid:
                continue
            qid = q["questId"]
            sp = STORY / f"{qid}.json"
            defines = json.loads(sp.read_text("utf-8")).get("defines", {}) if sp.is_file() else {}
            pop = (defines.get("POPRANGE0") or {}).get("value")
            terr = (defines.get("TERRITORYTYPE0") or {}).get("value")
            scene = (defines.get("SEQ_0_ACTOR0_LQ") or {}).get("value")
            row = {"quest": qid, "name": q["name"], "nativeId": q["nativeId"], "city": t["city"], "bg": bg,
                   "openingTerritory": oid, "cityTerritory": cid}
            if isinstance(pop, int) and terr == cid:
                row.update(popRange=pop, afterAcceptScene=scene if isinstance(scene, int) else None,
                           label="INFERRED use (ids MEASURED-static): the quest Lua defines POPRANGE0 and TERRITORYTYPE0; that the server moves there after the accept scene is not in the data",
                           source=f"data/story/scenes/{qid}.json defines POPRANGE0={pop}, TERRITORYTYPE0={terr}"
                                  + (f", SEQ_0_ACTOR0_LQ={scene}" if isinstance(scene, int) else ""))
            else:
                script = q["nativeId"].split("_")[0]
                cands = [p for p in pops if str(p.get("layer", "")).startswith(f"QST_{script}_")]
                if len(cands) != 1:
                    row.update(popRange=None, afterAcceptScene=None,
                               label=f"OPEN: no POPRANGE0 define and {len(cands)} PopRanges on layers QST_{script}_* of {bg}; the host keeps the same-point move",
                               source=f"data/story/scenes/{qid}.json has no POPRANGE0 / TERRITORYTYPE0 define")
                else:
                    c = cands[0]
                    row.update(popRange=c["InstanceId"], afterAcceptScene=None,
                               label=f"INFERRED candidate (layer {c['layer']}): the only PopRange on a layer named after the quest script; which step uses it is unknown",
                               source=f"state/conversion-cache/territories/{bg}/scene/markers.json popRanges layer {c['layer']} (layerId {c.get('layerId')}, layerSets {c.get('layerSets')}); "
                                      f"data/story/scenes/{qid}.json has no POPRANGE0 / TERRITORYTYPE0 define")
            if row["popRange"] is not None and pops and row["popRange"] not in by_id:
                raise SystemExit(f"quest {qid}: PopRange {row['popRange']} is not in the markers of {bg}")
            if row["popRange"] is not None and pops:
                p = by_id[row["popRange"]]
                row["popRangeLayer"] = p.get("layer")
                row["popRangeLayerSets"] = p.get("layerSets")
            rows.append(row)
    return {
        "schema": 1,
        "generatedBy": "tools/original-client/opening/build_opening_exits.py",
        "switch": "OF_OPENING_EXIT=1 (rules host and front; needs OF_OPENING=1; default off)",
        "description": "Where the character arrives in the city when the quest that leaves the opening territory is accepted. Ids only: the "
                       "rules host resolves position and facing from the city map's PopRanges and falls back to the same-point move when "
                       "a row or its PopRange is missing. ENGINEERING DATA ONLY, never seen in the client.",
        "exits": rows,
    }


def main() -> int:
    doc = build()
    text = (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").replace("\n", "\r\n")
    if "--check" in sys.argv:
        same = OUT.is_file() and OUT.read_bytes().decode("utf-8") == text
        print("up to date" if same else "DIFFERENT from " + str(OUT))
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(text.encode("utf-8"))
    print("wrote", OUT)
    for r in doc["exits"]:
        print(r["quest"], r["openingTerritory"], "->", r["cityTerritory"], "popRange", r["popRange"], "scene", r["afterAcceptScene"], "|", r["label"][:60])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
