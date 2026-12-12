"""Build data/original-client/duties/e27-hw/cfc-<n>.json + register.json (Heavensward MSQ duties).

Lane c5-hw-duties (E27). Read-only on every source; writes only to --out.
Sources (all local):
  TC sheets  D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd : InstanceContent, InstanceContentTextData,
             BNpcName, BNpcBase (Column3 = ModelChara, Column10 = rank, same reading as lanes duty-1 / duty2x-a)
  data/original-client/catalogue/duties.json  (CFC facts: party, level, item level, dawn rows)
  data/story/msq/quests/<id>.json             (quest todos: 5010000 / 5020000 content-result rows, previous quests)
  work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite (bossmod_all_modules,
             stats_lodestone_duty_boss_references_global, boss_aggro_distances) -- reference tier
  work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz
             (community observation tier: (BNpcName, BNpcBase) pairs seen in the territory; never placements)
Run: python -I -B -X utf8 build_e27_hw.py --repo D:/Download/remake --out <scratch dir>
"""
import argparse, collections, gzip, json, re, sqlite3, sys
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
LANE = "c5-hw-duties"
HELPER_MC = 480

# cfc -> (instanceContent row, msq quest(s) naming it with INSTANCEDUNGEON#)
DUTIES = {86: (20031, [67152]), 37: (37, [67153]), 39: (39, [67170]), 34: (34, [67176]), 88: (20033, [67183]),
          31: (31, [67196]), 38: (38, [67205]), 90: (20035, [67205]), 141: (43, [67768]), 171: (44, [67780]),
          169: (20039, [67781]), 182: (46, [67878]), 219: (48, [67890])}
# solo instanced battles named by QUESTBATTLE0 = InstanceContent row (catalogue questBattleReferences)
SOLO = {167: (5001, [67775]), 194: (5003, [67885]), 222: (5004, [67894])}
EXCLUDED = {60: "CFC 60 真 泰坦殲滅戰 is an ARR duty already defined in data/original-client/duties/cfc-60.json and "
                "result-contracts/60.json; the HW quest 67881 呼喚土神之聲 names it with INSTANCEDUNGEON0 (IC 20005). "
                "Its HW clear step is recorded in register.json crossExpansionCredit, no second duty file"}

# Hand decision per duty; every id/name/base is re-read from the sheets by the builder and the checker.
# final=(nameId, baseId) is bound only when >=2 independent local sources name it AND exactly one non-helper rank-2 base is seen.
SPEC = {
    37: dict(state="registered-inert", verdict="corroborated", final=(3798, 3734),
             sources=["InstanceContent Column38 = 3798", "objective text 8702 打倒刁曼", "BossMod D023Tioman NameID 3798 / base 3734",
                      "Lodestone section 2 Tioman", "AkuTrack (3798, 3734) MC 977 rank 2"],
             mid=[(3791, 3727), (3793, 3729)]),
    39: dict(state="registered-inert", verdict="corroborated", final=(3458, 14794),
             sources=["InstanceContent Column38 = 3458", "BossMod D033Nidhogg NameID 3458 / base 14794", "Lodestone section 2 Nidhogg",
                      "AkuTrack (3458, 14794) MC 338 rank 2"],
             mid=[(3452, 3750), (3455, 14704)]),
    34: dict(state="registered-inert", verdict="corroborated", final=(3642, 4182),
             sources=["InstanceContent Column38 = 3642", "objective text 8202 打倒沙里貝爾 (short form)", "BossMod D043SerCharibert NameID 3642 / base 4182",
                      "Lodestone section 2 Ser Charibert", "AkuTrack (3642, 4182) MC 1250 rank 2"],
             alsoNames=[(4142, "BossMod has a second D043SerCharibert module with NameID 4142 on the same base 4182; not observed in AkuTrack; "
                                "which name row the 7.3 duty spawns is OPEN, death credit stays on 3642 only")],
             mid=[(3634, 4177), (3639, 4180)]),
    31: dict(state="registered-inert", verdict="corroborated", final=(3930, 3716),
             sources=["InstanceContent Column38 = 3930", "objective text 7702 打倒永世珍本", "BossMod D053EverlivingBibliotaph NameID 3930 / base 3716",
                      "Lodestone section 2 The Everliving Bibliotaph", "AkuTrack (3930, 3716) MC 925 rank 2"],
             mid=[(3923, 3714), (3925, 3715)]),
    38: dict(state="registered-inert", verdict="corroborated", final=(3823, 15783),
             sources=["InstanceContent Column38 = 3823", "objective text 8604 打倒至尊無影", "BossMod D064AscianPrime NameID 3823 / base 15783",
                      "Lodestone section 3 Ascian Prime", "AkuTrack (3823, 15783) MC 1047 rank 2"],
             mid=[(3818, 3735), (3821, 3738), (2143, 15780), (3822, 15779)]),
    171: dict(state="registered-inert", verdict="corroborated", final=(4954, 15639),
              sources=["InstanceContent Column38 = 4954", "objective text 12402 打倒赫拉斯瓦爾格", "BossMod D133Hraesvelgr NameID 4954 / base 15639",
                       "Lodestone section 2 Hraesvelgr", "AkuTrack (4954, 15639) MC 3800 rank 2"],
              mid=[(4943, 5627), (4952, 5468)]),
    182: dict(state="registered-inert", verdict="corroborated", final=(5272, 6050),
              sources=["InstanceContent Column38 = 5272", "BossMod D153TozolHuatotl NameID 5272 / base 6050", "Lodestone section 2 Tozol Huatotl",
                       "AkuTrack (5272, 6050) MC 1582 rank 2"],
              otherRank2=[(1644, 6052, "迦樓羅 rank-2 body seen 2 times in this territory; role in the final fight OPEN; never credits the clear")],
              mid=[(5265, 6043), (5269, 6047)]),
    219: dict(state="registered-inert", verdict="corroborated", final=(5564, 6461),
              sources=["InstanceContent Column38 = 5564", "BossMod D173TheGriffin NameID 5564 / base 6461", "Lodestone section 2 The Griffin",
                       "AkuTrack (5564, 6461) MC 1804 rank 2"],
              mid=[(5560, 6456), (5562, 6458)]),
    90: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(3632, 4211),
             sources=["BossMod T03Thordan NameID 3632 / base 4211", "boss_aggro_distances 3632", "Lodestone King Thordan",
                      "AkuTrack (3632, 4211) MC 1067 rank 2: the only rank-2 body in the territory (all knights are rank 0)",
                      "InstanceContent Column38 = 0 (trial rows carry no link)"],
             mid=[]),
    # held: name corroborated, body ambiguous
    86: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=3660,
             sources=["BossMod T01Ravana NameID 3660 / base 3764", "boss_aggro_distances 3660", "Lodestone Ravana", "InstanceContent Column38 = 0"],
             held=[(3660, 3764), (3660, 4609), (3660, 4917)],
             why="three non-helper rank-2 bases carry 羅波那 (3764 MC 976 = BossMod record, 4609 MC 976 seen most, 4917 MC 1087); which one dies last is OPEN"),
    169: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=3458,
              sources=["BossMod T04Nidhogg/T05Nidhogg NameID 3458 / base 5855", "boss_aggro_distances 3458", "Lodestone Nidhogg", "InstanceContent Column38 = 0"],
              held=[(3458, 5855), (3458, 5856)],
              why="two rank-2 bodies (5855 MC 1406 = BossMod record, 5856 MC 1647 seen more); text 12605 announces a second phase; terminal body OPEN"),
    # open: no single final body or name
    88: dict(state="open", verdict="final-body-open", final=None, name=3649,
             sources=["BossMod T02Bismarck NameID 3649 / base 3832", "InstanceContent Column38 = 0", "text 9001 俾斯麥的體力 (gauge)"],
             held=[(3657, 4424), (3656, 4423)],
             why="base 3832 is never observed; 俾斯麥 is only seen on helper 3833 (MC 480); the rank-2 bodies seen are 3657 俾斯麥的核心 and 3656 角質甲殼; "
                 "which death clears the trial is OPEN"),
    141: dict(state="open", verdict="final-body-open", final=None, name=4813,
              sources=["BossMod D113Calcabrina NameID 4813 / bases 5378 and 5379", "Lodestone section 2 lists Calca, Brina and Calcabrina",
                       "InstanceContent Column38 = 0"],
              held=[(4813, 5378), (4811, 5379), (4812, 5380)],
              why="the last room has three bodies (卡爾克, 布莉娜 and the merged 卡爾克布莉娜); BossMod disagrees on the base; terminal actor OPEN"),
}
SOLO_WHY = {167: "solo instanced battle (ContentType 7 任務戰鬥, 1 player); scripted allies and win condition (protect/defeat target) not in local data; "
                 "InstanceContent Column38 = 4739 勞班 is an ally, not the enemy",
            194: "solo instanced battle; text 13300 打倒暗之戰士們 names a group, not one body; InstanceContent Column38 = 3818 雷古拉・范・休著斯 is an ally",
            222: "solo instanced battle; no BossMod/Lodestone/AkuTrack data for territory 633; InstanceContent Column38 = 0"}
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
    # AkuTrack (nameId, base) counts per territory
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
                res.append({"quest": q["id"], "questName": q["name"], "todoIndex": t["index"], "completesSeq": t["completesSeq"],
                            "listener": 5010000, "levelRow": lv[0], "territory": terr, "text": t["text"],
                            "tier": "MEASURED (data/story/msq/quests todo; listener 5010000 in the duty territory)"})
                if i + 1 < len(todos) and 5020000 in {x["id"] for x in todos[i + 1]["targets"]}:
                    n = todos[i + 1]
                    post.append({"quest": q["id"], "todoIndex": n["index"], "completesSeq": n["completesSeq"], "listener": 5020000,
                                 "levelRow": n["levels"][0], "territory": n["levelDetails"][0]["territoryId"], "text": n["text"],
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
                     for (j, nid, bid) in db.execute("select record_json,bnpc_name_id,bnpc_base_id from records where dataset='bossmod_all_modules' and territory_id=?", (terr,))})
        lode = sorted({(int(json.loads(j)["boss_section_index"]), json.loads(j)["boss_name_en"])
                       for (j,) in db.execute("select record_json from records where dataset='stats_lodestone_duty_boss_references_global' and territory_id=?", (terr,))})
        helpers = sorted({(n, b) for (n, b) in aku[terr] if bases.rows.get(b, {}).get("Column3") == HELPER_MC
                          and n in {x[0] for x in ([sp["final"]] if sp["final"] else []) + sp.get("held", []) + sp.get("mid", [])}})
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
        boss = {"bnpcNameId": sp["final"][0] if sp["final"] else sp["name"],
                "displayName": nm(sp["final"][0] if sp["final"] else sp["name"]),
                "nameVerdict": sp["verdict"], "nameSources": sp["sources"],
                "icLinkColumn38": {"value": row["Column38"], "text": nm(row["Column38"]) if row["Column38"] else None},
                "finalBody": body(*sp["final"], terr, "finalBody") if sp["final"] else None,
                "heldBodies": [body(n, b, terr, "held") for n, b in sp.get("held", [])],
                "heldReason": sp.get("why"),
                "helperBodiesWithBossNames": [body(n, b, terr, "helper-never-credits") for n, b in helpers],
                "otherRank2Bodies": [dict(body(n, b, terr, "other"), note=why) for n, b, why in sp.get("otherRank2", [])],
                "alsoNameRows": [{"bnpcNameId": n, "displayName": nm(n), "note": why} for n, why in sp.get("alsoNames", [])],
                "midBosses": [body(n, b, terr, "midBoss") for n, b in sp.get("mid", [])],
                "deathCreditRule": {"requireNameId": sp["final"][0] if sp["final"] else None,
                                    "requireBaseId": sp["final"][1] if sp["final"] else None,
                                    "never": "helper bases (ModelChara 480), mid bosses, other rank-2 bodies, name-only matches"},
                "placement": {"status": "OPEN", "reason": "no native encounter/LGB anchor for the boss in this territory; AkuTrack rows are wandering samples, not spawn points"},
                "bossmodReference": [{"moduleClass": m, "nameID": n, "recordNameId": rn, "recordBase": rb} for m, n, rn, rb in bm],
                "lodestoneBosses": [{"section": s, "en": e} for s, e in lode],
                "tiers": "BNpcName text, BNpcBase ModelChara/rank MEASURED (TC sheet); BossMod/Lodestone reference tier; AkuTrack community observation "
                         "(Global-collected, _TW_7_3_verified false); 'final boss' INFERRED until a live death record"}
        doc = {
            "schemaVersion": 1, "lane": LANE, "tool": "e27-c5-hw-duties/2026-12-12",
            "status": "DEFAULT-OFF candidate data; engineering only; nothing verified in the client; names verbatim from the installed TC sheets",
            "cfc": cfc, "tcName": c["name"], "territoryType": terr, "territoryName": c["territoryName"], "placeName": c["placeName"],
            "instanceContent": icr, "dutyClass": c["dutyClass"], "contentTypeNameTC": c["contentTypeNameTC"], "expansion": c["expansionName"],
            "party": {"total": c["members"]["totalPlayers"], "parties": c["members"]["parties"], "rolesPerParty": c["members"]["rolesPerParty"],
                      "tier": "MEASURED (ContentMemberType via catalogue/duties.json); role order INFERRED",
                      "companions": "one player + recruited AI companions fill every other slot (project rule); recruited on entry, released after the duty",
                      "dutySupport": [{"dawnContentRow": d["dawnContentRow"], "memberNpcRows": d["memberNpcRows"]} for d in c.get("dawn", [])],
                      "dutySupportNote": "DawnContent row present = the client has a Duty Support entry (INFERRED); member NPC list not in the sheet rows read"
                                         if c.get("dawn") else "no DawnContent row: companion roster for this trial is OPEN (owner decision: generic recruited AI by role)"},
            "levelRequired": c["classJobLevelRequired"], "levelSync": c["levelSync"],
            "itemLevelRequired": c["itemLevelRequired"], "itemLevelSync": c["itemLevelSync"],
            "levelSyncTier": "MEASURED (ContentFinderCondition via catalogue/duties.json)",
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
                     "tier": "MEASURED sheet values, column meanings INFERRED (pinned schema, same reading as duty2x-a)",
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
                          "clearSequence": [(s["quest"], s["completesSeq"]) for s in clear]})
        else:
            open_list.append({"cfc": cfc, "tcName": c["name"], "territoryType": terr, "state": sp["state"],
                              "nameCandidate": {"bnpcNameId": sp["name"], "displayName": nm(sp["name"])},
                              "bodyCandidates": boss["heldBodies"], "reason": sp["why"],
                              "party": doc["party"]["total"], "levelSync": c["levelSync"], "itemLevelSync": c["itemLevelSync"],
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
                          "reason": SOLO_WHY[cfc],
                          "missing": "capability: scripted solo battle with story allies (quest-battle path, not party duty); win/lose signal; enemy roster"})
    q67881 = quest(67881)
    cross, _ = steps(q67881, 293)
    reg = {"schemaVersion": 1, "lane": LANE, "enabled": False, "registered": False,
           "switch": "none: data only; DutyCatalog reads duties/index.json and the files it names; nothing enumerates duties/e27-hw",
           "chosenVersion": "this folder (e27 duty-lane format, as duty-1/duty2x-a/c). Codex proposal work/codex/hw-base/03-duty-results "
                            "(proposals/hw-duties + result contracts with bosses:[]) is NOT to be applied in parallel: its clear steps were re-derived "
                            "here from data/story and agree; its layout/coffer candidates stay clue data",
           "duties": files, "heldOrOpen": open_list, "soloBattlesOpen": solo_list,
           "excluded": [{"cfc": k, "reason": v} for k, v in EXCLUDED.items()],
           "crossExpansionCredit": [{"cfc": 60, "quest": 67881, "questName": q67881["name"],
                                     "clearSequence": [(s["quest"], s["completesSeq"]) for s in cross],
                                     "note": "same CFC credits ARR 65899 differently; a registry keyed by CFC alone cannot hold both (xrev-蒼天-a C10)"}]}
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print("files", len(files), "held/open", len(open_list), "solo", len(solo_list))


if __name__ == "__main__":
    main()
