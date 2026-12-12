"""Lane gap-data-6 builder (patch lane; writes ONLY under work/e27/lanes/gap-data-6/).

Run from anywhere:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_gap_data_6.py
Reads (read-only): work/codex/arr-base/quest-status.json, data/original-client/quests/definitions-e25d.json,
data/story/scenes/<id>.json, the TC named_tables exd sheets (via tools/job_audit/local_excel.py),
AkuTrack observations (work/world-evidence-pack/v5-objects), Sapphire 3.3 scripts (work/world-evidence-pack/v2, reference tier).
Writes: stage/data/original-client/quests/e27-gap-data-6/{<id>.json, register.json, check_gap_data_6.py} and gap-data-6.patch.
Nothing here was run in the client or server.
"""
import copy, hashlib, json, re, sys
from pathlib import Path

LANE = Path(__file__).resolve().parent
ROOT = LANE.parents[3]
OUTREL = "data/original-client/quests/e27-gap-data-6"
STAGE = LANE / "stage75" / OUTREL   # stage/ holds the superseded 85-entry build (kept: this lane deletes nothing)
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SAP = "work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest/"
AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
AKU_ALL = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz"

# ---------------------------------------------------------------- slice selection (reproducible)
# Same predicate as sibling lanes gap-data-1/2/3/5 (75 entries). gap-data-4 adds "spawn membership" (85 entries): flagged in STATUS.
GROUP_RE = r"no scene mapping|no BNpcName|spawn group|not placed|placement"
COVERED_BY = {  # quest -> lane (msq-*/class-*/job-* only, per task) whose patch already adds a per-quest definition ('+++ b/.../<id>.json')
    66613: ["job-BLM (e27-job-BLM/66613.json)"],
}
ALSO_IN = {  # other (non-skip) lanes whose patches also add a file for the quest; integrator must pick one
    65798: ["gap-cap-4"], 65993: ["gap-cap-4"], 66060: ["gap-unlock-1"], 69398: ["gap-cap-4", "gap-data-4"],
}


def sha(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest()


def load(p):
    return json.load(open(ROOT / p, encoding="utf8"))


status = load("work/codex/arr-base/quest-status.json")
group = sorted([e for e in status if e["status"] != "等實機" and re.search(GROUP_RE, e["reason"], re.I)], key=lambda e: e["id"])
slice6 = [e for i, e in enumerate(group) if i % 6 == 5]
defs = {q["questId"]: q for q in load("data/original-client/quests/definitions-e25d.json")["quests"]}
enpc = read_sheet(EXD, "ENpcResident", source_columns={0})
_lv = read_sheet(EXD, "Level").rows
LEVELROW = {}
for _i, _r in _lv.items():
    if _r.get("Column5") in (1006692, 1000972, 1006530):
        assert _r["Column5"] not in LEVELROW, "receiver Level row not unique"
        LEVELROW[_r["Column5"]] = _i
LEVEL = {k: _lv[v] for k, v in LEVELROW.items()}
bnn = read_sheet(EXD, "BNpcName", source_columns={0})


def story(q):
    return load(f"data/story/scenes/{q}.json")


def scene_info(q, sc):
    d = story(q)
    s = next(x for x in d["scenes"] if x["scene"] == sc)
    keys = [a["define"] for st in s["steps"] for a in (st.get("args") or []) if isinstance(a, dict) and str(a.get("define", "")).startswith("TEXT_")]
    meth = {st["method"] for st in s["steps"]}
    qb = None
    if "YesNoQuestBattle" in meth:
        qb = d["defines"]["QUESTBATTLE0"]["value"]
    return {"keys": keys, "cut": bool(meth & {"BeginCutScene", "PlayCutScene"}), "trade": "NpcTrade" in meth, "qb": qb,
            "lines": s.get("lines")}


def inter(q, actor, trigger, scenes, conf, completes, basis, name=None):
    """interaction in the definitions-e25d schema (+ e27 evidence fields)."""
    infos = [scene_info(q, s) for s in scenes]
    plan = [{"scene": scenes[0], "playAfter": None, "when": None}] + [
        {"scene": s, "playAfter": scenes[i], "when": {"returnIndex": None, "op": "any", "value": None, "meaning": "after the previous scene returns"}}
        for i, s in enumerate(scenes[1:])]
    qb = next((x["qb"] for x in infos if x["qb"]), None)
    if name is None and actor < 2000000:
        name = (enpc.rows.get(actor) or {}).get("Column0") or None
    return {"actorId": actor, "actorName": name, "trigger": trigger, "headScene": scenes[0], "confidence": conf, "playPlan": plan,
            "hasCutscene": any(x["cut"] for x in infos), "handsOverItems": any(x["trade"] for x in infos), "tradeItems": [],
            "startsQuestBattle": ({"define": "QUESTBATTLE0", "questBattleId": qb, "label": "client-lua-static (YesNoQuestBattle define in this scene)"} if qb else None),
            "completesStep": completes, "e27": {"lane": "gap-data-6", "basis": basis, "sceneTextKeys": [k for x in infos for k in x["keys"]]}}


def step(d, seq):
    return next(s for s in d["steps"] if s["seq"] == seq)


def drop(st, actor, head, why, log):
    before = len(st["interactions"])
    st["interactions"] = [i for i in st["interactions"] if not (i["actorId"] == actor and i["headScene"] == head)]
    assert len(st["interactions"]) == before - 1, (actor, head)
    log.append({"seq": st["seq"], "removed": {"actorId": actor, "headScene": head}, "why": why})


def put(st, it, log, replace_head=None):
    if replace_head is not None:
        drop(st, it["actorId"], replace_head, "replaced by e27 mapping (head %d -> %d)" % (replace_head, it["headScene"]), log)
    st["interactions"].append(it)
    log.append({"seq": st["seq"], "added": {"actorId": it["actorId"], "headScene": it["headScene"], "scenes": [p["scene"] for p in it["playPlan"]], "confidence": it["confidence"]}})


def TX(nid, row, key):
    sub = nid.split("_")[1][:3]
    return f"exd quest/{sub}/{nid} row {row} ({key})"


# ---------------------------------------------------------------- per-quest work
def q65624(d, log):
    nid = d["nativeId"]
    s2, s3 = step(d, 2), step(d, 3)
    put(s2, inter(65624, 1010533, "talk", [5], "order-dp", True,
                  "scene 5 dialogue (ILBERD_000_040-043: Bluefog soldiers saw her go north; WalkOut) is the hand-off that journal SEQ_03 summarises"), log)
    put(s3, inter(65624, 1010046, "talk", [6], "order-dp", True,
                  "scene 6 is the only YesNoQuestBattle scene (QB 101); seq 3 is the only step before the quest battle"), log, replace_head=5)
    res = [
        {"gate": "steps [2] have no scene mapping", "status": "CANDIDATE",
         "datum": "seq 2 talk 伊爾伯德 1010533 (藍霧營地, Level 5110417) -> scene 5; seq 3 伊爾伯德 1010046 -> scene 6 (QB 101) instead of the former speaker-join 5->6",
         "evidence": [
             {"label": "MEASURED", "ref": TX(nid, 57, "ILBERD_000_040") + ": text says the Camp Bluefog soldiers saw 艾莉娜 go north"},
             {"label": "MEASURED", "ref": TX(nid, 3, "SEQ_03") + ": journal after seq 2 = she went north, meet 伊爾伯德 at 青磷精煉所"},
             {"label": "MEASURED", "ref": "data/story/scenes/65624.json scene 5 (Talk ILBERD_000_040..043 + WalkOut/Transparency); scene 6 YesNoQuestBattle QUESTBATTLE0=101"},
             {"label": "MEASURED", "ref": "quest listener 1010533 spawns at seq 2, 1010046 at seq 3 (work/quest-data/cache/records.json 65624 listenerParamsRaw index 3/4)"},
             {"label": "MEASURED", "ref": "D:/Download/nj4h96/scripts_readable/game_script/quest/000/gaiuse418_00088.txt IsAcceptEvent (lines 220-357) has no SEQ_2 branch (same as other single-talk steps, e.g. 65856 seq 1/3), so it gives no scene for seq 2"},
             {"label": "INFERRED", "ref": "scene-to-actor assignment by dialogue/journal content; the two 伊爾伯德 ENpcs share one speaker label, so the earlier speaker-join could not separate them"}],
         "live": "65624 seq 2 at 藍霧營地: talk to 伊爾伯德 1010533 and record the scene id the client plays (expect 5 = 'ILBERD_000_040'); then seq 3 at 青磷精煉所 1010046: expect scene 6 (QB 101 prompt)"}]
    return res


def q65684(d, log):
    nid = d["nativeId"]
    s4, s5 = step(d, 4), step(d, 5)
    # Jacke in seq 4 keeps only his own line (scene 39); scene 40 is V'kebbe's QB prompt.
    put(s4, inter(65684, 1009943, "talk", [39], "join", False, "scene 39 = JACKE_000_070 only; scene 40 is spoken by VKEBBE (seq 5)"), log, replace_head=39)
    put(s5, inter(65684, 1010251, "talk", [40], "order-dp", True,
                  "scene 40 VKEBBE_000_080-082 ('準備好了嗎') + YesNoQuestBattle QB 94 matches journal SEQ_05 '再次和維・凱碧談談，奪回銀之淚'"), log)
    gar = "work/lane-mobdata/raw/mob.json (Garland, T3 community)"
    res = [
        {"gate": "steps [5] have no scene mapping", "status": "CANDIDATE",
         "datum": "seq 5 talk 維・凱碧 1010251 -> scene 40 (QB 94 prompt); seq 4 賈可 1009943 playPlan narrowed from [39,40] to [39]",
         "evidence": [
             {"label": "MEASURED", "ref": TX(nid, 91, "VKEBBE_000_075") + ": seq 4 talk ends with '準備好了的話就告訴我' (scene 38)"},
             {"label": "MEASURED", "ref": TX(nid, 92, "VKEBBE_000_080") + ": '我來向你說明作戰計畫' then YesNoQuestBattle (scene 40)"},
             {"label": "MEASURED", "ref": TX(nid, 5, "SEQ_05") + ": journal '再次和太陽海岸的維・凱碧談談，奪回銀之淚'"},
             {"label": "MEASURED", "ref": "data/story/scenes/65684.json scene 40: YesNoQuestBattle QUESTBATTLE0=94 (only QB prompt in the script)"},
             {"label": "INFERRED", "ref": "assignment by text order and journal; VKEBBE speaker has no data join to 維・凱碧 (name agreement only)"}],
         "live": "65684 seq 5 at 太陽海岸: talk to 維・凱碧 1010251, expect scene 40 with the QB 94 yes/no"},
        {"gate": "kill target BNpcBase 2864/2865/2866 has no BNpcName", "status": "OPEN",
         "datum": "no BNpcName bound. Candidates for all three bases (Garland pairs): 3185 地靈看門人 (Garland zone 31), 2686 法外地靈 and 3020 地靈伏兵 (zone 350)",
         "evidence": [
             {"label": "MEASURED", "ref": "Level 5110359/5110360/5110361 Object 2864/2865/2866, territory 135 (exd Level Column5/Column8)"},
             {"label": "MEASURED", "ref": TX(nid, 24, "TODO_00") + " '在廢棄小屋討伐黑市商人的護衛'; " + TX(nid, 1, "SEQ_01") + " mentions 地靈族護衛 (kobolds): no BNpcName text is quoted verbatim"},
             {"label": "INFERRED", "ref": gar + ": bases 2864-2866 pair with 2686/3020/3185; 3185 is the only pair whose Garland zone (31) is the step's zone; zone agreement is corroboration only (IC-E25D-KILL-1)"},
             {"label": "OPEN", "ref": AKU + ": no observation of base 2864/2865/2866 anywhere (only ambient kobolds 751/752/754 near the Level rows)"}],
         "live": "65684 seq 1 at 廢棄小屋 (territory 135, about 522,96,-454): when the three guards spawn, read their displayed name (expect one of 地靈看門人 / 法外地靈 / 地靈伏兵) and the BNpcName id in the spawn packet"}]
    return res


def q65798(d, log):
    nid = d["nativeId"]
    s3, s4 = step(d, 3), step(d, 4)
    put(s3, inter(65798, 1004224, "talk", [27], "order-dp", False, "scene 27 GUILDMEMBER_000_33 line only; the QB prompt (scene 40) belongs to the seq 4 talk"), log, replace_head=27)
    put(s4, inter(65798, 1004091, "talk", [40], "order-dp", True,
                  "journal SEQ_04 -> SEQ_05: the archers attack while talking to 阿爾迪斯 at 流沙屋; scene 40 is the only YesNoQuestBattle (QB 20); IsAcceptEvent SEQ_4 lists ACTOR3 first, then ACTOR0 (scene 41 MYLLA_000_80) and EOBJECT4"), log)
    return [{"gate": "steps [4] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 4 talk 阿爾迪斯 1004091 (流沙屋, Level 3982744) -> scene 40 (QB 20 prompt); seq 3 負傷的劍術士 1004224 narrowed from [27,40] to [27]",
             "evidence": [
                 {"label": "MEASURED", "ref": TX(nid, 4, "SEQ_04") + " '去流沙屋和阿爾迪斯對話' and " + TX(nid, 5, "SEQ_05") + " '在談話時襲來的弓術士'"},
                 {"label": "MEASURED", "ref": TX(nid, 77, "ALDIS_000_69") + " '我在流沙屋等你' closes scene 25 (seq 3 report to 密拉)"},
                 {"label": "MEASURED", "ref": "data/story/scenes/65798.json scene 40 YesNoQuestBattle QUESTBATTLE0=20 (only QB prompt), scene 41 MYLLA_000_80; ALDIS_000_100-121 (pre-battle talk at 流沙屋) are in no client scene"},
                 {"label": "MEASURED", "ref": "exd ENpcResident 1004091 阿爾迪斯; Level 3982744 Object 1004091 territory 130"},
                 {"label": "INFERRED", "ref": "actor/scene assignment from journal order and the IsAcceptEvent actor order"}],
             "live": "65798 seq 4 in 流沙屋 (130): talk to 阿爾迪斯 1004091, expect scene 40 (QB 20 yes/no)"}]


def q65884(d, log):
    nid = d["nativeId"]
    s4 = step(d, 4)
    for k in s4["kills"]:
        if k.get("bnpcBaseId") in (166, 1238):
            rec = {166: "14705873", 1238: "8326866"}[k["bnpcBaseId"]]
            k["bnpcNameId"], k["name"] = 1177, "蜥蜴人破壞者"
            k["nameEvidence"] = f"e27 gap-data-6: AkuTrack base {k['bnpcBaseId']} + name 1177 observed 0.0 m from Level {k['eventEnemy']['levelRow']} (record {rec}); TC BNpcName 1177 verbatim"
            k["spawnTerritories"] = [145]
    return [{"gate": "kill target BNpcBase 166 / 1238 has no BNpcName", "status": "PARTLY",
             "datum": "166 @ Level 4074126 and 1238 @ Level 4184413 -> BNpcName 1177 蜥蜴人破壞者; spawn membership and trigger stay OPEN",
             "evidence": [
                 {"label": "MEASURED", "ref": "exd Level 4074126 Object 166 and 4184413 Object 1238, territory 145; exd BNpcName 1177 = '蜥蜴人破壞者'"},
                 {"label": "INFERRED", "ref": AKU + ": base 166 nid 1177 record 14705873 0.0 m from Level 4074126; base 1238 nid 1177 record 8326866 0.0 m from Level 4184413 (global capture). Base 166 is also an ambient base there (nid 245 蜥蜴人槍兵, 155 sightings; nid 259, 9)"},
                 {"label": "INFERRED", "ref": "work/lane-mobdata/raw/mob.json Garland: 1238 pairs only with 1177 (zone 44); 166 pairs with 1177, 2155, 2300"},
                 {"label": "MEASURED", "ref": TX(nid, 4, "SEQ_04") + " '討伐蜥蜴人族' (no BNpcName quoted verbatim)"},
                 {"label": "OPEN", "ref": "whether the pair spawns on the 裝甲運兵車 2001511 interaction, and the kill count"}],
             "live": "65884 seq 4 at 145 (~-354,-36,290): interact with 裝甲運兵車 2001511, read the displayed name of the spawns (expect 蜥蜴人破壞者) and whether both must die"}]


def q65904(d, log):
    nid = d["nativeId"]
    s1, s2 = step(d, 1), step(d, 2)
    drop(s2, 1010868, 16, "scene 16 is MOENBRYDA_000_010 (穆恩布瑞達 1010875, seq 1 line repeated from seq 0 scene 8)", log)
    drop(s2, 1010869, 17, "scene 17 is spoken by YUYUHASE (the seq 2 target 尤尤哈塞 1010867), not the unnamed 1010869", log)
    put(s1, inter(65904, 1010875, "talk", [16], "order-dp", False, "scene 16 MOENBRYDA_000_010 = seq 0 scene 8 line (order-exact there) repeated in seq 1"), log)
    put(s2, inter(65904, 1010867, "talk", [17], "order-dp", True,
                  "scene 17 YUYUHASE_000_050-053 (marked areas on the map, split up) = journal SEQ_03 '前往尤尤哈塞做下標記的地點'"), log)
    for k in step(d, 3)["kills"] + step(d, 4)["kills"]:
        if k.get("bnpcBaseId") == 3566:
            k["bnpcNameId"], k["name"] = 3118, "第七大隊魔導先鋒"
            k["nameEvidence"] = "e27 gap-data-6: AkuTrack base 3566 + name 3118 observed 0.8 m from Level 5589315 (record 54194345); TC BNpcName 3118 verbatim"
            k["spawnTerritories"] = [147]
    return [
        {"gate": "steps [2] have no scene mapping", "status": "CANDIDATE",
         "datum": "seq 2 talk 尤尤哈塞 1010867 (Level 5579277) -> scene 17; dropped unnamed 1010868->16 / 1010869->17; seq 1 穆恩布瑞達 1010875 -> 16",
         "evidence": [
             {"label": "MEASURED", "ref": TX(nid, 76, "YUYUHASE_000_052") + " '我已經在地圖上標記了各自負責的區域' and " + TX(nid, 3, "SEQ_03") + " '前往尤尤哈塞做下標記的地點'"},
             {"label": "MEASURED", "ref": "data/story/scenes/65904.json scene 17 YUYUHASE_000_050-053 + WalkOut; scene 16 MOENBRYDA_000_010 (same key as scene 8); IsAcceptEvent SEQ_2 lists ACTOR8=1010867 first with a done-check"},
             {"label": "INFERRED", "ref": "assignment from content; 尤尤哈塞 has two ENpcs (1010867 seq 2, 1010876 seq 5 -> scene 33 order-exact)"}],
         "live": "65904 seq 2 at 勞班緩衝地 (147): talk to 尤尤哈塞 1010867, expect scene 17"},
        {"gate": "kill target BNpcBase 3566 has no BNpcName", "status": "PARTLY",
         "datum": "3566 @ Level 5589315 (seq 3 and 4) -> BNpcName 3118 第七大隊魔導先鋒; spawn membership and trigger stay OPEN",
         "evidence": [
             {"label": "MEASURED", "ref": "exd Level 5589315 Object 3566 territory 147; exd BNpcName 3118 = '第七大隊魔導先鋒'"},
             {"label": "INFERRED", "ref": AKU + ": base 3566 nid 3118 record 54194345 0.8 m from Level 5589315 (3 more sightings >100 m away, all nid 3118)"},
             {"label": "INFERRED", "ref": "work/lane-mobdata/raw/mob.json Garland: 3566 pairs with 3118 (zone 46) and 3179 (zone 67)"},
             {"label": "OPEN", "ref": "the Lua puts the same Level row in seq 3 and seq 4 (ENEMY1); whether one spawn counts for both steps is unknown"}],
         "live": "65904 seq 3/4 at 147 (~-258,60,-66): read the displayed name of the ENEMY1 spawn (expect 第七大隊魔導先鋒) in each sequence"}]


def acn_klyhia(q, d, log, eobj0, eobj1):
    nid = d["nativeId"]
    s3, s4, s5 = step(d, 3), step(d, 4), step(d, 5)
    put(s3, inter(q, 1005199, "talk", [3], "order-dp", True, "scene 3 KLYHIA_000_020-026 briefing + WalkOut = journal SEQ_03 -> SEQ_04"), log)
    put(s4, inter(q, 1005200, "talk", [4], "order-dp", True, "scene 4 is the only YesNoQuestBattle (QUESTBATTLE0=50)"), log, replace_head=3)
    drop(s4, 1005202, 12, "scene 12 is 克・莉霞's seq 5 debrief (KLYHIA_000_040-047 + Menu), not an unnamed actor", log)
    drop(s4, 1005203, 21, "scene 21 is 克・莉霞's KLYHIA_000_050 idle line, not an unnamed actor", log)
    put(s5, inter(q, 1005201, "talk", [12], "order-dp", True, "scene 12 KLYHIA_000_040-046 debrief ('快回行會，向代理會長圖比爾蓋姆報告') = journal SEQ_05 -> SEQ_06"), log)
    put(step(d, 255), inter(q, 1005201, "talk", [21], "order-dp", False, "scene 21 KLYHIA_000_050 tactics musing after the debrief (KLYHIA_000_047 says she stays)"), log)
    return [{"gate": "steps [3, 5] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 3 克・莉霞 1005199 -> 3; seq 4 克・莉霞 1005200 -> 4 (QB 50); seq 5 克・莉霞 1005201 -> 12; finish 1005201 -> 21; dropped unnamed 1005202->12, 1005203->21",
             "evidence": [
                 {"label": "MEASURED", "ref": TX(nid, 55, "KLYHIA_000_020") + " .. " + TX(nid, 61, "KLYHIA_000_026") + " '目標商隊正在中拉諾西亞的岩鍋附近…先和我打聲招呼'"},
                 {"label": "MEASURED", "ref": TX(nid, 3, "SEQ_03") + " / " + TX(nid, 4, "SEQ_04") + " / " + TX(nid, 5, "SEQ_05") + " / " + TX(nid, 6, "SEQ_06") + " journal chain"},
                 {"label": "MEASURED", "ref": TX(nid, 65, "KLYHIA_000_040") + " .. " + TX(nid, 74, "KLYHIA_000_046") + " '快回行會，向代理會長圖比爾蓋姆報告'"},
                 {"label": "MEASURED", "ref": f"data/story/scenes/{q}.json scene 3 (KLYHIA 020-026, WalkOut), scene 4 YesNoQuestBattle QUESTBATTLE0=50, scene 12 (KLYHIA 040-046 + Menu), scene 21 (KLYHIA 050)"},
                 {"label": "INFERRED", "ref": "assignment by content; QB 50 entry scene 4 becomes actor-bound (1005200) but the entry is still unmeasured; EObj %d/%d heads untouched" % (eobj0, eobj1)}],
             "live": f"{q} seq 3 in 巴術士行會訓練場: talk to 克・莉霞 1005199 expect scene 3; seq 5 at 岩鍋: talk 1005201 expect scene 12 with a 2-choice menu"}]


def q65993(d, log):
    return acn_klyhia(65993, d, log, 2002267, 2002268)


def retired(q, d, log, rcv, succ, succ_ref):
    nid = d["nativeId"]
    lv = LEVEL[rcv]
    d["receiver"] = {"enpcBaseId": rcv, "name": enpc.rows[rcv]["Column0"], "territoryId": int(lv["Column8"]), "levelRow": LEVELROW[rcv],
                     "position": [round(lv["Column0"], 3), round(lv["Column1"], 3), round(lv["Column2"], 3)],
                     "evidence": "client-sheet Level row whose Object is the receiver (sole row, e27 gap-data-6)"}
    return [
        {"gate": "issuer has no placement", "status": "RESOLVED",
         "datum": "no issuer placement exists: the row is a retired variant. Issuer ENpc 1034221 has an empty ENpcResident name and no Level row; the ToDo text tells the player to abandon it and re-accept from %s. Never offer it (gate kept in that form)" % succ,
         "evidence": [{"label": "MEASURED", "ref": TX(nid, 24, "TODO_00") + " '本任務已經過調整 建議放棄本任務…重新領取'"},
                      {"label": "MEASURED", "ref": "exd ENpcResident 1034221 Column0 empty; no exd Level row has Object 1034221 (checker reads the whole sheet)"},
                      {"label": "MEASURED", "ref": "exd Quest: " + succ_ref}]},
        {"gate": "receiver has no placement", "status": "RESOLVED",
         "datum": "receiver %s %d -> Level %d, territory %d" % (enpc.rows[rcv]["Column0"], rcv, LEVELROW[rcv], int(lv["Column8"])),
         "evidence": [{"label": "MEASURED", "ref": "exd Level row %d: Column5 Object %d, Column8 territory %d, Column9 type 8; the only Level row with that Object" % (LEVELROW[rcv], rcv, int(lv["Column8"]))}]}]


def q66060(d, log):
    return retired(66060, d, log, 1006692, "北薩納蘭的勞班緩衝地的勞班", "rows 66060 and 70058 share the name 超越幻想，究極武器; definitions-e25d 70058 issuer 勞班 1006657 (successor)")


def q66211(d, log):
    return retired(66211, d, log, 1000972, "沉溺海豚亭的巴德龍", "rows 65781 and 66211 share the name 挑戰沙斯塔夏之人; definitions-e25d 65781 issuer 巴德龍 1000972 (successor)")


def q66718(d, log):
    return retired(66718, d, log, 1006530, "喪靈鐘的斯拉佛伯恩", "no other row is named 埋沒聖堂的尋石之旅: the successor is not identified (OPEN)")


def q66519(d, log):
    nid = d["nativeId"]
    s1, s2 = step(d, 1), step(d, 2)
    put(s1, inter(66519, 1006522, "talk", [2], "reference", True,
                  "Sapphire GaiUsc408 Actor1 (1006522 Ignace) Seq1 -> Scene00002 (lines 84-89); scene 2 IGNACE_000_010-014 = journal SEQ_02"), log)
    put(s2, inter(66519, 1006525, "talk", [3], "order-dp", True, "scene 2 is the seq 1 talk; scene 3 is the YesNoQuestBattle (QB 62) of the seq 2 talk (Sapphire leaves Scene00003 commented out, line 98)"), log, replace_head=2)
    put(s2, inter(66519, 1006524, "talk", [4], "reference", False, "Sapphire Actor3 (1006524 Yda) Seq2 -> Scene00004 (lines 101-105); scene 14 is played by onWithinRange EVENTRANGE0 (lines 130-134), not by this talk"), log, replace_head=4)
    return [{"gate": "steps [1] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 1 talk 伊尼亞思 1006522 (Level 4273905, t155) -> scene 2; seq 2 雅・修朵拉 1006525 [2,3] -> [3] (QB 62); 伊達 1006524 [4,14] -> [4]",
             "evidence": [
                 {"label": "MEASURED", "ref": TX(nid, 53, "IGNACE_000_012") + " '…聖人旅道的洞穴，那裡可以通向白雲崖前哨' and " + TX(nid, 2, "SEQ_02") + " '聖人旅道是通往白雲崖前哨的洞穴，去那裡看看'"},
                 {"label": "MEASURED", "ref": "data/story/scenes/66519.json scene 2 IGNACE_000_010-014; scenes 3 and 14 YesNoQuestBattle QUESTBATTLE0=62; scene 4 YDA_000_020; define EVENTRANGE0=4330077"},
                 {"label": "INFERRED", "ref": SAP + "subquest/coerthas_central/GaiUsc408.cpp lines 42-45 (ids equal the client defines), 84-89 (Actor1 Seq1 -> Scene00002), 90-105 (Actor2 QB unimplemented, Scene00003 commented; Actor3 -> Scene00004), 130-134 (EVENTRANGE0 -> Scene00014)  [Sapphire 3.3 reference, not TC 7.3]"}],
             "live": "66519 seq 1 at 秘石塔 (155): talk to 伊尼亞思 1006522, expect scene 2; seq 2: note whether the QB 62 prompt comes from talking to 雅・修朵拉 1006525 (scene 3) or from entering range 4330077 (scene 14)"}]


def q69398(d, log):
    nid = d["nativeId"]
    s3, s4 = step(d, 3), step(d, 4)
    put(s3, inter(69398, 1006201, "talk", [6], "order-dp", True, "scene 6 LAURENTIUS_000_034 + WalkOut = journal SEQ_04 '勞倫修斯又走開了'"), log, replace_head=6)
    put(s4, inter(69398, 1006203, "talk", [8], "order-dp", True,
                  "scene 8 is the only YesNoQuestBattle (QB 13); journal SEQ_05 '再次打倒了勞倫修斯叫來的帝國兵' follows the seq 4 talk; IsAcceptEvent SEQ_4 order ACTOR3, EOBJECT1 (scene 9), EOBJECT0 (scene 10)"), log)
    return [{"gate": "steps [4] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 4 talk 勞倫修斯 1006203 (Level 4250774, t153) -> scene 8 (QB 13 prompt); seq 3 勞倫修斯 1006201 narrowed from [6,8] to [6]",
             "evidence": [
                 {"label": "MEASURED", "ref": TX(nid, 61, "LAURENTIUS_000_034") + " '你不要來煩我' (scene 6, WalkOut)"},
                 {"label": "MEASURED", "ref": TX(nid, 4, "SEQ_04") + " '勞倫修斯又走開了。追上去，再次和他對話' and " + TX(nid, 5, "SEQ_05") + " '再次打倒了勞倫修斯叫來的帝國兵'"},
                 {"label": "MEASURED", "ref": "data/story/scenes/69398.json scene 8 YesNoQuestBattle QUESTBATTLE0=13 (only QB prompt); exd Level 4250774 Object 1006203 territory 153"},
                 {"label": "INFERRED", "ref": "assignment by journal order and IsAcceptEvent actor order"}],
             "live": "69398 seq 4 at 153 (~33,11,-13): talk to 勞倫修斯 1006203, expect scene 8 (QB 13 yes/no)"}]


WORK = {65624: q65624, 65684: q65684, 65798: q65798, 65884: q65884, 65904: q65904, 65993: q65993,
        66060: q66060, 66211: q66211, 66519: q66519, 66718: q66718, 69398: q69398}
OD = "are mapped by order alone (order-dp): measure in the client first"
EV = "name inferred, spawn membership and trigger unverified"
S14 = "EVENTRANGE0 4330077 -> scene 14 (second QB 62 prompt): range trigger not represented, OPEN"
RET = "retired variant (issuer ENpc 1034221 has no name and no Level row; ToDo asks to abandon and re-accept): never offer"
GATES = {  # quest -> (exact definitions-e25d gates removed, gates added). Explicit so the checker can audit it.
    65624: (["steps [2] have no scene mapping"], [f"steps [2, 3] {OD}"]),
    65684: (["steps [5] have no scene mapping", f"steps [2, 4] {OD}"], [f"steps [2, 4, 5] {OD}"]),
    65798: (["steps [4] have no scene mapping", f"steps [2] {OD}"], [f"steps [2, 3, 4] {OD}"]),
    65884: (["kill target BNpcBase 166 has no BNpcName", "kill target BNpcBase 1238 has no BNpcName"],
            [f"event enemy BNpcBase 166: {EV}", f"event enemy BNpcBase 1238: {EV}"]),
    65904: (["steps [2] have no scene mapping", "kill target BNpcBase 3566 has no BNpcName"], [f"steps [2] {OD}", f"event enemy BNpcBase 3566: {EV}"]),
    65993: (["steps [3, 5] have no scene mapping", f"steps [4] {OD}"], [f"steps [3, 4, 5] {OD}"]),
    66060: (["issuer has no placement", "receiver has no placement"], [RET]),
    66211: (["issuer has no placement", "receiver has no placement"], [RET]),
    66519: (["steps [1] have no scene mapping", f"steps [2] {OD}"], [f"steps [1, 2] {OD}", S14]),
    66718: (["issuer has no placement", "receiver has no placement"], [RET]),
    69398: (["steps [4] have no scene mapping", f"steps [3] {OD}"], [f"steps [3, 4] {OD}"]),
}


def gates_after(q, d0):
    rm, add = GATES[q]
    for g in rm:
        assert g in d0["gates"], (q, g)
    out = [g for g in d0["gates"] if g not in rm] + add
    seen = []
    for g in out:
        if g not in seen:
            seen.append(g)
    return seen


def main():
    ids = [e["id"] for e in slice6]
    STAGE.mkdir(parents=True, exist_ok=True)
    reg = {"schema": "e27-lane-register/1", "lane": "gap-data-6",
           "note": "Inert until merged. Nothing here was played in the client. Every quest stays CLOSED (missing front capabilities and/or remaining gates). "
                   "Integrator: for each entry, the corrected definition is quests[].file -> .definition; it replaces the definitions-e25d.json entry only after "
                   "rerunning check_gap_data_6.py; scenes/<id>.json scene maps are NOT regenerated by this lane.",
           "selection": {"source": "work/codex/arr-base/quest-status.json", "filter": "status != 等實機 and reason matches /%s/i (same predicate as gap-data-1/2/3/5)" % GROUP_RE,
                         "sorted": "by id", "groupSize": len(group), "slice": "index % 6 == 5", "ids": ids},
           "covered": [], "quests": []}
    for e in slice6:
        q = e["id"]
        if q in COVERED_BY:
            reg["covered"].append({"questId": q, "name": e["name"], "coveredBy": COVERED_BY[q]})
            continue
        d0 = defs[q]
        d = copy.deepcopy(d0)
        log = []
        res = WORK[q](d, log)
        d["gates"] = gates_after(q, d0)
        rec = {"schema": "e27-gap-data-6-quest/1", "questId": q, "name": d0["name"], "nativeId": d0["nativeId"], "kind": e["kind"],
               "statusReason": e["reason"], "baseDefinition": "data/original-client/quests/definitions-e25d.json",
               "baseDefinitionSha256": sha(d0), "closed": True,
               "closedBecause": {"capabilities": d0["capabilities"], "remainingGates": d["gates"]},
               "gatesRemoved": GATES[q][0], "gatesAdded": GATES[q][1],
               "resolutions": res, "edits": log, "definition": d}
        (STAGE / f"{q}.json").write_bytes((json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf8"))
        reg["quests"].append({"questId": q, "name": d0["name"], "file": f"{q}.json", "alsoIn": ALSO_IN.get(q, []),
                              "results": [{"gate": r["gate"], "status": r["status"]} for r in res],
                              "remainingGates": d["gates"], "capabilities": d0["capabilities"], "closed": True})
    (STAGE / "register.json").write_bytes((json.dumps(reg, ensure_ascii=False, indent=1) + "\n").encode("utf8"))
    (STAGE / "check_gap_data_6.py").write_bytes((LANE / "check_gap_data_6.py").read_bytes().replace(b"\r\n", b"\n"))

    # unified diff of NEW files only
    parts = []
    for p in sorted(STAGE.iterdir()):
        rel = f"{OUTREL}/{p.name}"
        lines = p.read_text(encoding="utf8").split("\n")
        assert lines[-1] == ""
        lines = lines[:-1]
        parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n" + "".join("+" + l + "\n" for l in lines))
    (LANE / "gap-data-6.patch").write_bytes("".join(parts).encode("utf8"))
    print("slice", ids, "| covered", [c["questId"] for c in reg["covered"]], "| files", [x["questId"] for x in reg["quests"]])


if __name__ == "__main__":
    main()
