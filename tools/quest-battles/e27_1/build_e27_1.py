"""Lane qb-1 (E27): per-battle instance data for quest battles, part 1 of 4.

Part 1 = the first 25 battles of work/e26/plan/questbattle-enemies.md section 2 in listed order
(97 headings split 25/24/24/24): QB2..QB26.

Read-only inputs:
  - data/original-client/quest-battles/<qb>.json        (project data: params, layout, entry, winLose, adaptedProposal)
  - work/quest-data/cache/records.json                   (quest steps from the Quest sheet, generator cache)
  - data/story/quests/quests/<quest>.json `text`        (local TC quest text sheet export)
  - work/e26/plan/questbattle-enemies.md section 1       (master table: project entry / R10 route clue columns, quoted verbatim)
  - installed TC sheets (read only): QuestBattle, TerritoryType, ContentFinderCondition, PlaceName, Level, BNpcBase,
    BNpcName, ModelChara  via work/quest-data/common.py -> tools/story/_msq_schema.py
Output: one file per battle + register.json in --out (required; nothing is written anywhere else).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e27_1/build_e27_1.py --out <dir>

No enemy is ever written as bound: placement evidence for a BNpcName (an LGB BNPC instance object of the battle's
layer set, or a client nameplate observation) does not exist locally for any row (plan section 0/3). Every battle
therefore stays closed (status "closed"); the entry code must refuse it (wp-quest-battle.md section 5 gate).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("E27_PROJECT") or Path(__file__).resolve().parents[3])  # env only for running a scratch copy
sys.path.insert(0, str(PROJECT / "work" / "quest-data"))
import common as C  # noqa: E402  (read-only sheet reader)

PART1 = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]
SCHEMA = "e27-quest-battle-instance/1"
PLAN = "work/e26/plan/questbattle-enemies.md"
SPEC = "work/e26/specs/wp-quest-battle.md"
EXD_DIR = "素材提取/named_tables/exd"
# Physical columns of the schema-less reads (checked by self_check below against values quoted in the plan).
BASE_BATTALION, BASE_MODELCHARA = "Column1", "Column5"
MC_TYPE, MC_MODEL, MC_BASE, MC_VARIANT = "Column0", "Column1", "Column2", "Column3"


def jread(p):
    return json.loads(Path(p).read_text("utf-8"))


def plan_master_rows():
    """{(qb, questId): {'projectEntry':..., 'route':..., 'battleStep':...}} quoted verbatim from section 1."""
    out = {}
    for line in (PROJECT / PLAN).read_text("utf-8").splitlines():
        m = re.match(r"^\| (\d+) \| (\d+) ", line)
        if not m:
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) < 15:
            continue
        out[(int(cols[0]), int(cols[1].split()[0]))] = {
            "battleStep": cols[6], "resultListenerSeq": cols[7], "projectEntry": cols[8], "routeClue": cols[9]}
    return out


def plan_part1_order():
    heads = [int(m.group(1)) for m in re.finditer(r"^### QB(\d+) ", (PROJECT / PLAN).read_text("utf-8"), re.M)]
    n = len(heads)
    size = -(-n // 4)  # first part takes the remainder: 25 of 97
    return heads[:size], n


def text_rows(qid):
    p = PROJECT / "data/story/quests/quests" / f"{qid}.json"
    if not p.exists():
        return None, []
    t = jread(p).get("text") or {}
    rows = []
    for group in ("journal", "todo", "dialogue", "system", "other"):
        for r in t.get(group) or []:
            rows.append((group, r.get("key"), r.get("row"), r.get("text") or ""))
    return t.get("sheet"), rows


def self_check(base, mc):
    # values quoted in work/e26/plan/questbattle-enemies.md section 3 (BNpcBase -> ModelChara; ModelChara 84 fields)
    assert base[549][BASE_MODELCHARA] == 84 and base[549][BASE_BATTALION] == 4, "BNpcBase column map changed"
    assert base[933][BASE_MODELCHARA] == 363 and base[885][BASE_MODELCHARA] == 363, "BNpcBase column map changed"
    m = mc[84]
    assert (m[MC_TYPE], m[MC_MODEL], m[MC_BASE], m[MC_VARIANT]) == (3, 21, 1, 4), "ModelChara column map changed"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    order, total = plan_part1_order()
    assert order == PART1, f"plan order changed: {order}"
    master = plan_master_rows()
    records = jread(PROJECT / "work/quest-data/cache/records.json")

    qbs = C.rd("QuestBattle")
    tt = C.rd("TerritoryType", want={"Name", "Bg", "PlaceName", "ContentFinderCondition", "QuestBattle",
                                     "TerritoryIntendedUse", "BGM", "WeatherRate", "ExclusiveType"})
    cfc = C.rd("ContentFinderCondition", want={"Name", "ShortCode", "TerritoryType", "Content", "ContentLinkType",
                                               "ContentMemberType", "ClassJobLevelSync"})
    place = C.rd("PlaceName", schema=False)
    lvl = C.rd("Level")
    base = C.rd("BNpcBase", schema=False)
    names = C.rd("BNpcName", schema=False)
    mc = C.rd("ModelChara", schema=False)
    enpc = C.rd("ENpcResident", want={"Singular", "Title"})
    self_check(base, mc)

    def tc_name(i):
        r = names.get(i)
        return None if r is None else r["Column0"]

    def identity(b):
        r = base.get(b)
        if r is None:
            return {"bnpcBaseId": b, "rowExists": False}
        m = mc.get(r[BASE_MODELCHARA]) or {}
        return {"bnpcBaseId": b, "battalion": r[BASE_BATTALION], "modelCharaId": r[BASE_MODELCHARA],
                "modelChara": {k: m.get(c) for k, c in (("type", MC_TYPE), ("model", MC_MODEL), ("base", MC_BASE),
                                                        ("variant", MC_VARIANT))} if m else None,
                "label": "MEASURED (TC BNpcBase/ModelChara sheets); identity only, never name or placement evidence"}

    register = []
    for qb in PART1:
        src = PROJECT / "data/original-client/quest-battles" / f"{qb}.json"
        d = jread(src)
        row = qbs[qb]
        params = []
        for i in range(220):
            ins = row.get(f"QuestBattleParams[{i}].ScriptInstruction")
            val = row.get(f"QuestBattleParams[{i}].ScriptValue")
            if ins:
                params.append({"slot": i, "instruction": ins, "value": val})
        pmap = {p["instruction"]: p["value"] for p in params}
        terrs = sorted(t for t, r in tt.items() if r["QuestBattle"] == qb)
        assert len(terrs) == 1, (qb, terrs)
        terr = terrs[0]
        tr = tt[terr]
        crow = cfc.get(tr["ContentFinderCondition"], {})
        hosts = sorted(t for t, r in tt.items() if r["Bg"] == tr["Bg"] and r["QuestBattle"] == 0
                       and r["TerritoryIntendedUse"] == 1)
        pops = sorted((rid, r) for rid, r in lvl.items() if r["Territory"] == terr and r["Type"] == 40)

        # quests that use this battle: the project file's quest plus every master-table row with this QB
        qids = sorted({d["quest"]["id"]} | {q for (b, q) in master if b == qb})
        quests = []
        all_text = []
        for qid in qids:
            rec = records.get(str(qid)) or {}
            steps = rec.get("steps") or []
            qsteps = [s for s in steps if s.get("type") == "quest-battle"]
            # sequenced step of type quest-battle (MEASURED) that names this battle (or names none)
            bsteps = [s for s in qsteps if isinstance(s.get("seq"), int)
                      and qb in (s.get("questBattleEntry") or [qb])]
            # unsequenced battle record of this QB: generator placement candidate (INFERRED)
            loose = [s for s in qsteps if s.get("seq") is None and s.get("questBattleId") == qb]
            seqs = [s["seq"] for s in steps if isinstance(s.get("seq"), int)]
            after = None
            if bsteps:
                later = [s for s in steps if isinstance(s.get("seq"), int) and s["seq"] > bsteps[-1]["seq"]]
                if later:
                    s = later[0]
                    after = {"seq": s["seq"], "type": s.get("type"),
                             "actors": [a.get("name") for a in s.get("actors") or []]}
            sheet, rows = text_rows(qid)
            all_text += [(qid, sheet, *r) for r in rows]
            m = master.get((qb, qid), {})
            entry = d.get("entry") if qid == d["quest"]["id"] else None
            quests.append({
                "questId": qid, "name": rec.get("name"), "level": rec.get("level"), "nativeId": rec.get("nativeId"),
                "nameLabel": "MEASURED (Quest sheet via work/quest-data/cache/records.json)",
                "sequences": seqs,
                "promptStep": None if (entry is None or entry.get("questSequence") is None) else {
                    "seq": entry.get("questSequence"), "actor": entry.get("actor"), "promptScene": entry.get("promptScene"),
                    "scenes": entry.get("scenes"), "confidence": entry.get("confidence"), "basis": entry.get("basis"),
                    "label": "INFERRED (project alignment, data/original-client/quest-battles/%d.json entry); OPEN until the client opens the prompt (L-1)" % qb},
                "promptStepPlanText": m.get("projectEntry"),
                "battleStep": [{"seq": s["seq"], "todo": [t.get("text") for t in s.get("todos") or []]} for s in bsteps] or None,
                "battleStepPlanText": m.get("battleStep"),
                "battleStepLabel": ("MEASURED (Quest sheet step of type quest-battle)" if bsteps else
                                    "OPEN: the quest has no sequenced step of type quest-battle for this battle"),
                "unsequencedBattle": [{"afterSeq": (s.get("placementCandidate") or {}).get("afterSeq"),
                                       "entryScenes": s.get("entryScenes"),
                                       "label": "INFERRED (records.json placementCandidate; not stated by any local source)"}
                                      for s in loose] or None,
                "afterBattleStep": after,
                "resultListener5020000Seq": m.get("resultListenerSeq"),
                "routeClue": {"text": m.get("routeClue"), "label": "REF clue (R10 Questionable route), not evidence"},
            })

        def text_hits(name):
            if not name:
                return []
            return [f"{q}:{k}#{r}" for (q, _s, _g, k, r, t) in all_text if name in t][:8]

        def binding(e, role):
            lr = e["levelRow"]
            L = lvl.get(lr)
            cand = e.get("nameCandidate") or {}
            cid = cand.get("bnpcNameId") or 0
            ctext = tc_name(cid) if cid else None
            status = "candidate" if cid and ctext else "open"
            return {
                "questBattleId": qb, "role": role, "param": e["param"], "levelRow": lr,
                "bnpcBaseId": e.get("bnpcBaseId"), "bnpcNameId": None, "status": status,
                "evidenceTier": ("REF layout (Sapphire 3.3 base-id match) + TC name text" if status == "candidate"
                                 else "none: REF layout has BNpcName 0/empty or no candidate"),
                "evidencePaths": [f"data/original-client/quest-battles/{qb}.json {('enemies' if role == 'enemy' else 'allies')}.layout[param={e['param']}]",
                                  f"{PLAN} section 2 QB{qb}",
                                  f"{EXD_DIR}/Level (row {lr})"],
                "placement": None if L is None else {
                    "territoryTypeId": L["Territory"], "levelType": L["Type"], "levelObject": L["Object"],
                    "position": [round(L["X"], 3), round(L["Y"], 3), round(L["Z"], 3)], "yaw": round(L["Yaw"], 4),
                    "radius": L["Radius"],
                    "label": "MEASURED (TC Level sheet row: position + BNpcBase only; carries no BNpcName)"},
                "identity": identity(e.get("bnpcBaseId")),
                "nameCandidate": None if not cid else {
                    "bnpcNameId": cid, "nameTC": ctext, "sapphireLevel": cand.get("level"),
                    "tier": "REF candidate (not a binding; AGENTS.md needs placement evidence separate from BNpcBase/ModelChara)",
                    "questTextHits": text_hits(ctext),
                    "questTextLabel": "MEASURED text rows of the quest(s) that contain the TC name; links the name to the quest, not to the Level row (INFERRED)"},
                "wave": e.get("wave"),
                "displayName": None,
                "displayNameRule": "unset until bound; never shown from a candidate except under the TEST AID token names=candidate",
            }

        enemies = [binding(e, "enemy") for e in d["enemies"]["layout"]]
        def is_bnpc(e):
            L = lvl.get(e["levelRow"])
            return L is not None and L["Type"] == 9

        allies = [binding(e, "ally") for e in d["allies"]["layout"] if is_bnpc(e)]
        event_npcs = []
        for e in d["allies"]["layout"]:
            if is_bnpc(e):
                continue
            L = lvl.get(e["levelRow"])
            r = enpc.get(L["Object"]) if L is not None and L["Type"] == 8 else None
            event_npcs.append({
                "param": e["param"], "levelRow": e["levelRow"],
                "levelType": None if L is None else L["Type"], "enpcResidentId": None if L is None else L["Object"],
                "nameTC": None if r is None else r["Singular"],
                "territoryTypeId": None if L is None else L["Territory"],
                "position": None if L is None else [round(L["X"], 3), round(L["Y"], 3), round(L["Z"], 3)],
                "inBattleTerritory": L is not None and L["Territory"] == terr,
                "label": "MEASURED (TC Level row Type 8 -> ENpcResident name); listed under allies.layout in the project file "
                         "but not a BNpc: combat role OPEN (scene/event actor per spec 4.5 for QB18), not gated by the BNpcName rule"})
        name_params = [{"param": p["instruction"], "bnpcNameId": p["value"], "nameTC": tc_name(p["value"]),
                        "meaning": "OPEN: BNPC_NAME_nn is not an enemy-name field in every battle (plan section 3); not used as a binding"}
                       for p in params if p["instruction"].startswith("BNPC_NAME")]
        objective_rows = [{"quest": q, "key": k, "row": r, "text": t} for (q, _s, _g, k, r, t) in all_text
                          if k and ("QIB_TODO" in k or (k.startswith("SYSTEM") and "打倒" in t))]
        nb = sum(1 for e in enemies if e["status"] == "bound")
        reasons = []
        if not enemies:
            reasons.append("no-enemy-placements")
        if nb < len(enemies):
            reasons.append(f"enemies-unbound:{len(enemies) - nb}/{len(enemies)}")
        if allies:
            reasons.append(f"allies-unbound:{len(allies)}")
        if not pops:
            reasons.append("no-PopRange-start-row")
        if all(q["promptStep"] is None for q in quests):
            reasons.append("prompt-step-unplaced")
        reasons.append("prompt-actor-unconfirmed (L-1)")
        reasons.append("0x8006-director-packets-unmeasured (L-2)")

        doc = {
            "schema": SCHEMA, "lane": "qb-1", "part": "1/4", "questBattleId": qb,
            "status": "closed", "closedBecause": reasons,
            "labels": {"MEASURED": "read from an installed TC sheet or a project data file (pointer given)",
                       "INFERRED": "reasoning", "REF": "reference-tier data (Sapphire/R10/BossMod), not TC evidence",
                       "OPEN": "needs the client", "改編": "adapted project rule, not original behaviour"},
            "sources": {"projectFile": f"data/original-client/quest-battles/{qb}.json", "plan": f"{PLAN} QB{qb}",
                        "spec": SPEC, "sheets": EXD_DIR},
            "sheet": {"questBattleRow": qb, "questLink": row["Quest"], "timeLimit": row["TimeLimit"],
                      "timeLimitUnit": "minutes (INFERRED)", "levelSync": row["LevelSync"],
                      "questBattleScene": row["QuestBattleScene"], "label": "MEASURED (TC QuestBattle sheet)"},
            "scriptParams": {"rows": params, "label": "MEASURED (TC QuestBattle.QuestBattleParams, verbatim)"},
            "territory": {
                "territoryTypeId": terr, "name": tr["Name"], "bg": tr["Bg"], "placeNameId": tr["PlaceName"],
                "placeName": (place.get(tr["PlaceName"]) or {}).get("Column0"),
                "intendedUse": tr["TerritoryIntendedUse"], "exclusiveType": tr["ExclusiveType"], "bgm": tr["BGM"],
                "weatherRate": tr["WeatherRate"],
                "hostFieldCandidates": hosts,
                "hostFieldRule": "INFERRED: field TerritoryType rows (intended use 1, no QuestBattle) with the same Bg; collision/navmesh may be the host field's (spec section 1)",
                "label": "MEASURED (TC TerritoryType / PlaceName sheets)"},
            "contentFinderCondition": {
                "row": tr["ContentFinderCondition"], "shortCode": crow.get("ShortCode"), "territoryType": crow.get("TerritoryType"),
                "content": crow.get("Content"), "contentLinkType": crow.get("ContentLinkType"),
                "contentMemberType": crow.get("ContentMemberType"), "classJobLevelSync": crow.get("ClassJobLevelSync"),
                "name": crow.get("Name"), "label": "MEASURED (TC ContentFinderCondition sheet)"},
            "levelSync": {"value": row["LevelSync"], "cfcAgrees": crow.get("ClassJobLevelSync") == row["LevelSync"],
                          "rule": "sync only when the player is above it (existing _duty_level_sync rule)"},
            "start": {
                "popRange": [{"levelRow": rid, "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)],
                              "yaw": round(r["Yaw"], 4)} for rid, r in pops],
                "chosen": pops[0][0] if pops else None,
                "choiceLabel": ("INFERRED: lowest PopRange row (Level Type 40) of the territory is the player start; "
                                "which row the client uses is OPEN" if pops else "OPEN: no Level Type 40 row in this territory"),
                "label": "MEASURED (TC Level sheet, Type 40, Territory = battle territory)"},
            "quests": quests,
            "enemies": enemies,
            "allies": allies,
            "eventNpcs": event_npcs,
            "allyRule": "solo content (ContentMemberType from the CFC row); scripted allies spawn only after their names are bound; regular AI companions do not join (spec 4.5, coordinator decision pending)",
            "nameParams": name_params,
            "otherActors": [{"param": o["param"], "levelRow": o["levelRow"], "levelType": o.get("levelType"),
                             "label": "scene/locator actors (pack-reference via project file); not enemies"}
                            for o in d.get("otherLayout") or []],
            "objectiveText": {"rows": objective_rows,
                              "label": "MEASURED (quest text sheet rows); their use as the win condition is INFERRED"},
            "victory": {"original": "OPEN", "adapted": (d.get("winLose") or {}).get("win"),
                        "noEmptyWin": "zero spawned enemies never counts as a win (spec 4.5)"},
            "defeat": {"original": "OPEN", "adapted": (d.get("winLose") or {}).get("lose"),
                       "timeLimit": (d.get("winLose") or {}).get("timeLimit"),
                       "quest": "loss/timeout/abandon change nothing in the quest log (spec 3.2 seq=late)"},
            "waves": {"adaptedProposal": d.get("adaptedProposal"), "original": "OPEN (order and triggers)"},
            "enemyActions": d.get("enemyActions"),
            "gate": {"enemies": len(enemies), "bound": nb,
                     "candidate": sum(1 for e in enemies if e["status"] == "candidate"),
                     "open": sum(1 for e in enemies if e["status"] == "open"),
                     "allies": len(allies), "alliesBound": sum(1 for e in allies if e["status"] == "bound"),
                     "spawnable": False,
                     "rule": "an enemy spawns only with status bound; a battle opens only when every enemy and scripted ally is bound"},
        }
        name = f"qb-{qb}.json"
        (out / name).write_bytes((json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        register.append({"questBattleId": qb, "file": name, "territoryTypeId": terr, "cfc": tr["ContentFinderCondition"],
                         "quests": qids, "status": "closed", "enemies": len(enemies),
                         "candidate": doc["gate"]["candidate"], "open": doc["gate"]["open"], "allies": len(allies)})

    reg = {"schema": "e27-quest-battle-register/1", "lane": "qb-1", "folder": "data/original-client/quest-battles/e27-1",
           "part": {"index": 1, "of": 4, "planHeadings": total, "rule": "ceil(97/4)=25 first, in section-2 order", "battles": PART1},
           "inert": "nothing reads this folder; QuestBattleDef/Quests.Checks read only numeric files at the top level of quest-battles/",
           "switch": "none of its own; consumers must gate on OF_QUEST_BATTLE=instance and on gate.spawnable",
           "openBattles": [b["questBattleId"] for b in register if b["status"] != "closed"],
           "battles": register}
    (out / "register.json").write_bytes((json.dumps(reg, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(f"wrote {len(register)} battles to {out}")


if __name__ == "__main__":
    main()
