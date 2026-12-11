"""Quest-script territory entries and the transition survey (called by build_travel_index.py; also runnable alone for the survey).

Why this exists. A Warp row (TC sheet `Warp`) is normally triggered by an ENpc (`ENpcBase.ENpcData`) or an EObj (`EObj` Data)
holding its id. Warp 131098 (要進入銀胄團總長室嗎？, TerritoryType 210, PopRange 4087066, WarpCondition 8 = quest 66087) is held by
no ENpcBase, no EObj and no Level row EventId (checked below), so the transport files list it as an arrival without a source.
The entry is expressed by the quest instead: the Quest sheet script parameters of 66087 carry TERRITORYTYPE0 = 210 and
POPRANGE0 = 4087066 (the Warp row's own TerritoryType and PopRange), and the quest text sheet's Q1_000_1 (the YesNo the guard
scenes ask) is the Warp's Question verbatim. Rule applied to every quest of the chain (data/story/quests/quests):

  a Warp row WITHOUT a placed ENpc/EObj source whose (TerritoryType, PopRange) equals a quest's (TERRITORYTYPEn, POPRANGEn)
  parameters AND whose Question text equals one of that quest's system texts is a QUEST-SCRIPT ENTRY of that quest.

Its source NPC is the quest ACTOR that (a) the quest script accepts an interaction for (IsAcceptEvent returns true for it in some
sequence), (b) is placed in a territory other than the destination and (c) is unique under (a) and (b); otherwise the entry stays
unresolved with the candidates listed (nothing invented). The Warp's own ConditionSuccessEvent / ConditionFailEvent rows
(DefaultTalk) are the guard's two answers. WarpCondition quests count as met while the quest is accepted or completed for a
quest-script entry (inference: the entered room is the destination of the quest's own first ToDo, and the quest is the only
condition the sheet names).

Outputs: the entries are merged into data/territories/travel-index.json warps (build_travel_index.py calls this module last), and data/territories/transition-survey.json
(every Warp row classified by source kind; the rooms the 2.0 main story enters with entry and exit status).
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/territory/transport"))
import _sheets as SH  # noqa: E402

QUESTS = PROJECT / "data/story/quests/quests"
SCENES = PROJECT / "data/story/scenes"
SURVEY = PROJECT / "data/territories/transition-survey.json"


def load(path):
    return json.loads(Path(path).read_text("utf-8"))


def accepted_actors(scene_path: Path) -> dict[str, list[str]]:
    """IsAcceptEvent hook: ACTORn -> sequences for which the hook returns true (positive atoms of the condition only)."""
    if not scene_path.exists():
        return {}
    scene = load(scene_path)
    hook = (scene.get("hooks") or {}).get("IsAcceptEvent")
    out: dict[str, list[str]] = {}
    if not hook:
        return out
    for step in hook["steps"]:
        if step.get("method") != "return" or step.get("args") != [True]:
            continue
        cond = step.get("condition", "")
        atoms = [a.strip() for a in cond.split(" and ")]
        actor = next((re.fullmatch(r"p3 == (ACTOR\d+)", a).group(1) for a in atoms if re.fullmatch(r"p3 == (ACTOR\d+)", a)), None)
        seq = next((re.search(r"== (SEQ_\w+)$", a).group(1) for a in atoms if "GetQuestSequence" in a and re.search(r"== (SEQ_\w+)$", a)), None)
        if actor:
            out.setdefault(actor, []).append(seq or "any")
    return out


def yes_no_speakers(quest: dict, question: str) -> list[dict]:
    """Scenes of the quest whose YesNo uses the Warp's Question text key, with the speaker keys of that scene's Talk lines."""
    keys = {r["key"] for r in quest["text"].get("system", []) if r["text"] == question}
    path = SCENES / f"{quest['id']}.json"
    out = []
    if not path.exists():
        return out
    for sc in load(path)["scenes"]:
        if any(st["kind"] == "yes_no" and any(k in json.dumps(st["args"]) for k in keys) for st in sc["steps"]):
            out.append({"quest": quest["id"], "scene": sc["scene"], "speakers": sorted({x["speakerKey"] for x in sc["steps"] if x["kind"] == "talk" and x.get("speakerKey")})})
    return out


def main() -> int:
    warp = SH.read("Warp").rows
    wcond = SH.read("WarpCondition").rows
    talk = SH.read("DefaultTalk").rows
    level = SH.read("Level").rows
    enpc = SH.read("ENpcBase").rows
    eobj = SH.read("EObj").rows
    eobj_status = SH.SHEET_STATUS.get("EObj")
    travel = load(PROJECT / "data/territories/travel-index.json") if (PROJECT / "data/territories/travel-index.json").exists() else {"warps": []}
    served = load(PROJECT / "data/territories/served-index.json")["territories"]
    served_ids = {e["territoryId"]: (e["served"], bg) for bg, e in served.items() if e.get("served")}
    sibling_of: dict[int, str] = {}
    for bg, e in served.items():
        for sid in e.get("siblings", []) + [e["territoryId"]]:
            sibling_of.setdefault(sid, bg)

    # Warp rows that a placed ENpc/EObj source reaches (transport files / travel index, entries not made by this module).
    GENERATED = ("quest-script-entry", "level-row-holder")
    placed = {w["warpRow"] for w in travel["warps"] if w.get("subtype") not in GENERATED and w.get("placements")}
    held_by_npc: dict[int, list[int]] = {}
    for base, row in enpc.items():
        for n, v in row.items():
            if n.startswith("ENpcData") and v in warp:
                held_by_npc.setdefault(v, []).append(base)
    held_by_eobj: dict[int, list[int]] = {}
    for base, row in eobj.items():
        v = row.get("Column0")
        if v in warp:
            held_by_eobj.setdefault(v, []).append(base)
    held_by_level = {}
    for lid, row in level.items():
        if row.get("EventId") in warp:
            held_by_level.setdefault(row["EventId"], []).append(lid)

    # Quest-script entries.
    entries, unresolved = [], []
    quest_files = sorted(glob.glob(str(QUESTS / "*.json")))
    by_key: dict[tuple[int, int], list[tuple[dict, str]]] = {}
    for qf in quest_files:
        q = load(qf)
        params = {p["instruction"]: p["value"] for p in q.get("questParams", [])}
        for name, value in params.items():
            m = re.fullmatch(r"POPRANGE(\d+)", name)
            if m and f"TERRITORYTYPE{m.group(1)}" in params:
                by_key.setdefault((params[f"TERRITORYTYPE{m.group(1)}"], value), []).append((q, m.group(1)))
    matches: dict[int, list[dict]] = {}
    for row_id, w in sorted(warp.items()):
        if not w["PopRange"] or w["TerritoryType"] == 0 or row_id in placed:
            continue
        for q, n in by_key.get((w["TerritoryType"], w["PopRange"]), []):
            if w["Question"] not in {r["text"] for r in q["text"].get("system", [])}:
                continue
            acc = accepted_actors(SCENES / f"{q['id']}.json")
            actors = {p["instruction"]: p["value"] for p in q["questParams"] if re.fullmatch(r"ACTOR\d+", p["instruction"])}
            cands = []
            for a in q.get("scriptActors", []):
                inst = next((k for k, v in actors.items() if v == a["id"]), None)
                if inst is None or inst not in acc:
                    continue
                for pl in a.get("placementCandidates", []):
                    if pl["territoryId"] != w["TerritoryType"] and pl["levelType"] == 8:
                        cands.append({"actor": inst, "id": a["id"], "name": a["name"], "levelId": pl["levelId"], "territoryId": pl["territoryId"],
                                      "position": pl["position"], "sequences": acc[inst]})
            dest = next((p for p in q["content"]["popRanges"] if p["id"] == w["PopRange"]), None)
            matches.setdefault(row_id, []).append({"quest": q, "n": n, "cands": cands, "dest": dest})
    for row_id, ms in matches.items():
        w = warp[row_id]
        # Source actor: accepted by the script and placed outside the destination in EVERY quest that uses this Warp row (one quest: unique
        # candidate; several quests: the single actor common to all of them).
        common = None
        for m in ms:
            ids = {(c["id"], c["levelId"]) for c in m["cands"]}
            common = ids if common is None else common & ids
        q, n, dest = ms[0]["quest"], ms[0]["n"], ms[0]["dest"]
        base = {"warpRow": row_id, "questIds": [m["quest"]["id"] for m in ms], "questNames": [m["quest"]["name"] for m in ms],
                "question": w["Question"], "destTerritoryId": w["TerritoryType"], "destPopRangeId": w["PopRange"]}
        if common and len({c[0] for c in common}) == 1:
            sid, lid = next(iter(common))
            ms_c = [c for m in ms for c in m["cands"] if c["id"] == sid and c["levelId"] == lid]
            c = ms_c[0]
            basis = "unique" if len(ms) == 1 else f"common-to-{len(ms)}-quests"
            lv = level.get(w["PopRange"], {})
            cond = wcond.get(w["WarpCondition"], {})
            entries.append({
                "warpRow": row_id, "name": w["Name"] or None, "question": w["Question"], "subtype": "quest-script-entry",
                "sourceKind": "ENpc", "sourceId": c["id"], "sourceName": c["name"], "territoryId": c["territoryId"],
                "placements": [{"instanceId": c["levelId"], "position": c["position"], "festival": False}], "festivalOnly": False,
                "destTerritoryId": w["TerritoryType"], "destPopRangeId": w["PopRange"],
                "destPosition": [round(lv["X"], 3), round(lv["Y"], 3), round(lv["Z"], 3)] if lv else (dest["levelRow"]["position"] if dest else None),
                "destYaw": lv.get("Yaw") if lv else None,
                "destPositionSource": "Level row of the quest POPRANGE (sheet Level, type 40)",
                "gil": cond.get("Gil", 0),
                "requiredQuests": [cond[f"RequiredQuest{i}"] for i in range(1, 5) if cond.get(f"RequiredQuest{i}")],
                "completeParam": cond.get("CompleteParam", 1), "questReward": cond.get("QuestReward", 0), "classLevel": cond.get("ClassLevel", 0),
                "warpCondition": w["WarpCondition"], "logic": None,
                "successText": talk.get(w["ConditionSuccessEvent"], {}).get("Text0") if w["ConditionSuccessEvent"] else None,
                "failText": talk.get(w["ConditionFailEvent"], {}).get("Text0") if w["ConditionFailEvent"] else None,
                "successEvent": w["ConditionSuccessEvent"], "failEvent": w["ConditionFailEvent"],
                "questScript": {"questIds": base["questIds"], "questNames": base["questNames"], "instruction": f"POPRANGE{n}/TERRITORYTYPE{n}",
                                "actor": c["actor"], "sequences": c["sequences"], "sourceBasis": basis,
                                "yesNoScenes": [y for m in ms for y in yes_no_speakers(m["quest"], w["Question"])],
                                "evidence": f"Warp {row_id} (TerritoryType {w['TerritoryType']}, PopRange {w['PopRange']}) = POPRANGE/TERRITORYTYPE params of quest(s) "
                                            f"{base['questIds']}; Warp.Question = a quest system text; {c['actor']} {c['id']} is accepted by the quest script "
                                            f"({basis}) and placed outside the destination"},
                "sourceServed": c["territoryId"] in served_ids, "destServed": w["TerritoryType"] in served_ids,
                "source": "tools/server/build_scripted_entries.py (Warp + WarpCondition + DefaultTalk sheets, quest script params, IsAcceptEvent hook)"})
        else:
            unresolved.append({**base, "candidatesPerQuest": {m["quest"]["id"]: [(c["actor"], c["id"], c["name"], c["territoryId"]) for c in m["cands"]] for m in ms},
                               "why": "no single actor common to the quests that use this Warp row"})

    # Holder placed by a Level row (type 8 ENpc / type 45 EObj) in a served territory that the transport files did not list (rooms and towns without a transport file).
    npc_names = {k: v.get("Singular") for k, v in SH.read("ENpcResident").rows.items()}
    eobj_names = {k: v.get("Singular") for k, v in SH.read("EObjName").rows.items()}
    served_territory_ids = set(served_ids)
    level_entries = []
    quest_script_rows = {e["warpRow"] for e in entries}
    for row_id, w in sorted(warp.items()):
        if row_id in placed or row_id in quest_script_rows or not w["TerritoryType"] or not w["PopRange"]:
            continue
        for kind, bases, lt, names in (("ENpc", held_by_npc.get(row_id, []), 8, npc_names), ("EObj", held_by_eobj.get(row_id, []), 45, eobj_names)):
            for base in bases:
                by_territory: dict[int, list[tuple[int, dict]]] = {}
                for lid, v in level.items():
                    if v["Object"] == base and v["Type"] == lt and v["Territory"] in served_territory_ids:
                        by_territory.setdefault(v["Territory"], []).append((lid, v))
                for territory, pls in by_territory.items():
                    cond = wcond.get(w["WarpCondition"], {})
                    dl = level.get(w["PopRange"])
                    level_entries.append({
                        "warpRow": row_id, "name": w["Name"] or None, "question": w["Question"] or None, "subtype": "level-row-holder",
                        "sourceKind": kind, "sourceId": base, "sourceName": names.get(base), "territoryId": territory,
                        "placements": [{"instanceId": lid, "position": [round(v["X"], 3), round(v["Y"], 3), round(v["Z"], 3)], "festival": False} for lid, v in pls],
                        "festivalOnly": False, "destTerritoryId": w["TerritoryType"], "destPopRangeId": w["PopRange"],
                        "destPosition": [round(dl["X"], 3), round(dl["Y"], 3), round(dl["Z"], 3)] if dl else None, "destYaw": dl.get("Yaw") if dl else None,
                        "destPositionSource": "Level row (type 40)" if dl else None, "gil": cond.get("Gil", 0),
                        "requiredQuests": [cond[f"RequiredQuest{i}"] for i in range(1, 5) if cond.get(f"RequiredQuest{i}")],
                        "completeParam": cond.get("CompleteParam", 1), "questReward": cond.get("QuestReward", 0), "classLevel": cond.get("ClassLevel", 0),
                        "warpCondition": w["WarpCondition"], "logic": None,
                        "sourceServed": True, "destServed": w["TerritoryType"] in served_ids,
                        "source": f"tools/server/build_scripted_entries.py: {kind}{'Base.ENpcData' if kind == 'ENpc' else ' Data (EObj column 0)'} holds Warp {row_id}; Level rows type {lt} object {base}"})

    # Survey of every Warp row by source kind.
    kinds: dict[str, list[int]] = {}
    for row_id, w in warp.items():
        if not w["TerritoryType"]:
            continue
        if row_id in placed: k = "placed-source"
        elif row_id in quest_script_rows: k = "quest-script-entry"
        elif any(e["warpRow"] == row_id for e in level_entries): k = "level-row-holder"
        elif row_id in held_by_npc: k = "enpc-data-not-placed"
        elif row_id in held_by_eobj: k = "eobj-data-not-placed"
        elif row_id in held_by_level: k = "level-event-id"
        elif any(u["warpRow"] == row_id for u in unresolved): k = "quest-script-unresolved"
        else: k = "no-source-found"
        kinds.setdefault(k, []).append(row_id)

    # Rooms the 2.0 main story enters: indoor territories (bg /evt/ or served kind indoor) referenced by an ARR main-story quest.
    rooms: dict[int, dict] = {}
    for qf in quest_files:
        q = load(qf)
        if not q.get("inMsq") or q.get("expansion", {}).get("id") != 0:
            continue
        for t in q.get("territories", []):
            tid = t["id"]
            bg = sibling_of.get(tid)
            e = served.get(bg) if bg else None
            if e is None or "/evt/" not in (e.get("bgPath") or "") and e.get("served") != "indoor":
                continue
            r = rooms.setdefault(tid, {"territoryId": tid, "name": t["name"], "bg": bg, "served": e.get("served"), "quests": []})
            r["quests"].append(q["id"])
    placed_warps = [x for x in travel["warps"] if x.get("subtype") not in GENERATED] + level_entries + entries
    for tid, r in sorted(rooms.items()):
        into = [w for w in warp.items() if w[1]["TerritoryType"] == tid and w[1]["PopRange"]]
        r["entries"] = []
        for row_id, w in into:
            ph = [x for x in placed_warps if x["warpRow"] == row_id and x.get("subtype") not in GENERATED and x.get("placements")]
            lh = [x for x in level_entries if x["warpRow"] == row_id]
            qs = next((e for e in entries if e["warpRow"] == row_id), None)
            r["entries"].append({"warpRow": row_id, "question": w["Question"], "servedBy": "placed-source" if ph else "quest-script-entry" if qs else "level-row-holder" if lh else "none",
                                 "sourceIds": sorted({p["sourceId"] for p in ph + lh} | ({qs["sourceId"]} if qs else set())),
                                 "sourceTerritory": sorted({p["territoryId"] for p in ph + lh} | ({qs["territoryId"]} if qs else set())),
                                 "heldByEnpcData": held_by_npc.get(row_id, []), "heldByEobjData": held_by_eobj.get(row_id, [])})
        r["exits"] = [{"warpRow": x["warpRow"], "sourceKind": x["sourceKind"], "sourceId": x["sourceId"], "sourceName": x["sourceName"],
                       "destTerritoryId": x["destTerritoryId"], "destServed": x["destServed"], "placements": len(x["placements"])}
                      for x in placed_warps if x["territoryId"] == tid]
        r["quests"] = sorted(set(r["quests"]))
    doc = {"schema": 1, "generatedBy": "tools/server/build_scripted_entries.py",
           "eobjSheetStatus": eobj_status,
           "warpRowsBySource": {k: {"count": len(v), "rows": v if len(v) <= 60 else v[:60] + ["..."]} for k, v in sorted(kinds.items())},
           "questScriptEntries": [{k: e[k] for k in ("warpRow", "question", "sourceId", "sourceName", "territoryId", "destTerritoryId", "destPopRangeId", "requiredQuests")}
                                  | {"questIds": e["questScript"]["questIds"], "basis": e["questScript"]["sourceBasis"], "sourceServed": e["sourceServed"], "destServed": e["destServed"]}
                                  for e in entries],
           "levelRowHolderEntries": len(level_entries),
           "questScriptUnresolved": unresolved,
           "rooms": list(rooms.values())}
    SURVEY.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8")
    if travel["warps"] or (PROJECT / "data/territories/travel-index.json").exists():
        index_path = PROJECT / "data/territories/travel-index.json"
        merged = load(index_path)
        merged["warps"] = [w for w in merged["warps"] if w.get("subtype") not in GENERATED] + entries + level_entries
        merged["warps"].sort(key=lambda w: (w["territoryId"], w["warpRow"], w["sourceId"] or 0))
        merged["questScriptEntries"] = len(entries); merged["levelRowHolderEntries"] = len(level_entries)
        index_path.write_text(json.dumps(merged, ensure_ascii=False, indent=1) + chr(10), encoding="utf-8")
    print("quest-script entries", len(entries), "unresolved", len(unresolved), {k: len(v) for k, v in kinds.items()})
    for e in entries:
        print(" ", e["warpRow"], e["questScript"]["questIds"], e["questScript"]["sourceBasis"], e["sourceName"], e["territoryId"], "->", e["destTerritoryId"], e["sourceServed"], e["destServed"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
