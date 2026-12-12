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
STAGE = LANE / "stage" / OUTREL
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SAP = "work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest/"
AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
AKU_ALL = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz"

# ---------------------------------------------------------------- slice selection (reproducible)
GROUP_RE = r"no scene mapping|has no BNpcName|spawn membership|spawn group|not placed|placement"
COVERED_BY = {  # quest -> lane folder whose patch already adds a per-quest definition (checked by grep of '+++ b/...<id>.json')
    66103: ["class-PGL (e27-class-PGL/66103.json)", "job-MNK (e27-job-MNK/66103.json)"],
    66591: ["job-PLD (e27-job-PLD/66591.json)"],
    66610: ["job-BLM (e27-job-BLM/66610.json)"],
    66629: ["job-SMN (e27-job-SMN/66629.json)"],
}


def sha(o):
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest()


def load(p):
    return json.load(open(ROOT / p, encoding="utf8"))


status = load("work/codex/arr-base/quest-status.json")
group = sorted([e for e in status if e["status"] == "OPEN" and re.search(GROUP_RE, e["reason"], re.I)], key=lambda e: e["id"])
slice6 = [e for i, e in enumerate(group) if i % 6 == 5]
defs = {q["questId"]: q for q in load("data/original-client/quests/definitions-e25d.json")["quests"]}
enpc = read_sheet(EXD, "ENpcResident", source_columns={0})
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


def q65792(d, log):
    s6 = step(d, 6)
    k = next(x for x in s6["kills"] if x.get("bnpcBaseId") == 1390)
    assert k["bnpcNameId"] == 1178
    k["nameEvidence"] = (k.get("nameEvidence") or "") + " | e27 gap-data-6: AkuTrack observed base 1390 + name 1178 0.5 m and 2.0 m from Level 4148249 (records 10531, 13834172)"
    return [{"gate": "event enemy BNpcBase 1390: name inferred, spawn membership and trigger unverified", "status": "PARTLY",
             "datum": "name: BNpcBase 1390 at Level 4148249 -> BNpcName 1178 '疾風怒濤 法爾莫爾' (corroborated); spawn membership and trigger stay OPEN",
             "evidence": [
                 {"label": "MEASURED", "ref": "Level 4148249 Object 1390 territory 140 (exd Level)"},
                 {"label": "MEASURED", "ref": "exd BNpcName 1178 = '疾風怒濤 法爾莫爾'"},
                 {"label": "INFERRED", "ref": AKU + " records id 10531 (0.5 m) and 13834172 (2.0 m): base_id 1390 nid 1178 zone 140 (global client capture, pack-reference); base 1246 nid 1179 likewise at Level 3968834 (ids 10710085, 11469033)"},
                 {"label": "OPEN", "ref": "which client event spawns the pair (EObj 2001408/2001409 interaction or the step start) and whether both count: not in any local source"}],
             "live": "65792 seq 6 at 140 near (141,53,229): interact with 運輸商品 2001408/2001409 and record when 粗野的斧術士/疾風怒濤 法爾莫爾 spawn and whether the step completes after one or both die"}]


def q65856(d, log):
    nid = d["nativeId"]
    s2, s3, s4 = step(d, 2), step(d, 3), step(d, 4)
    put(s2, inter(65856, 1002947, "talk", [15], "order-dp", False, "scene 15 WYSTAN_000_40 is the seq 2 reminder ('把餅乾交給孩子們')"), log)
    put(s3, inter(65856, 1002947, "talk", [16], "order-dp", True,
                  "scene 16 WYSTAN_000_50 '孩子們已經回家去了' + BRASSSENTRY_000_57 silver vein report = journal SEQ_03 -> SEQ_04"), log)
    drop(s4, 1002955, 15, "scene 15 is the seq 2 reminder line (WYSTAN_000_40), not the ruins meeting", log)
    drop(s4, 1002952, 16, "scene 16 is the seq 3 report (WYSTAN_000_50..59); the guard only appears inside it via CreateCharacter ACTOR15/16", log)
    put(s4, inter(65856, 1002955, "talk", [17], "order-dp", True, "scene 17 is the only YesNoQuestBattle (QUESTBATTLE0=18); seq 5 is the quest battle"), log)
    return [{"gate": "steps [3] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 3 talk 維斯坦 1002947 -> scene 16; seq 2 維斯坦 reminder -> 15; seq 4 維斯坦 1002955 -> 17 (QB 18); removed 1002955->15 and 銅刃團衛兵 1002952->16/17",
             "evidence": [
                 {"label": "MEASURED", "ref": TX(nid, 72, "WYSTAN_000_40") + " '把「可愛的生薑餅乾」交給孩子們'"},
                 {"label": "MEASURED", "ref": TX(nid, 73, "WYSTAN_000_50") + " '孩子們已經回家去了' and " + TX(nid, 80, "BRASSSENTRY_000_57") + " silver vein found"},
                 {"label": "MEASURED", "ref": TX(nid, 3, "SEQ_03") + " '向金庫靈柩亭裡的維斯坦報告' and SEQ_04 '維斯坦便立刻動身前往希拉狄哈遺跡'"},
                 {"label": "MEASURED", "ref": "data/story/scenes/65856.json scene 16 Talk WYSTAN_000_50..59/BRASSSENTRY_000_57, CreateCharacter ACTOR15/16 (1002990/1002991); scene 17 YesNoQuestBattle QUESTBATTLE0=18"},
                 {"label": "INFERRED", "ref": "actor/sequence assignment from content; definitions-e25d lists no questBattles row for 65856 although the Lua defines QUESTBATTLE0=18 (OPEN for the integrator)"}],
             "live": "65856 seq 3 in 金庫靈柩亭: talk to 維斯坦 1002947, expect scene 16 (guard report, then he leaves for the ruins)"}]


def q65900(d, log):
    lv = read_sheet(EXD, "Level", row_ids={5580513}).rows[5580513]
    d["receiver"] = {"enpcBaseId": 1010849, "name": "伊爾伯德", "territoryId": int(lv["Column8"]), "levelRow": 5580513,
                     "position": [round(lv["Column0"], 3), round(lv["Column1"], 3), round(lv["Column2"], 3)],
                     "evidence": "client-sheet Level row whose Object is the receiver (sole row, e27 gap-data-6) + AkuTrack corroboration"}
    s2 = step(d, 2)
    for base, nid_, nm, aku in ((363, 3332, "黑市商人的護衛", "record 1225334 (4.6 m)"), (2844, 3333, "黑市商人的護衛隊長", "records 527951 (0.0 m), 34311295 (0.0 m), 30821640 (1.3 m)")):
        k = next(x for x in s2["kills"] if x.get("bnpcBaseId") == base)
        k["bnpcNameId"], k["name"] = nid_, nm
        k["nameEvidence"] = f"e27 gap-data-6: AkuTrack base {base} + name {nid_} at Level {k['eventEnemy']['levelRow']} ({aku}); TC BNpcName {nid_} verbatim; Garland pair {base}*10^10+{nid_} zone 44"
        k["spawnTerritories"] = [145]
    nid = d["nativeId"]
    return [
        {"gate": "receiver has no placement", "status": "RESOLVED",
         "datum": "receiver 伊爾伯德 1010849 -> Level 5580513, territory 145, (192.427, -27.482, 199.351)",
         "evidence": [{"label": "MEASURED", "ref": "exd Level row 5580513: Column5 Object 1010849, Column8 territory 145, Column9 type 8 (ENpc); the only Level row with Object 1010849 (checker re-reads the whole sheet)"},
                      {"label": "INFERRED", "ref": "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz: EventNpc 1010849 zone 145 at (192.4,-27.51,199.33) x2 (global capture, pack-reference)"},
                      {"label": "MEASURED", "ref": TX(nid, 27, "TODO_03") + " '尋找伊爾伯德' with area Level 5581546 (radius 202) around the same spot (records.json seq 255)"}]},
        {"gate": "kill target BNpcBase 363 / 2844 has no BNpcName", "status": "RESOLVED",
         "datum": "363 @ Level 5589283 -> 3332 黑市商人的護衛; 2844 @ Level 5589286 -> 3333 黑市商人的護衛隊長",
         "evidence": [{"label": "MEASURED", "ref": "exd BNpcName 3332 '黑市商人的護衛', 3333 '黑市商人的護衛隊長'; Level 5589283 Object 363 and 5589286 Object 2844, territory 145"},
                      {"label": "INFERRED", "ref": AKU + ": base 363 nid 3332 record 1225334 4.6 m from Level 5589283; base 2844 nid 3333 records 527951/34311295 0.0 m from Level 5589286 (pack-reference, global capture)"},
                      {"label": "INFERRED", "ref": "work/lane-mobdata/raw/mob.json Garland pairs 3630000003332 and 28440000003333 (zone 44); same step's bases 372/364 were already bound to 3332 by E25-C"},
                      {"label": "MEASURED", "ref": TX(nid, 25, "TODO_01") + " '和被僱用的無賴對話 討伐護衛們'"}]},
        {"gate": "kill: event enemies + talk target (K2): kill requirement OPEN", "status": "OPEN", "datum": "not a missing-data gate (count/credit policy); left as is",
         "evidence": [{"label": "OPEN", "ref": "ToDo 255 listener rows carry no quantity; Lua counter not decoded for this step"}],
         "live": "65900 seq 2 at 火牆 (145, ~331,-12,142): talk to 被僱用的無賴 1010847, kill the 4 spawns, note whether the sequence advances after the last kill or after a talk"}]


def q65992(d, log):
    nid = d["nativeId"]
    s3, s4, s5 = step(d, 3), step(d, 4), step(d, 5)
    put(s3, inter(65992, 1005199, "talk", [3], "order-dp", True, "scene 3 KLYHIA_000_020-026 briefing + WalkOut = journal SEQ_03 -> SEQ_04"), log)
    put(s4, inter(65992, 1005200, "talk", [4], "order-dp", True, "scene 4 is the only YesNoQuestBattle (QUESTBATTLE0=50)"), log, replace_head=3)
    drop(s4, 1005202, 12, "scene 12 is 克・莉霞's seq 5 debrief (KLYHIA_000_040-047 + Menu), not an unnamed actor", log)
    drop(s4, 1005203, 21, "scene 21 is 克・莉霞's KLYHIA_000_050 idle line, not an unnamed actor", log)
    put(s5, inter(65992, 1005201, "talk", [12], "order-dp", True, "scene 12 KLYHIA_000_040-046 debrief ('快回行會，向代理會長圖比爾蓋姆報告') = journal SEQ_05 -> SEQ_06"), log)
    put(step(d, 255), inter(65992, 1005201, "talk", [21], "order-dp", False, "scene 21 KLYHIA_000_050 tactics musing after the debrief (KLYHIA_000_047 says she stays)"), log)
    return [{"gate": "steps [3, 5] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 3 克・莉霞 1005199 -> 3; seq 4 克・莉霞 1005200 -> 4 (QB 50); seq 5 克・莉霞 1005201 -> 12; finish 1005201 -> 21",
             "evidence": [
                 {"label": "MEASURED", "ref": TX(nid, 55, "KLYHIA_000_020") + " .. row 61 KLYHIA_000_026 '目標商隊正在中拉諾西亞的岩鍋附近…先和我打聲招呼'"},
                 {"label": "MEASURED", "ref": TX(nid, 3, "SEQ_03") + " / SEQ_04 / SEQ_05 / SEQ_06 journal chain"},
                 {"label": "MEASURED", "ref": TX(nid, 65, "KLYHIA_000_040") + " .. row 74 KLYHIA_000_046 '快回行會，向代理會長圖比爾蓋姆報告'"},
                 {"label": "MEASURED", "ref": "data/story/scenes/65992.json scene 3 (KLYHIA 020-026, WalkOut), scene 4 YesNoQuestBattle QUESTBATTLE0=50, scene 12 (KLYHIA 040-046 + Menu), scene 21 (KLYHIA 050)"},
                 {"label": "INFERRED", "ref": "assignment by content; QB 50 entry scene 4 becomes actor-bound (1005200) but the entry is still unmeasured"}],
             "live": "65992 seq 3 in 巴術士行會訓練場: talk to 克・莉霞 1005199 expect scene 3; seq 5 at 岩鍋: talk 1005201 expect scene 12 with a 2-choice menu"}]


def q66047(d, log):
    nid = d["nativeId"]
    s1, s2, s255 = step(d, 1), step(d, 2), step(d, 255)
    ref = SAP + "mainquest/gridania/ManFst300.cpp"
    drop(s1, 1004884, 3, "scene 3 is FLAMEOFFICER (不滅隊軍官 1004883)", log)
    drop(s1, 1004885, 4, "scene 4 is SERPENTOFFICER (雙蛇黨軍官 1004884)", log)
    for a, sc in ((1004883, 3), (1004884, 4), (1004885, 5)):
        put(s1, inter(66047, a, "talk", [sc], "reference", False, f"Sapphire ManFst300 Actor seq1 -> Scene{sc:05d}; scene speaker label matches the officer"), log)
    for a, h in ((2001690, 5), (2001691, 6), (1004870, 7), (1004871, 9), (1004872, 10), (1004874, 11), (1006178, 30), (1004883, 31), (1004884, 32), (1004885, 34)):
        drop(s2, a, h, "order-dp head contradicted by Sapphire ManFst300 onTalk and by the scene speakers", log)
    put(s2, inter(66047, 2001690, "interact-eobj", [7], "reference", True, "Sapphire Eobject0 (2001690) -> Scene00007 (ManFst300.cpp line 224-229)", name="指定地點"), log)
    put(s2, inter(66047, 2001691, "interact-eobj", [9], "reference", True, "Sapphire Eobject1 (2001691) -> Scene00009 (line 234-239)", name="指定地點"), log)
    put(s2, inter(66047, 1001029, "talk", [10, 11], "reference", True, "Sapphire Actor5 (1001029 Zanthael) seq 2 -> Scene00010, return != 50 -> Scene00011 (lines 140-143, 386-395); scene 10 ZANTHAEL_000_130 + YesNo"), log)
    for a, sc in ((1004883, 30), (1004884, 31), (1004885, 32)):
        put(s2, inter(66047, a, "talk", [sc], "reference", False, f"Sapphire Actor seq2 -> Scene{sc:05d} (lines 109-134); speaker label matches"), log)
    return [{"gate": "steps [2] have no scene mapping", "status": "RESOLVED-REFERENCE",
             "datum": "seq 2 target 贊特海爾 1001029 -> scenes 10 -> 11 (YesNo, then cutscene); EObj 2001690 -> 7, 2001691 -> 9; officers seq1 -> 3/4/5 and seq2 -> 30/31/32 (former order-dp heads were shifted by one)",
             "evidence": [
                 {"label": "MEASURED", "ref": "data/story/scenes/66047.json scenes 3/4/5 Talk FLAMEOFFICER_000_900 / SERPENTOFFICER_000_901 / STORMOFFICER_000_902, scenes 30/31/32 the same three; scene 10 ZANTHAEL_000_130 + YesNo MANFST300_00511_Q1_000_1; scenes 7/9/11 the same Minfilia cutscene block"},
                 {"label": "MEASURED", "ref": "exd ENpcResident 1004883 不滅隊軍官, 1004884 雙蛇黨軍官, 1004885 黑渦團軍官, 1001029 贊特海爾"},
                 {"label": "REFERENCE", "ref": ref + " lines 46-75 (Actor/Eobject ids equal the client Lua defines), 109-143 (officers seq1/2, Actor5 seq2 -> Scene00010), 224-239 (Eobject0 -> 7, Eobject1 -> 9), 386-395 (10 -> 11)  [Sapphire 3.3, not TC 7.3]"},
                 {"label": "INFERRED", "ref": "the unnamed listeners 1004870/1004871/1004872/1004874/1006178 have no scene in Sapphire; their former order-dp heads were dropped"}],
             "live": "66047 seq 2 in 129 (海都): talk to 贊特海爾 1001029, expect scene 10 (yes/no) then 11 (cutscene)"}]


def q66412(d, log):
    s1, s2, s4 = step(d, 1), step(d, 2), step(d, 4)
    ref = SAP + "subquest/thanalan_east/GaiUsb507.cpp"
    for a, sc in ((1006345, 4), (1006346, 6), (1006347, 8), (1006348, 10)):
        put(s2, inter(66412, a, "talk", [sc], "reference", True, f"Sapphire Actor seq2 -> event action then Scene{sc:05d} (lines 147-190)"), log)
    drop(s4, 1006349, 47, "Sapphire: Scene00047 belongs to Actor17 不耐煩的車夫 1006362 in seq 4", log)
    for a, sc in ((1006349, 30), (1006344, 32), (1006350, 34), (1006351, 36)):
        put(s4, inter(66412, a, "talk", [sc], "reference", True, f"Sapphire Actor seq4 -> event action then Scene{sc:05d} (lines 217-275)"), log)
    put(s4, inter(66412, 1006362, "talk", [47], "reference", False, "Sapphire Actor17 seq4 -> Scene00047 (lines 199-212); scene 47 NPCB_000_031"), log)
    return [{"gate": "steps [2, 4] have no scene mapping", "status": "RESOLVED-REFERENCE",
             "datum": "seq 2 bodies 1006345/46/47/48 -> 4/6/8/10; seq 4 1006349 -> 30, 諾拉克希亞的遺體 1006344 -> 32, 1006350 -> 34, 1006351 -> 36; seq 4 車夫 1006362 -> 47 (was mis-bound to 1006349). Each body talk is preceded by an event action (EVENT_ACTION_PROCESS_LONG/MIDDLE/SHOR = 17/16/15 defined in the client Lua)",
             "evidence": [
                 {"label": "MEASURED", "ref": "data/story/scenes/66412.json defines ACTOR10-13 = 1006345-1006348, ACTOR18/19/24/25 = 1006349/1006344/1006350/1006351, EVENT_ACTION_PROCESS_* 15/16/17; IsAcceptEvent SEQ_2 / SEQ_4 lists exactly these actors with UI8AL/BH/BL/CH done-checks"},
                 {"label": "MEASURED", "ref": "exd ENpcResident 1006344 諾拉克希亞的遺體, 1006345-1006351 拂曉血盟成員的遺體"},
                 {"label": "REFERENCE", "ref": ref + " lines 54-83 (ids equal the client defines), 147-190 (Actor10-13 Seq2 -> Scene 4/6/8/10), 199-212 (Actor17), 217-275 (Actor18/19/24/25 Seq4 -> 30/32/34/36)  [Sapphire 3.3, not TC 7.3]"},
                 {"label": "INFERRED", "ref": "scenes 4-10 and 30-36 hold no talk lines in the client script (empty scenes after an event action); the order of bodies in seq 2 and the counter (UI8AL to 4) are from the Lua, the per-body action length from Sapphire"}],
             "live": "66412 seq 2 near 140 (-477,19,-370): examine one 拂曉血盟成員的遺體, record the event action and scene id (expect 4 for 1006345)"}]


def q66882(d, log):
    s2 = step(d, 2)
    for k in s2["kills"]:
        if k.get("bnpcBaseId") in (2853, 2877):
            k["nameEvidence"] = (k.get("nameEvidence") or "") + " | e27 gap-data-6: AkuTrack base %d + name 2670 at Level %s" % (k["bnpcBaseId"], (k.get("eventEnemy") or {}).get("levelRow"))
    return [{"gate": "event enemy BNpcBase 2853: name inferred, spawn membership and trigger unverified", "status": "PARTLY",
             "datum": "name: 2853 @ Level 4620255 and 2877 @ Level 4620257 -> BNpcName 2670 '不明身份的掠奪者' (corroborated); spawn membership/trigger OPEN",
             "evidence": [
                 {"label": "MEASURED", "ref": "Level 4620255 Object 2853 and 4620257 Object 2877, territory 140 (exd Level); exd BNpcName 2670 = '不明身份的掠奪者'"},
                 {"label": "INFERRED", "ref": AKU + ": base 2853 nid 2670 record 828255 0.0 m from Level 4620255 (+5 more <= 9.1 m); base 2877 nid 2670 record 25136700 0.0 m from Level 4620257 (+4 more <= 6.9 m)"},
                 {"label": "INFERRED", "ref": "Garland pairs 2853/2877 -> 2670 'Unknown Ravager' zone 42 (2853 also -> 3021 'Mysterious Assailant'; AkuTrack saw only 2670 at these rows)"},
                 {"label": "OPEN", "ref": "which interaction (指定地點 2003561 / EObj 2003562) spawns the group and how many kills count"}],
             "live": "66882 seq 2 at 140 (~158,54,-57): approach 指定地點 2003561, record when 不明身份的掠奪者 spawn (count, BNpcBase) and when seq 3 starts"}]


def q70058(d, log):
    s6 = step(d, 6)
    put(s6, inter(70058, 1039201, "talk", [24, 25], "order-dp", True,
                  "scene 24 is the only YesNoQuestBattle (QUESTBATTLE0=5061) with SYSTEM_100_900 level notice; scene 25 plays CUT_SCENE_CONTENT_21 after it"), log)
    nid = d["nativeId"]
    return [{"gate": "steps [6] have no scene mapping", "status": "CANDIDATE",
             "datum": "seq 6 talk 拉哈布雷亞 1039201 (territory 1053) -> scene 24 (QB 5061 prompt) -> 25 (cutscene)",
             "evidence": [
                 {"label": "MEASURED", "ref": "data/story/scenes/70058.json scene 24: SystemTalk SYSTEM_100_900 + YesNoQuestBattle QUESTBATTLE0=5061 (the only QB prompt); scene 25 PlayCutScene CUT_SCENE_CONTENT_21 (2873)"},
                 {"label": "MEASURED", "ref": TX(nid, 6, "SEQ_06") + " '無影拉哈布雷亞出現在冒險者面前。打倒無影拉哈布雷亞'; IsAcceptEvent SEQ_6 lists ACTOR5=1039201 first with a UI8AL done-check"},
                 {"label": "MEASURED", "ref": "exd ENpcResident 1039201 拉哈布雷亞"},
                 {"label": "INFERRED", "ref": "25 following 24 is from scene order only (24 returns nothing that selects 25)"}],
             "live": "70058 seq 6 in territory 1053: talk to 拉哈布雷亞 1039201, expect scene 24 (QB 5061 yes/no)"}]


WORK = {65624: q65624, 65684: q65684, 65792: q65792, 65856: q65856, 65900: q65900, 65992: q65992, 66047: q66047,
        66412: q66412, 66882: q66882, 70058: q70058}


OD = "are mapped by order alone (order-dp): measure in the client first"
GATES = {  # quest -> (exact definitions-e25d gates removed, gates added). Explicit so the checker can audit it.
    65624: (["steps [2] have no scene mapping"], [f"steps [2, 3] {OD}"]),
    65684: (["steps [5] have no scene mapping", f"steps [2, 4] {OD}"], [f"steps [2, 4, 5] {OD}"]),
    65792: (["event enemy BNpcBase 1390: name inferred, spawn membership and trigger unverified"],
            ["event enemy BNpcBase 1390: spawn membership and trigger unverified (name corroborated by AkuTrack position join)"]),
    65856: (["steps [3] have no scene mapping", f"steps [4, 6] {OD}"], [f"steps [2, 3, 4, 6] {OD}"]),
    65900: (["receiver has no placement", "kill target BNpcBase 363 has no BNpcName", "kill target BNpcBase 2844 has no BNpcName"], []),
    65992: (["steps [3, 5] have no scene mapping", f"steps [4] {OD}"], [f"steps [3, 4, 5] {OD}"]),
    66047: (["steps [2] have no scene mapping"], []),
    66412: (["steps [2, 4] have no scene mapping"], []),
    66882: (["event enemy BNpcBase 2853: name inferred, spawn membership and trigger unverified"],
            ["event enemy BNpcBase 2853: spawn membership and trigger unverified (name corroborated by AkuTrack position join)"]),
    70058: (["steps [6] have no scene mapping", f"steps [2, 3, 4, 5, 7] {OD}"], [f"steps [2, 3, 4, 5, 6, 7] {OD}"]),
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
           "selection": {"source": "work/codex/arr-base/quest-status.json", "filter": "status == OPEN and reason matches /%s/i" % GROUP_RE,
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
        (STAGE / f"{q}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        reg["quests"].append({"questId": q, "name": d0["name"], "file": f"{q}.json",
                              "results": [{"gate": r["gate"], "status": r["status"]} for r in res],
                              "remainingGates": d["gates"], "capabilities": d0["capabilities"], "closed": True})
    (STAGE / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    chk = (LANE / "check_gap_data_6.py").read_text(encoding="utf8")
    (STAGE / "check_gap_data_6.py").write_text(chk, encoding="utf8")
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
