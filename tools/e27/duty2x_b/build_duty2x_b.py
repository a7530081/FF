"""Build the lane duty2x-b duty files from local TC sheets (read-only).

Usage (repo root):  python -I -B -X utf8 tools/e27/duty2x_b/build_duty2x_b.py OUT_DIR
Reads only: installed TC sheets (named_tables/exd), data/story/quests-index.json,
the local world evidence pack sqlite (mode=ro). Writes nothing outside OUT_DIR.
Everything it writes is default-off data: registered=false, finalDeathBinding=null.
"""
from __future__ import annotations
import json, re, sqlite3, sys, collections
from pathlib import Path

import os
ROOT = Path(os.environ.get("REMAKE_ROOT") or Path(__file__).resolve().parents[3])
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

TC = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
EVID = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite"
QIDX = ROOT / "data/story/quests-index.json"
TOOL = "e27-duty2x-b/2026-12-12"

# Hard dungeons: scope = "2.4-2.5 dungeons". Patch is INFERRED (no patch column in any local sheet).
DUNGEONS = {26: {"patchInferred": "2.4", "enName": "The Sunken Temple of Qarn (Hard)", "unlockQuest": 65632},
            28: {"patchInferred": "2.4", "enName": "Sastasha (Hard)", "unlockQuest": 65630},
            29: {"patchInferred": "2.5", "enName": "Amdapor Keep (Hard)", "unlockQuest": 65966},
            30: {"patchInferred": "2.5", "enName": "The Wanderer's Palace (Hard)", "unlockQuest": 65967}}
# Solo InstanceContent quest battles of the 2.x main story (ContentType 7, ContentMemberType 1).
SOLO = {865: {"patchInferred": "2.0 end", "quest": 70057}, 867: {"patchInferred": "2.0 end", "quest": 70058},
        885: {"patchInferred": "2.55", "quest": 70127}}
# community BossMod NameID/base per duty (reference tier, read from the evidence pack at build time)


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


def build(out: Path) -> dict:
    if out.exists() and any(out.iterdir()):
        raise SystemExit("output directory must be empty")
    cfc = read_sheet(TABLES, "ContentFinderCondition", row_ids=set(DUNGEONS) | set(SOLO)).rows
    ic = read_sheet(TABLES, "InstanceContent").rows
    member = read_sheet(TABLES, "ContentMemberType").rows
    names = read_sheet(TABLES, "BNpcName").rows
    text = read_sheet(TABLES, "InstanceContentTextData").rows
    quests = {q["id"]: q for q in json.loads(QIDX.read_text("utf-8"))["quests"]}
    db = sqlite3.connect(f"file:{EVID.as_posix()}?mode=ro", uri=True)
    by_text = collections.defaultdict(list)
    for rid, row in names.items():
        if row["Column0"]:
            by_text[norm(row["Column0"])].append(rid)
    bases = read_sheet(TABLES, "BNpcBase").rows
    out.mkdir(parents=True, exist_ok=True)
    register = {"schemaVersion": 1, "tool": TOOL, "lane": "duty2x-b", "registered": False, "duties": []}

    def party(row):
        m = member[row["Column61"]]
        return {"contentMemberTypeId": row["Column61"], "totalPlayers": m["Column3"],
                "perPartyTank/Healer/Melee/Ranged": [m["Column8"], m["Column9"], m["Column10"], m["Column11"]],
                "tier": "MEASURED ContentMemberType row; role-column order INFERRED (as cfc-4.json)"}

    def quest_ref(qid):
        q = quests[qid]
        return {"id": qid, "tcName": q["name"], "inMsq": q["inMsq"], "category": q["category"], "level": q["level"],
                "previousQuests": q["previousQuests"], "issuer": q["issuer"]["name"], "issuerTerritory": q["issuer"]["territoryName"],
                "instancesParam": q["instances"], "questBattlesParam": q["questBattles"],
                "tier": "MEASURED data/story/quests-index.json (decoded quest script + Quest sheet)"}

    for cid, meta in sorted(DUNGEONS.items()):
        row, irow = cfc[cid], ic[cfc[cid]["Column54"]]
        assert irow["Column47"] == cid, (cid, irow["Column47"])
        terr = row["Column53"]
        # native objective list: every non-empty text in [ObjectiveStart .. ObjectiveEnd] that starts with the kill verb
        lo, hi = irow["Column39"], irow["Column40"]
        lines = [(i, text[i]["Column0"]) for i in range(lo, hi + 1) if i in text and text[i]["Column0"]]
        kills = [(i, t) for i, t in lines if re.fullmatch(r"打倒(?!了)[^、。！？…，]+", t)]
        bosses = []
        for order, (tid, t) in enumerate(kills):
            shown = norm(t[2:])
            rows = by_text.get(shown, [])
            bosses.append({"order": order + 1, "objectiveTextId": tid, "objectiveText": t,
                           "bnpcNameCandidates": [{"row": r, "displayName": names[r]["Column0"]} for r in rows],
                           "bnpcName": rows[0] if len(rows) == 1 else None,
                           "displayName": names[rows[0]]["Column0"] if len(rows) == 1 else None,
                           "nameTier": "MEASURED objective text; row binding by unique whitespace-normalised text equality = INFERRED"
                           if len(rows) == 1 else "OPEN: %d BNpcName rows share this text" % len(rows),
                           "role": "final" if order == len(kills) - 1 else "mid"})
        # community BossMod module per territory (reference only)
        mods = []
        for j, nm, bs in db.execute("select record_json,bnpc_name_id,bnpc_base_id from records where dataset='bossmod_all_modules' and territory_id=?", (terr,)):
            d = json.loads(j)
            mods.append({"moduleClass": d["module_class"], "nameId": nm, "baseId": bs,
                         "nameText": names[nm]["Column0"] if nm in names else None,
                         "baseModelChara": bases[bs]["Column3"] if bs in bases else None, "baseRank": bases[bs]["Column10"] if bs in bases else None,
                         "tier": "REFERENCE (community BossMod, evidence-pack dataset bossmod_all_modules); not native"})
        for b in bosses:
            for m in mods:
                if b["bnpcName"] == m["nameId"]:
                    b["bnpcBaseCandidate"] = {"base": m["baseId"], "tier": "REFERENCE candidate (BossMod); ModelChara %s rank %s" % (m["baseModelChara"], m["baseRank"])}
            b.setdefault("bnpcBaseCandidate", None)
            b["placement"] = None
        legacy = []
        for j, bs in db.execute("select record_json,bnpc_base_id from records where dataset='sapphire_legacy_layouts' and territory_id=?", (terr,)):
            d = json.loads(j)
            if "BOSS" in d["group_key"].upper():
                legacy.append({"group": d["group_key"], "instanceId": d["layout_instance_id"], "base": bs, "name": d["bnpc_name_id"],
                               "pos": [round(d["world_x"], 3), round(d["world_y"], 3), round(d["world_z"], 3)]})
        legacy.sort(key=lambda x: x["group"])
        loc = []
        for j, in db.execute("select record_json from records where dataset='stats_quest_objective_locations_tw' and territory_id=?", (terr,)):
            d = json.loads(j)
            if d["quest_id"] == str(meta["unlockQuest"]):
                loc.append({"levelRow": int(d["level_row_id"]), "pos": [float(d["world_x"]), float(d["world_y"]), float(d["world_z"])],
                            "todoSlot": int(d["todo_slot"]), "completeSequence": int(d["complete_sequence_raw"])})
        if loc and legacy and bosses:
            near = min(legacy, key=lambda r: sum((a - b) ** 2 for a, b in zip(r["pos"], loc[0]["pos"])) ** 0.5)
            dist = sum((a - b) ** 2 for a, b in zip(near["pos"], loc[0]["pos"])) ** 0.5
            if dist <= 25:
                bosses[-1]["placement"] = {"legacyInstanceId": near["instanceId"], "legacyGroup": near["group"], "legacyBase": near["base"],
                                           "distanceToQuestObjective": round(dist, 2),
                                           "tier": "INFERRED: nearest Sapphire 3.3 boss row to the TW quest objective location (within 25 units); legacy base id not valid for 7.3; name column of the layout is 0"}
        lodestone = [json.loads(j)["boss_name_en"] for j, in db.execute(
            "select record_json from records where dataset='stats_lodestone_duty_boss_references_global' and territory_id=? order by row_number", (terr,))]
        doc = {
            "schemaVersion": 1, "tool": TOOL, "cfc": cid,
            "status": "candidate-data; default-off; registered=false; engineering only; nothing verified in the client; names verbatim from the installed TC sheets",
            "registered": False,
            "duty": {"tcName": row["Column0"], "dutyClass": "dungeon", "contentType": row["Column70"], "territoryType": terr,
                     "instanceContentRow": row["Column54"], "bg": row["Column43"],
                     "party": party(row), "levelRequired": row["Column66"], "levelSync": row["Column67"],
                     "ilvlRequired": row["Column55"], "ilvlSync": row["Column56"], "timeLimitMin": irow["Column44"],
                     "patchInferred": meta["patchInferred"],
                     "patchTier": "INFERRED: no patch column in any local sheet; ilvl tier (%s) + CFC row order + unlock quest chain (all behind 70058)" % row["Column55"],
                     "npcCompanions": "project rule: AI companions are recruited for the missing members when the duty is entered and leave afterwards"},
            "entryRequirements": {"unlockQuest": quest_ref(meta["unlockQuest"]),
                                  "questObjectiveLocation": loc,
                                  "locationNote": "TW_QUEST_OBJECTIVE_LOCATION rows for the unlock quest inside this territory: the todo slot / complete sequence give the quest step the clear must advance (meaning INFERRED)",
                                  "cfcUnlockQuestColumn": "not read (column meaning unverified)"},
            "instanceContent": {"winBgm": irow["Column46"], "objectiveStartText": lo, "objectiveEndText": hi,
                                "exp": {"finalBoss": irow["Column2"], "clear": irow["Column9"], "clearGil": irow["Column10"], "tier": "INFERRED columns (as cfc-4.json)"},
                                "rewardItemRow": irow["Column11"], "tier": "MEASURED values; column meaning INFERRED except TimeLimit/WinBGM/CFC link"},
            "nativeObjectiveTexts": [{"id": i, "text": t} for i, t in lines],
            "bosses": bosses,
            "communityModules": mods,
            "lodestoneBossListEn": lodestone,
            "legacyBossLayout": {"rows": legacy, "tier": "Sapphire 3.3 legacy layout (reference); base ids are not valid for 7.3 (renumbered), name column is 0",
                                 "nativePlacements": "none found for BattleNPC in client layout files per Codex native-audit (not rescanned); unmeasured for this duty"},
            "completion": {"status": "OPEN", "finalDeathBinding": None, "registrable": False,
                           "sequence": [b["objectiveText"] for b in bosses],
                           "sequenceTier": "MEASURED native objective order (InstanceContentTextData); mid-boss objective texts such as the first-mate line are also kill objectives",
                           "deathToClearLink": "OPEN: no ContentDirector script or capture ties an actor death to the clear"},
            "open": ["final-boss death -> clear trigger", "BNpcBase of every boss for 7.3 (no native placement)", "boss placement and arena positions",
                     "entry position / PopRange", "chest table and distribution", "exit flow and return reward",
                     "patch number (inferred only)"],
        }
        (out / f"{cid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8")
        register["duties"].append({"cfc": cid, "tcName": row["Column0"], "kind": "dungeon", "file": f"{cid}.json",
                                   "bossesBound": sum(1 for b in bosses if b["bnpcName"]), "bossesTotal": len(bosses), "registered": False})
    for cid, meta in sorted(SOLO.items()):
        row, irow = cfc[cid], ic[cfc[cid]["Column54"]]
        assert irow["Column47"] == cid
        q = quest_ref(meta["quest"])
        texts = {i: text[i]["Column0"] for i in range(irow["Column39"], irow["Column40"] + 1) if i in text and text[i]["Column0"]}
        doc = {"schemaVersion": 1, "tool": TOOL, "cfc": cid,
               "status": "candidate-data; default-off; registered=false; engineering only; nothing verified in the client",
               "registered": False,
               "duty": {"tcName": row["Column0"], "dutyClass": "solo-quest-battle (InstanceContent)", "contentType": row["Column70"],
                        "territoryType": row["Column53"], "instanceContentRow": row["Column54"], "party": party(row),
                        "levelRequired": row["Column66"], "levelSync": row["Column67"], "ilvlSync": row["Column56"], "timeLimitMin": irow["Column44"],
                        "patchInferred": meta["patchInferred"], "patchTier": "INFERRED from the MSQ chain position (lane msq2x tables)",
                        "npcCompanions": "solo duty: no recruitment of a human-style party; story allies are scripted (OPEN)"},
               "entryRequirements": {"quest": q, "entry": "OPEN: msq-c reports no aligned entry interaction for this step" if cid == 885 else "OPEN: entry only at order-dp (msq-c)"},
               "instanceContent": {"nativeTexts": [{"id": i, "text": t} for i, t in texts.items()], "tier": "MEASURED"},
               "bosses": [], "completion": {"status": "OPEN", "finalDeathBinding": None, "registrable": False,
                                            "deathToClearLink": "OPEN: win condition not in local data (no QuestBattle sheet row; InstanceContent only)"},
               "open": ["enemies and BNpcName placements (no Level rows read here)", "win/lose condition", "entry interaction", "clear sequence on the quest",
                        "allies and their scripted behaviour"]}
        (out / f"{cid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8")
        register["duties"].append({"cfc": cid, "tcName": row["Column0"], "kind": "solo-quest-battle", "file": f"{cid}.json", "bossesBound": 0, "bossesTotal": 0, "registered": False})
    register["ownedByOtherLanes"] = {"27": "duty-2 lane (data/original-client/duties/e27-2/cfc-27.json in its patch)",
                                     "32": "duty-2 lane (cfc-32.json)", "79": "duty-3", "59/60/61": "duty-3", "84": "duty-3",
                                     "830": "duty-2", "72/77": "duty-2", "15": "duty-1", "16": "duty-2"}
    register["notTaken"] = {"74/75 死化奇美拉/海德拉, 76 吉爾伽美什, 81, 82, 85": "8-player trials but not 2.x main story and not dungeons",
                            "QuestBattle rows (QB101 etc.)": "solo QuestBattle sheet rows, defined in data/original-client/quest-battles/*.json by other lanes"}
    (out / "register.json").write_text(json.dumps(register, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return register


if __name__ == "__main__":
    r = build(Path(sys.argv[1]))
    print(json.dumps([(d["cfc"], d["bossesBound"], d["bossesTotal"]) for d in r["duties"]]))
