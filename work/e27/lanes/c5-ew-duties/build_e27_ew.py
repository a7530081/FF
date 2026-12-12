"""Build data/original-client/duties/e27-ew/cfc-<n>.json + register.json (Endwalker MSQ duties and trials).

Lane c5-ew-duties (E27). Read-only on every source; writes only to --out.  Same file format as lane c5-hw-duties
(one duty-lane format), with the stage convention of the main tree's DutyQuestResults (credit while the quest is AT
the 5010000 todo's completesSeq value, see STATUS.md "Stage convention").
Sources (all local):
  TC sheets  D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd : InstanceContent, InstanceContentTextData,
             BNpcName, BNpcBase (Column3 = ModelChara, Column10 = rank), TerritoryType (Column1 = bg path)
  data/original-client/catalogue/duties.json  (CFC facts: party, level, item level, dawn rows)
  data/story/msq/quests/<id>.json             (quest todos: 5010000 / 5020000 content-result rows, previous quests)
  work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite (bossmod_all_modules,
             stats_lodestone_duty_boss_references_global, boss_aggro_distances) -- reference tier
  work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz
             (community observation tier: (BNpcName, BNpcBase) pairs seen in the territory; never placements)
  D:/Download/nj4h96/index/assets.sqlite table scenes (read-only, short queries) + the LGB JSON it names: placement lookup
Run: python -I -B -X utf8 build_e27_ew.py --repo D:/Download/remake --out <scratch dir>
"""
import argparse, collections, gzip, json, re, sqlite3, sys
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
PACK = Path("D:/Download/nj4h96")
LANE = "c5-ew-duties"
HELPER_MC = 480

# cfc -> msq quest naming it with INSTANCEDUNGEON# (MEASURED: data/story/msq/quests content.instanceContent)
DUTIES = {783: [69913], 785: [69931], 802: [69934], 789: [69945], 787: [69973], 786: [69985], 790: [69985],
          792: [70000], 796: [70000], 844: [70065], 869: [70128], 870: [70133], 896: [70210], 886: [70213],
          822: [70272], 949: [70278], 823: [70284], 964: [70284]}
# EW-genre MSQ quest battles: cfc -> (InstanceContent row = QUESTBATTLE0 value, quest)
SOLO = {812: (5051, 69919), 793: (5045, 69930), 795: (5046, 69968), 804: (5049, 69975), 798: (5047, 70000),
        874: (5062, 70130), 910: (5065, 70209), 960: (5067, 70288)}
EXCLUDED = [
    {"cfc": 16, "quest": 70058, "reason": "70058 超越幻想，究極武器 is JournalGenre 新生艾奧傑亞 / Expansion 0 (6.x ARR rework); "
                                         "CFC 16 is already defined in data/original-client/duties/cfc-16.json (names 70058)"},
    {"cfc": 830, "quest": 70058, "reason": "same quest; CFC 830 already defined in data/original-client/duties/cfc-830.json (names 70058)"},
    {"cfc": 865, "quest": 70057, "reason": "QUESTBATTLE 5060 of 70057 賢者行軍行動, genre 新生艾奧傑亞 / Expansion 0: ARR lane"},
    {"cfc": 867, "quest": 70058, "reason": "QUESTBATTLE 5061 of 70058, genre 新生艾奧傑亞 / Expansion 0: ARR lane"},
    {"cfc": 885, "quest": 70127, "reason": "QUESTBATTLE 5063 of 70127 皇都伊修加爾德保衛戰, genre 第七星曆 / Expansion 0: ARR lane"},
]

BM = "BossMod %s NameID %d / base %d"
# Hand decision per duty; every id/name/base is re-read from the sheets by the builder and the checker.
# Bind rule (same as c5-hw-duties): >=2 independent local sources name it AND exactly one non-helper rank-2 body is observed.
# InstanceContent Column38 is 0 for all 18 EW rows, so no duty has a sheet link: best verdict "corroborated-without-sheet-link".
SPEC = {
    802: dict(final=(10456, 12876), sources=[BM % ("T01Zodiark", 10456, 12876), "Lodestone Zodiark", "AkuTrack (10456, 12876) rank 2 (2 rows: thin)"]),
    789: dict(final=(10719, 13291), sources=["objective text 30205 打倒斯伐婆奴 (name-string match)", BM % ("D033Svarbhanu", 10719, 13291),
                                             "Lodestone section 2 Svarbhanu", "AkuTrack (10719, 13291) rank 2"]),
    787: dict(final=(10399, 13450), sources=["objective text 30305 打倒赫密士 (name-string match)", "BossMod D043Hermes records: NameID 10399 / base 13450 and NameID 10363 / base 13450",
                                             "Lodestone section 2 Hermes", "AkuTrack (10399, 13450) rank 2, 17 rows"],
              alsoNames=[(10363, "BossMod D043Hermes records NameID 10363 (also 赫密士) on the same base 13450; never observed in AkuTrack; "
                                 "which name row the 7.3 duty spawns is OPEN, death credit stays on 10399 only")]),
    786: dict(final=(10293, 13422), sources=["objective text 30105 打倒邪執外道的亞蒙 (name-string match)", BM % ("D053Amon", 10293, 13422),
                                             "Lodestone section 2 Amon The Undying", "AkuTrack (10293, 13422) rank 2 (2 rows: thin)"]),
    790: dict(final=(10453, 13546), sources=[BM % ("T02Hydaelyn", 10453, 13546), "Lodestone Hydaelyn", "AkuTrack (10453, 13546) rank 2"]),
    792: dict(final=(10316, 13511), sources=[BM % ("D063Rala", 10316, 13511), "Lodestone section 2 Ra-la", "AkuTrack (10316, 13511) rank 2",
                                             "objective text 30805 突破第17個末日 does not name the boss"]),
    796: dict(final=(10448, 13555), sources=[BM % ("T03Endsinger", 10448, 13555), "Lodestone The Endsinger", "AkuTrack (10448, 13555) rank 2"],
              otherSameName=[(10448, 13557, "rank-0 body (MC 3324) with the boss name; role OPEN; never credits"),
                             (10448, 13558, "rank-0 body (MC 3324) with the boss name; role OPEN; never credits")]),
    844: dict(final=(11238, 14017), sources=["objective text 32805 打倒門奴 (name-string match)", BM % ("D093Kapikulu", 11238, 14017),
                                             "Lodestone section 2 Kapikulu", "AkuTrack (11238, 14017) rank 2"]),
    869: dict(final=(11372, 14789), sources=["objective text 33905 打倒斯卡米留尼 (name-string match)", BM % ("D103Scarmiglione", 11372, 14789),
                                             "Lodestone section 2 Scarmiglione", "AkuTrack (11372, 14789) rank 2"]),
    870: dict(final=(10298, 14801), sources=[BM % ("T04Barbariccia", 10298, 14801), "boss_aggro_distances 10298", "Lodestone Barbariccia",
                                             "AkuTrack (10298, 14801) rank 2"],
              otherSameName=[(11398, 14802, "second 巴爾巴莉希亞 name row on a rank-0 body (MC 3624); never credits")]),
    896: dict(final=(11995, 15074), sources=["objective text 35226 打倒凱納槽 (name-string match)", BM % ("D113Cagnazzo", 11995, 15074),
                                             "Lodestone section 2 Cagnazzo", "AkuTrack (11995, 15074) rank 2"]),
    886: dict(final=(12054, 15086), sources=[BM % ("T05Rubicante", 12054, 15086), "boss_aggro_distances 12054", "Lodestone Rubicante",
                                             "AkuTrack (12054, 15086) rank 2"]),
    822: dict(final=(12334, 16042), sources=["objective text 36605 打倒八足巨妖 (name-string match)", BM % ("D123Octomammoth", 12334, 16042),
                                             "Lodestone section 2 Octomammoth", "AkuTrack (12334, 16042) rank 2 (2 rows: thin)"]),
    949: dict(final=(12365, 16212), sources=[BM % ("T06Golbez", 12365, 16212), "Lodestone Golbez", "AkuTrack (12365, 16212) rank 2"]),
    823: dict(final=(12584, 16450), sources=["objective text 37805 打倒杜蘭特 (name-string match)", BM % ("D133Durante", 12584, 16450),
                                             "Lodestone section 2 Durante", "AkuTrack (12584, 16450) rank 2"],
              otherSameName=[(12590, 16409, "second 杜蘭特 name row on a rank-0 body (MC 0); never credits"),
                             (12590, 16660, "second 杜蘭特 name row on a rank-0 body (MC 0); never credits")]),
    964: dict(final=(12586, 16462), sources=[BM % ("T07Zeromus", 12586, 16462), "boss_aggro_distances 12586", "Lodestone Zeromus",
                                             "AkuTrack (12586, 16462) rank 2 (2 rows: thin)"]),
    # held / open
    785: dict(final=None, state="held", name=10285, verdict="name-corroborated-body-ambiguous",
              sources=["objective text 30505 打倒阿尼瑪 (name-string match)", BM % ("D023Anima", 10285, 13309), "Lodestone section 2 Anima"],
              held=[(10285, 13309), (10288, 13312)],
              why="two rank-2 阿尼瑪 bodies on two name rows (10285/13309 MC 3120 = BossMod record, 10288/13312 MC 3252), 2 AkuTrack rows each; "
                  "which one dies last is OPEN"),
    783: dict(final=None, state="open", name=10265, verdict="final-group-open",
              sources=["objective text 27105 打倒梅格斯三姐妹 (text row spelling 梅格斯; BNpcName 10265 spells 梅加斯三姐妹)",
                       "BossMod D013MagusSisters NameID 10265 / base 13297", "Lodestone section 2 lists Cinduruva, Minduruva and Sanduruva",
                       "world_evidence prior_bossmod_actor_candidates: D013MagusSisters actors 13297 (Boss), 13298 (Sanduruva), 13299 (Minduruva)"],
              held=[(10256, 13299), (10257, 13298), (10259, 13297)],
              why="the last room is three rank-2 bodies (拉格 13299, 多格 13298, 馬格 13297); BossMod's NameID 10265 is never observed "
                  "(AkuTrack sees 10259 馬格 on 13297); whether the clear needs all three deaths is OPEN"),
}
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
    tt = read_sheet(TABLES, "TerritoryType")
    cat = {d["id"]: d for d in json.load(open(repo / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
    db = sqlite3.connect("file:%s?mode=ro" % (repo / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite").as_posix(), uri=True)
    pk = sqlite3.connect("file:%s?mode=ro" % (PACK / "index/assets.sqlite").as_posix(), uri=True)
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
            if 5010000 in ids and terr in {d["territoryId"] for d in t["levelDetails"]}:
                lv = [d["levelId"] for d in t["levelDetails"] if d["territoryId"] == terr]
                nxt = todos[i + 1] if i + 1 < len(todos) else None
                res.append({"quest": q["id"], "questName": q["name"], "todoIndex": t["index"], "atSeq": t["completesSeq"],
                            "nextSeq": nxt["completesSeq"] if nxt else None,
                            "listener": 5010000, "levelRow": lv[0], "territory": terr, "text": t["text"],
                            "otherTerritoriesOnTodo": sorted({d["territoryId"] for d in t["levelDetails"]} - {terr}),
                            "tier": "MEASURED (data/story/msq/quests todo; listener 5010000 in the duty territory); "
                                    "'atSeq = quest sequence while this todo is active' INFERRED (last todo carries 255 = SEQ_FINAL; "
                                    "same reading as src/Reimagined.Runs/DutyQuestResults.cs and Codex's manifest)"})
                if nxt and 5020000 in {x["id"] for x in nxt["targets"]}:
                    post.append({"quest": q["id"], "todoIndex": nxt["index"], "atSeq": nxt["completesSeq"], "listener": 5020000,
                                 "levelRow": nxt["levels"][0], "territory": nxt["levelDetails"][0]["territoryId"], "text": nxt["text"],
                                 "tier": "MEASURED todo; meaning 'result after leaving the duty' INFERRED"})
        return res, post

    def lgb_lookup(terr, want_base):
        bg = tt.rows[terr]["Column1"]
        d = "bg/" + bg.rsplit("/", 1)[0] + "/"
        rows = list(pk.execute("select game_path,json from scenes where game_path like ? and game_path like '%.lgb'", (d + "%",)))
        types, hits = collections.Counter(), []
        for gp, js in rows:
            p = PACK / js
            if not p.exists():
                continue
            stack = [json.load(open(p, encoding="utf8"))]
            while stack:
                o = stack.pop()
                if isinstance(o, dict):
                    if "type" in o and "id" in o:
                        types[str(o["type"])] += 1
                        if want_base in (o.get("baseId"), o.get("bnpcBaseId"), o.get("BaseId")):
                            hits.append({"lgb": gp, "type": str(o["type"]), "instanceId": o["id"], "pos": o.get("pos")})
                    stack.extend(o.values())
                elif isinstance(o, list):
                    stack.extend(o)
        wp = [json.loads(j) for (j,) in db.execute("select record_json from records where dataset='tw_client_placement_references' and territory_id=?", (terr,))]
        wp_hits = [{"levelRow": r["level_row_id"], "pos": [r["world_x"], r["world_y"], r["world_z"]]} for r in wp if r.get("bnpc_base_id") == want_base]
        spawn = sorted(p.name for p in (repo / "data/original-client/spawns").rglob("%d.json" % terr))
        return {"index": "nj4h96:index/assets.sqlite table scenes (read-only)", "bgPath": bg, "lgbFilesChecked": sorted(g for g, _ in rows),
                "lgbInstanceTypes": dict(sorted(types.items())), "finalBaseInstances": hits,
                "worldEvidenceTwClientPlacementRows": len(wp), "worldEvidenceFinalBaseRows": wp_hits,
                "projectSpawnFiles": spawn,
                "result": ("no instance with baseId %d in the LGB files listed (any instance type; types 83/87/90 undecoded); "
                           "no tw_client_placement_references row for it; no data/original-client/spawns file for this territory" % want_base)
                          if not (hits or wp_hits or spawn) else "candidate anchor found: review before use"}

    files, open_list, solo_list = [], [], []
    for cfc, quests in DUTIES.items():
        c = cat[cfc]
        terr = c["territoryType"]
        icr = c["instanceContent"]["id"]
        row = ic.rows[icr]
        assert row["Column47"] == cfc, (cfc, row["Column47"])
        sp = SPEC[cfc]
        state = sp.get("state", "registered-inert")
        lo, hi = row["Column39"], row["Column40"]
        objtext = [{"id": i, "text": txt.rows[i]["Column0"]} for i in range(lo, hi + 1)
                   if txt.rows.get(i, {}).get("Column0", "").startswith(OBJ_PREFIX)]
        bm = sorted({(json.loads(j)["module_class"], str(json.loads(j)["metadata_expressions"].get("NameID")), nid, bid)
                     for (j, nid, bid) in db.execute("select record_json,bnpc_name_id,bnpc_base_id from records where dataset='bossmod_all_modules' and territory_id=?", (terr,))})
        lode = sorted({(int(json.loads(j)["boss_section_index"]), json.loads(j)["boss_name_en"])
                       for (j,) in db.execute("select record_json from records where dataset='stats_lodestone_duty_boss_references_global' and territory_id=?", (terr,))})
        key_names = {x[0] for x in ([sp["final"]] if sp["final"] else []) + sp.get("held", [])} | ({sp["name"]} if sp.get("name") else set())
        helpers = sorted({(n, b) for (n, b) in aku[terr] if bases.rows.get(b, {}).get("Column3") == HELPER_MC and n in key_names})
        mids = sorted({(n, b) for (n, b) in aku[terr] if bases.rows.get(b, {}).get("Column10") == 6 and bases.rows[b]["Column3"] != HELPER_MC})
        clear, post = [], []
        for q in quests:
            r_, p_ = steps(quest(q), terr)
            clear += r_
            post += p_
        assert len(clear) == 1, (cfc, clear)
        qinfo = []
        for q in quests:
            qq = quest(q)
            qinfo.append({"id": q, "tcName": qq["name"], "instruction": next(x["instruction"] for x in qq["content"]["instanceContent"] if x["cfcId"] == cfc),
                          "previousQuests": [{"id": p["id"], "tcName": p["name"]} for p in qq["requirements"]["previousQuests"]],
                          "classJobLevel": qq["requirements"]["classJobLevel"],
                          "tier": "MEASURED (Quest sheet via data/story projection); 'the duty is entered through this quest' INFERRED"})
        fin = sp["final"]
        bname = fin[0] if fin else sp["name"]
        boss = {"bnpcNameId": bname, "displayName": nm(bname),
                "nameVerdict": sp.get("verdict", "corroborated-without-sheet-link"), "nameSources": sp["sources"],
                "icLinkColumn38": {"value": row["Column38"], "text": nm(row["Column38"]) if row["Column38"] else None},
                "finalBody": body(*fin, terr, "finalBody") if fin else None,
                "heldBodies": [body(n, b, terr, "held") for n, b in sp.get("held", [])],
                "heldReason": sp.get("why"),
                "helperBodiesWithBossNames": [body(n, b, terr, "helper-never-credits") for n, b in helpers],
                "otherRank2Bodies": [],
                "otherSameNameBodies": [dict(body(n, b, terr, "same-name-never-credits"), note=w) for n, b, w in sp.get("otherSameName", [])],
                "alsoNameRows": [{"bnpcNameId": n, "displayName": nm(n), "note": w} for n, w in sp.get("alsoNames", [])],
                "midBosses": [body(n, b, terr, "midBoss") for n, b in mids],
                "midBossRule": "every non-helper rank-6 body observed in this territory (EW mid bosses are rank 6; MEASURED BNpcBase Column10)",
                "deathCreditRule": {"requireNameId": fin[0] if fin else None, "requireBaseId": fin[1] if fin else None,
                                    "never": "helper bases (ModelChara 480, e.g. base 9020), mid bosses, same-name other bodies, name-only matches"},
                "placement": dict(status="OPEN", lookup=lgb_lookup(terr, fin[1] if fin else -1),
                                  reason="no native encounter or LGB anchor for the boss; AkuTrack rows are wandering samples, not spawn points"),
                "bossmodReference": [{"moduleClass": m, "nameID": n, "recordNameId": rn, "recordBase": rb} for m, n, rn, rb in bm],
                "lodestoneBosses": [{"section": s, "en": e} for s, e in lode],
                "tiers": "BNpcName text, BNpcBase ModelChara/rank MEASURED (TC sheet); BossMod/Lodestone reference tier; AkuTrack community observation "
                         "(Global-collected, _TW_7_3_verified false); 'final boss' INFERRED until a live death record"}
        doc = {
            "schemaVersion": 1, "lane": LANE, "tool": "e27-c5-ew-duties/2026-12-12",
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
                      "note": "Duty Finder unlock rule OPEN (CFC.UnlockQuest and quest-reward unlocks as read in the catalogue)"},
            "registration": {"state": state, "enabled": False, "registered": False,
                             "note": "inert until an integrator adds it to duties/index.json; held/open = no single final body"},
            "objectiveText": {"rows": objtext, "tier": "MEASURED text rows inside InstanceContent Column39..Column40 starting with 打倒/突破/到達/殲滅/清除; objective meaning INFERRED"},
            "boss": boss,
            "completion": {"enabled": False, "mode": "duty-clear-result", "finalDeathBinding": None,
                           "clearSequence": clear, "postResult": post,
                           "requires": [{"kind": "final-boss-death", "status": "OPEN",
                                         "reason": "no local source links the boss death to the duty clear; needs one live death record"}]},
            "flow": {"bgm": row["Column45"], "winBgm": row["Column46"], "cutsceneRow": row["Column34"], "lgbEventRange": row["Column35"],
                     "clearExp": {"FinalBossExp": row["Column2"], "InstanceClearExp": row["Column9"], "InstanceClearGil": row["Column10"]},
                     "tier": "MEASURED sheet values, column meanings INFERRED (pinned schema, same reading as duty2x-a / c5-hw-duties)",
                     "order": "boss falls -> clear image/sound -> chest -> stay -> exit -> return reward: every step OPEN until seen in the client"},
            "open": [x for x in [
                "final boss death -> duty clear (all)",
                "boss spawn placement / arrival PopRange (entrance): no instance of the final base in the LGB files checked; how it spawns is OPEN",
                "chest loot and exit flow",
                "Duty Finder unlock and item-level gate behaviour",
                ("final body: " + sp["why"]) if sp.get("why") else None] if x],
        }
        fn = "cfc-%d.json" % cfc
        cs = [[s["quest"], s["atSeq"]] for s in clear]
        if state == "registered-inert":
            (out / fn).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
            files.append({"cfc": cfc, "file": fn, "tcName": c["name"], "state": state, "boss": boss["displayName"],
                          "bnpcNameId": boss["bnpcNameId"], "bnpcBase": fin[1], "quests": quests, "clearSequence": cs})
        else:
            open_list.append({"cfc": cfc, "tcName": c["name"], "territoryType": terr, "state": state,
                              "nameCandidate": {"bnpcNameId": sp["name"], "displayName": nm(sp["name"])},
                              "bodyCandidates": boss["heldBodies"], "reason": sp["why"], "nameSources": sp["sources"],
                              "party": doc["party"]["total"], "levelSync": c["levelSync"], "itemLevelRequired": c["itemLevelRequired"],
                              "itemLevelSync": c["itemLevelSync"], "quests": quests, "clearSequence": cs,
                              "missing": "one live death record (Name/Base/spawn id) at the clear"})
    for cfc, (icr, q) in SOLO.items():
        c = cat[cfc]
        row = ic.rows[icr]
        assert row["Column47"] == cfc and c["instanceContent"]["id"] == icr, cfc
        qq = quest(q)
        assert any(b["questBattleId"] == icr for b in qq["content"]["questBattles"]), (cfc, q)
        solo_list.append({"cfc": cfc, "tcName": c["name"], "territoryType": c["territoryType"], "instanceContent": icr,
                          "contentTypeNameTC": c["contentTypeNameTC"], "party": c["members"]["totalPlayers"], "levelSync": c["levelSync"],
                          "quests": [{"id": q, "tcName": qq["name"], "instruction": "QUESTBATTLE0 = InstanceContent %d" % icr}],
                          "icLinkColumn38": {"value": row["Column38"], "text": nm(row["Column38"]) if row["Column38"] else None},
                          "reason": "solo instanced battle (1 player); scripted allies, enemy roster and win condition not in local data",
                          "missing": "capability: scripted solo battle with story allies (quest-battle path, not party duty); win/lose signal; enemy roster"})
    reg = {"schemaVersion": 1, "lane": LANE, "enabled": False, "registered": False,
           "switch": "none: data only; DutyCatalog reads duties/index.json and the files it names; nothing enumerates duties/e27-ew",
           "stageConvention": "clearSequence [quest, atSeq]: credit only while the quest sequence equals atSeq, then the quest moves to nextSeq "
                              "(same as DutyQuestResults / Codex manifest; the c5-hw-duties replay used completesSeq-1, an integrator item)",
           "chosenVersion": "this folder (e27 duty-lane format, as c5-hw-duties). Codex proposal work/codex/ew-base/duty-results "
                            "(proposals/ew-duties + result contracts with bosses:[] and private absolute paths) is NOT to be applied in parallel: "
                            "its 18 clear steps were re-derived here from data/story and agree; its observation clusters and layout candidates stay clue data",
           "duties": files, "heldOrOpen": open_list, "soloBattlesOpen": solo_list, "excluded": EXCLUDED}
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print("files", len(files), "held/open", len(open_list), "solo", len(solo_list))


if __name__ == "__main__":
    main()
