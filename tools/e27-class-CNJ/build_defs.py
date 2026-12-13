"""E27 lane class-CNJ: build the closed per-quest records for the CNJ Lv5-30 class quests.

Inputs (read only): data/original-client/quests/definitions-e25d.json, class-CNJ-WHM.json, the installed TC sheets
(Level, Quest, ENpcResident, BNpcName, EventItem, Action) through tools/job_audit/local_excel.py.
Outputs: data/original-client/quests/e27-class-CNJ/{<id>.json, register.json, sheet-snapshot.json}.

Nothing here registers a quest. Every record is HELD: no CNJ Lv5-30 class quest needs only front-served capabilities.
Run:  python -I -B -X utf8 tools/e27-class-CNJ/build_defs.py --repo <root> [--tools-dir <root>/tools/job_audit] [--tables <exd dir>]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

QUESTS = [65584, 65627, 65683, 65628, 65629, 65976, 65977, 66615]
DEFAULT_TABLES = Path(__file__).resolve().parents[3] / "FINAL FANTASY XIV TC" / "素材提取/named_tables/exd"
OUT = "data/original-client/quests/e27-class-CNJ"
LABELS = "MEASURED = sheet row / Lua define / listener row read from a local file; INFERRED = reasoning from those; OPEN = needs a live session"

# Level-sheet columns (tools/job_audit schema): 0-2 position, 3 yaw, 4 radius, 5 object, 6 event, 7 map, 8 territory, 9 type
def level_row(rid, r):
    return {"levelId": rid, "territoryId": r["Column8"], "mapId": r["Column7"],
            "position": [round(r["Column0"], 3), round(r["Column1"], 3), round(r["Column2"], 3)],
            "yaw": round(r["Column3"], 5), "radius": round(r["Column4"], 3), "levelType": r["Column9"],
            "object": r["Column5"], "eventId": r["Column6"]}


# Per quest, per step seq: the Level rows of the event enemy of that step. The 65977 rows are bound by the Lua listener rows
# (actorSpawnSeq == step seq), not by "first row" (class-CNJ-WHM.json kill[].layoutLevelRow picks 3876178 for all three steps).
def kill_rows_from_listeners(cls_quest, seq):
    rows = []
    for s in cls_quest["steps"]:
        if s["seq"] != seq:
            continue
        for k in s.get("kill") or []:
            for r in k["rawListenerRows"]:
                if r["conditionType"] == 3 and r["actorSpawnSeq"] == seq:
                    rows.append({"listenerRow": r, "bnpcBaseId": k["bnpcBaseId"]})
    return rows


# Non-server blockers written from the local rows (exact; see STATUS.md for the row references).
BLOCKERS = {
    65584: [
        "capability event-enemies: step 2 spawns Level row 2320919 (BNpcBase 294) after the interact on EObj 2000883 (listener actorSpawnSeq 2); no served spawn-on-interact",
        "capability eobj-interact: EObj 2000883 土之濁 (Level row 3766545, territory 154): no front 'interact' sender (event_flow.py never sends it)",
        "kill name binding: BNpcName 134 污濁的土元精 is the ToDo text and the twin of Level row 2320919 in the Sapphire 3.3 layer QST_CLSCNJ001_001 only (legacy_layout_candidate); the TC Level row carries no BNpcName",
        "scene dispatch: order-exact by e25d, class file says 'inferred-name' (step 2 scene 2 vs 3 differ between the two files); cutscene 4 placement unverified in client",
    ],
    65627: [
        "capability eobj-interact: EObj 2000885 指定地點 (Level 3768182) before the 蜜蜂群 spawn and EObj 2000887 風之濁 (Level 3859463) at step 4",
        "capability event-enemies: step 2 event enemy Level row 3768148 (BNpcBase 295, name 蜜蜂群 BNpcName 553 by Sapphire twin QST_CLSCNJ002_001); actorDespawnSeq 255 (stays until quest end)",
        "capability quest-battle: QuestBattle 54 (territory 289) entry only at order-dp (scene 8); enemy script, waves, win/lose, timer have no source (adaptation)",
        "steps 1,3,4,5 scenes order-dp only (scenes 2/6/9 shared by three talk steps)",
    ],
    65683: [
        "same blockers as 65627 with EObj 2001229 (Level 3896297) and 2001230 (Level 3896298); QuestBattle 54 quest-battles/54.json names this quest as its linked quest, class-CNJ-WHM.json gives linkedQuest 852182 for 65627 (unexplained value, OPEN)",
        "join variant: prerequisite 65584 + 65669 (all)",
    ],
    65628: [
        "capability eobj-interact + event item: step 1 uses EventItem 2000121 無濁的清水 (Lua ITEM0, held in every sequence 0..255) on EObj 2000889 水之濁 (Level 3799225); listener rows for 2000889 carry questUInt8A 1 and 8 (the 8 is not decoded, OPEN); no front item-use",
        "capability event-enemies: Level row 3799227 (BNpcBase 297, 污濁的水元精 BNpcName 136 by Sapphire twin QST_CLSCNJ003_001)",
        "capability use-action: step 4 ToDo 對身受重傷的鬼哭隊隊員施放療傷 on NPC 1003001; Lua define ACTION0 = 120 (Action 120 = 療傷), listener rows of 1003001 carry questUInt8A 1 and 18 (18 not decoded, OPEN); nothing credits a cast on a quest NPC and the auto rotation never targets one",
        "capability quest-battle: QuestBattle 16 (territory 234), entry actor 1006158 has no name in the sheet, order-dp (scenes 17/34)",
        "steps 2-6 have no/ambiguous scene mapping (e25d gate); NPC 1003000 has an empty name in ENpcResident",
    ],
    65629: [
        "capability eobj-interact x3: EObj 2000891 (Level 3878294), 2000893 (Level 3771393), 2000895 (Level 3769497), all territory 148, type 45",
        "capability event-enemies x3: Level rows 3878392 / 3796339 / 3876177 (BNpcBase 294 / 299 / 297; names 134 / 135 / 136 by Sapphire twin QST_ClsCnj004_001)",
        "following NPC: 希爾菲 changes ENpcResident id per step (1002961 / 1002962 / 1002963) and scenes 2,3,5,6,8,9 are shared by three talk steps (speaker-join only)",
    ],
    65976: [
        "capability quest-battle: QuestBattle 56 (territory 291), entry actor 1008150 希爾菲, scene 11 shared by 4 steps; placement INFERRED",
        "capability scene-zone-move served, but steps 1 and quest-battle step have no scene mapping; 12 content scenes unassigned (2,3,4,6,7,8,28,29,30,36,37,38)",
        "EObj 2002551/2002552/2002553 (Level 4326366/4326393/4326375, territory 153) are listed by definitions-e25d as targetEobj but are 'present' actors in the Lua; role OPEN (eobj-interact kept as the conservative requirement)",
    ],
    65977: [
        "capability eobj-interact x3: EObj 2000899 (Level 3796483), 2000901 (Level 3796487), 2000906 (Level 3796492), territory 153",
        "capability event-enemies x3: Level rows 3876178 / 3876179 / 3876180 (BNpcBase 294, name 134 by Sapphire twin QST_CLSCNJ_006_001)",
        "capability quest-battle: QuestBattle 17 (territory 235), boss BNpcBase 301; entry actor 1002968 希爾菲 scene 26, placement INFERRED (last sequence)",
        "scenes 8,9,16,17,24,25 shared by four talk steps (speaker-join only)",
    ],
    66615: [
        "prerequisite 66049 青葉的思考 is outside this chain (previousQuestJoin all with 65977)",
        "capability quest-battle: QuestBattle 75 (territory 319), entry actor 1007850 拉雅・奧・神納, scene 2, placement order-dp; receiver 1006751 is in territory 153 while the issuer is in 133",
        "step 1 ToDo quantity 0 (talk) and EObj 2002391 (Level 4306511, territory 148) role OPEN (e25d lists it as targetEobj, so eobj-interact is kept as the conservative requirement)",
    ],
}


def served_caps(repo):
    import re
    src = (repo / "work/original-client-run/event_flow.py").read_text("utf-8")
    m = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src)
    return sorted(re.findall(r"'([^']+)'", m.group(1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--tools-dir", default=None)
    ap.add_argument("--tables", default=str(DEFAULT_TABLES))
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    sys.path.insert(0, a.tools_dir or str(repo / "tools/job_audit"))
    from local_excel import read_sheet  # noqa: PLC0415 (lazy: needs the installed TC sheets)
    T = Path(a.tables)
    qd = repo / "data/original-client/quests"
    e25d = json.loads((qd / "definitions-e25d.json").read_text("utf-8"))
    cls = json.loads((qd / "class-CNJ-WHM.json").read_text("utf-8"))
    defs = {q["questId"]: q for q in e25d["quests"]}
    clsq = {}
    for q in cls["quests"]:
        clsq.setdefault(q["questId"], q)
    L = read_sheet(T, "Level").rows
    names_q = read_sheet(T, "Quest", source_columns={0}).rows
    names_e = read_sheet(T, "ENpcResident", source_columns={0}).rows
    names_b = read_sheet(T, "BNpcName", source_columns={0}).rows
    items = read_sheet(T, "EventItem", source_columns={0}).rows
    acts = read_sheet(T, "Action", source_columns={0}).rows

    snap = {"schema": "e27-class-CNJ-sheet-snapshot/1", "labels": LABELS, "source": str(T), "quest": {}, "enpc": {}, "bnpcName": {}, "level": {}, "eventItem": {}, "action": {}}
    served = served_caps(repo)
    register = {"schema": "e27-class-CNJ-register/1",
                "note": "Integrator merge list. 'register' = quests that need only front-served capabilities and have no open gate; EMPTY for CNJ Lv5-30 (see held).",
                "frontServedCapabilities": served, "register": [], "held": []}

    def need_level(rid):
        r = L[rid]
        snap["level"][str(rid)] = level_row(rid, r)
        return snap["level"][str(rid)]

    e25d_sha = hashlib.sha256((qd / "definitions-e25d.json").read_bytes()).hexdigest()
    for qid in QUESTS:
        base = copy.deepcopy(defs[qid])
        c = clsq[qid]
        snap["quest"][str(qid)] = names_q[qid]["Column0"]
        caps = set(base.get("capabilities", []))
        for step in base["steps"]:
            # NPC rows
            for t in step.get("targetEnpc", []):
                lv = need_level(t["levelRow"])
                snap["enpc"][str(t["enpcBaseId"])] = names_e[t["enpcBaseId"]]["Column0"]
                assert lv["object"] == t["enpcBaseId"], (qid, step["seq"], t)
            # EObj placements from the Level sheet (type 45, Object == eobj id); e25d has them unknown for 65584/65629/65977
            eo_fixed = []
            for t in step.get("targetEobj", []):
                rows = [(rid, r) for rid, r in L.items() if r["Column5"] == t["eobjId"] and r["Column9"] == 45]
                assert len(rows) == 1, (qid, t, rows)
                rid, r = rows[0]
                lv = need_level(rid)
                eo_fixed.append({"eobjId": t["eobjId"], "name": t["name"], "territoryId": lv["territoryId"], "levelRow": rid,
                                 "position": lv["position"], "radius": lv["radius"], "evidence": "client-sheet (Level row, Object == EObj id, type 45)",
                                 "e25dEvidence": t.get("evidence")})
            # de-duplicate repeated EObj (65628 step 1 lists 2000889 twice in e25d)
            seen, uniq = set(), []
            for t in eo_fixed:
                if t["eobjId"] not in seen:
                    seen.add(t["eobjId"]); uniq.append(t)
            if uniq or step.get("targetEobj"):
                step["targetEobj"] = uniq
                caps.add("eobj-interact")
            # kills -> event enemies bound to the Level row of the Lua listener of this step
            for k in step.get("kills", []):
                lr = kill_rows_from_listeners(c, step["seq"])
                if k.get("eventEnemy"):
                    rows = [k["eventEnemy"]["levelRow"]]
                else:
                    rows = [x["listenerRow"]["conditionValue"] for x in lr]
                assert len(rows) == 1, (qid, step["seq"], rows)
                rid = rows[0]
                lv = need_level(rid)
                snap["bnpcName"][str(k["bnpcNameId"])] = names_b[k["bnpcNameId"]]["Column0"]
                k.pop("counter", None)
                k["qty"] = 1
                k["eventEnemy"] = {"levelRow": rid, "placement": lv,
                                   "evidence": "client-sheet listener (Quest Lua ConditionType 3 row, actorSpawnSeq == step seq) + Level row",
                                   "nameBinding": "INFERRED: Sapphire 3.3 legacy layer twin of the Level row + ToDo text; TC Level rows carry no BNpcName"}
                assert lv["object"] == k["bnpcBaseId"], (qid, step["seq"], lv["object"], k["bnpcBaseId"])
                caps.add("event-enemies")
            if step.get("kills") or step.get("targetEobj"):
                step["e27ListenerSeq"] = step["seq"]
        if base.get("questBattles"):
            caps.add("quest-battle")
        if qid == 65628:
            caps.add("use-action")
            for step in base["steps"]:
                if step["seq"] == 4:
                    step["actionIds"] = [120]
                    step["actionEvidence"] = "MEASURED define ACTION0 = 120 in the quest Lua (no listener uses it) and Action 120 = 療傷; role as 'cast on NPC 1003001' is INFERRED from ToDo text"
                if step["seq"] == 1:
                    step["eventItems"] = [{"eventItemId": 2000121, "name": items[2000121]["Column0"], "evidence": "MEASURED Lua ITEM0 held in sequences 0..255"}]
            snap["eventItem"]["2000121"] = items[2000121]["Column0"]
            snap["action"]["120"] = acts[120]["Column0"]
        base["schema"] = "e27-class-CNJ-quest/1"
        base["status"] = "held"
        base["registrable"] = False
        base["capabilities"] = sorted(caps)
        base["missingCapabilities"] = sorted(c_ for c_ in caps if c_ not in served)
        base["e27"] = {"labels": LABELS, "sourceDefinition": "data/original-client/quests/definitions-e25d.json", "sourceSha256": e25d_sha,
                       "blockers": BLOCKERS[qid], "e25dCapabilities": defs[qid].get("capabilities", []), "e25dGates": defs[qid].get("gates", [])}
        out = repo / OUT / f"{qid}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(base, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        register["held"].append({"questId": qid, "name": base["name"], "level": base["level"], "file": f"e27-class-CNJ/{qid}.json",
                                 "missingCapabilities": base["missingCapabilities"], "gates": defs[qid].get("gates", []), "blockers": BLOCKERS[qid]})
    for key in ("quest", "enpc", "bnpcName", "level", "eventItem", "action"):
        snap[key] = dict(sorted(snap[key].items(), key=lambda kv: int(kv[0])))
    (repo / OUT / "register.json").write_text(json.dumps(register, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (repo / OUT / "sheet-snapshot.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", len(QUESTS), "records; register empty:", register["register"] == [])


if __name__ == "__main__":
    main()
