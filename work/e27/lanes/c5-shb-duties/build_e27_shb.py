"""Build data/original-client/duties/e27-shb/cfc-<n>.json + register.json (Shadowbringers MSQ duties and trials).

Lane c5-shb-duties (E27). Same format and binding rule as lane c5-hw-duties (data/original-client/duties/e27-hw), so there is
one rule set for expansion duties. Read-only on every source; writes only to --out.
Sources (all local):
  TC sheets  D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd : InstanceContent, InstanceContentTextData,
             BNpcName, BNpcBase (Column3 = ModelChara, Column10 = rank)
  data/original-client/catalogue/duties.json  (CFC facts: party, level, item level, dawn rows)
  data/story/msq/quests/<id>.json             (quest todos: 5010000 / 5020000 content-result rows, previous quests,
                                               INSTANCEDUNGEON# / QUESTBATTLE# parameters)
  work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite (bossmod_all_modules,
             stats_lodestone_duty_boss_references_global) -- reference tier
  work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz
             (community observation tier: (BNpcName, BNpcBase) pairs seen in the territory; never placements)
Run: python -I -B -X utf8 build_e27_shb.py --repo D:/Download/remake --out <scratch dir>
"""
import argparse, collections, gzip, json, re, sqlite3, sys
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
LANE = "c5-shb-duties"
HELPER_MC = 480

# cfc -> (InstanceContent row, msq quest(s) naming it with INSTANCEDUNGEON#)  -- MEASURED from data/story/msq/quests content.instanceContent
DUTIES = {676: (72, [68836]), 649: (65, [68848]), 657: (20062, [68856]), 651: (66, [68876]), 656: (69, [69157]),
          659: (70, [69179]), 666: (20064, [69179]), 652: (67, [69190]), 687: (20066, [69190]), 692: (73, [69210]),
          714: (74, [69305]), 737: (75, [69313]), 738: (20071, [69314]), 746: (76, [69547]), 777: (77, [69598])}
# solo instanced battles: QUESTBATTLE0 = InstanceContent row (Column47 -> CFC, ContentType 任務戰鬥, 1 player)
SOLO = {680: (5031, [69155]), 681: (5032, [68873]), 702: (5035, [69218]), 724: (5038, [69301]), 743: (5041, [69311]),
        764: (5042, [69551]), 780: (5044, [69602])}
# QUESTBATTLE0 values that are QuestBattle sheet rows (no CFC; battle inside a quest copy of a field territory)
FIELD_QB = {185: 68841, 186: 69142, 191: 69167, 192: 69174}

# Hand decision per duty; every id/name/base is re-read from the sheets by the builder and the checker.
# final=(nameId, baseId) is bound only when >=2 independent local sources name it AND exactly one non-helper rank-2 base
# carries that name in the territory (same rule as e27-hw).
SPEC = {
    676: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(8301, 10124),
              sources=["BossMod D013Philia NameID 8301 / base 10124", "Lodestone section 2 Philia",
                       "AkuTrack (8301, 10124) rank 2: the only rank-2 body observed in the territory",
                       "InstanceContent Column38 = 0 (no sheet link)", "objective text 22105 is the bare verb 打倒 (no name)"]),
    649: dict(state="registered-inert", verdict="corroborated", final=(8146, 3860),
              sources=["InstanceContent Column38 = 8146", "BossMod D033AencThon NameID 8146 / base 3860",
                       "Lodestone section 2 Aenc Thon, Lord Of The Lengthsome Gait", "AkuTrack (8146, 3860) rank 2"],
              otherRank2=[(8958, 3939, "夢幻的弦樂器 rank-2 body seen in this territory; role in the final fight OPEN; never credits the clear")]),
    657: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(8361, 10221),
              sources=["BossMod T01Titania NameID 8361 / base 10221", "Lodestone Titania",
                       "AkuTrack (8361, 10221) rank 2: the only rank-2 body observed in the territory",
                       "quest todo text 討伐靈光衛緹坦妮雅 (68856)", "InstanceContent Column38 = 0 (trial rows carry no link)"]),
    651: dict(state="registered-inert", verdict="corroborated", final=(8233, 10161),
              sources=["InstanceContent Column38 = 8233", "BossMod D033Eros NameID 8233 / base 10161", "Lodestone section 2 Eros",
                       "AkuTrack (8233, 10161) rank 2"]),
    656: dict(state="registered-inert", verdict="corroborated-sheet-link-conflicts", final=(8249, 9851),
              sources=["BossMod D043Storge NameID 8249 / base 9851", "Lodestone section 2 Storge", "AkuTrack (8249, 9851) rank 2",
                       "InstanceContent Column38 = 257 金剛爪 奈寨德・夏 CONFLICTS: never observed in territory 836 (xrev-漆黑-a C1); "
                       "the column is not used for this duty"]),
    652: dict(state="registered-inert", verdict="corroborated", final=(8210, 10177),
              sources=["InstanceContent Column38 = 8210", "BossMod D063Therion NameID 8210 / base 10177", "Lodestone section 2 Therion",
                       "AkuTrack (8210, 10177) rank 2"]),
    692: dict(state="registered-inert", verdict="corroborated", final=(9046, 11283),
              sources=["InstanceContent Column38 = 9046", "objective text 23418 打倒盧格斯", "BossMod D093Lugus NameID 9046 / base 11283",
                       "Lodestone section 2 Lugus", "AkuTrack (9046, 11283) rank 2"]),
    714: dict(state="registered-inert", verdict="corroborated", final=(9264, 11519),
              sources=["InstanceContent Column38 = 9264", "BossMod D103RukshsDheem NameID 9264 / base 11519",
                       "Lodestone section 2 Rukshs Dheem", "AkuTrack (9264, 11519) rank 2"],
              otherRank2=[(9265, 11520, "海洋之手 rank-2 body seen in this territory; role in the final fight OPEN; never credits the clear")]),
    737: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(9511, 12029),
              sources=["objective text 25005 打倒幻光狂戰士", "BossMod D113SpectralBerserker NameID 9511 / base 12029",
                       "Lodestone section 2 Spectral Berserker", "AkuTrack (9511, 12029) rank 2", "InstanceContent Column38 = 0"]),
    746: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(9741, 12299),
              sources=["objective text 25905 打倒仙子豬之母", "BossMod D123MotherPorxie NameID 9741 / base 12299",
                       "Lodestone section 2 Mother Porxie", "AkuTrack (9741, 12299) rank 2", "InstanceContent Column38 = 0"]),
    777: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(10077, 12650),
              sources=["objective text 25105 打倒真月巴哈姆特", "BossMod D133LunarBahamut NameID 10077 / base 12650",
                       "Lodestone section 2 Lunar Bahamut", "AkuTrack (10077, 12650) rank 2", "InstanceContent Column38 = 0"]),
    # held: name corroborated, two rank-2 bodies carry it
    659: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=8262,
              sources=["InstanceContent Column38 = 8262", "BossMod D055ForgivenObscenity NameID 8262 / base 10190",
                       "Lodestone section 2 Forgiven Obscenity"],
              held=[(8262, 10190), (8262, 10191)],
              why="two rank-2 bases carry 得到寬恕的猥褻 (10190 = BossMod record, 10191 seen more often); which body's death ends the duty is OPEN"),
    666: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=8353,
              sources=["BossMod T02Innocence NameID 8353 / base 10491, T02InnocenceP2 base 10494", "Lodestone Innocence",
                       "quest todo text 討伐靈光衛無瑕靈君 (69179)", "InstanceContent Column38 = 0"],
              held=[(8353, 10491), (8353, 10494)],
              why="two rank-2 bodies (10491 MC 2514 phase 1, 10494 MC 2515 phase 2 per BossMod module names); terminal body INFERRED only"),
    687: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=8352,
              sources=["BossMod T03Hades NameID 8352 / base 10569, T03HadesP2 base 10570", "Lodestone Hades",
                       "quest todo text 討伐黑迪斯 (69190)", "InstanceContent Column38 = 0"],
              held=[(8352, 10569), (8352, 10570)],
              why="two rank-2 bodies (10569 MC 2478, 10570 MC 2533 = BossMod phase 2); terminal body INFERRED only"),
    738: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=9462,
              sources=["BossMod T04WarriorOfLightP1/T05WarriorOfLight NameID 9462 / base 11741, T05WarriorOfLightP2 base 11742",
                       "Lodestone Warrior Of Light", "quest todo text 討伐「光之戰士」 (69314)", "InstanceContent Column38 = 0"],
              held=[(9462, 11741), (9462, 11742)],
              why="two rank-2 bases carry 光之戰士 with the same ModelChara; which one dies last is OPEN"),
}
SOLO_WHY = ("solo instanced battle (ContentType 任務戰鬥, 1 player); scripted allies, enemy roster and win condition not in "
            "local data read here; InstanceContent Column38 = 0")
OBJ_PREFIX = ("打倒", "突破", "到達", "殲滅", "清除")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(a.repo)
    sys.path.insert(0, str(repo / "tools/job_audit"))
    from local_excel import read_sheet
    ic = read_sheet(TABLES, "InstanceContent")
    txt = read_sheet(TABLES, "InstanceContentTextData")
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    cat = {d["id"]: d for d in json.load(open(repo / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
    db = sqlite3.connect("file:%s?mode=ro" % (repo / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite").as_posix(), uri=True)
    terrs = {cat[c]["territoryType"] for c in list(DUTIES) + list(SOLO)}
    aku = collections.defaultdict(collections.Counter)
    zre = re.compile(rb'"zone_id":(\d+)')
    with gzip.open(repo / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz", "rb") as fh:
        for line in fh:
            m = zre.search(line)
            if not m or int(m[1]) not in terrs:
                continue
            r = json.loads(line)
            if r.get("objecttype") == "BattleNpc":
                aku[r["zone_id"]][(int(r["nid"]), int(r["base_id"]))] += 1
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def nm(i):
        return names.rows.get(i, {}).get("Column0")

    def body(nid, bid, terr, kind):
        b = bases.rows[bid]
        return {"bnpcNameId": nid, "displayName": nm(nid), "bnpcBase": bid, "modelChara": b["Column3"], "rank": b["Column10"],
                "akuTrackRows": aku[terr].get((nid, bid), 0), "kind": kind}

    def quest(qid):
        return json.load(open(repo / ("data/story/msq/quests/%d.json" % qid), encoding="utf8"))

    def steps(q, terr):
        res, post = [], []
        todos = q["objectives"]["todos"]
        for i, t in enumerate(todos):
            ids = {x["id"] for x in t["targets"]}
            tl = {d["territoryId"] for d in t["levelDetails"]}
            if 5010000 in ids and terr in tl:
                lv = [d["levelId"] for d in t["levelDetails"] if d["territoryId"] == terr]
                seqrow = [x for x in q["objectives"]["sequences"] if x["seq"] == t["completesSeq"]]
                assert seqrow and any(l["id"] == 5010000 and l["todoIndex"] == t["index"] for l in seqrow[0]["listeners"]), (q["id"], t["index"])
                nxt = todos[i + 1]["completesSeq"] if i + 1 < len(todos) else None
                res.append({"quest": q["id"], "questName": q["name"], "todoIndex": t["index"], "completesSeq": t["completesSeq"],
                            "acceptedAtSeq": t["completesSeq"], "advancesToSeq": nxt,
                            "listener": 5010000, "levelRow": lv[0], "territory": terr, "text": t["text"],
                            "tier": "MEASURED (data/story/msq/quests todo + objectives.sequences: the 5010000 listener of this todo sits in "
                                    "sequence completesSeq, so the clear is accepted while the quest is AT that seq and moves it to the next "
                                    "todo's seq; same reading as DutyQuestResults.cs, which accepts when progress.Seq is in clearSequence)"})
                if i + 1 < len(todos) and 5020000 in {x["id"] for x in todos[i + 1]["targets"]}:
                    n = todos[i + 1]
                    post.append({"quest": q["id"], "todoIndex": n["index"], "completesSeq": n["completesSeq"], "listener": 5020000,
                                 "otherTargets": sorted(x["id"] for x in n["targets"] if x["id"] != 5020000),
                                 "levelRow": n["levels"][0] if n["levels"] else None,
                                 "territory": n["levelDetails"][0]["territoryId"] if n["levelDetails"] else None, "text": n["text"],
                                 "tier": "MEASURED todo; meaning 'result after leaving the duty' INFERRED"})
        return res, post

    files, open_list, solo_list = [], [], []
    for cfc, (icr, quests) in DUTIES.items():
        c = cat[cfc]
        terr = c["territoryType"]
        row = ic.rows[icr]
        assert row["Column47"] == cfc, (cfc, row["Column47"])
        sp = SPEC[cfc]
        lo, hi = row["Column39"], row["Column40"]
        objtext = [{"id": i, "text": txt.rows[i]["Column0"]} for i in range(lo, hi + 1)
                   if txt.rows.get(i, {}).get("Column0", "").startswith(OBJ_PREFIX)]
        bm = sorted({(json.loads(j)["module_class"], json.loads(j)["metadata_expressions"].get("NameID"), nid, bid)
                     for (j, nid, bid) in db.execute("select record_json,bnpc_name_id,bnpc_base_id from records where dataset='bossmod_all_modules' and territory_id=?", (terr,))},
                    key=lambda x: (x[0], str(x[1]), x[2] or 0, x[3] or 0))
        lode = sorted({(int(json.loads(j)["boss_section_index"]), json.loads(j)["boss_name_en"])
                       for (j,) in db.execute("select record_json from records where dataset='stats_lodestone_duty_boss_references_global' and territory_id=?", (terr,))})
        final_name = sp["final"][0] if sp["final"] else sp["name"]
        # mid bosses: BossMod (name, base) pairs in this territory other than the final name, base present in the sheet
        mid = sorted({(nid, bid) for (_, _, nid, bid) in bm if nid and bid and nid != final_name and bid in bases.rows})
        boss_names = {final_name} | {n for n, _ in mid} | {n for n, _ in sp.get("held", [])}
        helpers = sorted({(n, b) for (n, b) in aku[terr] if bases.rows.get(b, {}).get("Column3") == HELPER_MC and n in boss_names})
        # bodies (rank 2, non-helper) carrying the final name in this territory, and other names seen on the final base
        rank2_final = sorted({b for (n, b) in aku[terr] if n == final_name and bases.rows.get(b, {}).get("Column10") == 2
                              and bases.rows.get(b, {}).get("Column3") != HELPER_MC})
        if sp["final"]:
            assert rank2_final == [sp["final"][1]], (cfc, rank2_final)
            base_other = sorted({n for (n, b) in aku[terr] if b == sp["final"][1] and n != final_name})
            assert not base_other, (cfc, base_other)
        else:
            assert rank2_final == sorted(b for _, b in sp["held"]), (cfc, rank2_final)
        clear, post = [], []
        for q in quests:
            r_, p_ = steps(quest(q), terr)
            clear += r_
            post += p_
        assert clear, cfc
        qinfo = []
        for q in quests:
            qq = quest(q)
            qinfo.append({"id": q, "tcName": qq["name"], "instruction": next(x["instruction"] for x in qq["content"]["instanceContent"] if x["cfcId"] == cfc),
                          "previousQuests": [{"id": p["id"], "tcName": p["name"]} for p in qq["requirements"]["previousQuests"]],
                          "classJobLevel": qq["requirements"]["classJobLevel"],
                          "tier": "MEASURED (Quest sheet via data/story projection); 'the duty is entered through this quest' INFERRED"})
        boss = {"bnpcNameId": final_name, "displayName": nm(final_name),
                "nameVerdict": sp["verdict"], "nameSources": sp["sources"],
                "icLinkColumn38": {"value": row["Column38"], "text": nm(row["Column38"]) if row["Column38"] else None},
                "finalBody": body(*sp["final"], terr, "finalBody") if sp["final"] else None,
                "heldBodies": [body(n, b, terr, "held") for n, b in sp.get("held", [])],
                "heldReason": sp.get("why"),
                "helperBodiesWithBossNames": [body(n, b, terr, "helper-never-credits") for n, b in helpers],
                "otherRank2Bodies": [dict(body(n, b, terr, "other"), note=why) for n, b, why in sp.get("otherRank2", [])],
                "alsoNameRows": [],
                "midBosses": [body(n, b, terr, "midBoss") for n, b in mid],
                "midBossesTier": "BossMod reference pairs (name, base) in this territory; text MEASURED from the sheet; order and placement OPEN",
                "deathCreditRule": {"requireNameId": sp["final"][0] if sp["final"] else None,
                                    "requireBaseId": sp["final"][1] if sp["final"] else None,
                                    "never": "helper bases (ModelChara 480), mid bosses, other rank-2 bodies, name-only matches"},
                "placement": {"status": "OPEN", "reason": "no native encounter/LGB anchor for the boss in this territory; AkuTrack rows are wandering samples, not spawn points"},
                "bossmodReference": [{"moduleClass": m, "nameID": n, "recordNameId": rn, "recordBase": rb} for m, n, rn, rb in bm],
                "lodestoneBosses": [{"section": s, "en": e} for s, e in lode],
                "tiers": "BNpcName text, BNpcBase ModelChara/rank MEASURED (TC sheet); BossMod/Lodestone reference tier; AkuTrack community observation "
                         "(Global-collected, _TW_7_3_verified false); 'final boss' INFERRED until a live death record"}
        doc = {
            "schemaVersion": 1, "lane": LANE, "tool": "e27-c5-shb-duties/2026-12-12",
            "status": "DEFAULT-OFF candidate data; engineering only; nothing verified in the client; names verbatim from the installed TC sheets",
            "cfc": cfc, "tcName": c["name"], "territoryType": terr, "territoryName": c["territoryName"], "placeName": c["placeName"],
            "instanceContent": icr, "dutyClass": c["dutyClass"], "contentTypeNameTC": c["contentTypeNameTC"], "expansion": c["expansionName"],
            "party": {"total": c["members"]["totalPlayers"], "parties": c["members"]["parties"], "rolesPerParty": c["members"]["rolesPerParty"],
                      "tier": "MEASURED (ContentMemberType via catalogue/duties.json); role order INFERRED",
                      "companions": "one player + recruited AI companions fill every other slot (project rule); recruited on entry, released after the duty",
                      "dutySupport": [{"dawnContentRow": d["dawnContentRow"], "memberNpcRows": d["memberNpcRows"]} for d in c.get("dawn", [])],
                      "dutySupportNote": "DawnContent row present = the client has a Trust entry (INFERRED); member list from the catalogue's DawnContent reading"
                                         if c.get("dawn") else "no DawnContent row: companion roster for this trial is OPEN (owner decision: generic recruited AI by role)"},
            "levelRequired": c["classJobLevelRequired"], "levelSync": c["levelSync"],
            "itemLevelRequired": c["itemLevelRequired"], "itemLevelSync": c["itemLevelSync"],
            "levelSyncTier": "MEASURED (ContentFinderCondition via catalogue/duties.json); itemLevelSync 0 = no item-level sync column value",
            "allowUndersized": c["allowUndersized"], "timeLimitMin": row["Column44"],
            "entry": {"msqQuests": qinfo, "cfcUnlockQuest": c["unlockQuest"], "questsUnlockingViaReward": c["questsUnlockingViaReward"],
                      "note": "CFC.UnlockQuest empty and no quest reward unlocks it; Duty Finder unlock rule OPEN"},
            "registration": {"state": sp["state"], "enabled": False, "registered": False,
                             "note": "inert until an integrator adds it to duties/index.json; held/open = no single final body"},
            "objectiveText": {"rows": objtext, "tier": "MEASURED text rows inside InstanceContent Column39..Column40 starting with 打倒/突破/到達/殲滅/清除; objective meaning INFERRED"},
            "boss": boss,
            "completion": {"enabled": False, "mode": "duty-clear-result", "finalDeathBinding": None,
                           "clearSequence": clear, "postResult": post,
                           "requires": [{"kind": "final-boss-death", "status": "OPEN",
                                         "reason": "no local source links the boss death to the duty clear; needs one live death record"}]},
            "flow": {"bgm": row["Column45"], "winBgm": row["Column46"], "cutsceneRow": row["Column34"], "lgbEventRange": row["Column35"],
                     "clearExp": {"FinalBossExp": row["Column2"], "InstanceClearExp": row["Column9"], "InstanceClearGil": row["Column10"]},
                     "tier": "MEASURED sheet values, column meanings INFERRED (pinned schema, same reading as e27-hw)",
                     "order": "boss falls -> clear image/sound -> chest -> stay -> exit -> return reward: every step OPEN until seen in the client"},
            "open": [x for x in [
                "final boss death -> duty clear (all)",
                "boss spawn placement / arrival PopRange (entrance)",
                "chest loot and exit flow",
                "Duty Finder unlock and item-level gate behaviour",
                ("final body: " + sp["why"]) if sp.get("why") else None] if x],
        }
        fn = "cfc-%d.json" % cfc
        if sp["state"] == "registered-inert":
            (out / fn).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
            files.append({"cfc": cfc, "file": fn, "tcName": c["name"], "state": sp["state"], "boss": boss["displayName"],
                          "bnpcNameId": boss["bnpcNameId"], "bnpcBase": sp["final"][1], "quests": quests,
                          "party": c["members"]["totalPlayers"], "levelSync": c["levelSync"], "itemLevelSync": c["itemLevelSync"],
                          "clearSequence": [(s["quest"], s["completesSeq"]) for s in clear]})
        else:
            open_list.append({"cfc": cfc, "tcName": c["name"], "territoryType": terr, "state": sp["state"],
                              "nameCandidate": {"bnpcNameId": sp["name"], "displayName": nm(sp["name"])},
                              "nameSources": sp["sources"],
                              "bodyCandidates": boss["heldBodies"], "reason": sp["why"],
                              "party": doc["party"]["total"], "levelRequired": c["classJobLevelRequired"], "levelSync": c["levelSync"],
                              "itemLevelSync": c["itemLevelSync"],
                              "quests": quests, "clearSequence": [(s["quest"], s["completesSeq"]) for s in clear],
                              "missing": "one live death record (Name/Base/spawn id) at the clear"})
    for cfc, (icr, quests) in SOLO.items():
        c = cat[cfc]
        row = ic.rows[icr]
        assert row["Column47"] == cfc
        solo_list.append({"cfc": cfc, "tcName": c["name"], "territoryType": c["territoryType"], "instanceContent": icr,
                          "contentTypeNameTC": c["contentTypeNameTC"], "party": c["members"]["totalPlayers"], "levelSync": c["levelSync"],
                          "quests": [{"id": q, "tcName": quest(q)["name"], "instruction": "QUESTBATTLE0 = InstanceContent %d" % icr} for q in quests],
                          "icLinkColumn38": {"value": row["Column38"], "text": nm(row["Column38"]) if row["Column38"] else None},
                          "reason": SOLO_WHY,
                          "missing": "capability: scripted solo battle with story allies (quest-battle path, not party duty); win/lose signal; enemy roster"})
    field_qb = []
    for qb, qid in FIELD_QB.items():
        qq = quest(qid)
        ref = next(x for x in qq["content"]["questBattles"] if x["questBattleId"] == qb)
        field_qb.append({"questBattle": qb, "quest": qid, "questName": qq["name"], "territoryIds": ref["territoryIds"],
                         "territoryNames": ref["territoryNames"],
                         "missing": "capability: QuestBattle sheet row in a quest copy of a field territory (no CFC); roster and win condition OPEN"})
    reg = {"schemaVersion": 1, "lane": LANE, "enabled": False, "registered": False,
           "switch": "none: data only; DutyCatalog reads duties/index.json and the files it names; nothing enumerates duties/e27-shb",
           "chosenVersion": "this folder (e27 duty-lane format, identical to duties/e27-hw from lane c5-hw-duties). Codex proposal "
                            "work/codex/shb-base/duty-results (proposals/shb-duties + result contracts with bosses:[]) is NOT to be applied in "
                            "parallel: its 15 clear steps were re-derived here from data/story and agree; its bossNameLink for 656 (257) is "
                            "rejected (xrev-漆黑-a C1); its layout/coffer candidates stay clue data",
           "duties": files, "heldOrOpen": open_list, "soloBattlesOpen": solo_list, "fieldQuestBattlesOpen": field_qb,
           "sameQuestTwoDuties": [{"quest": 69179, "duties": [[659, 3], [666, 5]]}, {"quest": 69190, "duties": [[652, 7], [687, 9]]}],
           "sameQuestNote": "each CFC credits only its own todo; the replay advances a step only from the stage just before it"}
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print("files", len(files), "held/open", len(open_list), "solo", len(solo_list), "fieldQB", len(field_qb))


if __name__ == "__main__":
    main()
