"""E27 patch lane gap-data-5: corrected per-quest definitions for slice 5 of 6 of the MISSING DATA reason group.

Read-only on every source.  Writes a staged tree under --stage (outside the repo) and the unified diff
work/e27/lanes/gap-data-5/gap-data-5.patch (NEW files only, all under data/original-client/quests/e27-gap-data-5/).

  python -I -B -X utf8 build_gap_data_5.py --stage <scratch dir>
"""
from __future__ import annotations

import argparse
import copy
import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LANE = "gap-data-5"
OUTREL = "data/original-client/quests/e27-gap-data-5"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.dont_write_bytecode = True
from local_excel import read_sheet  # noqa: E402

SERVED = ["cutscene", "guild-join", "hand-over", "scene-zone-move"]   # HEAD work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES (same list as lanes gap-data-1/2)
AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
AKU_PAIRS = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/bnpc_base_name_id_membership.csv"
RANK = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1, 'none': 0}   # work/e25c/tools/scene_event_order.py:354
NEED_TYPES = ("accept", "talk", "report", "deliver-item", "accept-and-complete", "interact-eobj", "investigate", "quest-battle", "guild-join-dialogue")
COVERED = {65992: "work/e27/lanes/class-ACN/class-ACN.patch -> data/original-client/quests/e27-class-ACN/register.json blocked[questId 65992] (full issuer/receiver/step entry)",
           66611: "work/e27/lanes/job-BLM/0001-job-BLM-quest-definitions-and-checker.patch -> data/original-client/quests/e27-job-BLM/66611.json"}


def J(p):
    return json.loads((ROOT / p).read_text("utf-8"))


def selection():
    st = J("work/codex/arr-base/quest-status.json")
    pat = re.compile(r"no scene mapping|no BNpcName|not placed|spawn group|placement|without", re.I)   # same predicate as gap-data-1/2
    grp = sorted([e for e in st if e["status"] != "等實機" and pat.search(e.get("reason", ""))], key=lambda e: e["id"])
    return grp, [e for i, e in enumerate(grp) if i % 6 == 4]


def listener_raw(q):
    for f in ["data/original-client/quests/msq-arr.json"] + sorted(glob.glob(str(ROOT / "data/original-client/quests/class-*.json"))):
        d = json.loads(Path(f if Path(f).is_absolute() else ROOT / f).read_text("utf-8"))
        for x in d["quests"]:
            if x.get("questId") == q:
                return Path(f).name, x.get("listenerParamsRaw") or []
    return None, []


def lrow(raw, actor, seq):
    for r in raw:
        if r["listener"] == actor and r["actorSpawnSeq"] == seq:
            return r["index"]
    return None


def story(q):
    return J("data/story/scenes/%d.json" % q)


def scene_doc(sto, n):
    """minimal scene doc from the decoded script (same keys as scenes/<id>.json scene entries)"""
    sc = next(s for s in sto["scenes"] if s["scene"] == n)
    steps = sc["steps"]
    meth = [s.get("method") for s in steps]
    sp = []
    for s in steps:
        if s.get("speakerKey") and s["speakerKey"] not in sp:
            sp.append(s["speakerKey"])
    qb = None
    if "YesNoQuestBattle" in meth:
        d = sto["defines"].get("QUESTBATTLE0", {})
        qb = dict(define="QUESTBATTLE0", questBattleId=d.get("value"), label="client-lua-static (YesNoQuestBattle define) + client-sheet (QuestBattle row)")
    talk = sum(1 for s in steps if s["kind"] == "talk")
    empty = all(s["kind"] == "return" for s in steps)
    role = ("empty-handler" if empty else "quest-battle-prompt" if qb else "trade" if "NpcTrade" in meth
            else "cutscene" if "PlayCutScene" in meth and not talk else "reward" if "QuestReward" in meth else "talk")
    return dict(scene=n, role=role, isCutscene="PlayCutScene" in meth, cutscenes=[], hasFade=any(m in ("FadeOut", "FadeIn") for m in meth if m),
                handsOverItems="NpcTrade" in meth, startsQuestBattle=qb, speakers=sp, talkLines=talk, empty=empty,
                e27Built="data/story/scenes/%d.json scene %d (lines %s)" % (sto["questId"], n, sc.get("lines")))


# ------------------------------------------------------------------------------------------------ per-quest corrections
# interaction edit: (seq, actorId, define, scenes, playPlan-after rules, completesStep, startsQB?, confidence, basis)
# playPlan entries: (scene, playAfter, when) ; when = None or dict
AFTER_ANY = dict(returnIndex=None, op="any", value=None, meaning="after the previous scene returns")
TRADE_OK = dict(returnIndex=0, op="==", value=1, meaning="hand-over confirmed (ret#NpcTrade == 1 in the Lua)")

def I(seq, actor, define, scenes, plan=None, cs=False, conf="order-exact", basis=(), trigger="talk", nxt=None):
    return dict(seq=seq, actor=actor, define=define, scenes=list(scenes), plan=plan, cs=cs, conf=conf, basis=list(basis), trigger=trigger, nxt=nxt)


CHAIN = "MEASURED data/story/scenes/{q}.json hooks.IsAcceptEvent order"
SPK = "INFERRED speaker key {k} = {n} (target param 1 of every Talk in the scene)"

EDITS = {
    65682: dict(
        replace=[I(6, 1010242, "ACTOR5", [43], conf="order-dp", basis=["e27: scene 48 removed (it belongs to seq 7 ACTOR6)"]),
                 I(7, 1010237, "ACTOR6", [48], cs=True, conf="join", nxt=8,
                   basis=[CHAIN.format(q=65682) + ": SEQ_7 = ACTOR6, EOBJECT3, ACTOR7, EOBJECT4, ACTOR0; SEQ_6 = ACTOR0, ACTOR2, ACTOR5, EOBJECT1, EOBJECT2",
                          SPK.format(k="JACKE", n="賈可 (ACTOR6 1010237 = 賈可 at 莫拉比造船廠, ToDo 在莫拉比造船廠和賈可會合)"),
                          "MEASURED scene 48 text: 你來了啊，我們都搞定了 ... 用準備好的船前往魔鬼海域 + YesNoQuestBattle(QUESTBATTLE0 = 93); scene 54 (seq 7 ACTOR0 guild 賈可) points the player to 莫拉比造船廠",
                          "INFERRED seq 7 completes on QB 93 victory, not on the prompt"])]),
    65856: dict(
        replace=[I(2, 1002947, "ACTOR1", [15], conf="join", basis=[CHAIN.format(q=65856) + ": SEQ_2 ... ACTOR1 last", SPK.format(k="WYSTAN", n="維斯坦"), "MEASURED scene 15 text: 把「可愛的生薑餅乾」交給孩子們 (repeat while seq 2)"]),
                 I(3, 1002947, "ACTOR1", [16], cs=True, conf="join", nxt=4,
                   basis=["MEASURED scene 16 text: 辛苦了，謝謝你。孩子們已經回家去了 ... 就來希拉狄哈遺跡吧！ (after all four children took the cookies)", SPK.format(k="WYSTAN", n="維斯坦 ACTOR1 1002947"),
                          "MEASURED seq 1 and seq 3 are not in the IsAcceptEvent chain (plain talk listeners); scene 16 creates ACTOR15/ACTOR16 itself (the 銅刃團 sentries), so it is not the ACTOR7 1002952 scene"]),
                 I(4, 1002955, "ACTOR6", [17], cs=True, conf="order-exact", nxt=5,
                   basis=[CHAIN.format(q=65856) + ": SEQ_4 = ACTOR6, ACTOR7..ACTOR12, EOBJECT0 (scenes 17..24)", "MEASURED scene 17 = YesNoQuestBattle(QUESTBATTLE0 = 18) only", "INFERRED seq 4 advances on QB 18 entry/victory"]),
                 I(4, 1002952, "ACTOR7", [18], conf="order-exact", basis=["e27: was scene 16 + QB 18 (structure); scene 18 is the empty handler after ACTOR6's scene 17"])]),
    66057: dict(
        replace=[I(2, 1006567, "ACTOR7", [11, 12, 13], conf="join", basis=[SPK.format(k="IMPERIALSOLDIER_A", n="帝國軍十夫長 (three emote outcomes)")], trigger="talk"),
                 I(2, 1007537, "ACTOR5", [14], conf="join", basis=[SPK.format(k="CID", n="希德")]),
                 I(2, 1006531, "ACTOR6", [15], conf="join", basis=[SPK.format(k="GLAUMUNT", n="格拉烏蒙特")]),
                 I(2, 1007614, "ACTOR8", [16], conf="order-exact", basis=["empty handler between GLAUMUNT 15 and IMPERIALSOLDIER_B 17"]),
                 I(2, 1006568, "ACTOR9", [17, 18, 19], conf="join", basis=[SPK.format(k="IMPERIALSOLDIER_B", n="帝國軍運輸兵")]),
                 I(2, 1006569, "ACTOR10", [20, 21, 22], conf="join", basis=[SPK.format(k="IMPERIALSOLDIER_C", n="帝國軍警備兵")]),
                 I(3, 1007611, "ACTOR11", [23, 24, 25], conf="join", basis=[SPK.format(k="IMPERIALSOLDIER_D", n="帝國軍百夫長")]),
                 I(3, 1007537, "ACTOR5", [26], conf="join", basis=[SPK.format(k="CID", n="希德")]),
                 I(3, 1006531, "ACTOR6", [27], conf="join", basis=[SPK.format(k="GLAUMUNT", n="格拉烏蒙特")]),
                 I(3, 1007614, "ACTOR8", [28], conf="order-exact", basis=["empty handler after GLAUMUNT 27"]),
                 I(4, 1006562, "ACTOR12", [29, 30], plan=[(29, None, None), (30, 29, TRADE_OK)], cs=True, conf="join", nxt=5,
                   basis=[CHAIN.format(q=66057) + ": SEQ_4 = ACTOR12, ACTOR5, ACTOR6, ACTOR8", SPK.format(k="BIGGS", n="畢格斯 ACTOR12 1006562"),
                          "MEASURED scene 29: Talk + SetNpcTradeItem/NpcTrade, return result 10 when ret#10 == 1; scene 30 is the follow-up event scene (CreateCharacter LOC_ACTOR1/2)",
                          "MEASURED ToDo 將〔…〕交給畢格斯 (ITEM0 2000773)"]),
                 I(4, 1007537, "ACTOR5", [31], conf="join", basis=[SPK.format(k="CID", n="希德")]),
                 I(4, 1006531, "ACTOR6", [32], conf="join", basis=[SPK.format(k="GLAUMUNT", n="格拉烏蒙特"), "e27: QB 65 removed from this scene (it is on scene 35)"]),
                 I(4, 1007614, "ACTOR8", [33], conf="order-exact", basis=["empty handler after GLAUMUNT 32"]),
                 I(5, 2002376, "EOBJECT0", [34, 35], plan=[(34, None, None), (35, 34, AFTER_ANY)], cs=True, conf="order-exact", trigger="interact-eobj", nxt=6,
                   basis=[CHAIN.format(q=66057) + ": SEQ_5 = EOBJECT0 (two branches), ACTOR5, ACTOR6, ACTOR13, ACTOR14", "MEASURED scene 35 = YesNoQuestBattle(QUESTBATTLE0 = 65) + Skip + FadeOut"]),
                 I(5, 1007537, "ACTOR5", [36], conf="join", basis=[SPK.format(k="CID", n="希德")]),
                 I(5, 1006531, "ACTOR6", [37], conf="join", basis=[SPK.format(k="GLAUMUNT", n="格拉烏蒙特")]),
                 I(5, 1007694, "ACTOR13", [38], conf="order-exact", basis=["empty handler"]),
                 I(5, 1007696, "ACTOR14", [39], conf="order-exact", basis=["empty handler"])]),
    66196: dict(
        replace=[I(4, 1004621, "ACTOR1", [11], cs=True, conf="order-dp", nxt=5,
                   basis=[CHAIN.format(q=66196) + ": SEQ_4 = ACTOR1 (accepted while UI8AL < 1), EOBJECT0", "MEASURED scene 11 is an empty handler, scene 12 (EOBJECT0) the cutscene CUT_SCENE_04_SEA/FST/WIL",
                          "MEASURED data/original-client/npcs/130.json: EObj 2001854 instance 4217237 at [23.09, 7.0, -86.29] and 佩恩特德・梅薩 1004621 instance 4088929 at [23.12, 6.97, -86.50], both layer QST_ManFst205",
                          "INFERRED which of the two co-located listeners advances seq 4 is OPEN"])]),
    66448: dict(
        replace=[I(2, 1006384, "ACTOR0", [3], cs=True, conf="join", nxt=3, basis=[SPK.format(k="HAURCHEFANT", n="奧爾什方"), "e27: scene 4 and QB 60 removed (scene 4 is spoken by HOURLINET)"]),
                 I(3, 1006416, "ACTOR2", [4], cs=True, conf="join", nxt=255,
                   basis=[CHAIN.format(q=66448) + ": SEQ_3 starts with ACTOR2 (accepted while UI8AL < 1)", SPK.format(k="HOURLINET", n="烏爾利內 ACTOR2 1006416 (ToDo 和烏爾利內對話)"),
                          "MEASURED scene 4 = Talk HOURLINET + YesNoQuestBattle(QUESTBATTLE0 = 60)", "MEASURED Quest 66448 QuestListenerParams[2]: listener 1006416 ActorSpawnSeq 3",
                          "INFERRED seq 3 completes on QB 60 victory"])],),
    66995: dict(
        replace=[I(4, 1009087, "ACTOR10", [18, 19], plan=[(18, None, None), (19, 18, AFTER_ANY)], cs=True, conf="join", nxt=5, basis=[SPK.format(k="CAVALRYMAN01459", n="狄蘭達爾家的騎兵"), "MEASURED scene 19 = BeginCutScene/PlayCutScene/EndCutScene"]),
                 I(4, 1009082, "ACTOR3", [20]), I(4, 1009083, "ACTOR4", [21]), I(4, 1009084, "ACTOR5", [22]), I(4, 1009085, "ACTOR6", [23]), I(4, 1009086, "ACTOR7", [24]),
                 I(4, 1006481, "ACTOR8", [25], conf="join", basis=[SPK.format(k="LANCEFER", n="ACTOR8 1006481")]),
                 I(4, 1006480, "ACTOR9", [26], conf="join", basis=[SPK.format(k="OURDILIC", n="ACTOR9 1006480")]),
                 I(4, 1009088, "ACTOR11", [27]),
                 I(4, 1009081, "ACTOR2", [28], conf="join", basis=[SPK.format(k="MERCHANT01459", n="遇襲的商人 1009081")]),
                 I(5, 1009087, "ACTOR10", [29], cs=True, conf="join", nxt=6,
                   basis=[CHAIN.format(q=66995) + ": SEQ_4 and SEQ_5 have the same ten listeners in the same order (ACTOR10, ACTOR3..7, ACTOR8, ACTOR9, ACTOR11, ACTOR2) = scenes 18/19..28 and 29..38",
                          SPK.format(k="CAVALRYMAN01459", n="狄蘭達爾家的騎兵 ACTOR10 1009087 (ToDo 再次和狄蘭達爾家的騎兵對話)"),
                          "MEASURED scene 29 text: 剛才有個女人消失在了大冰壁中？"]),
                 I(5, 1009082, "ACTOR3", [30]), I(5, 1009083, "ACTOR4", [31]), I(5, 1009084, "ACTOR5", [32]), I(5, 1009085, "ACTOR6", [33]), I(5, 1009086, "ACTOR7", [34]),
                 I(5, 1006481, "ACTOR8", [35], conf="join", basis=[SPK.format(k="LANCEFER", n="ACTOR8 1006481")]),
                 I(5, 1006480, "ACTOR9", [36], conf="join", basis=[SPK.format(k="OURDILIC", n="ACTOR9 1006480")]),
                 I(5, 1009088, "ACTOR11", [37]),
                 I(5, 1009081, "ACTOR2", [38], conf="join", basis=[SPK.format(k="MERCHANT01459", n="遇襲的商人 1009081")])]),
}

# kill-name bindings: (q, seq, listenerIndex, base, levelRow, nameId, [AkuTrack observation (uuid prefix, page offset, item index, distance m)])
KILLS = [
    (65613, 5, 22, 726, 5040708, 3182, [("4266402bbbc98f26", 670000, 3748, 0.03), ("796dd596744a2023", 955000, 2828, 3.23)]),
    (65768, 1, 2, 3572, 5330180, 3166, []),
    (65768, 3, 8, 3573, 5330182, 3166, [("3771fb4fb40b712a", 950000, 3015, 0.03)]),
    (65768, 5, 15, 3572, 5330171, 3166, [("bd086911238c9fef", 1045000, 1731, 0.03), ("82682d9488e358fd", 1100000, 49, 4.86)]),
    (65768, 7, 22, 3573, 5330175, 3166, []),
    (65768, 9, 29, 3572, 5330179, 3166, [("72d99f830b5adaf1", 1035000, 4558, 0.02), ("9d614c45ab4625d3", 1550000, 3250, 4.51)]),
    (65900, 2, 3, 363, 5589283, 3332, [("5b8f97061b57eb91", 475000, 3438, 4.64)]),
    (65900, 2, 4, 372, 5589284, 3332, [("c97248e02cc1d892", 475000, 3439, 2.63), ("1024363f91aa5319", 1290000, 3336, 2.65)]),
    (65900, 2, 5, 364, 5589285, 3332, [("783bfe2dd1d4d008", 1040000, 982, 0.0)]),
    (65900, 2, 6, 2844, 5589286, 3333, [("4c4ffc414fef264c", 315000, 62, 0.0), ("f1f09b8f667910cb", 1225000, 4951, 0.02), ("d298e8e5a085a976", 1180000, 3079, 1.28)]),
]
AKU_PAIR_ROWS = {726: "726,3182 (3 obs, territory 155; base 726 also pairs with 652/1989/2229/4296)", 3572: "3572,3166 (4 obs, territories 137/180; no other name for base 3572)",
                 3573: "3573,3166 (1 obs, territory 135; no other name for base 3573)", 363: "363,3332 (1 obs, territory 145; base 363 also pairs with 331/1997)",
                 372: "372,3332 (2 obs, territory 145; no other name)", 364: "364,3332 (1 obs, territory 145; base 364 also pairs with 333)",
                 2844: "2844,3333 (3 obs, territory 145; base 2844 also pairs with 2729/2737 in territory 138)"}

# receiver / issuer placements (q, role, id, kind, levelRow, npcsFile, npcsIndexKey)
PLACE = [
    (65768, "receiver", 2004932, "EObj", 5327295, "data/original-client/npcs/134.json"),
    (65900, "receiver", 1010849, "ENpcResident", 5580513, "data/original-client/npcs/145.json"),
]


def level_rows(rows):
    s = read_sheet(EXD, "Level", row_ids=set(rows))
    return s.rows


def names(sheet, ids):
    return {k: v["Column0"] for k, v in read_sheet(EXD, sheet, row_ids=set(ids)).rows.items()}


def make_inter_def(sto, e, actor_name):
    sd = [scene_doc(sto, n) for n in e["scenes"]]
    plan = [dict(scene=a, playAfter=b, when=c) for a, b, c in e["plan"]] if e["plan"] else [dict(scene=e["scenes"][0], playAfter=None, when=None)]
    qb = next((s["startsQuestBattle"] for s in sd if s["startsQuestBattle"]), None)
    return dict(actorId=e["actor"], actorName=actor_name, trigger=e["trigger"], headScene=e["scenes"][0], confidence=e["conf"], playPlan=plan,
                hasCutscene=any(s["isCutscene"] for s in sd), handsOverItems=any(s["handsOverItems"] for s in sd), tradeItems=[],
                startsQuestBattle=qb, completesStep=e["cs"], e27Basis=e["basis"] or ["INFERRED " + CHAIN.format(q=sto["questId"])[9:] + " (empty handler slot)"]), sd, plan, qb


def readiness(rec, inters):
    miss, weak = [], []
    for st in rec["steps"]:
        if st["type"] not in NEED_TYPES:
            continue
        ms = [m for m in inters if m["sequence"] == st["seq"] and m.get("completesStep")]
        if st["type"] == "quest-battle":
            ms = [m for m in inters if m.get("startsQuestBattle") or m.get("trigger") == "duty-entry"]
            if not ms:
                miss.append(st["seq"])
            elif max(RANK.get(m["confidence"], 0) for m in ms) < 2:
                weak.append(st["seq"])
            continue
        tg = set() if st["seq"] == 0 else ({t["enpcBaseId"] for t in st["targetEnpc"]} or ({t["eobjId"] for t in st["targetEobj"]} if st["type"] == "interact-eobj" else set()))
        have = {m["actor"]["id"] for m in ms}
        if not ms or (tg - have and st["seq"] != 0):
            miss.append(st["seq"])
        elif min(max(RANK.get(m["confidence"], 0) for m in ms if m["actor"]["id"] == a) for a in (have if st["seq"] == 0 else tg)) < 2:
            weak.append(st["seq"])
    return miss, weak


def build(stage: Path):
    grp, sl = selection()
    defs = {x["questId"]: x for x in J("data/original-client/quests/definitions-e25d.json")["quests"]}
    status = {e["id"]: e for e in J("work/codex/arr-base/quest-status.json")}
    work = [e["id"] for e in sl if e["id"] not in COVERED]
    LV = level_rows([k[4] for k in KILLS] + [p[4] for p in PLACE] + [5040710])
    BN = names("BNpcName", {k[5] for k in KILLS})
    out, scenes_out = {}, {}
    for q in work:
        r = copy.deepcopy(defs[q])
        r["e27"] = dict(lane=LANE, reasonGroup="MISSING DATA", sourceDefinition="data/original-client/quests/definitions-e25d.json questId %d" % q,
                        sourceSceneMap="data/original-client/quests/%s" % r["sceneMapFile"], codexReason=status[q]["reason"], gatesBefore=list(r.get("gates") or []),
                        resolved=[], corrections=[], remainingGates=[], open=[], liveCheck=[], status="held", registrable=False)
        out[q] = r

    # ---------------- kills
    for q, seq, li, base, row, nid, obs in KILLS:
        r = out[q]
        lvr = LV[row]
        pos = [round(lvr["Column%d" % i], 3) for i in range(3)]
        st = next(s for s in r["steps"] if s["seq"] == seq)
        ev = [dict(label="MEASURED", source="Quest %d QuestListenerParams[%d]: Listener %d, ConditionType 3, ConditionValue %d, ActorSpawnSeq %d (%s listenerParamsRaw)" % (q, li, base, row, seq, listener_raw(q)[0])),
              dict(label="MEASURED", source="TC Level row %d: Object %d, Territory %d, Type %d, position %s" % (row, base, lvr["Column8"], lvr["Column9"], pos)),
              dict(label="MEASURED", source="TC BNpcName row %d = %s" % (nid, BN[nid]))]
        if obs:
            ev.append(dict(label="INFERRED", source="%s: BattleNpc base_id %d, nid %d observed %s (community observation rows, _TW_7_3_verified false)" % (
                AKU, base, nid, "; ".join("uuid %s page offset %s item %s at %.2f m from the Level row" % o for o in obs))))
        else:
            ev.append(dict(label="INFERRED", source="no observation at this Level row; same BNpcBase %d, same quest, sibling rows of this quest are observed with name %d" % (base, nid)))
        ev.append(dict(label="INFERRED", source="%s row %s" % (AKU_PAIRS, AKU_PAIR_ROWS[base])))
        tmpl = next((k for k in st["kills"] if k["bnpcBaseId"] == base), None)
        newk = copy.deepcopy(tmpl) if tmpl else dict(qty=0, qtySource="script counter max (Lua GetTodoArgs)", todoIndex=255, counter=None, spawnTerritories=[])
        newk.update(bnpcNameId=nid, name=BN[nid], bnpcBaseId=base, nameEvidence="e27 gap-data-5: " + "; ".join("%s %s" % (e["label"], e["source"]) for e in ev[2:]),
                    spawnTerritories=[lvr["Column8"]],
                    eventEnemy=dict(levelRow=row, placement=dict(levelId=row, territoryId=lvr["Column8"], mapId=lvr["Column7"], position=pos, yaw=round(lvr["Column3"], 4),
                                                                 radius=lvr["Column4"], levelType=lvr["Column9"], object=base, eventId=lvr["Column6"]),
                                    evidence="client-sheet listener (QuestListenerParams[%d]) + Level row" % li))
        r["e27"]["resolved"].append(dict(id="kill-%d-L%d" % (seq, row), kind="kill-name", seq=seq, listenerIndex=li, bnpcBaseId=base, levelRow=row, territoryId=lvr["Column8"],
                                         position=pos, bnpcNameId=nid, name=BN[nid], label="INFERRED", evidence=ev,
                                         observations=[dict(uuidPrefix=o[0], pageOffset=o[1], itemIndex=o[2], distanceM=o[3]) for o in obs]))
        st.setdefault("_e27kills", []).append(newk)
    for q, r in out.items():
        for st in r["steps"]:
            if "_e27kills" in st:
                old = [(k["bnpcBaseId"], (k.get("eventEnemy") or {}).get("levelRow"), k.get("bnpcNameId")) for k in st["kills"]]
                keep = [k for k in st["kills"] if not k.get("eventEnemy") and k["bnpcBaseId"] not in {x["bnpcBaseId"] for x in st["_e27kills"]}]
                st["kills"] = keep + st.pop("_e27kills")
                new = [(k["bnpcBaseId"], (k.get("eventEnemy") or {}).get("levelRow"), k.get("bnpcNameId")) for k in st["kills"]]
                if old != new:
                    r["e27"]["corrections"].append(dict(kind="kill-list", seq=st["seq"], before=old, after=new,
                                                        why="one kill entry per QuestListenerParams enemy row of this sequence; definitions-e25d repeated or mis-assigned Level rows and left names null"))

    # ---------------- placements
    for q, role, aid, kind, row, npcf in PLACE:
        r = out[q]
        lvr = LV[row]
        pos = [round(lvr["Column%d" % i], 3) for i in range(3)]
        npcs = J(npcf)
        hit = [x for x in (npcs["eobjs"] if kind == "EObj" else npcs["npcs"]) if x.get("eobjBaseId" if kind == "EObj" else "enpcBaseId") == aid and x.get("instanceId") == row]
        assert hit, (q, aid, row)
        h = hit[0]
        nm = names("EObjName" if kind == "EObj" else "ENpcResident", [aid])[aid]
        before = copy.deepcopy(r[role])
        r[role].update(territoryId=lvr["Column8"], levelRow=row, position=pos, evidence="client-sheet")
        if kind == "EObj":
            r[role]["kind"] = "EObj"
            r[role]["eobjId"] = aid
        if not r[role].get("name"):
            r[role]["name"] = nm
        r["e27"]["resolved"].append(dict(id="%s-placement" % role, kind="%s-placement" % role, actorId=aid, actorKind=kind, levelRow=row, territoryId=lvr["Column8"], position=pos,
                                         label="MEASURED", before=before,
                                         evidence=[dict(label="MEASURED", source="TC Level row %d: Object %d, Territory %d, Type %d, position %s" % (row, aid, lvr["Column8"], lvr["Column9"], pos)),
                                                   dict(label="MEASURED", source="%s %s instance %d, layer %s, position %s (front territory table)" % (npcf, "eobjs" if kind == "EObj" else "npcs", row, h.get("layer"), h.get("position"))),
                                                   dict(label="MEASURED", source="TC %s row %d = %s" % ("EObjName" if kind == "EObj" else "ENpcResident", aid, nm))]
                                         + ([dict(label="MEASURED", source="work/e25d/tools/build_playable_e25d.py:285 looks the receiver up in the ENpc placement index only, so an EObj receiver always fails; the datum was present")] if kind == "EObj" else
                                            [dict(label="MEASURED", source="definitions-e25d receiver had territoryId/levelRow/position null (evidence unknown); the Level row whose Object is %d exists in the quest layer QST_GaiUse502" % aid)])))

    # ---------------- scene edits
    for q, ed in EDITS.items():
        if q not in out:
            continue
        r = out[q]
        sto = story(q)
        _, raw = listener_raw(q)
        smap = J("data/original-client/quests/%s" % r["sceneMapFile"])
        sm = copy.deepcopy(smap)
        en = names("ENpcResident", [e["actor"] for e in ed["replace"] if e["actor"] < 2000000])
        en.update(names("EObjName", [e["actor"] for e in ed["replace"] if e["actor"] >= 2000000]))
        for e in ed["replace"]:
            seq = e["seq"]
            st = next(s for s in r["steps"] if s["seq"] == seq)
            idef, sd, plan, qb = make_inter_def(sto, e, en.get(e["actor"]) or None)
            before = [dict(actorId=m["actorId"], headScene=m["headScene"], confidence=m["confidence"], completesStep=m["completesStep"]) for m in st["interactions"] if m["actorId"] == e["actor"]]
            st["interactions"] = [m for m in st["interactions"] if m["actorId"] != e["actor"]] + [idef]
            st["interactions"].sort(key=lambda m: m["headScene"])
            # drop the reassigned scenes from any other interaction of the same quest (one scene, one listener)
            for s2 in r["steps"]:
                for m in s2["interactions"]:
                    if m is idef:
                        continue
                    if m["headScene"] in e["scenes"] and not (s2["seq"] == seq and m["actorId"] == e["actor"]):
                        r["e27"]["corrections"].append(dict(kind="scene-conflict", seq=s2["seq"], actorId=m["actorId"], headScene=m["headScene"], note="scene now assigned to seq %d actor %d; definitions-e25d entry kept but marked" % (seq, e["actor"])))
                        m["e27SceneReassigned"] = True
            old = [m for m in sm["interactions"] if m["sequence"] == seq and m["actor"]["id"] == e["actor"]]
            actor = dict(id=e["actor"], define=e["define"], name=en.get(e["actor"]) or None, listenerKind="eobj" if e["actor"] >= 2000000 else "npc",
                         listenerRow=lrow(raw, e["actor"], seq) if lrow(raw, e["actor"], seq) is not None else (old[0]["actor"].get("listenerRow") if old else None), condition=None)
            new = dict(sequence=seq, actor=actor, trigger=e["trigger"], stepType=st["type"], headScene=e["scenes"][0], scenes=sd, confidence=e["conf"],
                       basis=["e27-gap-data-5"] + e["basis"], completesStep=e["cs"], nextSequenceOnComplete=e["nxt"], playPlan=plan,
                       hasCutscene=any(s["isCutscene"] for s in sd), needsFadeOrZoneMove=any(s["hasFade"] for s in sd), handsOverItems=any(s["handsOverItems"] for s in sd),
                       tradeItems=[], startsQuestBattle=qb, label="client-sheet (slot) + client-lua-static (scene) + INFERRED (alignment, e27 gap-data-5)")
            for m in sm["interactions"]:
                if m in old:
                    continue
                keep = [s for s in m["scenes"] if s["scene"] not in e["scenes"]]
                if len(keep) != len(m["scenes"]):
                    r["e27"]["corrections"].append(dict(kind="scene-moved", fromSeq=m["sequence"], fromActor=m["actor"]["id"], scenes=[s["scene"] for s in m["scenes"] if s["scene"] in e["scenes"]], toSeq=seq, toActor=e["actor"]))
                    m["scenes"] = keep
                    m["playPlan"] = [p for p in m.get("playPlan", []) if p["scene"] not in e["scenes"]]
                    if keep:
                        m["headScene"] = keep[0]["scene"]
                        if not any(s.get("startsQuestBattle") for s in keep):
                            m["startsQuestBattle"] = None
                    m.setdefault("basis", []).append("e27-gap-data-5: scene(s) moved to seq %d actor %d" % (seq, e["actor"]))
            sm["interactions"] = [m for m in sm["interactions"] if m not in old and m["scenes"]] + [new]
            sm["noScene"] = [n for n in sm["noScene"] if not (n["sequence"] == seq and n["actor"]["id"] == e["actor"])]
            r["e27"]["corrections"].append(dict(kind="interaction", seq=seq, actorId=e["actor"], define=e["define"], before=before, after=dict(scenes=e["scenes"], confidence=e["conf"], completesStep=e["cs"], startsQuestBattle=(qb or {}).get("questBattleId"))))
        # definitions side: drop interactions whose scene moved elsewhere
        for s2 in r["steps"]:
            s2["interactions"] = [m for m in s2["interactions"] if not m.pop("e27SceneReassigned", False)]
        sm["interactions"].sort(key=lambda m: (m["sequence"] == 255, m["sequence"], m["headScene"]))
        used = {s["scene"] for m in sm["interactions"] for s in m["scenes"]}
        sm["unusedScenes"] = [u for u in sm["unusedScenes"] if u["scene"] not in used]
        mb, wb = readiness(defs[q], smap["interactions"])
        assert (mb, wb) == (smap["readiness"]["stepsWithoutMapping"], smap["readiness"]["stepsWithOrderDpOnly"]), ("readiness rule mismatch", q, mb, wb, smap["readiness"])
        miss, weak = readiness(r, sm["interactions"])
        sm["readinessBefore"] = smap["readiness"]
        sm["readiness"] = dict(stepsWithoutMapping=miss, stepsWithOrderDpOnly=weak, mappedForPlay=not miss and not weak, mappedButUnconfirmed=not miss and bool(weak))
        sm["e27"] = dict(lane=LANE, source="data/original-client/quests/%s" % r["sceneMapFile"], rule="readiness recomputed with the rule of work/e25c/tools/scene_event_order.py:533-553 (checked to reproduce the source readiness first)")
        scenes_out[q] = sm
        r["sceneMapFile"] = "e27-gap-data-5/scenes/%d.json" % q
        r["e27"]["sceneReadiness"] = dict(before=smap["readiness"], after=sm["readiness"])

    # ---------------- gates
    for q, r in out.items():
        g = list(r.get("gates") or [])
        res_kill = {k[3] for k in KILLS if k[0] == q}
        g = [x for x in g if not (re.match(r"kill target BNpcBase (\d+) has no BNpcName", x) and int(re.match(r"kill target BNpcBase (\d+)", x).group(1)) in res_kill)]
        g = [x for x in g if not any(x.startswith("%s has no placement" % p[1]) or ("%s ENpc %d" % (p[1], p[2])) in x for p in PLACE if p[0] == q)]
        if q in scenes_out:
            rd = scenes_out[q]["readiness"]
            g = [x for x in g if "have no scene mapping" not in x and "are mapped by order alone" not in x]
            if rd["stepsWithoutMapping"]:
                g.append("steps %s have no scene mapping" % rd["stepsWithoutMapping"])
            if rd["stepsWithOrderDpOnly"]:
                g.append("steps %s are mapped by order alone (order-dp): measure in the client first" % rd["stepsWithOrderDpOnly"])
            # quest battle entry gates: re-evaluate on the new map
            for b in r.get("questBattles") or []:
                bid = b.get("questBattleId")
                ms = [m for m in scenes_out[q]["interactions"] if (m.get("startsQuestBattle") or {}).get("questBattleId") == bid]
                g = [x for x in g if not x.startswith("quest battle %s:" % bid)]
                if not ms:
                    g.append("quest battle %s: no entry interaction aligned" % bid)
                elif max(RANK.get(m["confidence"], 0) for m in ms) < 2:
                    g.append("quest battle %s: entry only at order-dp (owner check)" % bid)
        r["gates"] = g
        r["e27"]["remainingGates"] = g
        r["e27"]["missingCapabilities"] = sorted(set(r.get("capabilities") or []) - set(SERVED))
        r["e27"]["frontServedCapabilities"] = SERVED
    return grp, sl, work, out, scenes_out


OPEN = {
    65613: (["seq 3 (four EObj footprints) is still order-dp; the event-enemy trigger and death credit of the two harriers (Level 5040708 / 5040710) are not measured",
             "name 3182 for base 726 at Level 5040708 rests on two community observations (INFERRED)"],
            [dict(quest=65613, step=5, watch="when the two harriers appear near Level 5040708/5040710 in 庫爾札斯中央高地, read both nameplates (憎恨異端者?) and whether each kill advances the step")]),
    65682: (["the exact head scene of seq 7 (46/47 empty handlers before 48) and whether QB 93 victory or the prompt moves seq 7 -> 8 are OPEN", "steps 1, 3, 5 order-dp and the K2 kill rule at seq 4 are unchanged"],
            [dict(quest=65682, step=7, watch="talk to 賈可 at 莫拉比造船廠 with seq 7: record the event scene number (expect 48 with the quest-battle prompt) and the sequence after QB 93")]),
    65768: (["names at Level 5330180 (territory 134) and 5330175 (139) have no observation (INFERRED from the same base)", "steps 4, 6, 8, 10 order-dp and the K2 kill rule are unchanged"],
            [dict(quest=65768, step=1, watch="at 德內維爾關 (territory 134) talk to 形跡可疑的送貨員 and read the nameplate of the enemy that appears at Level 5330180 (expect 帝國陰影)")]),
    65856: (["whether QB 18 entry or victory advances seq 4 -> 5, and the scenes of ACTOR8..ACTOR12 / EOBJECT0 at seq 4 (18..24 by order) are OPEN"],
            [dict(quest=65856, step=3, watch="after the 4th cookie, talk to 維斯坦 (1002947): expect the long scene 16 ending with 就來希拉狄哈遺跡吧 and the journal moving to 再次和維斯坦對話")]),
    65900: (["names rest on community observations (INFERRED)", "the K2 kill rule at seq 2 (talk 被僱用的無賴 then four guards) is unchanged"],
            [dict(quest=65900, step=2, watch="talk to 被僱用的無賴 and read the four nameplates at Level 5589283-5589286 (expect 黑市商人的護衛 x3 + 黑市商人的護衛隊長)")]),
    66057: (["seq 5 EObj 2002376 two-branch dispatch (34 then 35) is order-only; seq 2/3 emote outcomes per soldier scene are OPEN"],
            [dict(quest=66057, step=4, watch="hand ITEM0 to 畢格斯 at seq 4: expect scene 29 (trade window) then scene 30, and the journal moving to 調查〔…〕")]),
    66196: (["which of the co-located listeners (佩恩特德・梅薩 1004621 / EObj 2001854) advances seq 4, and whether scene 11 (empty) or 12 (cutscene) plays, is OPEN"],
            [dict(quest=66196, step=4, watch="after 銅鈴銅山, in 流沙屋 target 佩恩特德・梅薩: record the event scene number (11 or 12) and the sequence after it")]),
    66448: (["seq 3 completes on QB 60 victory (INFERRED)"],
            [dict(quest=66448, step=3, watch="talk to 烏爾利內 with seq 3: expect scene 4 with the quest-battle prompt; record the sequence after QB 60")]),
    66672: (["superseded content: no placement exists for issuer 1034221 (ENpcResident name empty, no Level row); restoring it is not possible from local data"],
            [dict(quest=69409, step=0, watch="none for 66672; the playable 南方堡死戰 is 69409 (艾德爾斯坦, data-ready waiting for instance-duty)")]),
    66995: (["seq 4/5 actor -> scene alignment is speaker/order based (INFERRED)"],
            [dict(quest=66995, step=5, watch="after the 披雪大冰壁 kills, talk to 狄蘭達爾家的騎兵 twice (seq 4 then seq 5): expect scenes 18(+19 cutscene) then 29 (剛才有個女人消失在了大冰壁中？)")]),
}


def finish(grp, sl, work, out, scenes_out):
    # 66672: superseded quest, keep the definition closed with the measured facts
    if 66672 in out:
        r = out[66672]
        en = names("ENpcResident", [1034221, 1006657])
        r["e27"]["resolved"].append(dict(id="issuer-receiver-placement", kind="superseded", label="MEASURED",
                                         evidence=[dict(label="MEASURED", source="TC ENpcResident row 1034221 name = %r (empty)" % en[1034221]),
                                                   dict(label="MEASURED", source="TC Level: no row has Object 1034221 (full sheet scan, see STATUS.md)"),
                                                   dict(label="MEASURED", source="TC Quest text ManFst502_01136 ToDo: 本任務已經過調整 建議放棄本任務 前往青磷精煉所找艾德爾斯坦重新領取"),
                                                   dict(label="MEASURED", source="definitions-e25d.json questId 69409 南方堡死戰 XxaFst502_03873 issuer 1006646 艾德爾斯坦, previous [69408] (the current version)")],
                                         supersededBy=69409, receiverName=en[1006657]))
        r["e27"]["status"] = "superseded"
    for q, r in out.items():
        r["e27"]["open"], r["e27"]["liveCheck"] = OPEN[q]
    reg = dict(schema="e27-gap-data-5-register/1", lane=LANE,
               note="Integrator merge list. register = quests needing only front-served capabilities with no open gate: EMPTY for this slice. held = corrected definitions kept closed (enabled/registered false).",
               enabled=False, registered=False, live=False,
               selection=dict(source="work/codex/arr-base/quest-status.json", rule="status != 等實機 and reason matches /no scene mapping|no BNpcName|not placed|spawn group|placement|without/i; sorted by id; index % 6 == 4 (same predicate as gap-data-1/2)",
                              groupSize=len(grp), slice=[e["id"] for e in sl]),
               covered=[dict(questId=k, by=v) for k, v in sorted(COVERED.items())],
               frontServedCapabilities=SERVED, register=[],
               held=[dict(questId=q, name=r["name"], level=r["level"], file="e27-gap-data-5/%d.json" % q, sceneMapFile=r["sceneMapFile"] if q in scenes_out else None,
                          status=r["e27"]["status"], resolved=[i["id"] for i in r["e27"]["resolved"]], missingCapabilities=r["e27"]["missingCapabilities"], remainingGates=r["gates"])
                     for q, r in sorted(out.items())],
               merge=["nothing reads this folder; when a quest becomes registrable append e27-gap-data-5/<id>.json to playable.json quests and replace quests/scenes/<id>.json with e27-gap-data-5/scenes/<id>.json (SceneDocs reads only scenes/<id>.json)",
                      "regenerating definitions/scenes from definitions-e25d.json or work/lane-scenes drops these corrections: carry e27.corrections into the generator overrides",
                      "check: python -I -B -X utf8 data/original-client/quests/e27-gap-data-5/check_gap_data_5.py"])
    return reg


def dump(o):
    return json.dumps(o, ensure_ascii=False, indent=1) + "\n"


def patch_for(files):
    out = []
    for rel, text in files:
        lines = text.split("\n")
        assert lines[-1] == ""
        lines = lines[:-1]
        out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (rel, rel, rel, len(lines)))
        out.append("".join("+" + ln + "\n" for ln in lines))
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    a = ap.parse_args()
    stage = Path(a.stage)
    grp, sl, work, out, scenes_out = build(stage)
    reg = finish(grp, sl, work, out, scenes_out)
    files = [("%s/%d.json" % (OUTREL, q), dump(r)) for q, r in sorted(out.items())]
    files += [("%s/scenes/%d.json" % (OUTREL, q), dump(s)) for q, s in sorted(scenes_out.items())]
    files.append(("%s/register.json" % OUTREL, dump(reg)))
    chk = (Path(__file__).parent / "check_gap_data_5.py").read_text("utf-8").replace("\r\n", "\n")
    files.append(("%s/check_gap_data_5.py" % OUTREL, chk))
    for rel, text in files:
        p = stage / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    (Path(__file__).parent / "gap-data-5.patch").write_bytes(patch_for(files).encode("utf-8"))
    print("slice", [e["id"] for e in sl], "covered", sorted(COVERED), "written", sorted(out), "scene maps", sorted(scenes_out))
    for q, r in sorted(out.items()):
        print(q, r["e27"]["status"], "gates:", r["gates"])


if __name__ == "__main__":
    main()
