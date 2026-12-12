"""Build data/original-client/duties/e27-sb/cfc-<n>.json + register.json (Stormblood MSQ duties and trials).

Lane c5-sb-duties (E27). Same format and rules as lane c5-hw-duties (one rule set across expansions).
Read-only on every source; writes only to --out.
Sources (all local):
  TC sheets  D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd : InstanceContent, InstanceContentTextData,
             BNpcName, BNpcBase (Column3 = ModelChara, Column10 = rank, same reading as lanes duty-1 / duty2x-a / c5-hw-duties)
  data/original-client/catalogue/duties.json  (CFC facts: party, level, item level, dawn rows, quest-battle refs)
  data/story/msq/quests/<id>.json             (MSQ projection: INSTANCEDUNGEON#/QUESTBATTLE# params, todos with
                                               5010000 / 5020000 content-result rows, previous quests)
  work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite (bossmod_all_modules,
             stats_lodestone_duty_boss_references_global, boss_aggro_distances) -- reference tier
  work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz
             (community observation tier: (BNpcName, BNpcBase) pairs seen in the territory, with a sample position;
              never a spawn placement)
Run: python -I -B -X utf8 build_e27_sb.py --repo D:/Download/remake --out <scratch dir>
"""
import argparse, collections, gzip, json, re, sqlite3, sys
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
LANE = "c5-sb-duties"
HELPER_MC = 480
EXPANSION = 2

# cfc -> instanceContent row. The MSQ quests that name each duty are derived from data/story/msq/quests and asserted.
DUTIES = {238: 52, 240: 53, 241: 54, 242: 55, 247: 56, 279: 58, 585: 63, 611: 64,
          239: 20045, 243: 20046, 263: 20048, 537: 20055}
CROSS = {59: "CFC 59 真 伊弗利特殲滅戰 is an ARR trial (ARR lanes own its duty file and result contract); the SB quest 68025 "
             "豪神須佐之男 names it with INSTANCEDUNGEON0 (IC 20004). No second duty file; its SB step is listed in "
             "register.json crossExpansionCredit"}

# Hand decision per duty; every id/name/base is re-read from the sheets by the builder and the checker.
# final=(nameId, baseId) is bound only when >=2 independent local sources name it AND exactly one non-helper rank-2 base
# with that name is observed in the territory (same rule as c5-hw-duties).
SPEC = {
    238: dict(state="registered-inert", verdict="corroborated", final=(6074, 6910),
              sources=["InstanceContent 52 Column38 = 6074", "BossMod D013Lorelei NameID 6074 / base 6910",
                       "Lodestone section 2 Lorelei", "AkuTrack (6074, 6910) MC 1716 rank 2"],
              mid=[(6071, 6907), (6072, 6908)]),
    240: dict(state="registered-inert", verdict="corroborated", final=(6155, 6822),
              sources=["InstanceContent 53 Column38 = 6155", "BossMod D033Yol NameID 6155 / base 6822",
                       "Lodestone section 2 Yol", "AkuTrack (6155, 6822) MC 1710 rank 2"],
              otherRank2=[(6183, 7178, "右翼: rank-2 part body next to the final; never credits the clear (INFERRED part)"),
                          (6184, 7179, "左翼: rank-2 part body next to the final; never credits the clear (INFERRED part)")],
              mid=[(6173, 6814), (6180, 6821)]),
    241: dict(state="registered-inert", verdict="corroborated", final=(6205, 7124),
              sources=["InstanceContent 54 Column38 = 6205", "BossMod D043HypertunedGrynewaht NameID 6205 / base 7124",
                       "Lodestone section 2 Hypertuned Grynewaht", "AkuTrack (6205, 7124) MC 1917 rank 2"],
              mid=[(6200, 7116), (6203, 7120)]),
    242: dict(state="registered-inert", verdict="corroborated", final=(6268, 6830),
              sources=["InstanceContent 55 Column38 = 6268", "BossMod D053Inferno NameID 6268 / base 6830",
                       "Lodestone section 2 Inferno", "AkuTrack (6268, 6830) MC 1754 rank 2"],
              mid=[(6263, 6825), (12392, 16187)]),
    247: dict(state="registered-inert", verdict="corroborated", final=(6039, 7082),
              sources=["InstanceContent 56 Column38 = 6039", "BossMod D063ZenosYaeGalvus NameID 6039 / base 7082",
                       "Lodestone section 2 Zenos Yae Galvus", "AkuTrack (6039, 7082) MC 1969 rank 2"],
              otherRank2=[(6039, 7083, "same name, rank 0, MC 1970, observed at the same arena spot: a second body of the "
                                       "final fight (role OPEN); never credits the clear")],
              alsoNames=[(5954, "BNpcName 5954 has the identical text; not observed in this territory; death credit stays on 6039")],
              mid=[(6037, 7076), (6038, 7078)]),
    279: dict(state="registered-inert", verdict="corroborated", final=(6910, 8110),
              sources=["InstanceContent 58 Column38 = 6910", "BossMod D093HrodricPoisontongue NameID 6910 / base 8110",
                       "Lodestone section 2 Hrodric Poisontongue", "AkuTrack (6910, 8110) MC 1927 rank 2"],
              mid=[(6907, 8107), (6908, 8108)]),
    239: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(5640, 6531),
              sources=["BossMod T03Shinryu NameID 5640 / base 6531", "boss_aggro_distances 5640", "Lodestone Shinryu",
                       "AkuTrack (5640, 6531) MC 1893 rank 2: the only rank-2 body in the territory, seen on both maps 405 and 406",
                       "InstanceContent 20045 Column38 = 0 (trial rows carry no link)"],
              mid=[]),
    537: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(7225, 8720),
              sources=["BossMod T04Tsukuyomi NameID 7225 / base 8720", "boss_aggro_distances 7225", "Lodestone Tsukuyomi",
                       "AkuTrack (7225, 8720) MC 2210 rank 2: the only rank-2 body in the territory",
                       "InstanceContent 20055 Column38 = 0 (trial rows carry no link)"],
              mid=[]),
    # held: name corroborated, body ambiguous
    585: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=7672,
              sources=["InstanceContent 63 Column38 = 7672", "BossMod D133MistDragon NameID 7672 / base 9265", "Lodestone section 2 Mist Dragon"],
              held=[(7672, 9265), (7672, 9268)],
              why="two non-helper rank-2 bodies carry 霧龍 (9265 MC 2313 = BossMod record, 9268 MC 2314 seen more); terminal body OPEN"),
    243: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=6221,
              sources=["BossMod T01Susano NameID 6221 / base 6903", "boss_aggro_distances 6221", "Lodestone Susano",
                       "InstanceContent 20046 Column38 = 0"],
              held=[(6221, 6903), (6221, 6904), (6225, 7300)],
              why="two rank-2 須佐之男 bodies (6903 MC 1674 = BossMod record, 6904 MC 2012) plus rank-2 天之叢雲 7300; terminal body OPEN"),
    263: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=6385,
              sources=["BossMod T02Lakshmi NameID 6385 / base 7712", "Lodestone Lakshmi", "InstanceContent 20048 Column38 = 0"],
              held=[(6385, 7712), (6385, 7715)],
              why="two rank-2 吉祥天女 bodies (7712 MC 1675 = BossMod record, 7715 MC 2013); boss_aggro_distances lists 6386 "
                  "夢寐的剎帝利, not 6385; terminal body OPEN"),
    # open: no single final body or name
    611: dict(state="open", verdict="final-body-open", final=None, name=7859,
              sources=["InstanceContent 64 Column38 = 7859 (never observed; same text as 7857)",
                       "BossMod D153JuliaQuoSoranus NameID 7857 / base 9647 and D153SoranusDuo NameID 7861 / base 9648",
                       "Lodestone section 2 lists Annia Quo Soranus and Julia Quo Soranus"],
              held=[(7857, 9647), (7858, 9648), (7861, 9649)],
              why="the last room holds two named bodies (茱莉亞 / 安妮亞) and a joint body 茱莉亞&安妮亞; the sheet link 7859 is never "
                  "observed; BossMod pairs 7861 with base 9648 while AkuTrack sees 9648 only as 7858; which death (or both) clears is OPEN"),
}
OBJ_PREFIX = ("打倒", "突破", "到達", "殲滅", "清除")
# planmap LGB JSON (read-only asset pack index, located once with grep on the "source" field; the builder asserts the
# source equals bg/<TerritoryType Column1 dir>/planmap.lgb). Trials have no LVD_Boss / LVD_FaithLayout layer.
PACK = Path("D:/Download/nj4h96/scenes/lgb/ex2")
PLANMAP = {1142: "020203/70d80a6b_0_00000a924d80.json", 1143: "020202/7b07d78c_0_000013318580.json",
           1144: "020202/ace557d4_0_000016763080.json", 1145: "020201/2bb97eb5_0_0000032ce700.json",
           1146: "020201/88eff81c_0_000005e90b80.json", 1172: "020201/1533f30f_0_0000107cb180.json",
           1173: "020202/458d5a36_0_000030b1f880.json", 1174: "020201/c2d17357_0_0000183ec400.json"}
EXIT_EOBJ = 2000139  # EObjName 退出點


def arena_anchor(tt_row, terr, sample_pos):
    """Native layout evidence for the final arena: nearest 退出點 EObj and the LVD_FaithLayout ENpc group."""
    if terr not in PLANMAP:
        return {"status": "OPEN", "reason": "no planmap LVD_Boss / LVD_FaithLayout layer for this trial territory"}
    rel = PLANMAP[terr]
    doc = json.load(open(PACK / rel, encoding="utf8"))
    want = "bg/" + tt_row["Column1"].rsplit("/", 1)[0] + "/planmap.lgb"
    assert doc["source"] == want, (terr, doc["source"], want)
    exits, faith = [], []
    for g in doc["groups"]:
        for l in g["layers"]:
            for i in l["instances"]:
                if i.get("type") == "EventObject" and i.get("baseId") == EXIT_EOBJ:
                    exits.append((l["name"], i["id"], i["pos"]))
                if l["name"] == "LVD_FaithLayout" and i.get("type") == "EventNPC":
                    faith.append((i["baseId"], i["id"], i["pos"]))
    dist = lambda p: round(sum((a - b) ** 2 for a, b in zip(p, sample_pos)) ** 0.5, 2)
    ex = min(exits, key=lambda e: dist(e[2])) if exits else None
    cen = [round(sum(f[2][k] for f in faith) / len(faith), 2) for k in range(3)] if faith else None
    return {"status": "arena-anchor-only",
            "source": "nj4h96:scenes/lgb/ex2/" + rel, "lgbSource": doc["source"],
            "nearestExitEObj": {"instanceId": ex[1], "eobjBase": EXIT_EOBJ, "layer": ex[0], "position": [round(x, 3) for x in ex[2]],
                                "distanceToBossSample": dist(ex[2])} if ex else None,
            "faithLayoutNpcs": [{"enpcBase": b, "instanceId": i, "position": [round(x, 3) for x in p]} for b, i, p in faith],
            "faithLayoutCentroid": cen, "faithCentroidDistanceToBossSample": dist(cen) if cen else None,
            "tier": "MEASURED layout instances (client LGB via the read-only nj4h96 JSON); 'this is the final arena' INFERRED from "
                    "distance to the AkuTrack boss sample; LVD_FaithLayout = Duty Support actors (INFERRED from the layer name; "
                    "ENpcResident names of these bases are empty). The boss's own spawn point is not in the LGB and stays OPEN"}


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
    tt = read_sheet(TABLES, "TerritoryType", source_columns={0, 1})
    cat = {d["id"]: d for d in json.load(open(repo / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
    db = sqlite3.connect("file:%s?mode=ro" % (repo / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite").as_posix(), uri=True)

    # MSQ set: every data/story/msq/quests file of expansion 2 (162 quests, the x-sb-1..4 set)
    msq = {}
    for p in sorted((repo / "data/story/msq/quests").glob("*.json")):
        q = json.load(open(p, encoding="utf8"))
        if q["expansion"]["id"] == EXPANSION:
            msq[q["id"]] = q
    assert len(msq) == 162, len(msq)
    named = collections.defaultdict(list)
    qbs = []
    for qid, q in sorted(msq.items()):
        for x in q["content"]["instanceContent"]:
            named[x["cfcId"]].append((qid, x["instruction"], x["instanceContentId"]))
        for x in q["content"]["questBattles"]:
            qbs.append((qid, x))
    assert set(named) == set(DUTIES) | set(CROSS), sorted(named)
    for cfc, icr in DUTIES.items():
        assert all(i == icr for _, _, i in named[cfc]), (cfc, named[cfc])

    terrs = {cat[c]["territoryType"] for c in DUTIES}
    aku = collections.defaultdict(collections.Counter)
    sample = {}
    zre = re.compile(rb'"zone_id":(\d+)')
    with gzip.open(repo / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz", "rb") as fh:
        for line in fh:
            m = zre.search(line)
            if not m or int(m[1]) not in terrs:
                continue
            r = json.loads(line)
            if r.get("objecttype") == "BattleNpc":
                k = (int(r["nid"]), int(r["base_id"]))
                aku[r["zone_id"]][k] += 1
                sample.setdefault((r["zone_id"],) + k, {"akuRowId": r["id"], "mapId": r["map_id"],
                                                         "position": [round(r["x"], 2), round(r["y"], 2), round(r["z"], 2)]})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def nm(i):
        return names.rows.get(i, {}).get("Column0")

    def body(nid, bid, terr, kind):
        b = bases.rows[bid]
        return {"bnpcNameId": nid, "displayName": nm(nid), "bnpcBase": bid, "modelChara": b["Column3"], "rank": b["Column10"],
                "akuTrackRows": aku[terr].get((nid, bid), 0), "kind": kind}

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
                                    "todo's seq; same reading as DutyQuestResults.cs, which accepts when progress.Seq is in clearSequence, "
                                    "and as lanes c5-dt-duties / c5-ew-duties)"})
                if i + 1 < len(todos) and 5020000 in {x["id"] for x in todos[i + 1]["targets"]}:
                    n = todos[i + 1]
                    post.append({"quest": q["id"], "todoIndex": n["index"], "completesSeq": n["completesSeq"], "listener": 5020000,
                                 "levelRow": n["levels"][0], "territory": n["levelDetails"][0]["territoryId"], "text": n["text"],
                                 "tier": "MEASURED todo; meaning 'result after leaving the duty' INFERRED"})
        return res, post

    files, open_list = [], []
    for cfc, icr in DUTIES.items():
        c = cat[cfc]
        terr = c["territoryType"]
        row = ic.rows[icr]
        assert row["Column47"] == cfc, (cfc, row["Column47"])
        sp = SPEC[cfc]
        quests = sorted({qid for qid, _, _ in named[cfc]})
        lo, hi = row["Column39"], row["Column40"]
        objtext = [{"id": i, "text": txt.rows[i]["Column0"]} for i in range(lo, hi + 1)
                   if txt.rows.get(i, {}).get("Column0", "").startswith(OBJ_PREFIX)]
        bm = sorted({(json.loads(j)["module_class"], json.loads(j)["metadata_expressions"].get("NameID"), nid, bid)
                     for (j, nid, bid) in db.execute("select record_json,bnpc_name_id,bnpc_base_id from records where dataset='bossmod_all_modules' and territory_id=?", (terr,))})
        lode = sorted({(int(json.loads(j)["boss_section_index"]), json.loads(j)["boss_name_en"])
                       for (j,) in db.execute("select record_json from records where dataset='stats_lodestone_duty_boss_references_global' and territory_id=?", (terr,))})
        keyed = {x[0] for x in ([sp["final"]] if sp["final"] else []) + sp.get("held", []) + sp.get("mid", [])}
        helpers = sorted({(n, b) for (n, b) in aku[terr] if bases.rows.get(b, {}).get("Column3") == HELPER_MC and n in keyed})
        clear, post = [], []
        for q in quests:
            r_, p_ = steps(msq[q], terr)
            clear += r_
            post += p_
        assert clear, cfc
        qinfo = []
        for q in quests:
            qq = msq[q]
            qinfo.append({"id": q, "tcName": qq["name"],
                          "instruction": next(x["instruction"] for x in qq["content"]["instanceContent"] if x["cfcId"] == cfc),
                          "previousQuests": [{"id": p["id"], "tcName": p["name"]} for p in qq["requirements"]["previousQuests"]],
                          "classJobLevel": qq["requirements"]["classJobLevel"],
                          "tier": "MEASURED (Quest sheet via data/story projection); 'the duty is entered through this quest' INFERRED"})
        fin = sp["final"]
        fb = body(*fin, terr, "finalBody") if fin else None
        if fb:
            fb["observedSample"] = dict(sample[(terr,) + tuple(fin)], tier="community observation (AkuTrack, Global-collected, "
                                        "_TW_7_3_verified false): one sample position of this body in the arena, not a spawn point")
        boss = {"bnpcNameId": fin[0] if fin else sp["name"],
                "displayName": nm(fin[0] if fin else sp["name"]),
                "nameVerdict": sp["verdict"], "nameSources": sp["sources"],
                "icLinkColumn38": {"value": row["Column38"], "text": nm(row["Column38"]) if row["Column38"] else None},
                "finalBody": fb,
                "heldBodies": [body(n, b, terr, "held") for n, b in sp.get("held", [])],
                "heldReason": sp.get("why"),
                "helperBodiesWithBossNames": [body(n, b, terr, "helper-never-credits") for n, b in helpers],
                "otherRank2Bodies": [dict(body(n, b, terr, "other"), note=why) for n, b, why in sp.get("otherRank2", [])],
                "alsoNameRows": [{"bnpcNameId": n, "displayName": nm(n), "note": why} for n, why in sp.get("alsoNames", [])],
                "midBosses": [body(n, b, terr, "midBoss") for n, b in sp.get("mid", [])],
                "deathCreditRule": {"requireNameId": fin[0] if fin else None,
                                    "requireBaseId": fin[1] if fin else None,
                                    "never": "helper bases (ModelChara 480), mid bosses, other bodies, name-only matches"},
                "placement": {"status": "OPEN", "reason": "no native encounter/LGB BattleNpc anchor for the boss in this territory "
                              "(the planmap LGB has no BattleNpc instance type; no data/original-client/spawns/encounters file); "
                              "AkuTrack gives a sample arena position only"},
                "arenaAnchor": arena_anchor(tt.rows[terr], terr,
                                            sample[(terr,) + tuple(fin if fin else sp["held"][0])]["position"]),
                "bossmodReference": [{"moduleClass": m, "nameID": n, "recordNameId": rn, "recordBase": rb} for m, n, rn, rb in bm],
                "lodestoneBosses": [{"section": s, "en": e} for s, e in lode],
                "tiers": "BNpcName text, BNpcBase ModelChara/rank MEASURED (TC sheet); BossMod/Lodestone reference tier; AkuTrack community "
                         "observation (Global-collected, _TW_7_3_verified false); 'final boss' INFERRED until a live death record"}
        doc = {
            "schemaVersion": 1, "lane": LANE, "tool": "e27-c5-sb-duties/2026-12-12",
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
                     "tier": "MEASURED sheet values, column meanings INFERRED (pinned schema, same reading as duty2x-a / c5-hw-duties)",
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
                          "bnpcNameId": boss["bnpcNameId"], "bnpcBase": fin[1], "quests": quests,
                          "party": doc["party"]["total"], "levelSync": c["levelSync"], "itemLevelSync": c["itemLevelSync"],
                          "clearSequence": [(s["quest"], s["completesSeq"]) for s in clear]})
        else:
            open_list.append({"cfc": cfc, "tcName": c["name"], "territoryType": terr, "state": sp["state"],
                              "nameCandidate": {"bnpcNameId": sp["name"], "displayName": nm(sp["name"])},
                              "bodyCandidates": boss["heldBodies"], "reason": sp["why"],
                              "party": doc["party"]["total"], "levelSync": c["levelSync"], "itemLevelSync": c["itemLevelSync"],
                              "quests": quests, "clearSequence": [(s["quest"], s["completesSeq"]) for s in clear],
                              "missing": "one live death record (Name/Base/spawn id) at the clear"})
    # MSQ solo quest battles: listed, not authored (different capability: scripted solo battle, not a party duty)
    qbref = {}
    for d in cat.values():
        for r in d.get("questBattleReferences") or []:
            qbref[(r["quest"], r["arg"])] = d
    solo_list = []
    for qid, x in qbs:
        d = qbref.get((qid, x["questBattleId"]))
        solo_list.append({"quest": qid, "questName": msq[qid]["name"], "instruction": x["instruction"], "arg": x["questBattleId"],
                          "cfc": d["id"] if d else None, "cfcName": d["name"] if d else None,
                          "territoryType": d["territoryType"] if d else None, "party": d["members"]["totalPlayers"] if d else None,
                          "missing": "capability: scripted solo quest battle with story allies (quest-battle path, not party duty); "
                                     "win/lose signal; enemy roster -- owned by the quest-battle lanes, not authored here"})
    cross = []
    for cfc, why in CROSS.items():
        terr = cat[cfc]["territoryType"]
        for qid, ins, icr in named[cfc]:
            st, _ = steps(msq[qid], terr)
            cross.append({"cfc": cfc, "tcName": cat[cfc]["name"], "territoryType": terr, "quest": qid, "questName": msq[qid]["name"],
                          "instruction": ins, "instanceContent": icr,
                          "clearSequence": [(s["quest"], s["completesSeq"]) for s in st], "note": why})
    reg = {"schemaVersion": 1, "lane": LANE, "enabled": False, "registered": False,
           "switch": "none: data only; DutyCatalog reads duties/index.json and the files it names; nothing enumerates duties/e27-sb",
           "chosenVersion": "this folder (e27 duty-lane format, same as c5-hw-duties / duty-1 / duty2x-a). Codex proposal "
                            "work/codex/sb-base/duties (proposals/sb-duties + contracts with bosses:[]) is NOT to be applied in parallel: "
                            "its clear steps were re-derived here from data/story and its boss names re-read from the sheets; its "
                            "layout/coffer/entrance candidates stay clue data",
           "msqSet": {"quests": len(msq), "dutiesNamed": sorted(named), "rule": "data/story/msq/quests files with expansion.id 2; "
                      "duties = content.instanceContent of those quests (INSTANCEDUNGEON# params)"},
           "duties": files, "heldOrOpen": open_list, "soloBattlesOpen": solo_list, "crossExpansionCredit": cross}
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print("files", len(files), "held/open", len(open_list), "solo", len(solo_list), "cross", len(cross))


if __name__ == "__main__":
    main()
