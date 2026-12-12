"""E27 patch lane gap-data-1: build corrected per-quest definitions for slice 1/6 of the MISSING DATA reason group.

Reads (read-only): work/codex/arr-base/quest-status.json, data/original-client/quests/definitions-e25d.json, the TC Level sheet,
data/story/scenes/<q>.json. Writes only inside work/e27/lanes/gap-data-1/ (stage/ + the patch file).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/gap-data-1/build_gap_data_1.py
"""
from __future__ import annotations
import copy, json, re, sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
LANE = ROOT / "work/e27/lanes/gap-data-1"
REL = "data/original-client/quests/e27-gap-data-1"
STAGE = LANE / "stage" / REL
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.dont_write_bytecode = True
from local_excel import read_sheet  # noqa: E402

SERVED = ["cutscene", "guild-join", "hand-over", "scene-zone-move"]   # HEAD work/original-client-run/event_flow.py:370
AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
AKU_PAIRS = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/bnpc_base_name_id_membership.csv"
QSHEET = "TC Quest sheet (tools/story/_msq_schema.py + state/test-work/story-schemas/04c6c083...Quest.yml)"

# ------------------------------------------------------------------------------------------------ selection
def selection():
    st = json.loads((ROOT / "work/codex/arr-base/quest-status.json").read_text("utf-8"))
    pat = re.compile(r"no scene mapping|no BNpcName|not placed|spawn group|placement|without", re.I)
    grp = sorted([e for e in st if e["status"] != "等實機" and pat.search(e.get("reason", ""))], key=lambda e: e["id"])
    return grp, [e for i, e in enumerate(grp) if i % 6 == 0]


COVERED = {
    65583: "work/e27/lanes/class-LNC/02-class-lnc-data.patch -> data/original-client/quests/e27-class-LNC/65583.json",
    65628: "work/e27/lanes/class-CNJ/class-CNJ.patch -> data/original-client/quests/e27-class-CNJ/65628.json",
    65800: "work/e27/lanes/job-PLD/job-PLD.patch -> data/original-client/quests/e27-job-PLD/65800.json",
    66614: "work/e27/lanes/job-BLM/0001-job-BLM-quest-definitions-and-checker.patch -> data/original-client/quests/e27-job-BLM/66614.json",
}


def level_rows(ids):
    return read_sheet(EXD, "Level", None, row_ids=set(ids)).rows


def placement(lv, row):
    r = lv[row]
    return dict(levelId=row, territoryId=r["Column8"], mapId=r["Column7"], position=[round(r["Column%d" % i], 3) for i in range(3)],
                yaw=round(r["Column3"], 4), radius=round(r["Column4"], 3), levelType=r["Column9"], object=r["Column5"], eventId=r["Column6"])


# ------------------------------------------------------------------------------------------------ evidence tables
# kill-name bindings: (quest, seq, listenerIndex, base, levelRow, nameId, name, [AkuTrack obs (id, position)], sapphire layer group or None)
KILLS = [
    (65690, 1, 1, 3570, 5110345, 3153, "斷罪黨的甲板員", [(39936804, [-440.1541, -2.2629628, 56.59965])], None),
    (65690, 1, 2, 3570, 5110346, 3153, "斷罪黨的甲板員", [], None),
    (65690, 1, 3, 3569, 5110348, 3153, "斷罪黨的甲板員", [(39936805, [-444.7657, -2.564075, 47.8884])], None),
    (65690, 1, 4, 3569, 5110349, 3153, "斷罪黨的甲板員", [(30661900, [-428.0659, -1.4928364, 47.80256])], None),
    (65690, 1, 5, 3571, 5110352, 3154, "斷罪黨的船醫", [(39936803, [-433.0735, -2.2917464, 57.90478])], None),
    (65885, 4, 4, 166, 4074136, 1177, "蜥蜴人破壞者", [(14705873, [-354.3567, -35.885162, 289.5909])], "145.quest.QST_CLSTHM101_001.1177.166"),
    (65885, 4, 5, 1238, 4184412, 1177, "蜥蜴人破壞者", [(8326866, [-351.21692, -35.701923, 293.07996])], "145.quest.QST_CLSTHM101_001.1177.1238"),
    (65994, 2, 4, 317, 4261265, 1107, "賊眉鼠眼的無賴", [(2445340, [206.7611, -36.40073, 308.3502])], "138.quest.QST_ClsAcn150.1107.317"),
    (65994, 2, 5, 318, 4261272, 1107, "賊眉鼠眼的無賴", [(17269002, [199.00455, -36.37939, 302.75497])], "138.quest.QST_ClsAcn150.1107.318"),
]
AKU_PAIR_ROWS = {3570: "3570,3153 (2 obs, territory 139)", 3569: "3569,3153 (2 obs, territory 139)", 3571: "3571,3154 (1 obs, territory 139)",
                 166: "166,1177 (8 obs, territory 145; base 166 also pairs with 245/259/1353/2155/2300 elsewhere)", 1238: "1238,1177 (3 obs, territory 145)",
                 317: "317,1107 (2 obs, territory 138; base 317 also pairs with 342/979)", 318: "318,1107 (2 obs, territory 138; base 318 also pairs with 978)",
                 55: "55,1809 (108 obs, territory 156; base 55 also pairs with 53/57/1113/1364/1815/1821/2234/3110/3176)"}


def build():
    grp, sl = selection()
    defs = {x["questId"]: x for x in json.loads((ROOT / "data/original-client/quests/definitions-e25d.json").read_text("utf-8"))["quests"]}
    status = {e["id"]: e for e in json.loads((ROOT / "work/codex/arr-base/quest-status.json").read_text("utf-8"))}
    need_lv = [k[4] for k in KILLS] + [3766655, 3970361, 4126792, 4126799, 4491865, 4265821]
    LV = level_rows(need_lv)
    out = {}
    res = {q: [] for q in [e["id"] for e in sl] if q not in COVERED}
    for q in res:
        r = copy.deepcopy(defs[q])
        r["e27"] = dict(lane="gap-data-1", reasonGroup="MISSING DATA", sourceDefinition="data/original-client/quests/definitions-e25d.json questId %d" % q,
                        codexReason=status[q]["reason"], resolved=[], corrections=[], remainingGates=[], open=[], liveCheck=None)
        out[q] = r

    # ---------------- kill-name bindings (65690, 65885, 65994)
    for q, seq, li, base, row, nid, nm, obs, sap in KILLS:
        r = out[q]
        st = next(s for s in r["steps"] if s["seq"] == seq)
        ev = [dict(label="MEASURED", source="%s Quest %d QuestListenerParams[%d]: Listener %d, ConditionType 3, ConditionValue %d (sequence %d)" % (QSHEET, q, li, base, row, seq)),
              dict(label="MEASURED", source="TC Level row %d: Object %d, Territory %d, position %s" % (row, base, LV[row]["Column8"], [round(LV[row]["Column%d" % i], 3) for i in range(3)])),
              dict(label="MEASURED", source="TC BNpcName row %d = %s" % (nid, nm))]
        if obs:
            ev.append(dict(label="INFERRED", source="%s ids %s: BattleNpc base %d with name id %d observed at the Level row position (community observation, _TW_7_3_verified false)" % (AKU, [o[0] for o in obs], base, nid)))
        else:
            ev.append(dict(label="INFERRED", source="no observation at this Level row; same BNpcBase %d as the observed sibling rows of this step" % base))
        ev.append(dict(label="INFERRED", source="%s row %s" % (AKU_PAIRS, AKU_PAIR_ROWS[base])))
        if sap:
            ev.append(dict(label="INFERRED", source="data/original-client/spawns/%d.json separate.legacyQuest %s (Sapphire 3.3 quest layer, same instance id as the Level row)" % (LV[row]["Column8"], sap)))
        r["e27"]["resolved"].append(dict(id="kill-%d-L%d" % (seq, row), kind="kill-name", seq=seq, listenerIndex=li, bnpcBaseId=base, levelRow=row,
                                         territoryId=LV[row]["Column8"], position=[round(LV[row]["Column%d" % i], 3) for i in range(3)],
                                         bnpcNameId=nid, name=nm, label="INFERRED", evidence=ev,
                                         observations=[dict(id=o[0], position=o[1]) for o in obs]))
    # rebuild the kill lists: one entry per listener row (definitions-e25d repeats some rows and omits 5110346/5110349 for 65690)
    for q in (65690, 65885, 65994):
        r = out[q]
        for st in r["steps"]:
            mine = [k for k in KILLS if k[0] == q and k[1] == st["seq"]]
            if not mine:
                continue
            tmpl = {k["bnpcBaseId"]: k for k in st["kills"] if k.get("eventEnemy")}
            keep = [k for k in st["kills"] if not k.get("eventEnemy")]
            before = [(k["bnpcBaseId"], (k.get("eventEnemy") or {}).get("levelRow")) for k in st["kills"] if k.get("eventEnemy")]
            new = []
            for _q, _s, li, base, row, nid, nm, obs, sap in mine:
                k = copy.deepcopy(tmpl[base])
                k["eventEnemy"]["levelRow"] = row
                k["eventEnemy"]["placement"] = placement(LV, row)
                k["eventEnemy"]["listenerIndex"] = li
                k["bnpcNameId"], k["name"] = nid, nm
                k["nameEvidence"] = "INFERRED (e27 gap-data-1: Level-row position match to AkuTrack observation%s; see e27.resolved)" % (" + Sapphire 3.3 quest layer" if sap else "")
                k["spawnTerritories"] = [LV[row]["Column8"]]
                new.append(k)
            st["kills"] = keep + new
            after = [(k["bnpcBaseId"], k["eventEnemy"]["levelRow"]) for k in new]
            if before != after:
                r["e27"]["corrections"].append(dict(step=st["seq"], field="kills[].eventEnemy.levelRow", before=before, after=after, label="MEASURED",
                                                    source="%s listener rows of sequence %d with ConditionType 3" % (QSHEET, st["seq"])))

    # ---------------- 69407: base 55 -> 1809 from the quest text SeString
    r = out[69407]
    st = next(s for s in r["steps"] if s["seq"] == 1)
    k = next(k for k in st["kills"] if k["bnpcBaseId"] == 55)
    k["bnpcNameId"], k["name"], k["nameEvidence"], k["spawnTerritories"] = 1809, "第五大隊劍鬥士", "INFERRED (e27 gap-data-1: quest text BNpcName reference + listener pairing; see e27.resolved)", [156]
    r["e27"]["resolved"].append(dict(
        id="kill-1-base55", kind="kill-name", seq=1, listenerIndex=3, bnpcBaseId=55, bnpcNameId=1809, name="第五大隊劍鬥士", label="INFERRED",
        textRef=dict(key="TEXT_XXAUSC603_03871_SEQ_01", bnpcNameIds=[1813, 1812, 1811, 1809, 1810]),
        evidence=[dict(label="MEASURED", source="TC quest text quest/038/XxaUsc603_03871 row 1 TEXT_XXAUSC603_03871_SEQ_01: BNpcName refs 1813, 1812, 1811 -> EventItem 2003021, then 1809, 1810 -> EventItem 2003022"),
                  dict(label="MEASURED", source="%s Quest 69407 listeners 0-4 (sequence 1): 64/1813, 63/1812, 62/1811 (ConditionType 1), 55 (ConditionType 0, no name), 61/1810 (ConditionType 1)" % QSHEET),
                  dict(label="MEASURED", source="TC BNpcName row 1809 = 第五大隊劍鬥士"),
                  dict(label="INFERRED", source="pairing: the second text group names 1809 and 1810; 1810 is bound to base 61 by its listener, so the unnamed base-55 listener is 1809"),
                  dict(label="INFERRED", source="%s row %s" % (AKU_PAIRS, AKU_PAIR_ROWS[55])),
                  dict(label="INFERRED", source="data/original-client/spawns/156.json ambient group 156.ambient.1809.55 (Sapphire 3.3, 6 points)")],
        observations=[]))

    # ---------------- scene mappings
    def add_inter(q, seq, inter, item, demote=None):
        r = out[q]
        st = next(s for s in r["steps"] if s["seq"] == seq)
        st["interactions"] = [m for m in st["interactions"] if not (m["actorId"] == inter["actorId"] and m["headScene"] == inter["headScene"])]
        st["interactions"].append(inter)
        if not any(c["scene"] == inter["headScene"] for c in st["scenes"]):
            st["scenes"].append(dict(scene=inter["headScene"], offer=False, accepted=False, reward=False, completed=False))
            st["scenes"].sort(key=lambda c: c["scene"])
        r["e27"]["resolved"].append(item)

    def inter(actor, name, head, conf, completes, plan=None, qb=None, e27=None):
        return dict(actorId=actor, actorName=name, trigger="talk", headScene=head, confidence=conf,
                    playPlan=plan or [dict(scene=head, playAfter=None, when=None)], hasCutscene=False, handsOverItems=False, tradeItems=[],
                    startsQuestBattle=(dict(define="QUESTBATTLE0", questBattleId=qb, label="client-lua-static (YesNoQuestBattle define) + client-sheet (QuestBattle row)") if qb else None),
                    completesStep=completes, e27=e27)

    # 65950 seq 3: 吉姆托塔 listener 3 -> empty handler scene 5
    add_inter(65950, 3, inter(1002237, "吉姆托塔", 5, "order-exact", True, e27=dict(label="INFERRED", basis="listener-order: L0->1, L1->2, L2->3+4 (YesNoQuestBattle 24), L3->5, L4 (EObj 2001730)->6, L5->7 (speaker 阿特比爾姆), L6->8 (QuestReward); 7 listeners, 8 scenes, one battle-prompt pair", note="scene 5 is an empty handler (only return)")),
              dict(id="scene-3-1002237", kind="scene-mapping", seq=3, listenerIndex=3, actorId=1002237, actorName="吉姆托塔", headScene=5, scenes=[5], emptyScene=True,
                   todoIndex=2, todoLevelRow=3766655, label="INFERRED",
                   anchors=[dict(scene=7, text="我要感謝你", listener=1002238, listenerIndex=5)],
                   evidence=[dict(label="MEASURED", source="%s Quest 65950 QuestListenerParams[3]: Listener 1002237, sequence 3; [4]: EObj 2001730, sequence 3" % QSHEET),
                             dict(label="MEASURED", source="%s Quest 65950 TodoParams[2]: sequence 3, ToDoQty 1, ToDoLocation 3766655 (= Level row of ENpc 1002237, territory 135)" % QSHEET),
                             dict(label="MEASURED", source="data/story/scenes/65950.json hooks.IsAcceptEvent: SEQ_3 and ACTOR0 accepted while UI8AL < 1; scenes 5 and 6 are empty handlers; scene 7 speaker 阿特比爾姆 (listener 5)"),
                             dict(label="INFERRED", source="monotone listener->scene order gives listener 3 -> scene 5; the e25d map gave EObj 2001730 scene 6 and left scene 5 unused")]))
    # 66086 seq 1: 穿袍子的少女 -> scene 2 (QB37 prompt); EObj 2001853 -> scene 3 (empty)
    r = out[66086]
    st1 = next(s for s in r["steps"] if s["seq"] == 1)
    old = [m for m in st1["interactions"] if m["actorId"] == 2001853]
    for m in old:
        r["e27"]["corrections"].append(dict(step=1, field="interactions[actorId=2001853]", before=dict(headScene=m["headScene"], startsQuestBattle=37, confidence=m["confidence"]),
                                            after=dict(headScene=3, startsQuestBattle=None, confidence="order-dp", completesStep=False), label="INFERRED",
                                            source="scene 2 belongs to listener 0 (ENpc 1003996); listener 1 (EObj 2001853) takes the next scene, 3, an empty handler"))
        m.update(headScene=3, confidence="order-dp", startsQuestBattle=None, completesStep=False, playPlan=[dict(scene=3, playAfter=None, when=None)],
                 e27=dict(label="INFERRED", basis="listener order"))
    add_inter(66086, 1, inter(1003996, "穿袍子的少女", 2, "join", True, qb=37, e27=dict(label="INFERRED", basis="speaker display name '(-穿袍子的少女-)' in scene 2 = ENpcResident 1003996 name; listener 0 of sequence 1; ToDo 0 location = its Level row")),
              dict(id="scene-1-1003996", kind="scene-mapping", seq=1, listenerIndex=0, actorId=1003996, actorName="穿袍子的少女", headScene=2, scenes=[2], questBattleId=37,
                   speakerDisplay="穿袍子的少女", todoIndex=0, todoLevelRow=3970361, label="INFERRED",
                   evidence=[dict(label="MEASURED", source="%s Quest 66086 QuestListenerParams[0]: Listener 1003996, sequence 1; [1]: EObj 2001853; [2]: 5020000 (sequence 2)" % QSHEET),
                             dict(label="MEASURED", source="%s Quest 66086 TodoParams[0]: sequence 1, qty 1, ToDoLocation 3970361 = Level row of ENpc 1003996 (territory 141)" % QSHEET),
                             dict(label="MEASURED", source="data/story/scenes/66086.json scene 2: talk speaker 莉莉菈 shown as '(-穿袍子的少女-)', then YesNoQuestBattle(QUESTBATTLE0 = 37)"),
                             dict(label="MEASURED", source="TC ENpcResident 1003996 = 穿袍子的少女"),
                             dict(label="INFERRED", source="the step completes through the QB37 prompt; whether the sequence moves to 2 on accepting the prompt or on entering the battle is OPEN")]))
    r["questBattles"] = r.get("questBattles") or []
    if not any(b["questBattleId"] == 37 for b in r["questBattles"]):
        r["questBattles"].append(dict(questBattleId=37, placementCandidate=dict(afterSeq=1, label="INFERRED", basis="YesNoQuestBattle in scene 2 (listener 0, sequence 1)"),
                                      evidence=dict(type="client-lua-static", placement="sequence 1 scene 2")))
        r["e27"]["corrections"].append(dict(step=None, field="questBattles", before=[], after=[37], label="MEASURED", source="data/story/scenes/66086.json defines.QUESTBATTLE0 = 37; e25d list was empty"))
    # 66218 seq 2: 飛空艇乘務員 listener 4 -> scene 5 (QB47 prompt); scene 4 / 12 lose their battle prompt
    r = out[66218]
    for seq_, actor, head in ((1, 1004883, 4), (2, 1004885, 12)):
        st_ = next(s for s in r["steps"] if s["seq"] == seq_)
        for m in st_["interactions"]:
            if m["actorId"] == actor and m["headScene"] == head and m.get("startsQuestBattle"):
                r["e27"]["corrections"].append(dict(step=seq_, field="interactions[actorId=%d].startsQuestBattle / playPlan" % actor, before=dict(scenes=[p["scene"] for p in m["playPlan"]], questBattle=47),
                                                    after=dict(scenes=[head], questBattle=None), label="INFERRED",
                                                    source="scenes %d/%d are separate listeners: scene 5 = listener 4 (ENpc 1004887), scene 13 = listener 12 (range 5000000, Level 4126799)" % (head, head + 1)))
                m.update(startsQuestBattle=None, playPlan=[dict(scene=head, playAfter=None, when=None)])
    add_inter(66218, 2, inter(1004887, "飛空艇乘務員", 5, "order-exact", True, qb=47, e27=dict(label="INFERRED", basis="listeners 0-3 <-> scenes 1-4 and listeners 8-11 <-> scenes 9-12 by speaker; listeners 4-7 fill scenes 5-8 exactly")),
              dict(id="scene-2-1004887", kind="scene-mapping", seq=2, listenerIndex=4, actorId=1004887, actorName="飛空艇乘務員", headScene=5, scenes=[5], questBattleId=47,
                   todoIndex=1, todoLevelRow=4126792, label="INFERRED",
                   anchors=[dict(scene=4, text="辦理正式的入隊手續", listener=1004883, listenerIndex=3), dict(scene=9, text="特別任命你作為不滅隊一員", listener=1002391, listenerIndex=8),
                            dict(scene=10, text="辦理正式的入隊手續", listener=1004883, listenerIndex=9)],
                   evidence=[dict(label="MEASURED", source="%s Quest 66218 QuestListenerParams[4..7]: 1004887, 1004995, 1004996, 1004997 (sequence 2); [8..11]: 1002391, 1004883, 1004884, 1004885; [12]: 5000000 ConditionType 3 Level 4126799" % QSHEET),
                             dict(label="MEASURED", source="%s Quest 66218 TodoParams[1]: sequence 2, ToDoLocation 4126792 = Level row of ENpc 1004887 (territory 140)" % QSHEET),
                             dict(label="MEASURED", source="data/story/scenes/66218.json: scene 5 = YesNoQuestBattle(QUESTBATTLE0 = 47), scenes 6-8 empty, scenes 9-12 repeat the lines of scenes 1-4, scene 13 = second YesNoQuestBattle"),
                             dict(label="MEASURED", source="TC Level row 4126799: Object 5000000, EventId 66218, Type 49, radius 14.177, territory 140"),
                             dict(label="INFERRED", source="listener 12 (range Level 4126799) -> scene 13 (second battle prompt) by order; not needed for the step gate")]))
    # 66726 seq 5: 咕波洛・叩普 1008277 -> scene 20 (content-anchored; order alone does not fix it)
    add_inter(66726, 5, inter(1008277, "咕波洛・叩普", 20, "order-dp", True, e27=dict(label="INFERRED", basis="content: scene 20 asks the player to put a hand on <28> (the sequence-6 EObj 結界邊緣); repeated in scene 26 by listener 34 (1008277, sequence 6)")),
              dict(id="scene-5-1008277", kind="scene-mapping", seq=5, listenerIndex=31, actorId=1008277, actorName="咕波洛・叩普", headScene=20, scenes=[20],
                   todoIndex=4, todoLevelRow=4491865, label="INFERRED",
                   anchors=[dict(scene=17, text="請你護送莫古到荊棘森的最深處", listener=1008276, listenerIndex=28), dict(scene=26, text="你把手放在", listener=1008277, listenerIndex=34)],
                   evidence=[dict(label="MEASURED", source="%s Quest 66726 QuestListenerParams[31]: Listener 1008277, sequence 5 (only ENpc of sequence 5; [32] EObj 2003057)" % QSHEET),
                             dict(label="MEASURED", source="%s Quest 66726 TodoParams[4]: sequence 5, ToDoLocation 4491865 = Level row of ENpc 1008277 (territory 152)" % QSHEET),
                             dict(label="MEASURED", source="data/story/scenes/66726.json scene 20: KUPLOKOPP '得趕快解除結界…你把手放在<28>上'; scene 26 repeats the second line; scene 17 repeats scene 8 (escort start)"),
                             dict(label="INFERRED", source="between anchors 17 (listener 28) and 26 (listener 34) there are 5 listeners for 8 scenes, so the scene is fixed by content, not by count; kept at confidence order-dp")]))

    # ---------------- 66572: issuer row has no location; receiver placement
    r = out[66572]
    lvr = LV[4265821]
    r["receiver"].update(territoryId=140, levelRow=4265821, position=[round(lvr["Column%d" % i], 3) for i in range(3)], evidence="client-sheet (Level row; e27 gap-data-1)")
    r["e27"]["resolved"].append(dict(id="receiver-1006578", kind="placement", role="receiver", seq=255, enpcBaseId=1006578, name="同盟軍聯絡軍官", levelRow=4265821, territoryId=140,
                                     position=r["receiver"]["position"], label="INFERRED",
                                     evidence=[dict(label="MEASURED", source="TC Level row 4265821: Object 1006578, Territory 140, Type 8"),
                                               dict(label="MEASURED", source="data/original-client/npcs/140.json enpcBaseId 1006578 instanceId 4265821 layer QST_SubXX2 (quest layer, spawn policy quest-gated)"),
                                               dict(label="INFERRED", source="the Quest row has no TargetEnd location field; this is the only Level row of ENpc 1006578 in the placement files")]))
    r["issuer"]["evidence"] = "client-sheet: IssuerStart 1034221, IssuerLocation 0 (no Level row by design; e27 gap-data-1)"
    r["e27"]["resolved"].append(dict(id="issuer-1034221", kind="issuer-absent", seq=0, enpcBaseId=1034221, supersededBy=70057, label="MEASURED",
                                     todoKey="TEXT_GAIUSC901_01036_TODO_00", todoText="本任務已經過調整",
                                     evidence=[dict(label="MEASURED", source="%s Quest 66572: IssuerStart 1034221, IssuerLocation 0, JournalGenre 0, PreviousQuest[0] 66058" % QSHEET),
                                               dict(label="MEASURED", source="TC ENpcResident 1034221: empty name"),
                                               dict(label="MEASURED", source="TC quest text quest/010/GaiUsc901_01036 TODO rows: '本任務已經過調整 建議放棄本任務 前往砂之家找敏菲利亞重新領取'"),
                                               dict(label="MEASURED", source="%s Quest 70057 XxcUsc901_04521: same Name, PreviousQuest[0] 66058, IssuerStart 1006690, IssuerLocation 4259225, JournalGenre 1, same TargetEnd 1006578" % QSHEET),
                                               dict(label="INFERRED", source="66572 is the superseded row of 70057: there is no issuer placement to find; the playable quest is 70057")]))
    return grp, sl, out


GATES_AFTER = {
    65690: (["steps [2, 4] are mapped by order alone (order-dp): measure in the client first"],
            ["kill count: ToDo 0 qty 5 with five event-enemy rows and a range listener 5000000 (Level 5110339): whether all five must die is OPEN",
             "Level row 5110346 (base 3570) has no observation; its name rests on the base pairing only"],
            dict(quest=65690, step=1, watch="at the 撒拉奧斯的遺骸 range (Level 5110339) count the spawned enemies and read each nameplate; check whether the step advances after all five die")),
    65885: (["steps [5] are mapped by order alone (order-dp): measure in the client first"],
            ["ToDo 3 qty 5 (蜥蜴人的鮮血) against two event-enemy rows: kill/drop count rule OPEN (see work/e27/lanes/class-THM/STATUS.md)"],
            dict(quest=65885, step=4, watch="nameplates of the two enemies near 裝甲運兵車 (Level 4074136 / 4184412) and the ToDo counter after each kill")),
    65950: ([], ["scene 5 is an empty handler: what the client shows when 吉姆托塔 is spoken to at sequence 3, and whether QB24 itself moves the sequence to 3, is OPEN"],
            dict(quest=65950, step=3, watch="after QB24 talk to 吉姆托塔; record the event-start scene number and the next sequence")),
    65994: (["quest battle 51: entry only at order-dp (owner check)", "steps [1, 3] are mapped by order alone (order-dp): measure in the client first",
             "kill: event enemies + talk target (K2): kill requirement OPEN"],
            ["two event-enemy rows, one name: whether both must die before the 艇長 talk counts is OPEN"],
            dict(quest=65994, step=2, watch="nameplates of the two enemies at the 小麥酒港 pier (Level 4261265 / 4261272) and whether the 艇長 talk is refused before both die")),
    66086: ([], ["whether sequence 1 ends on accepting the QB37 prompt or on entering QB37 is OPEN", "EObj 2001853 (listener 1) -> scene 3 is order-only"],
            dict(quest=66086, step=1, watch="talk to 穿袍子的少女 at Level 3970361; confirm scene 2 plays and the QB37 prompt appears; read the sequence before and after the prompt")),
    66218: ([], ["second QB47 prompt in scene 13 for the range listener (Level 4126799) is order-only"],
            dict(quest=66218, step=2, watch="talk to 飛空艇乘務員 at 地平 (Level 4126792); confirm scene 5 and the QB47 prompt; also note whether entering the 4126799 range alone prompts")),
    66572: (["not an MSQ or class/job quest (groups ['unlock:mounts'])", "steps [3] are mapped by order alone (order-dp): measure in the client first"],
            ["superseded row: playable content is 70057 (outside this slice)"], None),
    66726: (["steps [5] are mapped by content only (kept at order-dp): measure in the client first", "steps [1, 6] are mapped by order alone (order-dp): measure in the client first",
             "kill: event enemies + talk target (K2): kill requirement OPEN"],
            ["escort / event-enemy listener-to-scene layout of sequence 4 (scenes 9-16) unresolved"],
            dict(quest=66726, step=5, watch="at the deepest part of 荊棘森 talk to 咕波洛・叩普 (Level 4491865); record the scene number (expected 20)")),
    69407: ([], ["drop rule for 受損的帝國軍頭盔 from 第五大隊劍鬥士 / 第五大隊繩鬥士 (ToDo 1 qty 3) is server policy"],
            dict(quest=69407, step=1, watch="kill 第五大隊劍鬥士 in 156 and confirm the ToDo 1 counter rises")),
}


def finish(grp, sl, out):
    held = []
    for q, r in sorted(out.items()):
        gates, opn, live = GATES_AFTER[q]
        r["e27"]["remainingGates"] = gates
        r["e27"]["open"] = opn
        r["e27"]["liveCheck"] = live
        r["e27"]["missingCapabilities"] = sorted(set(r.get("capabilities") or []) - set(SERVED))
        r["e27"]["frontServedCapabilities"] = SERVED
        r["e27"]["status"] = "superseded" if q == 66572 else "held"
        r["e27"]["registrable"] = False
        r["gates"] = gates
        held.append(dict(questId=q, name=r["name"], level=r["level"], file="e27-gap-data-1/%d.json" % q, status=r["e27"]["status"],
                         resolved=[i["id"] for i in r["e27"]["resolved"]], missingCapabilities=r["e27"]["missingCapabilities"], remainingGates=gates))
    reg = dict(schema="e27-gap-data-1-register/1", lane="gap-data-1",
               note="Integrator merge list. register = quests needing only front-served capabilities with no open gate: EMPTY for this slice. held = corrected definitions kept closed.",
               selection=dict(source="work/codex/arr-base/quest-status.json", rule="status != 等實機 and reason matches /no scene mapping|no BNpcName|not placed|spawn group|placement|without/i; sorted by id; index % 6 == 0",
                              groupSize=len(grp), slice=[e["id"] for e in sl]),
               covered=[dict(questId=q, by=v) for q, v in sorted(COVERED.items())],
               frontServedCapabilities=SERVED, register=[], held=held)
    return reg


def dump(o):
    return json.dumps(o, ensure_ascii=False, indent=1) + "\n"


def patch_for(files):
    chunks = []
    for rel, text in files:
        lines = text.split("\n")
        assert lines[-1] == ""
        lines = lines[:-1]
        chunks.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (rel, rel, rel, len(lines)) + "".join("+%s\n" % l for l in lines))
    return "".join(chunks)


def main():
    grp, sl, out = build()
    reg = finish(grp, sl, out)
    STAGE.mkdir(parents=True, exist_ok=True)
    files = []
    for q, r in sorted(out.items()):
        files.append(("%s/%d.json" % (REL, q), dump(r)))
    files.append(("%s/register.json" % REL, dump(reg)))
    files.append(("%s/check_gap_data_1.py" % REL, (LANE / "check_gap_data_1.py").read_text("utf-8")))
    for rel, text in files:
        p = LANE / "stage" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, "utf-8", newline="\n")
    (LANE / "register.json").write_text(dump(reg), "utf-8", newline="\n")
    (LANE / "gap-data-1.patch").write_text(patch_for(files), "utf-8", newline="\n")
    print("slice", [e["id"] for e in sl], "covered", sorted(COVERED), "written", sorted(out))


if __name__ == "__main__":
    main()
