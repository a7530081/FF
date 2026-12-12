"""Build data/original-client/duties/e27-2x-a/duty-<cfc>.json (CFC 17-25: 2.1-2.3 dungeons).

Lane duty2x-a. Read-only on every source; writes only to --out.
Sources: TC sheets (InstanceContent, InstanceContentTextData, BNpcName, BNpcBase, ModelChara, Quest),
data/original-client/catalogue/duties.json, data/original-client/quests/unlocks.json,
world_evidence.sqlite (read-only: sapphire_legacy_layouts, bossmod_all_modules,
stats_lodestone_duty_boss_references_global, stats_quest_objective_locations_tw).
Run: python -I -B -X utf8 build_e27_2x_a.py --repo D:/Download/remake --db <world_evidence.sqlite> --out <dir>
"""
import argparse, json, sqlite3, sys
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
QUEST_SCHEMA = "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"

DUTIES = {17: 160, 18: 349, 19: 350, 20: 362, 21: 360, 22: 363, 23: 361, 24: 373, 25: 365}
PATCH = {17: "2.1", 18: "2.1", 19: "2.1", 20: "2.2", 21: "2.2", 22: "2.2", 23: "2.3", 24: "2.3", 25: "2.3"}
EN = {17: "Pharos Sirius", 18: "Copperbell Mines (Hard)", 19: "Haukke Manor (Hard)", 20: "Brayflox's Longstop (Hard)",
      21: "Halatali (Hard)", 22: "The Lost City of Amdapor", 23: "Hullbreaker Isle", 24: "The Tam-Tara Deepcroft (Hard)",
      25: "The Stone Vigil (Hard)"}
UNLOCK_QUEST = {17: (66744, "gap-unlock-1"), 18: (66752, "gap-unlock-1"), 19: (66751, "gap-data-2"),
                20: (66947, "gap-unlock-2"), 21: (66946, "gap-unlock-1"), 22: (66925, "gap-unlock-2")}
ENTRY_QUEST = {23: 67062, 24: 67060, 25: 67061}  # INSTANCEDUNGEON param, "the duty is entered by it"
CLEAR_GATED = {17: 66745}  # Quest.InstanceContent[0] == 17

# (nameId, baseId, note) ; hand-authored role split, every fact re-read from sheets by build + checker
SPEC = {
    17: dict(state="registered-inert", verdict="confirmed",
             basis="IC Column38 = 2265 and objective text 4604 (打倒賽蓮) name it; BossMod NameID 2265 and Lodestone final boss (Siren) agree",
             final=(2265, 2287), also=[1417],
             rejected=[(2265, 434, "same BNpcName on a helper actor, ModelChara 480, rank 0 (layout LVD_boss 4504875)")],
             mid=[(2259, 2299), (2261, 2292), (2261, 2297), (2264, 2328)], held=[]),
    18: dict(state="registered-inert", verdict="confirmed",
             basis="IC Column38 = 2289 and objective text 4802 (打倒復仇者烏拉諾斯); Lodestone final boss (Ouranos). Objective text spacing differs from the sheet name: display uses BNpcName",
             final=(2289, 2386), also=[],
             rejected=[(2294, 434, "結晶石 helper, ModelChara 480"), (2290, 2388, "深淵蠕蟲 helper, ModelChara 480")],
             mid=[(2282, 2375), (2285, 2381), (2286, 2382)], held=[]),
    19: dict(state="registered-inert", verdict="confirmed",
             basis="IC Column38 = 2346 and objective text 5002 (打倒哈利卡納蘇斯); Lodestone final boss (Halicarnassus)",
             final=(2346, 2419), also=[5633],
             rejected=[(2917, 2420, "阿芒迪娜女士 in the same layout group LVD_bnpc_mboss_03 with the same ModelChara 18 (rank 0): which actor ends the fight is not proven, never credit it"),
                       (2345, 434, "深淵鍘刀 helper, ModelChara 480")],
             mid=[(426, 2412), (2341, 2415)], held=[]),
    20: dict(state="registered-inert", verdict="candidate",
             basis="IC Column38 = 2547 (unique sheet text); no objective text names it; Lodestone final boss 'Gobmachine G-VI' <-> 6號哥布林坦克 is INFERRED from the number",
             final=(2547, 2796), also=[],
             rejected=[(2547, 434, "same BNpcName on a helper actor, ModelChara 480 (layout 4604053)")],
             mid=[(2548, 2791), (2549, 2793)], held=[]),
    21: dict(state="held", verdict="candidate-conflicting",
             basis="IC Column38 = 1197 獸鬥士 坦伽塔 is absent from the territory 360 layout; objective 5111 is 打倒所有敵人; text 5112-5113 make 穆穆艾珀 the last opponent after the gladiators (INFERRED)",
             final=None, also=[],
             rejected=[(2605, 434, "無雙槍 朗格盧瓦西耶 helper, ModelChara 480"), (2598, 434, "卡托布雷帕斯 helper, ModelChara 480"),
                       (2603, 2831, "那羅希摩 second base, rank 0")],
             mid=[(2597, 2757), (2598, 2761)],
             held=[(2602, 2724), (2603, 2764), (2604, 2721), (2605, 2722), (2606, 2723), (2607, 2725)]),
    22: dict(state="registered-inert", verdict="confirmed",
             basis="IC Column38 = 2564 and objective text 5402 (打倒迪亞布羅斯); Lodestone final boss (Diabolos); 虛空迪亞布羅斯 5526 is a different text",
             final=(2564, 2684), also=[],
             rejected=[(2568, 2948, "異界的門扉 helper, ModelChara 480")],
             mid=[(2556, 2688), (2560, 2701)], held=[]),
    23: dict(state="held", verdict="candidate",
             basis="IC Column38 = 0; the last objective text 6005 is 打倒克拉肯的腕足與觸手 (arms and tentacles), not the Kraken itself: there is no single boss death to bind",
             final=None, name=2904, also=[],
             rejected=[(2903, 434, "肖魯姆 helper, ModelChara 480"), (2907, 434, "間歇泉 helper, ModelChara 480")],
             mid=[(2901, 2968), (2903, 2994)],
             held=[(2904, 2970), (2904, 2973), (2905, 2972), (2906, 2971)]),
    24: dict(state="registered-inert", verdict="candidate",
             basis="IC Column38 = 0 and no native text names the boss; only the legacy layout group LVD_BNPC_Dungeon_HARD_Boss (rank-2 base) and the Lodestone final boss (Avere Bravearm) point at 雄壯的阿維爾",
             final=(2860, 3059), also=[],
             rejected=[(2861, 3060, "純潔的艾妲 partner actor in the same group, rank 0, ModelChara 0: not the credited body"),
                       (2857, 3056, "未婚夫 adds"), (2851, 3048, "伴郎 adds")],
             mid=[(2852, 3050), (2855, 3053)], held=[]),
    25: dict(state="held", verdict="confirmed-name-only",
             basis="objective text 6103 (打倒吉魯維伽諾斯) equals the unique BNpcName 2774; IC Column38 = 0; the world pack has 0 layout rows for territory 365, so no base or placement exists locally",
             final=None, also=[], rejected=[], mid=[], held=[],
             name_only=[(2774, "吉魯維伽諾斯", "final: objective 6103"), (2778, "格里尼奇惡龍", "first boss: objective 6100"),
                        (2775, "庫卡龍龜", "second boss: objective 6101")]),
}
LABEL = {0: "Column0"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(a.repo)
    sys.path.insert(0, str(repo / "tools/job_audit"))
    sys.path.insert(0, str(repo / "tools/story"))
    from local_excel import read_sheet
    import _msq_schema as ms

    ic = read_sheet(TABLES, "InstanceContent")
    txt = read_sheet(TABLES, "InstanceContentTextData")
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    models = read_sheet(TABLES, "ModelChara")
    cat = {d["id"]: d for d in json.load(open(repo / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
    unl = {q["questId"]: q for q in json.load(open(repo / "data/original-client/quests/unlocks.json", encoding="utf8"))["quests"]}
    qsheet = ms.read(TABLES, "Quest", repo / QUEST_SCHEMA, want={
        "Name", "InstanceContentUnlock", "InstanceContent[0]", "InstanceContent[1]", "InstanceContent[2]",
        "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "PreviousQuestJoin", "ClassJobLevel[0]"})
    db = sqlite3.connect("file:%s?mode=ro" % Path(a.db).as_posix(), uri=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def nm(i):
        return names.rows[i]["Column0"]

    def body(nid, bid, kind):
        b = bases.rows[bid]
        return {"bnpcNameId": nid, "displayName": nm(nid), "bnpcBase": bid, "modelChara": b["Column3"],
                "rank": b["Column10"], "kind": kind}

    def prevs(q):
        r = qsheet[q]
        return [r["PreviousQuest[%d]" % i] for i in range(3) if r["PreviousQuest[%d]" % i]]

    index = []
    for cfc, terr in DUTIES.items():
        c = cat[cfc]
        row = ic.rows[cfc]
        sp = SPEC[cfc]
        assert c["territoryType"] == terr and row["Column47"] == cfc
        # text rows in the IC objective range
        lo, hi = row["Column39"], row["Column40"]
        rows = []
        for i in range(lo, hi + 1):
            t = txt.rows.get(i, {}).get("Column0")
            if t:
                rows.append({"id": i, "text": t.replace("\n", "\n")})
        for col, lab in ((36, "BossStart"), (37, "BossEnd"), (39, "ObjectiveStart"), (40, "ObjectiveEnd")):
            for r_ in rows:
                if r_["id"] == row["Column%d" % col]:
                    r_.setdefault("linkedAs", []).append(lab)
        # layout evidence
        lay = {}
        for (j,) in db.execute("select record_json from records where dataset='sapphire_legacy_layouts' and territory_id=?", (terr,)):
            d = json.loads(j)
            lay.setdefault((d["bnpc_name_id"], d["bnpc_base_id"]), []).append(d)

        def placement(nid, bid):
            L = lay.get((nid, bid), [])
            return [{"layoutInstanceId": d["layout_instance_id"], "group": d["group_key"], "level": d["level_raw"],
                     "position": [round(d["world_x"], 3), round(d["world_y"], 3), round(d["world_z"], 3)]} for d in L[:6]]

        def with_pl(b):
            b["placementLegacy"] = placement(b["bnpcNameId"], b["bnpcBase"])
            b["placementTier"] = "legacy Sapphire layout (old repository) only; not native, not observed in TC 7.3"
            return b

        final = with_pl(body(*sp["final"], "finalBody")) if sp["final"] else None
        held = [with_pl(body(n, b, "held")) for n, b in sp["held"]]
        mid = [with_pl(body(n, b, "midBoss")) for n, b in sp["mid"]]
        rejected = []
        for n, b, why in sp["rejected"]:
            x = body(n, b, "rejected")
            x["reason"] = why
            rejected.append(x)
        bm = []
        for (j, nid, bid) in db.execute("select record_json,bnpc_name_id,bnpc_base_id from records where dataset='bossmod_all_modules' and territory_id=?", (terr,)):
            d = json.loads(j)
            m = d["metadata_expressions"]
            bm.append({"moduleClass": d["module_class"], "nameID": m.get("NameID"), "sortOrder": m.get("SortOrder"),
                       "recordNameId": nid, "recordBase": bid, "tier": "community module, reference only"})
        lode = sorted(({"order": int(json.loads(j)["boss_section_index"]), "en": json.loads(j)["boss_name_en"]}
                       for (j,) in db.execute("select record_json from records where dataset='stats_lodestone_duty_boss_references_global' and territory_id=?", (terr,))),
                      key=lambda x: (x["order"], x["en"]))
        qobj = []
        for (j,) in db.execute("select record_json from records where dataset='stats_quest_objective_locations_tw' and territory_id=?", (terr,)):
            d = json.loads(j)
            qobj.append({"questId": int(d["quest_id"]), "questName": d["quest_name_tw"], "todoSlot": int(d["todo_slot"]),
                         "completeSequence": int(d["complete_sequence_raw"]), "levelRow": int(d["level_row_id"]),
                         "tier": "client objective marker, not a live spawn"})
        qobj.sort(key=lambda x: (x["questId"], x["todoSlot"]))
        # entry
        entry = {"unlockQuest": None, "entryQuest": None, "clearGatedQuests": [], "cfcUnlockQuest": c["unlockQuest"]}
        if cfc in UNLOCK_QUEST:
            q, lane = UNLOCK_QUEST[cfc]
            r = qsheet[q]
            assert r["InstanceContentUnlock"] == cfc and r["Name"]
            entry["unlockQuest"] = {"id": q, "tcName": r["Name"], "previousQuests": prevs(q), "level": r["ClassJobLevel[0]"],
                                    "instanceContentJoin": [r["InstanceContent[%d]" % i] for i in range(3) if r["InstanceContent[%d]" % i]],
                                    "param": "Quest.InstanceContentUnlock", "tier": "MEASURED (Quest sheet)",
                                    "ownedByLane": lane, "note": "unlock quest is defined by that lane; this file only references id and TC name"}
        else:
            q = ENTRY_QUEST[cfc]
            r = qsheet[q]
            assert r["InstanceContentUnlock"] == 0
            entry["entryQuest"] = {"id": q, "tcName": r["Name"], "previousQuests": prevs(q), "level": r["ClassJobLevel[0]"],
                                   "param": "INSTANCEDUNGEON (unlocks.json: 'the duty is entered by it, not unlocked by it')",
                                   "tier": "id/name/previous MEASURED; that the duty is entered through it is INFERRED",
                                   "note": "no Quest.InstanceContentUnlock names this duty (full Quest sheet scan): how Duty Finder unlocks it is OPEN"}
        if cfc in CLEAR_GATED:
            q = CLEAR_GATED[cfc]
            r = qsheet[q]
            assert r["InstanceContent[0]"] == cfc
            entry["clearGatedQuests"].append({"id": q, "tcName": r["Name"], "previousQuests": prevs(q),
                                              "tier": "MEASURED: Quest.InstanceContent[0] = %d" % cfc,
                                              "note": "no local quest definition or step data for this quest: seq and result OPEN"})
        if cfc == 21:
            entry["unlockQuest"]["alsoRequiresDutyClear"] = {"cfc": 7, "tier": "MEASURED: 66946 InstanceContent[0] = 7"}
        doc = {
            "schemaVersion": 1, "lane": "duty2x-a", "tool": "e27-duty2x-a/2026-12-12",
            "status": "DEFAULT-OFF candidate data; engineering only; nothing verified in the client; names verbatim from the installed TC sheets (BNpcName Column0)",
            "cfc": cfc, "tcName": c["name"], "territoryType": terr, "shortCode": c["shortCode"], "dutyClass": "dungeon",
            "patch": {"value": PATCH[cfc], "english": EN[cfc], "tier": "INFERRED: web patch pages (consolegameswiki Patch_2.1/2.2/2.3) match item-level tiers 48/55/70 in the sheet; no patch field exists locally"},
            "party": {"total": c["members"]["totalPlayers"], "parties": c["members"]["parties"],
                      "rolesPerParty": c["members"]["rolesPerParty"], "tier": "MEASURED (ContentMemberType via catalogue/duties.json); role order INFERRED",
                      "companions": "AI NPC party fills missing slots (private single-player rule), recruited on entry and released after; no Duty Support row exists (dawn: [])",
                      "dutySupportRow": None},
            "levelRequired": c["classJobLevelRequired"], "levelSync": c["levelSync"],
            "itemLevelRequired": c["itemLevelRequired"], "itemLevelSync": c["itemLevelSync"],
            "levelSyncTier": "MEASURED (ContentFinderCondition via catalogue/duties.json)",
            "allowUndersized": c["allowUndersized"], "timeLimitMin": row["Column44"],
            "entry": entry,
            "registration": {"state": sp["state"], "enabled": False, "registered": False,
                             "note": "inert until an integrator adds the file to duties/index.json; held = no single final body can be bound"},
            "objective": {"start": next((x for x in rows if x["id"] == row["Column39"]), None),
                          "end": next((x for x in rows if x["id"] == row["Column40"]), None),
                          "textRows": rows,
                          "tier": "MEASURED text rows in InstanceContent Column39..Column40; which row is an objective vs speech is INFERRED; ContentTodo (subrow sheet) not read"},
            "boss": {"icLinkColumn38": {"value": row["Column38"], "text": names.rows.get(row["Column38"], {}).get("Column0")},
                     "bnpcNameId": (sp["final"][0] if sp["final"] else (sp["name_only"][0][0] if sp.get("name_only") else sp.get("name"))),
                     "displayName": None, "nameVerdict": sp["verdict"], "nameBasis": sp["basis"],
                     "finalBody": final, "heldBodies": held, "alsoNameRows": sp["also"], "rejectedBases": rejected,
                     "midBosses": mid,
                     "deathCreditRule": "credit only when BNpcName AND base match the final body; helper (ModelChara 480) and same-group look-alike bases never credit",
                     "bossmodReference": bm, "lodestoneBosses": lode},
            "completion": {"enabled": False, "mode": "duty-clear-result", "finalDeathBinding": None,
                           "clearSequence": [],
                           "requires": [{"kind": "final-boss-death", "status": "OPEN",
                                         "reason": "no local source links a death to the duty clear; 0 native BattleNPC, 0 mappy/ACT rows for this territory"}],
                           "questObjectiveRows": qobj,
                           "tier": "clearSequence stays empty: no MSQ step names this duty; quest rows are objective markers only"},
            "flow": {"winBgm": row["Column46"], "bgm": row["Column45"], "cutsceneRow": row["Column34"], "lgbEventRange": row["Column35"],
                     "clearExp": {"FinalBossExp": row["Column2"], "BossExp": [row["Column4"], row["Column5"], row["Column6"]],
                                  "InstanceClearExp": row["Column9"], "InstanceClearGil": row["Column10"]},
                     "tier": "MEASURED sheet values, column meanings INFERRED (pinned schema)",
                     "order": "boss falls -> clear image/sound -> chest -> stay -> exit -> return reward: only the order is specified by presentation requirements; every step OPEN until seen in the client",
                     "coffers": "not collected in this lane (OPEN)", "exit": "not collected in this lane (OPEN)"},
            "evidenceTier": "every base and placement here is a legacy Sapphire layout row or a community module: weaker than the observed bases of duty-1/duty-2",
        }
        if sp["final"]:
            doc["boss"]["displayName"] = nm(sp["final"][0])
        elif sp.get("name_only"):
            doc["boss"]["displayName"] = nm(sp["name_only"][0][0])
            doc["boss"]["nameOnlyRows"] = [{"bnpcNameId": n, "displayName": nm(n), "role": r_} for n, _, r_ in sp["name_only"]]
        elif sp.get("name"):
            doc["boss"]["displayName"] = nm(sp["name"])
        index.append({"cfc": cfc, "file": "duty-%d.json" % cfc, "state": sp["state"], "tcName": c["name"]})
        (out / ("duty-%d.json" % cfc)).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    reg = {"schemaVersion": 1, "lane": "duty2x-a", "enabled": False,
           "switch": "none: data only; DutyCatalog.Load reads duties/index.json and the files it names; duty_flow.py opens duties/cfc-<n>.json; nothing enumerates duties/ recursively",
           "duties": index}
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
