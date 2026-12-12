"""Build data/original-client/duties/e27-dt/cfc-<n>.json + register.json (Dawntrail 黃金遺產 MSQ duties and trials).

Lane c5-dt-duties (E27). Same format and rules as lanes c5-hw-duties / c5-sb-duties (one rule set across expansions).
Read-only on every source; writes only to --out.
Sources (all local):
  TC sheets  D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd : InstanceContent, InstanceContentTextData,
             BNpcName, BNpcBase (Column3 = ModelChara, Column10 = rank, same reading as duty-1 / duty2x-a / c5-hw-duties),
             ENpcResident (Column0, to re-read the Duty Support member names)
  data/original-client/catalogue/duties.json  (CFC facts: party, level, item level, dawn rows, quest-battle refs)
  data/story/msq/quests/<id>.json             (MSQ projection: INSTANCEDUNGEON#/QUESTBATTLE# params, todos with
                                               5010000 / 5020000 content-result rows, previous quests)
  work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite (bossmod_all_modules,
             stats_lodestone_duty_boss_references_global, boss_aggro_distances) -- reference tier
  work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz
             (community observation tier: (BNpcName, BNpcBase) pairs seen in the territory, with a sample position;
              never a spawn placement)
DT differences from the HW/SB template (all MEASURED this session):
  * InstanceContent Column38 is 0 on all 14 DT rows (dungeons too), so no row carries a sheet boss link.
  * The InstanceContentTextData range also holds battle talk (827: 38745/38753 start with 清除/殲滅); only the first
    contiguous run of objective rows is kept.  For 1027/1028 that run does not start at Column39.
  * Mid-boss (name, base) pairs come from BossMod; AkuTrack counts of the same pair are recorded per body.
  * Names are kept verbatim (14093 has a trailing space; objective 38805 writes 蟒蛇將詹德 without the space of BNpcName 12752).
Run: python -I -B -X utf8 build_e27_dt.py --repo D:/Download/remake --out <scratch dir>
"""
import argparse, collections, gzip, json, re, sqlite3, sys
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
LANE = "c5-dt-duties"
HELPER_MC = 480
EXPANSION = 5
MSQ_COUNT = 125

# cfc -> instanceContent row. The MSQ quests naming each duty are derived from data/story/msq/quests and asserted.
DUTIES = {826: 94, 824: 92, 832: 20093, 829: 96, 831: 97, 825: 93, 995: 20096, 827: 95, 984: 20095,
          1008: 100, 1027: 101, 1030: 20100, 1028: 102, 1061: 20104}
CROSS = {}   # no DT MSQ quest names a duty of another expansion (asserted)
BM_SOURCE = "BossMod %s NameID %d / base %d"

# Hand decision per duty; every id/name/base is re-read from the sheets by the builder and the checker.
# final=(nameId, baseId) is bound only when >=2 independent local sources name it AND exactly one non-helper rank-2 base
# with that name is observed in the territory AND every other same-name non-helper body wears a ModelChara that is also worn
# by an unrelated BNpcName (shared part/placeholder model: 2751, 526).  Measured: 984's 16833/16834/16836 (MC 4157/4156/4145)
# are worn only by 永恆女王, so 984 is held; 1061's 18757 (MC 526, also on blank-name 108) and 832's 16761/16762 (MC 2751)
# do not block.  826's 16825 shares MC 3952 with the final body itself (2 rows) and is listed as never-credit.
# (Same rule as c5-hw-duties / c5-sb-duties plus the model clause, which is stricter than SB 247.)
PART = "ModelChara 2751 is shared by unrelated part names (右翼, 左翼, 腿部, 牢固的魔法障壁) in other territories: a part/placeholder body"
SPEC = {
    826: dict(state="registered-inert", verdict="corroborated", final=(12711, 16741),
              sources=["objective text 38405 打倒亞巴頓 (last objective row)", BM_SOURCE % ("D013Apollyon", 12711, 16741),
                       "Lodestone section 2 Apollyon", "AkuTrack (12711, 16741) MC 3952 rank 2"],
              otherRank2=[(12711, 16825, "same name and ModelChara 3952 at rank 0, 2 rows: a second body of the final fight (role OPEN); never credits")],
              mid=[(12723, 16784), (12716, 16789)]),
    824: dict(state="registered-inert", verdict="corroborated", final=(12705, 16735),
              sources=["objective text 38105 打倒固伏魯 (last objective row)", BM_SOURCE % ("D023Gurfurlur", 12705, 16735),
                       "Lodestone section 2 Gurfurlur", "AkuTrack (12705, 16735) MC 4084 rank 2"],
              mid=[(12699, 16729), (12703, 16733)]),
    829: dict(state="registered-inert", verdict="corroborated", final=(12728, 16839),
              sources=["objective text 38605 打倒錘顱巨兵 (last objective row)", BM_SOURCE % ("D033Maulskull", 12728, 16839),
                       "Lodestone section 2 Maulskull", "AkuTrack (12728, 16839) MC 4085 rank 2"],
              mid=[(12755, 16851), (12888, 16772)]),
    825: dict(state="registered-inert", verdict="corroborated", final=(12695, 16765),
              sources=["objective text 38206 打倒實驗體安波羅修 (last objective row)", BM_SOURCE % ("D053Ambrose", 12695, 16765),
                       "Lodestone section 2 Ambrose The Undeparted", "AkuTrack (12695, 16765) MC 4095 rank 2"],
              mid=[(12741, 16773), (12693, 16752)],
              bmNote="BossMod also lists Un1Ultima (2137 / 14427) and D050OrigenicsAerostat (12895 / 16866) for territory 1208; "
                     "neither is in the objective rows nor observed here; excluded from boss candidates"),
    827: dict(state="registered-inert", verdict="corroborated", final=(12729, 16846),
              sources=["objective text 38705 打倒清除者 (last objective row)", BM_SOURCE % ("D063Eliminator", 12729, 16846),
                       "Lodestone section 2 Eliminator", "AkuTrack (12729, 16846) MC 4006 rank 2"],
              mid=[(12844, 16755), (12864, 16746)]),
    1008: dict(state="registered-inert", verdict="corroborated", final=(13610, 17996),
               sources=["objective text 40905 打倒魯尼皮亞提 (last objective row)", BM_SOURCE % ("D093Lunipyati", 13610, 17996),
                        "Lodestone section 2 Lunipyati", "AkuTrack (13610, 17996) MC 4312 rank 2"],
               mid=[(13623, 17985), (13634, 17994)]),
    1027: dict(state="registered-inert", verdict="corroborated", final=(13749, 18318),
               sources=["objective text 42119 打倒靈變柱 (last objective row)", BM_SOURCE % ("D103ValiaPira", 13749, 18318),
                        "Lodestone section 2 Valia Pira", "AkuTrack (13749, 18318) MC 4423 rank 2"],
               mid=[(13753, 18321), (13757, 18349)]),
    1028: dict(state="registered-inert", verdict="corroborated", final=(13974, 18622),
               sources=["objective text 42608 打倒某些人的記憶 (last objective row)", BM_SOURCE % ("D113ImmortalRemains", 13974, 18622),
                        "Lodestone section 2 Immortal Remains", "AkuTrack (13974, 18622) MC 4526 rank 2"],
               mid=[(13970, 18575), (14047, 18576), (14049, 18577)]),
    832: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(12854, 16661),
              sources=["quest 70430 todo text 打倒艷翼蛇鳥 (5010000 step)", BM_SOURCE % ("T01Valigarmanda", 12854, 16661),
                       "Lodestone Valigarmanda", "AkuTrack (12854, 16661) MC 3999 rank 2: the only rank-2 body in the territory",
                       "InstanceContent 20093 Column38 = 0"],
              otherRank2=[(12854, 16761, "same name, rank 0; " + PART + "; never credits"),
                          (12854, 16762, "same name, rank 0; " + PART + "; never credits")],
              mid=[]),
    1030: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(13861, 18371),
               sources=["quest 70840 todo text 討伐澤蓮尼亞 (5010000 step in territory 1270)", BM_SOURCE % ("T04Zelenia", 13861, 18371),
                        "Lodestone Zelenia", "AkuTrack (13861, 18371) MC 4411 rank 2: the only non-helper body with this name",
                        "InstanceContent 20100 Column38 = 0"],
               mid=[]),
    1061: dict(state="registered-inert", verdict="corroborated-without-sheet-link", final=(14093, 18544),
               sources=["quest 70907 todo text 討伐永恆黑暗 (5010000 step in territory 1295; no trailing space, BNpcName 14093 has one)", BM_SOURCE % ("T05Necron", 14093, 18544),
                        "boss_aggro_distances 14093", "Lodestone Necron",
                        "AkuTrack (14093, 18544) MC 4497 rank 2: the only rank-2 body in the territory", "InstanceContent 20104 Column38 = 0"],
               otherRank2=[(14093, 18757, "same name, rank 0, ModelChara 526, 15 rows; MC 526 is also worn by blank-name BNpcName 108 bodies "
                                          "in territories 1153/1154/1176 (shared model); role OPEN; never credits"),
                           (14093, 18865, "same name, rank 0; " + PART + "; never credits")],
               mid=[]),
    # held: name corroborated, body ambiguous
    831: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=12752,
              sources=["objective text 38805 打倒蟒蛇將詹德 (no space; BNpcName 12752 reads 蟒蛇將 詹德)",
                       BM_SOURCE % ("D043ZanderSnakeskinner", 12752, 16670), "Lodestone section 2 Zander The Snakeskinner"],
              held=[(12752, 16670), (12752, 16826)],
              why="two non-helper rank-2 bodies carry 蟒蛇將 詹德 (16670 MC 3506 = BossMod record, 6 rows; 16826 MC 4219, 18 rows); "
                  "terminal body OPEN"),
    995: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=12882,
              sources=["quest 70481 todo text 討伐佐拉加", "BossMod T02ZoraalJa NameID 12881 / base 17065 and T02ZoraalJaP2 NameID 12882 / base 17076",
                       "Lodestone Zoraal Ja", "InstanceContent 20096 Column38 = 0"],
              held=[(12881, 17065), (12882, 17076)],
              alsoNames=[(12739, "same text 佐拉加; seen in territory 1193 (xrev-黃金-a B4), not in 1200; never credits")],
              why="two BNpcName rows read 佐拉加 (12881 and 12882), each with one rank-2 body (17065 MC 3605, 8 rows; 17076 MC 4029, 6 rows); "
                  "the BossMod 'P2' module name hints 12882 / 17076 ends the fight, which is reference tier only; terminal body OPEN"),
    984: dict(state="held", verdict="name-corroborated-body-ambiguous", final=None, name=13029,
              sources=["quest 70495 todo text 討伐永恆女王", BM_SOURCE % ("T03QueenEternal", 13029, 16832), "Lodestone Queen Eternal",
                       "InstanceContent 20095 Column38 = 0"],
              held=[(13029, 16832), (13029, 16833), (13029, 16834), (13029, 16836)],
              otherRank2=[(13029, 17527, "same name, rank 0; " + PART + "; never credits")],
              alsoNames=[(13611, "same text 永恆女王; seen in territory 1243, not in 1202; never credits")],
              why="one rank-2 body 16832 (MC 4036, 4 rows = BossMod record) but three same-name rank-0 bodies with their own models "
                  "(16833 MC 4157, 39 rows; 16834 MC 4156, 14 rows; 16836 MC 4145, 41 rows) are seen far more often; which body dies "
                  "last is OPEN (held: stricter than SB 247)"),
}
OBJ_PREFIX = ("打倒", "突破", "到達", "殲滅", "清除", "攻略")


# planmap LGB JSON (read-only asset pack index; the 14 files Codex cites, re-checked: the builder asserts each "source" equals
# bg/<TerritoryType Column1 dir>/planmap.lgb). The pack's LGB export carries no BattleNPC instance type at all (types seen in
# 3000 pack LGB files: BG, Light, SharedGroup, EventNPC, MapRange, EventObject, EventRange, ...), so the absence of boss
# placements here is not evidence of anything; placement stays OPEN.
LGB_TYPES = {"EventNPC", "EventObject", "EventRange", "MapRange", "SharedGroup", "PopRange", "ClientPath", "Treasure",
             "CollisionBox", "LineVFX"}
PACK = Path("D:/Download/nj4h96/scenes/lgb/ex5")
PLANMAP = {1242: "020501/64bef42d_0_0000709a5f00.json", 1266: "020501/b35c7475_0_000095d4dc00.json",
           1292: "020501/f0c3e2bb_0_00009604b800.json", 1270: "020501/4b65cc7b_1_00005ef2fd80.json",
           1295: "020501/9c874c23_0_000095edc580.json", 1193: "020502/44d8eac1_0_000020e73700.json",
           1208: "020501/8dd6f9cf_0_00000db2d300.json", 1167: "020502/e78e6c68_0_0000162d0600.json",
           1199: "020501/5a347997_0_00001673ef00.json", 1194: "020502/933a6a99_0_0000320f5480.json",
           1198: "020501/2e807f66_0_000007910780.json", 1195: "020502/bce152cf_1_000019f55280.json",
           1202: "020501/d6b9c768_1_000027b7f780.json", 1200: "020501/75ef41c1_1_00001e9d8880.json"}
EXIT_EOBJ = 2000139  # EObjName 退出點
ANCHOR_MAX = 30.0


def arena_anchor(tt_row, terr, sample_pos, enpc_name):
    """Native layout evidence for the final arena: nearest 退出點 EObj, nearest Treasure and the LVD_FaithLayout ENpc group
    (same reading as c5-sb-duties). status arena-anchor-only only when the exit lies within ANCHOR_MAX of the boss sample."""
    rel = PLANMAP[terr]
    doc = json.load(open(PACK / rel, encoding="utf8"))
    want = "bg/" + tt_row["Column1"].rsplit("/", 1)[0] + "/planmap.lgb"
    assert doc["source"] == want, (terr, doc["source"], want)
    exits, faith, chests, bosslayer, types = [], [], [], [], set()
    for g in doc["groups"]:
        for l in g["layers"]:
            for i in l["instances"]:
                if i.get("type") == "EventObject" and i.get("baseId") == EXIT_EOBJ:
                    exits.append((l["name"], i["id"], i["pos"]))
                if l["name"] == "LVD_FaithLayout" and i.get("type") == "EventNPC":
                    faith.append((i["baseId"], i["id"], i["pos"]))
                if i.get("type") == "Treasure":
                    chests.append((l["name"], i["id"], i["pos"]))
                types.add(i.get("type"))
                if "bnpc" in l["name"].lower():
                    bosslayer.append((l["name"], i.get("type"), i.get("baseId"), i["id"], i["pos"]))
    assert types <= LGB_TYPES, (terr, types - LGB_TYPES)
    dist = lambda p: round(sum((a - b) ** 2 for a, b in zip(p, sample_pos)) ** 0.5, 2)
    ex = min(exits, key=lambda e: dist(e[2])) if exits else None
    ch = min(chests, key=lambda e: dist(e[2])) if chests else None
    cen = [round(sum(f[2][k] for f in faith) / len(faith), 2) for k in range(3)] if faith else None
    near = bool(ex) and dist(ex[2]) < ANCHOR_MAX
    return {"status": "arena-anchor-only" if near else "OPEN",
            "reason": None if near else "no 退出點 EObj within %.0f of the boss sample" % ANCHOR_MAX,
            "source": "nj4h96:scenes/lgb/ex5/" + rel, "lgbSource": doc["source"], "instanceTypes": sorted(types),
            "bnpcLayerObjects": [{"layer": ln, "type": ty, "baseId": b, "enpcName": enpc_name(b) if ty == "EventNPC" else None,
                                  "instanceId": i, "position": [round(x, 3) for x in p], "distanceToBossSample": dist(p)}
                                 for ln, ty, b, i, p in bosslayer],
            "bnpcLayerNote": "objects found in layers whose name contains 'Bnpc' (MEASURED); unnamed ENpc actors, role INFERRED as "
                             "boss-fight event actors; they are not BattleNpc spawns",
            "nearestExitEObj": {"instanceId": ex[1], "eobjBase": EXIT_EOBJ, "layer": ex[0], "position": [round(x, 3) for x in ex[2]],
                                "distanceToBossSample": dist(ex[2])} if ex else None,
            "nearestTreasure": {"instanceId": ch[1], "layer": ch[0], "position": [round(x, 3) for x in ch[2]],
                                "distanceToBossSample": dist(ch[2]), "treasureInstancesInLgb": len(chests),
                                "note": "Treasure instance nearest the boss sample: chest candidate after the final boss (INFERRED); loot OPEN"} if ch else None,
            "faithLayoutNpcs": [{"enpcBase": b, "instanceId": i, "position": [round(x, 3) for x in p]} for b, i, p in faith],
            "faithLayoutCentroid": cen, "faithCentroidDistanceToBossSample": dist(cen) if cen else None,
            "tier": "MEASURED layout instances (client LGB via the read-only nj4h96 JSON); 'this is the final arena' INFERRED from "
                    "distance to the AkuTrack boss sample; LVD_FaithLayout = Duty Support actors (INFERRED from the layer name). "
                    "The boss's own spawn point is not in the LGB and stays OPEN"}


def objective_run(txt, lo, hi):
    """First contiguous run of objective rows inside lo..hi (battle talk after the run is excluded)."""
    run = []
    for i in range(lo, hi + 1):
        t = txt.rows.get(i, {}).get("Column0", "")
        if t.startswith(OBJ_PREFIX):
            run.append({"id": i, "text": t})
        elif run:
            break
    return run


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
    enpc = read_sheet(TABLES, "ENpcResident", source_columns={0})
    tt = read_sheet(TABLES, "TerritoryType", source_columns={0, 1})
    cat = {d["id"]: d for d in json.load(open(repo / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
    db = sqlite3.connect("file:%s?mode=ro" % (repo / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite").as_posix(), uri=True)

    msq = {}
    for p in sorted((repo / "data/story/msq/quests").glob("*.json")):
        q = json.load(open(p, encoding="utf8"))
        if q["expansion"]["id"] == EXPANSION:
            msq[q["id"]] = q
    assert len(msq) == MSQ_COUNT, len(msq)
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
                                    "todo's seq; same reading as DutyQuestResults.cs, which accepts when progress.Seq is in clearSequence)"})
                if i + 1 < len(todos) and 5020000 in {x["id"] for x in todos[i + 1]["targets"]}:
                    n = todos[i + 1]
                    post.append({"quest": q["id"], "todoIndex": n["index"], "completesSeq": n["completesSeq"], "listener": 5020000,
                                 "levelRow": n["levels"][0], "territory": n["levelDetails"][0]["territoryId"], "text": n["text"],
                                 "tier": "MEASURED todo; meaning 'result after leaving the duty' INFERRED"})
        return res, post

    def dawn(c):
        rows = []
        for d in c.get("dawn", []):
            mem = []
            for m in d["memberNpcRows"]:
                sheet = enpc.rows.get(m["enpcResidentId"], {}).get("Column0")
                assert sheet == m["name"], (c["id"], m)
                mem.append({"enpcResidentId": m["enpcResidentId"], "name": m["name"], "jobLabelTC": m["jobLabelTC"]})
            rows.append({"dawnContentRow": d["dawnContentRow"], "memberCount": d["memberCount"], "members": mem})
        return rows

    files, open_list = [], []
    for cfc, icr in DUTIES.items():
        c = cat[cfc]
        terr = c["territoryType"]
        row = ic.rows[icr]
        assert row["Column47"] == cfc, (cfc, row["Column47"])
        assert row["Column38"] == 0, (cfc, row["Column38"])
        sp = SPEC[cfc]
        quests = sorted({qid for qid, _, _ in named[cfc]})
        objtext = objective_run(txt, row["Column39"], row["Column40"])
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
        mids = [dict(body(n, b, terr, "midBoss"), tier="(name, base) pair from BossMod (reference tier); akuTrackRows = AkuTrack rows of "
                     "the same pair in this territory (community observation)") for n, b in sp.get("mid", [])]
        boss = {"bnpcNameId": fin[0] if fin else sp["name"],
                "displayName": nm(fin[0] if fin else sp["name"]),
                "nameVerdict": sp["verdict"], "nameSources": sp["sources"],
                "icLinkColumn38": {"value": row["Column38"], "text": None, "note": "0 on every DT InstanceContent row read (dungeons too)"},
                "finalObjectiveText": objtext[-1] if objtext else None,
                "finalBody": fb,
                "heldBodies": [body(n, b, terr, "held") for n, b in sp.get("held", [])],
                "heldReason": sp.get("why"),
                "helperBodiesWithBossNames": [body(n, b, terr, "helper-never-credits") for n, b in helpers],
                "otherRank2Bodies": [dict(body(n, b, terr, "other"), note=why) for n, b, why in sp.get("otherRank2", [])],
                "otherBodiesNote": "key kept from the HW/SB format; holds every non-crediting same-name body, whatever its rank",
                "alsoNameRows": [{"bnpcNameId": n, "displayName": nm(n), "note": why} for n, why in sp.get("alsoNames", [])],
                "midBosses": mids,
                "deathCreditRule": {"requireNameId": fin[0] if fin else None,
                                    "requireBaseId": fin[1] if fin else None,
                                    "never": "helper bases (ModelChara 480, e.g. shared base 9020), mid bosses, other bodies, name-only matches"},
                "placement": {"status": "OPEN", "reason": "no native BattleNpc anchor for the boss: the duty planmap LGB in the asset pack "
                              "(arenaAnchor.source) has no BattleNPC-type instance (the pack export carries none anywhere; its Bnpc layers "
                              "hold at most unnamed EventNPC actors, see arenaAnchor.bnpcLayerObjects); data/original-client/spawns/encounters "
                              "has no file for this territory; the type-51 Level rows are result markers, not spawns; AkuTrack gives a "
                              "sample arena position only"},
                "arenaAnchor": arena_anchor(tt.rows[terr], terr, sample[(terr,) + tuple(fin if fin else sp["held"][0])]["position"],
                                            lambda b: enpc.rows.get(b, {}).get("Column0")),
                "bossmodReference": [{"moduleClass": m, "nameID": n, "recordNameId": rn, "recordBase": rb} for m, n, rn, rb in bm],
                "bossmodNote": sp.get("bmNote"),
                "lodestoneBosses": [{"section": s, "en": e} for s, e in lode],
                "tiers": "BNpcName text, BNpcBase ModelChara/rank MEASURED (TC sheet); BossMod/Lodestone reference tier; AkuTrack community "
                         "observation (Global-collected, _TW_7_3_verified false); 'final boss' INFERRED until a live death record"}
        dr = dawn(c)
        doc = {
            "schemaVersion": 1, "lane": LANE, "tool": "e27-c5-dt-duties/2026-12-12",
            "status": "DEFAULT-OFF candidate data; engineering only; nothing verified in the client; names verbatim from the installed TC sheets",
            "cfc": cfc, "tcName": c["name"], "territoryType": terr, "territoryName": c["territoryName"], "placeName": c["placeName"],
            "instanceContent": icr, "dutyClass": c["dutyClass"], "contentTypeNameTC": c["contentTypeNameTC"], "expansion": c["expansionName"],
            "party": {"total": c["members"]["totalPlayers"], "parties": c["members"]["parties"], "rolesPerParty": c["members"]["rolesPerParty"],
                      "tier": "MEASURED (ContentMemberType via catalogue/duties.json); role order INFERRED",
                      "companions": "one player + recruited AI companions fill every other slot (project rule); recruited on entry, released after the duty",
                      "dutySupport": dr,
                      "dutySupportNote": ("DawnContent row with member NPC rows (names re-read from ENpcResident Column0, all equal); that this is "
                                          "the Duty Support roster is INFERRED; when memberCount exceeds the free slots the selection rule is OPEN")
                                         if dr else "no DawnContent row: companion roster for this trial is OPEN (owner decision: generic recruited AI by role)"},
            "levelRequired": c["classJobLevelRequired"], "levelSync": c["levelSync"],
            "itemLevelRequired": c["itemLevelRequired"], "itemLevelSync": c["itemLevelSync"],
            "levelSyncTier": "MEASURED (ContentFinderCondition via catalogue/duties.json); itemLevelSync 0 = no item-level sync column value",
            "allowUndersized": c["allowUndersized"], "timeLimitMin": row["Column44"],
            "entry": {"msqQuests": qinfo, "cfcUnlockQuest": c["unlockQuest"], "questsUnlockingViaReward": c["questsUnlockingViaReward"],
                      "note": ("CFC.UnlockQuest empty and no quest reward unlocks it (catalogue); Duty Finder unlock rule OPEN"
                               if not c["unlockQuest"] and not c["questsUnlockingViaReward"] else "unlock fields present; behaviour OPEN")},
            "registration": {"state": sp["state"], "enabled": False, "registered": False,
                             "note": "inert until an integrator adds it to duties/index.json; held/open = no single final body"},
            "objectiveText": {"rows": objtext, "tier": "MEASURED: first contiguous run of rows inside InstanceContent Column39..Column40 "
                              "starting with 打倒/突破/到達/殲滅/清除/攻略; battle talk after the run excluded; objective meaning INFERRED"},
            "boss": boss,
            "completion": {"enabled": False, "mode": "duty-clear-result", "finalDeathBinding": None,
                           "clearSequence": clear, "postResult": post,
                           "requires": [{"kind": "final-boss-death", "status": "OPEN",
                                         "reason": "no local source links the boss death to the duty clear; needs one live death record"}]},
            "flow": {"bgm": row["Column45"], "winBgm": row["Column46"], "cutsceneRow": row["Column34"], "lgbEventRange": row["Column35"],
                     "clearExp": {"FinalBossExp": row["Column2"], "InstanceClearExp": row["Column9"], "InstanceClearGil": row["Column10"]},
                     "tier": "MEASURED sheet values, column meanings INFERRED (pinned positional reading as duty2x-a / c5-hw-duties; "
                             "xrev-黃金-a C1: the 56-field story schema does not match the 72-column sheet)",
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
                              "bodyCandidates": boss["heldBodies"], "otherBodies": boss["otherRank2Bodies"],
                              "alsoNameRows": boss["alsoNameRows"], "arenaAnchor": boss["arenaAnchor"], "reason": sp["why"],
                              "party": doc["party"]["total"], "levelSync": c["levelSync"], "itemLevelSync": c["itemLevelSync"],
                              "dutySupport": [{"dawnContentRow": d["dawnContentRow"], "memberCount": d["memberCount"]} for d in dr],
                              "quests": quests, "clearSequence": [(s["quest"], s["completesSeq"]) for s in clear],
                              "missing": "one live death record (Name/Base/spawn id) at the clear"})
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
                          "levelSync": d["levelSync"] if d else None,
                          "resolvedVia": "catalogue questBattleReferences: ContentFinderCondition(ContentType 7).Content = param arg",
                          "missing": "capability: scripted solo quest battle with story allies (quest-battle path, not party duty); "
                                     "win/lose signal; enemy roster -- owned by the quest-battle lanes, not authored here"})
    reg = {"schemaVersion": 1, "lane": LANE, "enabled": False, "registered": False,
           "switch": "none: data only; DutyCatalog reads duties/index.json and the files it names; nothing enumerates duties/e27-dt",
           "chosenVersion": "this folder (e27 duty-lane format, same as c5-hw-duties / c5-sb-duties / duty-1 / duty2x-a). Codex proposal "
                            "work/codex/dt-base/duty-results (proposals/dt-duties + result contracts with bosses:[]) is NOT to be applied in "
                            "parallel: its 14 clear stages were re-derived here from data/story and agree; its layout/coffer/entrance candidates "
                            "stay clue data",
           "msqSet": {"quests": len(msq), "dutiesNamed": sorted(named), "rule": "data/story/msq/quests files with expansion.id 5; "
                      "duties = content.instanceContent of those quests (INSTANCEDUNGEON# params)"},
           "duties": files, "heldOrOpen": open_list, "soloBattlesOpen": solo_list, "crossExpansionCredit": []}
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print("files", len(files), "held/open", len(open_list), "solo", len(solo_list))


if __name__ == "__main__":
    main()
