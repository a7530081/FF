"""Indoor room doors (E26-ranges part B, switch OF_ROOM_WARP, default off).

Output: data/original-client/travel/room-warps.json, read by work/original-client-run/room_warp.py (front) and
src/Reimagined.OriginalFront/RoomWarpHost.cs (rules host). data/original-client/travel/warps.json is NOT regenerated or changed.

A record is one placed holder (an EObj door or an ENpc) whose event handler chain ends in a TC Warp row, where the holder stands in, or
the Warp leads to, a territory that data/territories/served-index.json serves as "indoor" (砂之家 212, 石之家 351, 接待室 395, 提督室 198,
芙蓉圓桌 205, 神勇隊司令室 204, 銀胄團總長室 210, ...). Rooms with no such entry holder are listed under `rooms.<id>.entry = "OPEN"`
with the Warp rows that lead there (clue only).

MEASURED-static (local data only, nothing seen in the client):
  * holder placement (territory, layout instance id, position): data/original-client/npcs/<territory>.json
  * EObj handler: local TC sheet EObj, physical Column0 (the object's event handler id); for an ArrayEventHandler id (type 0x0D)
    every member of that row (local TC sheet ArrayEventHandler), in order; ENpc handlers: the `handlers` list of the npcs file
  * the Warp row (question text, destination TerritoryType, PopRange, WarpCondition): local TC sheets Warp / WarpCondition
  * destination point and facing: the PopRange marker of the destination's baked scene (state/conversion-cache/territories/<bg>/
    scene/markers.json; facing = atan2(m8, m10) as in src/Reimagined.Server/Territories.cs), else the TC Level row. `destSource`
    names the source used; `destSources` says which of the two exist
INFERRED:
  * that a click on the holder reaches the server as C2S Talk 766 with the layout instance id and one of `handlers`
    (which of them is unmeasured: the EObj's own handler, an array member or the Warp row)
  * that the server's whole effect is "move the character to the PopRange" (no confirmation window, no first-visit scene)
implementation_choice: only the RequiredQuest ids that are in playable.json are enforced by the host (`requiredQuestsEnforced`).

The generator fails loudly when ArrayEventHandler 852119 (door 2001715) does not contain Warp 131090 or when a destination has no
point in either source.

Run: work/original-client-study/venv/Scripts/python.exe -B tools/original-client/travel/build_room_warps.py [--check]
"""
from __future__ import annotations

import glob
import json
import math
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(PROJECT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402
sys.path.insert(0, str(PROJECT / "work/original-client-run"))
from event_flow import EXPANSION_PLACEMENTS  # noqa: E402

OUT = PROJECT / "data/original-client/travel/room-warps.json"
NPCS = PROJECT / "data/original-client/npcs"
PLAYABLE = PROJECT / "data/original-client/quests/playable.json"
SERVED = PROJECT / "data/territories/served-index.json"
MARKERS = PROJECT / "state/conversion-cache/territories"
EXD = PROJECT.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"      # read-only
SCHEMA = PROJECT / "tools/territory/npcs/schemas_expanded"

TYPE_WARP, TYPE_ARRAY = 0x02, 0x0D
MUST_CONTAIN = {852119: 131090, 852117: 131088, 852392: 131144}     # ArrayEventHandler row -> Warp member that must be there


def handler_type(h: int) -> int:
    return h >> 16


def main_build() -> dict:
    served = json.loads(SERVED.read_text("utf-8"))["territories"]
    by_id = {int(v["territoryId"]): dict(v, bg=bg) for bg, v in served.items() if v.get("served")}
    indoor = {t for t, v in by_id.items() if v["served"] == "indoor"}
    playable = json.loads(PLAYABLE.read_text("utf-8"))["quests"]
    playable_ids = {int(q["questId"]) for q in playable}

    files = {}
    for f in sorted(glob.glob(str(NPCS / "*.json"))):
        # Keep the six ARR trial tables, but never publish expansion holders here.
        if Path(f).stem.isdecimal() and int(Path(f).stem) in EXPANSION_PLACEMENTS:
            continue
        d = json.loads(Path(f).read_text("utf-8"))
        files[int(d["territory"])] = d
    eobj_ids = {int(o["eobjBaseId"]) for d in files.values() for o in d["eobjs"]}
    eobj = read_sheet(EXD, "EObj", None, row_ids=eobj_ids).rows
    array_ids = {int(r["Column0"]) for r in eobj.values() if handler_type(int(r["Column0"])) == TYPE_ARRAY}
    arrays = read_sheet(EXD, "ArrayEventHandler", None, row_ids=array_ids).rows
    members = {a: [int(v) for k, v in sorted(r.items(), key=lambda kv: int(kv[0][6:])) if k.startswith("Column") and int(v)]
               for a, r in arrays.items()}
    for a, w in MUST_CONTAIN.items():
        if w not in members.get(a, []):
            raise SystemExit("ArrayEventHandler %d does not contain Warp %d: %s" % (a, w, members.get(a)))
    warp_all = read_sheet(EXD, "Warp", SCHEMA).rows
    cond_all = read_sheet(EXD, "WarpCondition", SCHEMA).rows

    holders = []     # (kind, territory, entry, handler list, warp row)
    for t, d in sorted(files.items()):
        for o in d["eobjs"]:
            h = int(eobj[int(o["eobjBaseId"])]["Column0"])
            chain = [h] + (members.get(h, []) if handler_type(h) == TYPE_ARRAY else [])
            for w in [m for m in chain if handler_type(m) == TYPE_WARP and m in warp_all]:
                holders.append(("EObj", t, o, chain, w, {"eobjHandler": h, "arrayRow": h if handler_type(h) == TYPE_ARRAY else None,
                                                         "arrayMembers": members.get(h) if handler_type(h) == TYPE_ARRAY else None}))
        for n in d["npcs"]:
            for hd in n.get("handlers", []):
                if hd.get("kind") == "Warp" and int(hd["handlerId"]) in warp_all:
                    w = int(hd["handlerId"])
                    holders.append(("ENpc", t, n, [w], w, {"npcHandlers": [int(x["handlerId"]) for x in n.get("handlers", [])]}))

    wanted = [h for h in holders if h[1] in indoor or int(warp_all[h[4]]["TerritoryType"]) in indoor]
    pops = {int(warp_all[h[4]]["PopRange"]) for h in wanted}
    level = read_sheet(EXD, "Level", SCHEMA, row_ids=pops).rows
    marker_pops: dict[int, dict[int, dict]] = {}

    def marker_pop(territory: int, pop: int):
        bg = by_id.get(territory, {}).get("bg")
        if bg is None:
            return None
        if territory not in marker_pops:
            path = MARKERS / bg / "scene" / "markers.json"
            doc = json.loads(path.read_text("utf-8")) if path.is_file() else {"markers": {}}
            marker_pops[territory] = {int(p["InstanceId"]): p for p in doc["markers"].get("popRanges", [])}
        return marker_pops[territory].get(pop)

    records = []
    for kind, t, e, chain, w, detail in wanted:
        wr = warp_all[w]
        dest = int(wr["TerritoryType"]); pop = int(wr["PopRange"])
        mp, lv = marker_pop(dest, pop), level.get(pop)
        if lv is not None and int(lv["Territory"]) != dest:
            lv = None
        if mp is not None:
            m = mp["matrix"]
            point, yaw, source = [round(float(v), 3) for v in mp["position"]], round(math.atan2(m[8], m[10]), 4), "markers"
        elif lv is not None:
            point, yaw, source = [round(float(lv["X"]), 3), round(float(lv["Y"]), 3), round(float(lv["Z"]), 3)], round(float(lv["Yaw"]), 4), "level"
        else:
            raise SystemExit("Warp %d: PopRange %d of territory %d is in neither the baked markers nor the Level sheet" % (w, pop, dest))
        cond = cond_all.get(int(wr["WarpCondition"])) or {}
        required = [int(cond.get("RequiredQuest%d" % i) or 0) for i in (1, 2, 3, 4)]
        required = [q for q in required if q]
        same = dest == t
        role = "inner" if same else ("entry" if dest in indoor else "exit")
        records.append({
            "warpRow": w, "holderKind": kind, "baseId": int(e["eobjBaseId"] if kind == "EObj" else e["enpcBaseId"]), "name": e.get("name"),
            "territory": t, "instanceId": int(e["instanceId"]), "position": [round(float(v), 3) for v in e["position"]],
            "yaw": round(float(e.get("yaw") or 0.0), 4),
            "layer": e.get("layer"), "layerClass": e.get("layerClass"),
            "handlers": chain, "handlersHex": ["%#x" % h for h in chain], "handlerDetail": detail,
            "question": wr.get("Question") or None,
            "destTerritory": dest, "destPlaceName": by_id.get(dest, {}).get("placeName"), "destServed": by_id.get(dest, {}).get("served"),
            "popRange": pop, "dest": point, "destYaw": yaw, "destSource": source,
            "destSources": {"markers": mp is not None, "level": lv is not None},
            "sameTerritory": same, "role": role, "room": t if t in indoor else dest,
            "warpCondition": int(wr["WarpCondition"]), "requiredQuests": required,
            "requiredQuestsEnforced": [q for q in required if q in playable_ids],
            "conditionFailEvent": int(wr.get("ConditionFailEvent") or 0), "conditionSuccessEvent": int(wr.get("ConditionSuccessEvent") or 0),
        })
    records.sort(key=lambda r: (r["room"], {"entry": 0, "inner": 1, "exit": 2}[r["role"]], r["warpRow"], r["instanceId"]))

    # which playable quests need a room (issuer, receiver or a step target placed in an indoor territory)
    need: dict[int, set] = {}
    for q in playable:
        actors = [q.get("issuer") or {}, q.get("receiver") or {}] + [t for s in q.get("steps", []) for t in s.get("targetEnpc", [])]
        for a in actors:
            if int(a.get("territoryId") or 0) in indoor:
                need.setdefault(int(a["territoryId"]), set()).add(int(q["questId"]))

    rooms = {}
    for t in sorted(indoor):
        mine = [r for r in records if r["room"] == t]
        entries = [r for r in mine if r["role"] == "entry"]
        clue = sorted(int(w) for w, wr in warp_all.items() if int(wr["TerritoryType"]) == t and int(w) not in {r["warpRow"] for r in mine})
        rooms[str(t)] = {
            "placeName": by_id[t]["placeName"], "bg": by_id[t]["bg"], "unbuiltSheetRow": bool(by_id[t].get("unbuiltSheetRow")),
            "entry": [r["warpRow"] for r in entries] if entries else "OPEN",
            "inner": [r["warpRow"] for r in mine if r["role"] == "inner"],
            "exit": [r["warpRow"] for r in mine if r["role"] == "exit"],
            "otherWarpRowsToThisRoom": [{"warpRow": w, "warpCondition": int(warp_all[w]["WarpCondition"]),
                                         "requiredQuests": [q for q in (int((cond_all.get(int(warp_all[w]["WarpCondition"])) or {}).get("RequiredQuest%d" % i) or 0)
                                                                        for i in (1, 2, 3, 4)) if q],
                                         "question": warp_all[w].get("Question") or None} for w in clue],
            "playableQuestsNeedingRoom": sorted(need.get(t, ())),
        }
    return {
        "schema": 1,
        "generatedBy": "tools/original-client/travel/build_room_warps.py",
        "status": "E26-ranges part B, switch OF_ROOM_WARP (default off). Engineering data only; nothing here was seen in the client.",
        "labels": {
            "placement / handler chain / Warp row / destination point": "MEASURED-static (project data and local TC sheets EObj, ArrayEventHandler, Warp, WarpCondition, Level)",
            "the click arrives as Talk 766 with the layout instance id and one of `handlers`": "INFERRED",
            "the server only moves the character (no question window, no first-visit scene)": "INFERRED / adapted (implementation_choice for v1)",
            "requiredQuestsEnforced": "implementation_choice: only ids that are in playable.json",
            "rooms.<id>.entry OPEN": "no placed holder with a Warp handler to that room was found; how the original enters it is OPEN",
        },
        "counts": {
            "records": len(records), "eobj": sum(1 for r in records if r["holderKind"] == "EObj"), "enpc": sum(1 for r in records if r["holderKind"] == "ENpc"),
            "entry": sum(1 for r in records if r["role"] == "entry"), "inner": sum(1 for r in records if r["role"] == "inner"),
            "exit": sum(1 for r in records if r["role"] == "exit"),
            "destFromMarkers": sum(1 for r in records if r["destSource"] == "markers"), "destFromLevel": sum(1 for r in records if r["destSource"] == "level"),
            "rooms": len(rooms), "roomsWithOpenEntry": sorted(int(t) for t, v in rooms.items() if v["entry"] == "OPEN"),
            "playableQuests": len(playable), "playableQuestsNeedingARoom": len(set().union(*need.values())) if need else 0,
            "playableQuestsByRoom": {str(t): len(v) for t, v in sorted(need.items())},
        },
        "rooms": rooms,
        "records": records,
    }


def dump(doc: dict) -> str:
    head = {k: v for k, v in doc.items() if k != "records"}
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    lines = ",\n ".join(json.dumps(r, ensure_ascii=False) for r in doc["records"])
    return text + ',\n "records": [\n ' + lines + "\n ]\n}\n"


def main() -> int:
    text = dump(main_build()).replace("\n", "\r\n")
    if "--check" in sys.argv:
        if not OUT.is_file() or OUT.read_bytes().decode("utf-8") != text:
            print("room-warps.json is NOT up to date (run tools/original-client/travel/build_room_warps.py)")
            return 1
        print("room-warps.json up to date")
        return 0
    OUT.write_bytes(text.encode("utf-8"))
    print("wrote %s: %s" % (OUT.relative_to(PROJECT), json.dumps(json.loads(text)["counts"], ensure_ascii=False)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
