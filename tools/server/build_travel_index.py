"""Travel data for the authority's `teleport` and `warp` commands (src/Reimagined.Server/TerritoryTravel.cs).

Reads (read-only): data/territories/transports/<bg>.json (built bgs: aetherytes, departures, arrivals) and unbuilt.json
(sheet-only rows: aetheryte PopRange ids, Level-row warp sources), data/territories/served-index.json, the local TC
TerritoryTypeTelepo sheet (teleport map coordinates) and data/story/msq quests (evidence for the quest-granted trips).
Writes data/territories/travel-index.json:

  aetherytes[]  Aetheryte rows with kind "aetheryte" (not aethernet shards): territory, name, PopRange ids and positions.
  warps[]       one entry per (source placement, Warp row): source kind/base id/instance or Level row and position,
                destination territory, PopRange id, position/yaw when the data resolves one, WarpCondition gil, required
                quests (completeParam 2 = any of; inferred, see notes), class level, festival-only flag.
  telepo        TerritoryTypeTelepo X/Y per territory (input of the project teleport fee rule).
  grants[]      quest-granted free trips with the quest text that grants them (verbatim keys).

Run: py -3 tools/server/build_travel_index.py
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/story"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _msq_schema as S  # noqa: E402

TRANSPORTS = PROJECT / "data/territories/transports"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = PROJECT / "data/territories/travel-index.json"
QUESTS = PROJECT / "data/story/msq/quests"

# Quest-granted trips. Each entry names the quest text that grants it; the server makes the trip free while the quest is
# active (accepted, not completed). Evidence is re-read from the quest files below and copied verbatim into the index.
GRANTS = [
    # 131106: Limsa desk -> Gridania, the quest's second flight (TODO_05 talk to 黎・諾芙蘿 at the Limsa landing, TODO_06 wait
    # at the gangplank); without it the active quest would strand the player in Limsa (WarpCondition 9 needs a completion).
    {"questIds": [66064], "kind": "warp", "warpRows": [131101, 131102, 131106],
     "evidence": [(66064, "dialogue", "RAUBAHN_000_22"), (66064, "journal", "SEQ_03"), (66064, "journal", "SEQ_04"),
                  (66064, "todo", "TODO_02"), (66064, "todo", "TODO_05"), (66064, "todo", "TODO_06"), (66064, "system", "SYSTEM_000_300")],
     "rule": "the airship pass (飛空艇登艇證) from 66064 covers its own flights; after completion the WarpCondition gil applies "
             "(SYSTEM_000_300: from now on by paying gil)"},
    {"questIds": [66043], "kind": "warp", "warpRows": [], "match": "required-quest",
     "evidence": [(66043, "todo", "TODO_02"), (66043, "todo", "TODO_06")],
     "rule": "Gridania variant of the same airship chain (66043 海都與沙都): its flights are free while it is active"},
    {"questIds": [66082], "kind": "warp", "warpRows": [], "match": "required-quest",
     "evidence": [(66082, "todo", "TODO_02"), (66082, "todo", "TODO_06")],
     "rule": "Limsa variant of the same airship chain (66082 森都與沙都): its flights are free while it is active"},
    {"questIds": [69414], "kind": "teleport", "territories": [156],
     "evidence": [(69414, "dialogue", "MINFILIA_000_024")],
     "rule": "Minfilia pays the aetheryte fee for the trip to Mor Dhona (喪靈鐘, territory 156) while 69414 is active"},
]


def load(path: Path):
    return json.loads(path.read_text("utf-8"))


def quest_text(qid: int, section: str, key: str) -> str | None:
    path = QUESTS / f"{qid}.json"
    if not path.exists():
        return None
    for row in load(path).get("text", {}).get(section, []):
        if row.get("key") == key:
            return row.get("text")
    return None


def main() -> int:
    served = load(PROJECT / "data/territories/served-index.json")["territories"]
    served_by_id = {e["territoryId"]: bg for bg, e in served.items() if e.get("served")}
    unbuilt = load(TRANSPORTS / "unbuilt.json")["territories"]
    aetherytes: dict[int, dict] = {}
    warps: list[dict] = []
    arrivals: dict[int, dict] = {}  # PopRange id -> resolved position (from any transport file)

    for path in sorted(TRANSPORTS.glob("*.json")):
        if path.name in ("index.json", "unbuilt.json"):
            continue
        data = load(path)
        territory = data["territory"]
        for a in data.get("aetherytes", []):
            if a.get("kind") != "aetheryte":
                continue
            pops = [{"popRangeId": p["popRangeInstanceId"], "position": p.get("resolvedPosition")} for p in a.get("popRanges", [])]
            aetherytes[a["aetheryteRow"]] = {"aetheryteId": a["aetheryteRow"], "name": a.get("displayName"), "territoryId": a["territory"],
                                            "pops": pops, "marker": (a.get("lgbMarker") or {}).get("position"),
                                            "source": f"data/territories/transports/{path.name}"}
        for arr in data.get("arrivals", []):
            pop = arr["destPopRange"]
            if pop.get("resolvedPosition"):
                arrivals[pop["popRangeInstanceId"]] = {"position": pop["resolvedPosition"],
                                                       "yaw": (pop.get("levelRow") or {}).get("yaw"), "source": pop.get("positionSource")}
        for dep in data.get("departures", []):
            w = dep["warp"]
            c = w["condition"]
            src = dep["source"]
            pop = w["destPopRange"]
            placements = [{"instanceId": i["instanceId"], "position": i["position"], "festival": i.get("effectiveFestivalId", 0) != 0}
                          for i in src.get("instances", [])]
            placements += [{"instanceId": l["levelRow"], "position": l["position"], "festival": False}
                           for l in src.get("levelRows", []) if l["levelRow"] not in {p["instanceId"] for p in placements}]
            warps.append({
                "warpRow": w["warpRow"], "name": w.get("name"), "question": w.get("question"), "subtype": dep.get("subtype"),
                "sourceKind": src["type"], "sourceId": src.get("baseId"), "sourceName": src.get("displayName"),
                "territoryId": territory, "placements": placements, "festivalOnly": bool(src.get("festivalLayersOnly")),
                "destTerritoryId": w["destTerritoryType"], "destPopRangeId": pop["popRangeInstanceId"],
                "destPosition": pop.get("resolvedPosition"), "destYaw": (pop.get("levelRow") or {}).get("yaw"),
                "destPositionSource": pop.get("positionSource"),
                "gil": c["gil"], "requiredQuests": [q["id"] for q in c["requiredQuests"]], "completeParam": c["completeParam"],
                "questReward": c["questReward"], "classLevel": c["classLevel"], "warpCondition": c["warpCondition"],
                "logic": (w.get("logic") or {}).get("warpName"), "source": f"data/territories/transports/{path.name}",
            })
    # Sheet-only rows: aetheryte PopRange ids and Level-row warp sources of territories without a transport file.
    for tid, entry in unbuilt.items():
        tid = int(tid)
        for a in entry.get("aetherytes", []):
            if a.get("kind") != "aetheryte" or a["aetheryteRow"] in aetherytes:
                continue
            aetherytes[a["aetheryteRow"]] = {"aetheryteId": a["aetheryteRow"], "name": a.get("name"), "territoryId": tid,
                                            "pops": [{"popRangeId": p, "position": None} for p in a.get("popRangeIds", [])],
                                            "marker": None, "requiredQuestId": a.get("requiredQuestId"),
                                            "source": "data/territories/transports/unbuilt.json (sheet-only; positions from the served pack markers)"}
        bg = entry.get("name")
        if bg and (TRANSPORTS / f"{bg}.json").exists():
            continue  # the built transport file is authoritative
        for s in entry.get("warpSources", []):
            warps.append({
                "warpRow": s["warpRow"], "name": s.get("name"), "question": s.get("question"), "subtype": "sheet-only",
                "sourceKind": s["type"], "sourceId": s["baseId"], "sourceName": s.get("displayName"), "territoryId": tid,
                "placements": [{"instanceId": s["levelRow"], "position": s["position"], "festival": False}], "festivalOnly": False,
                "destTerritoryId": s["destTerritory"], "destPopRangeId": None, "destPosition": None, "destYaw": None,
                "destPositionSource": None, "gil": s.get("gil", 0), "requiredQuests": s.get("requiredQuests", []),
                "completeParam": 1, "questReward": 0, "classLevel": 0, "warpCondition": None, "logic": None,
                "source": "data/territories/transports/unbuilt.json warpSources (Level row; destination PopRange from the arrivals below)",
            })
    # Destination PopRange of sheet-only warps: the arrival of the same Warp row listed by the destination territory.
    arrival_by_warp: dict[int, int] = {}
    for tid, entry in unbuilt.items():
        for a in entry.get("warpArrivalsFrom", []):
            arrival_by_warp.setdefault(a["warpRow"], a["popRangeId"])
    for path in sorted(TRANSPORTS.glob("*.json")):
        if path.name in ("index.json", "unbuilt.json"):
            continue
        for arr in load(path).get("arrivals", []):
            arrival_by_warp.setdefault(arr["warpRow"], arr["destPopRange"]["popRangeInstanceId"])
    for w in warps:
        if w["destPopRangeId"] is None:
            w["destPopRangeId"] = arrival_by_warp.get(w["warpRow"])
        if w["destPosition"] is None and w["destPopRangeId"] in arrivals:
            w["destPosition"] = arrivals[w["destPopRangeId"]]["position"]
            w["destYaw"] = arrivals[w["destPopRangeId"]]["yaw"]
            w["destPositionSource"] = arrivals[w["destPopRangeId"]]["source"]
        w["sourceServed"] = w["territoryId"] in served_by_id
        w["destServed"] = w["destTerritoryId"] in served_by_id

    tt = S.read(EXD, "TerritoryTypeTelepo", None)
    telepo = {str(tid): {"x": tt[tid]["Column0"], "y": tt[tid]["Column1"]} for tid in sorted(served_by_id) if tid in tt and tt[tid]["Column0"]}

    grants = []
    for g in GRANTS:
        rows = list(g.get("warpRows", []))
        if g.get("match") == "required-quest":
            rows = sorted({w["warpRow"] for w in warps if set(g["questIds"]) & set(w["requiredQuests"])})
        evidence = [{"questId": q, "section": s, "key": k, "text": quest_text(q, s, k)} for q, s, k in g["evidence"]]
        grants.append({"questIds": g["questIds"], "kind": g["kind"], "warpRows": rows, "territories": g.get("territories", []),
                       "rule": g["rule"], "evidence": evidence})

    doc = {
        "schema": 1,
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "generatedBy": "tools/server/build_travel_index.py",
        "notes": [
            "completeParam 2 on WarpCondition rows that list several quests is read as any-of: rows 9 (airship) list the three city variants "
            "66043/66064/66082 of one chain step, of which a character completes only its own city's (inferred; single-quest rows carry 1).",
            "Teleport fee: not a sheet column (transport files: 'teleportGil: not a sheet column'). The authority uses the labelled project rule "
            "teleport-fee-v1 on the TerritoryTypeTelepo coordinates below.",
            "Level-row-only destinations (no LGB PopRange in the destination pack) use the Level row position and yaw.",
        ],
        "aetherytes": [aetherytes[k] for k in sorted(aetherytes)],
        "warps": sorted(warps, key=lambda w: (w["territoryId"], w["warpRow"], w["sourceId"] or 0)),
        "telepo": telepo,
        "grants": grants,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT, len(doc["aetherytes"]), "aetherytes", len(doc["warps"]), "warps",
          sum(1 for w in warps if w["sourceServed"] and w["destServed"]), "between served territories")
    for g in grants:
        print(" grant", g["questIds"], g["kind"], g["warpRows"], g["territories"], [bool(e["text"]) for e in g["evidence"]])
    import build_scripted_entries  # quest-script entries + transition survey (reads and merges into the file just written)
    return build_scripted_entries.main()


if __name__ == "__main__":
    raise SystemExit(main())
