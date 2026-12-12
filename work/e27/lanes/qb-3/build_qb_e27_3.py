"""Lane qb-3 generator: quest-battle instance data for part 3 of 4 of work/e26/plan/questbattle-enemies.md.

Read-only inputs (nothing in the main tree is written; output goes to --out, default a scratch dir):
- work/e26/plan/questbattle-enemies.md section 2 headers (battle order; part 3 of 4)
- data/original-client/quest-battles/<qb>.json (project data: REF name candidates, entry, waves, adapted rules)
- work/quest-data/cache/records.json (quest steps, ToDo text)
- data/story/quests/quests/<quest>.json (local TC quest text sheet export)
- installed TC sheets via work/quest-data/common.py (QuestBattle, TerritoryType, ContentFinderCondition,
  Level, PlaceName, BNpcName, BNpcBase, ENpcResident), read only.

Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_qb_e27_3.py --out <dir>
Writes <out>/data/original-client/quest-battles/e27-3/qb-<id>.json and register.json.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PROJECT / "work" / "quest-data"))
import common as C  # noqa: E402  (read-only sheet reader)

PLAN = PROJECT / "work/e26/plan/questbattle-enemies.md"
QBDIR = PROJECT / "data/original-client/quest-battles"
RECORDS = PROJECT / "work/quest-data/cache/records.json"
QTEXT = PROJECT / "data/story/quests/quests"
REL_OUT = "data/original-client/quest-battles/e27-3"
SAPPHIRE_TABLE = "work/world-evidence-pack (tables/sapphire_legacy_layouts.jsonl.gz, raw/sapphire/data/bnpcs) - REF tier"
HELPER_RE = re.compile(r"KEEP_TARGETING|NOTAR|BAIT|LCUT_POS|SHUKUCHI|TOUMEI|RAITON|COMPA|DUMMY|MARKER|POS_")
OBJECTIVE_RE = re.compile(r"(QIB.*TODO|TODO.*QIB)")


def sheet(name, rows=None, schema=True):
    d = C.S.read(C.EXD, name, C.SCHEMAS.get(name) if schema else None, rows=rows)
    out = {}
    for k, v in d.items():
        out[k] = v[0] if isinstance(v, list) else v
    return out


def clean(row):
    return {k: v for k, v in (row or {}).items() if not k.endswith("RawHex")}


def r3(x):
    return round(float(x), 3)


def part_battles():
    lines = PLAN.read_text("utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("## 2. "))
    end = next(i for i, l in enumerate(lines) if l.startswith("## 3. "))
    order = []
    for i in range(start, end):
        m = re.match(r"^### QB(\d+) - ", lines[i])
        if m:
            order.append((int(m.group(1)), i + 1))
    n = len(order)
    # four parts, sizes as even as possible, larger parts first (97 -> 25, 24, 24, 24)
    sizes = [n // 4 + (1 if k < n % 4 else 0) for k in range(4)]
    lo = sum(sizes[:2])
    return order[lo:lo + sizes[2]], n, sizes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out) / REL_OUT
    out.mkdir(parents=True, exist_ok=True)

    part, total, sizes = part_battles()
    qbids = [q for q, _ in part]
    records = C.jload(RECORDS)
    tt_all = sheet("TerritoryType")
    level = C.rd("Level")
    qb_rows = sheet("QuestBattle", rows=set(qbids))
    names = sheet("BNpcName", schema=False)
    bases = sheet("BNpcBase", schema=False)
    places = sheet("PlaceName", schema=False)
    enpc = sheet("ENpcResident")
    cfc_all = sheet("ContentFinderCondition")

    register = []
    for qb, plan_line in part:
        proj_path = QBDIR / f"{qb}.json"
        proj = C.jload(proj_path)
        qrow = clean(qb_rows.get(qb))
        params = []
        for i in range(0, 1000):
            ins = qrow.get(f"QuestBattleParams[{i}].ScriptInstruction")
            if ins is None:
                break
            if ins:
                params.append((ins, qrow.get(f"QuestBattleParams[{i}].ScriptValue")))
        tts = sorted(k for k, v in tt_all.items() if v.get("QuestBattle") == qb)
        terr = []
        for t in tts:
            v = clean(tt_all[t])
            cid = v.get("ContentFinderCondition")
            c = clean(cfc_all.get(cid))
            pr = sorted((k, l) for k, l in level.items() if l.get("Type") == 40 and l.get("Territory") == t)
            terr.append({
                "territoryTypeId": t,
                "name": v.get("Name"),
                "bg": v.get("Bg"),
                "placeName": {"id": v.get("PlaceName"), "text": (places.get(v.get("PlaceName")) or {}).get("Column0")},
                "weatherRate": v.get("WeatherRate"),
                "bgm": v.get("BGM"),
                "exclusiveType": v.get("ExclusiveType"),
                "territoryIntendedUse": v.get("TerritoryIntendedUse"),
                "questBattleColumn": v.get("QuestBattle"),
                "cfc": {"id": cid, "shortCode": c.get("ShortCode"), "territoryType": c.get("TerritoryType"),
                        "content": c.get("Content"), "contentLinkType": c.get("ContentLinkType"),
                        "contentMemberType": c.get("ContentMemberType"), "classJobLevelSync": c.get("ClassJobLevelSync")},
                "startCandidates": [{"levelRow": k, "levelType": 40, "position": [r3(l["X"]), r3(l["Y"]), r3(l["Z"])],
                                     "yaw": round(l["Yaw"], 4)} for k, l in pr],
                "label": "MEASURED TerritoryType/ContentFinderCondition/PlaceName/Level sheets",
            })

        # quests that use this battle (records.json questBattles), their battle steps and objective text
        quests = []
        for qid, rec in sorted(records.items(), key=lambda kv: int(kv[0])):
            links = [x for x in rec.get("questBattles") or [] if x.get("questBattleId") == qb]
            if not links:
                continue
            qb_count = len({x.get("questBattleId") for x in rec.get("questBattles") or []})
            steps = []
            for s in rec.get("steps", []):
                if s.get("type") != "quest-battle":
                    continue
                if s.get("seq") is None and s.get("questBattleId") not in (None, qb):
                    continue
                steps.append({
                    "seq": s.get("seq"),
                    "todo": [t.get("text") for t in s.get("todos") or []],
                    "placementCandidate": s.get("placementCandidate"),
                    "typeWhy": s.get("typeWhy"),
                    "label": "records.json (client-sheet Quest rows; seq null = no own sequence, placement INFERRED)",
                    "boundToThisBattle": "MEASURED (one battle in quest)" if qb_count == 1 else
                    f"INFERRED (quest links {qb_count} battles; which seq belongs to which is OPEN)",
                })
            text = {}
            tp = QTEXT / f"{qid}.json"
            if tp.exists():
                text = C.jload(tp).get("text") or {}
            objective = []
            talk_keys = []
            for sec in ("todo", "system", "other"):
                for row in text.get(sec) or []:
                    k = row.get("key") or ""
                    if OBJECTIVE_RE.search(k) or (sec == "system" and "打倒" in (row.get("text") or "")):
                        objective.append({"sheet": text.get("sheet"), "key": k, "row": row.get("row"), "text": row.get("text")})
                    if "BATTLETALK" in k:
                        talk_keys.append(k)
            if not steps:
                steps.append({"seq": None, "todo": [], "placementCandidate": None, "status": "OPEN",
                              "typeWhy": "records.json has no step of type quest-battle for this quest; the QuestBattle "
                                         "link is only in its questBattles list",
                              "label": "MEASURED absence in records.json", "boundToThisBattle": "OPEN"})
            quests.append({
                "questId": int(qid), "name": rec.get("name"), "level": rec.get("level"), "nativeId": rec.get("nativeId"),
                "battleSteps": steps,
                "objectiveText": objective,
                "battleTalkKeys": sorted(talk_keys),
                "textSheet": text.get("sheet"),
                "label": "MEASURED (records.json from Quest sheet; text from local TC quest text sheet export)",
            })

        entry = proj.get("entry")
        prompt = {
            "projectEntry": entry,
            "projectEntryLabel": "project data quest-battles/<qb>.json entry (INFERRED alignment, see its own label)",
            "status": "OPEN",
            "note": "which entity opens the YesNoQuestBattle prompt is a live item (wp-quest-battle.md L-1); the "
                    "master table route column of the plan is an R10 clue, not evidence",
        }

        def base_info(bid):
            b = bases.get(bid) or {}
            return {"bnpcBaseId": bid, "battalion": b.get("Column1"), "modelChara": b.get("Column3"),
                    "label": "MEASURED BNpcBase sheet (model/battalion only; never binds a name)"}

        def placement(levelrow, param, side, cand, wave):
            lv = level.get(levelrow)
            rec = {"param": param, "levelRow": levelrow, "side": side}
            if lv is None:
                rec.update({"tcLevelRow": False, "status": "open", "bnpcNameId": None,
                            "openReason": "param value is not a TC Level row (MEASURED); no TC placement"})
                return rec
            rec.update({
                "tcLevelRow": True,
                "levelTerritory": lv.get("Territory"), "levelType": lv.get("Type"),
                "position": [r3(lv["X"]), r3(lv["Y"]), r3(lv["Z"])], "yaw": round(lv["Yaw"], 4),
                "radius": lv.get("Radius"),
                "placementLabel": "MEASURED TC Level row (position/territory/object only; carries no name)",
                "wave": wave,
            })
            if lv.get("Type") == 8:
                eid = lv.get("Object")
                rec.update({"enpcResidentId": eid, "enpcName": (enpc.get(eid) or {}).get("Singular"),
                            "status": "enpc-level", "bnpcNameId": None,
                            "note": "ENpc placed by the TC Level row; whether it is shown in the battle is OPEN"})
                return rec
            bid = lv.get("Object")
            rec["base"] = base_info(bid)
            nid = (cand or {}).get("bnpcNameId") or 0
            txt = (names.get(nid) or {}).get("Column0") if nid else None
            hits = []
            if txt:
                for q in quests:
                    tp = QTEXT / f"{q['questId']}.json"
                    t = C.jload(tp).get("text") or {} if tp.exists() else {}
                    for sec in ("journal", "todo", "dialogue", "system", "other"):
                        for row in t.get(sec) or []:
                            if txt in (row.get("text") or ""):
                                hits.append(f"{q['questId']}:{row.get('key')}#{row.get('row')}")
            helper = []
            if HELPER_RE.search(param):
                helper.append("param name")
            if rec["base"]["modelChara"] == 480:
                helper.append("ModelChara 480")
            if rec["base"]["battalion"] == 0 and side == "enemy":
                helper.append("Battalion 0")
            rec.update({
                "bnpcNameId": nid or None,
                "displayNameTC": txt,
                "nameLabel": "candidate id REF (Sapphire 3.3 layout, base id matched); text MEASURED BNpcName sheet" if nid else None,
                "referenceLevel": (cand or {}).get("level"),
                "referenceLevelLabel": "REF (Sapphire); no TC source for monster level" if cand else None,
                "questTextHits": hits[:12],
                "questTextHitCount": len(hits),
                "suspectedHelper": helper or None,
                "evidenceTier": ("REF layout + quest text (name only)" if hits else "REF layout") if nid else "none",
                "evidencePaths": [f"data/original-client/quest-battles/{qb}.json", SAPPHIRE_TABLE] +
                                 ([q["textSheet"] for q in quests if q.get("textSheet")] if hits else []),
                "placementEvidence": None,
                "status": "candidate" if nid and txt else "open",
            })
            if rec["status"] == "open":
                rec["openReason"] = "REF layout gives BNpcName 0/empty or no candidate"
            return rec

        enemies = [placement(e["levelRow"], e["param"], "enemy", e.get("nameCandidate"), e.get("wave"))
                   for e in proj.get("enemies", {}).get("layout", [])]
        allies = [placement(e["levelRow"], e["param"], "ally", e.get("nameCandidate"), e.get("wave"))
                  for e in proj.get("allies", {}).get("layout", [])]
        seen = {e["param"] for e in enemies} | {e["param"] for e in allies}
        seen |= {e.get("param") for e in proj.get("otherLayout") or []}
        # INIT_POP params the project did not generate (e.g. not TC Level rows): keep them as open placements
        uncovered = []
        plan_text = "\n".join(PLAN.read_text("utf-8").splitlines()[plan_line - 1:plan_line + 40])
        ref_names = {m.group(1): (int(m.group(2)), int(m.group(3)), m.group(4))
                     for m in re.finditer(r"(INIT_[A-Z0-9_]+)=(\d+)->name (\d+) '([^']*)'", plan_text)}
        for ins, val in params:
            if ins.startswith(("INIT_POP", "INIT_P_POP", "INIT_ENPC")) and ins not in seen:
                side = "ally" if ins.startswith(("INIT_P_POP", "INIT_ENPC")) or "ENPC" in ins else "enemy"
                p = placement(val, ins, side, None, None)
                p["note"] = "param not in the project file"
                rn = ref_names.get(ins)
                if rn and rn[0] == val:
                    tc = (names.get(rn[1]) or {}).get("Column0") if rn[1] else None
                    p["referenceName"] = {
                        "bnpcNameId": rn[1] or None, "displayNameTC": tc,
                        "planText": rn[2], "textMatchesTcSheet": (tc or "") == rn[2],
                        "label": f"REF (Sapphire layout, quoted in work/e26/plan/questbattle-enemies.md:{plan_line}); "
                                 "text re-read MEASURED BNpcName; no TC placement, so not a candidate binding",
                    }
                (enemies if side == "enemy" else allies).append(p)
                uncovered.append(ins)

        en_status = {}
        for e in enemies:
            en_status[e["status"]] = en_status.get(e["status"], 0) + 1
        reasons = []
        if any(e["status"] != "bound" for e in enemies):
            reasons.append("enemy BNpcName not placement-bound (AGENTS.md naming rule): " +
                           ", ".join(f"{k} {v}" for k, v in sorted(en_status.items())))
        if not enemies:
            reasons.append("no enemy placement from a TC Level row")
        if not any(s["seq"] is not None for q in quests for s in q["battleSteps"]):
            reasons.append("quest step holding the battle has no own sequence (INFERRED placement only)")
        reasons.append("prompt actor unconfirmed (L-1)")
        reasons.append("original wave order, enemy levels and actions OPEN")
        if len(tts) != 1:
            reasons.append(f"TerritoryType rows with QuestBattle={qb}: {len(tts)}")

        sh = proj.get("sheet") or {}
        doc = {
            "schema": "e27-quest-battle-instance/1",
            "lane": "qb-3",
            "questBattleId": qb,
            "status": "closed",
            "closedReasons": reasons,
            "planRef": f"work/e26/plan/questbattle-enemies.md:{plan_line}",
            "specRef": "work/e26/specs/wp-quest-battle.md sections 1, 4.1, 5",
            "sheet": {"quest": qrow.get("Quest"), "timeLimit": qrow.get("TimeLimit"), "levelSync": qrow.get("LevelSync"),
                      "questBattleScene": qrow.get("QuestBattleScene"), "label": "MEASURED QuestBattle sheet"},
            "levelSync": qrow.get("LevelSync"),
            "timeLimit": {"value": qrow.get("TimeLimit"), "unit": "minutes (INFERRED)",
                          "timeLimitS": qrow.get("TimeLimit") * 60 if qrow.get("TimeLimit") else None,
                          "label": "value MEASURED; unit INFERRED (wp-quest-battle.md 4.3)"},
            "territories": terr,
            "quests": quests,
            "prompt": prompt,
            "enemies": enemies,
            "allies": allies,
            "waves": {
                "original": None, "originalStatus": "OPEN",
                "paramGroups": proj.get("enemies", {}).get("waveGroups"),
                "paramGroupsLabel": "INFERRED from param names",
                "adaptedProposal": proj.get("adaptedProposal"),
            },
            "victory": {
                "original": None, "originalStatus": "OPEN (no local source states the win condition)",
                "objectiveText": [o for q in quests for o in q["objectiveText"]],
                "objectiveTextLabel": "MEASURED quest text sheet (displayed objective; not a rule)",
                "adapted": (proj.get("winLose") or {}).get("win"),
            },
            "defeat": {
                "original": None, "originalStatus": "OPEN",
                "adapted": (proj.get("winLose") or {}).get("lose"),
                "timeLimit": (proj.get("winLose") or {}).get("timeLimit"),
            },
            "enemyActions": proj.get("enemyActions"),
            "companions": {"rule": "none (solo CFC ContentMemberType 1 MEASURED; scripted allies only after their names are bound)",
                           "label": "wp-quest-battle.md 4.5 default"},
            "uncoveredParams": uncovered or None,
            "source": {"projectFile": f"data/original-client/quest-battles/{qb}.json",
                       "projectSheetCopy": {"timeLimit": sh.get("timeLimit"), "levelSync": sh.get("levelSync")}},
        }
        p = out / f"qb-{qb}.json"
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        register.append({
            "questBattleId": qb, "file": f"{REL_OUT}/qb-{qb}.json", "status": "closed",
            "territoryTypeIds": tts, "questIds": [q["questId"] for q in quests],
            "enemies": len(enemies), "enemyStatus": en_status, "allies": len(allies),
        })

    reg = {
        "schema": "e27-quest-battle-register/1",
        "lane": "qb-3",
        "part": {"index": 3, "of": 4, "battlesInPlan": total, "partSizes": sizes,
                 "rule": "plan section 2 headers in listed order; sizes as even as possible, larger parts first",
                 "questBattleIds": qbids},
        "switch": "inert data: nothing loads data/original-client/quest-battles/e27-3/ until the integrator merges this register; every battle is status closed",
        "mergeHint": "enemy rows follow the instance-bindings.json row schema of wp-quest-battle.md section 5 "
                     "(questBattleId via file, param, levelRow, base.bnpcBaseId, bnpcNameId, evidenceTier, evidencePaths, status)",
        "checker": "tools/quest-battles-e27/check_qb_e27_3.py",
        "battles": register,
    }
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"out": str(out), "battles": qbids, "sizes": sizes}, ensure_ascii=False))


if __name__ == "__main__":
    main()
