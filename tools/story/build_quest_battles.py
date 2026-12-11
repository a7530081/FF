"""Collect what local data proves about the instanced steps that block the Ul'dah MSQ route.

Output: data/story/msq/quest-battles.json (read by the server agent; research only).
Docs:   docs/main-scenario.md section 11.

Local sources (read-only):
- installed TC sheets (named_tables/exd): QuestBattle, Level, BNpcBase, BNpcName, ENpcResident,
  TerritoryType, Action, Status;
- data/story/msq/quests/<id>.json (Quest params, ToDo rows, quest text sheet);
- data/story/scenes/<id>.json (decoded quest Lua: YesNoQuestBattle scene, territory-entry hooks);
- state/conversion-cache/territories/<bg> (presence only).

Method: QuestBattle param INIT_POP_* / INIT_P_POP_* -> Level row (Type 9, Object = BNpcBase,
territory, position, yaw). Level gives placement and BNpcBase only; there is no base->name link
in the client (main-scenario.md section 10). Names are therefore candidates (text match against
the installed BNpcName sheet) unless a rule binds them; nothing here is reference-derived except
where a field says so. QuestBattle header columns 1-3 are not mapped in tools/story/tc-layout.json;
their meaning (scene index / time limit / level sync) is derived from the value distribution.
"""
import hashlib
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = PROJECT / "data/story/msq/quest-battles.json"
CACHE = PROJECT / "state/conversion-cache/territories"

# Interpretation of each QuestBattle param, per battle. Roles come from the param name only.
QB = {
    37: {"quest": 66086, "launchTodo": 0, "resultTodo": 1, "yesNoScene": 2,
         "launchNote": "ToDo 0: talk to 1003996 穿袍子的少女 (莉莉菈); scene 2 plays SYSTEM_000_40/41 then YesNoQuestBattle(QUESTBATTLE0).",
         "pops": [
             ("INIT_POP_BOSS", "enemy", "boss; appears in wave 2 per THANCRED_BATTLETALK_SQ_02_02 (inferred)", [945],
              "presumed-text: 945 is the only BNpcName row whose text equals the target named in QIB_TODO001 「打倒布蘭伽！」 (推定 rule of section 6.6; not bound)"),
             ("INIT_POP_01_01", "enemy", "wave 1 (param group 01; inferred)", [942],
              "candidate: 942 「布蘭伽的隨從」 shares the boss model (BNpcBase 885 = ModelChara 363, scale 0.5) but its text does not occur in the quest text; not bound"),
             ("INIT_POP_01_02", "enemy", "wave 1 (param group 01; inferred)", [942], None),
             ("INIT_POP_02_01", "enemy", "wave 2 (param group 02; inferred)", [942], None),
             ("INIT_POP_02_02", "enemy", "wave 2 (param group 02; inferred)", [942], None),
             ("INIT_POP_02_03", "enemy", "wave 2 (param group 02; inferred)", [942], None),
             ("INIT_POP_02_04", "enemy", "wave 2 (param group 02; inferred)", [942], None),
             ("INIT_P_POP_01", "ally", "party NPC 桑克瑞德 (FACE_GRAPHIC_THANCRED_VER20 and THANCRED_BATTLETALK_*; inferred from names)", [713, 9348, 11424, 12808],
              "candidates: four BNpcName rows with the identical text 「桑克瑞德」; 713 is the ARR-era row; not bound"),
         ],
         "winTextKey": "QIB_TODO001",
         "battleTalkPrefix": ["THANCRED_BATTLETALK"],
         "mechanics": {},
         "questions": [
             "QB37 enemies: confirm BNpcName of the boss at Level 4077147 (BNpcBase 933) is 945 布蘭伽 and of the six small ones (BNpcBase 885) is 942 布蘭伽的隨從.",
             "QB37 waves: wave 1 = 2 small; wave 2 = boss + 4 small? THANCRED_BATTLETALK_SQ_03_01 「真是的，竟然還有增援」 implies a third group: how many, which monster, and what triggers it (time, kill count, boss HP)? The param list has only 1 boss + 6 small.",
             "QB37 win: is killing 布蘭伽 enough, or must every enemy die? What happens at the HP15 line (THANCRED_BATTLETALK_SQ_HP15)?",
             "QB37 lose: player KO only, or also 桑克瑞德 KO / time-out? Is 莉莉菈 present and protectable?",
             "QB37 ally: 桑克瑞德's level, job/actions (he heals: THANCRED_BATTLETALK_SQ_02_03) and BNpcName row.",
             "QB37 start: where does the player start (no start marker in the params)? Time limit shown on screen (header value 30: minutes?) and level sync (header value 8)?",
         ]},
    18: {"quest": 65856, "launchTodo": 3, "resultTodo": 4, "yesNoScene": 17,
         "launchNote": "ToDo 3: talk to 1002955 維斯坦 at Level 3817007; SEQ_4 listeners (ACTOR6..12, EOBJECT0 2001851) lead to scene 17 YesNoQuestBattle(QUESTBATTLE0). Which listener runs scene 17 is not mapped.",
         "pops": [
             ("INIT_POP_01", "enemy", "single enemy (only pop param)", [30, 616],
              "candidates: two BNpcName rows with the identical text 「泥土魔像」, the target named in QIB_TODO001 「打倒泥土魔像！」; the row is not bound"),
         ],
         "winTextKey": "QIB_TODO001",
         "battleTalkPrefix": ["MASKEDMAGUS_BATTLETALK"],
         "mechanics": {"DEF_ACTION_SAND_BREATH": "Action", "DEF_BLIND": "Status"},
         "questions": [
             "QB18 enemy: which BNpcName row (30 or 616, both 泥土魔像) is the golem at Level 3872242 (BNpcBase 549, ModelChara 84, scale 2.0)? Is it the only enemy, or do adds appear?",
             "QB18 param BNPC_NAME_01 = 750 「？？？？」: which actor uses it (the 假面魔道士 battle-talk speaker, or a BNpc)? Is the 假面魔道士 present as a combatant?",
             "QB18 mechanics: when does 沙塵噴射 (Action 445) with 失明 (Status 15) occur (MASKEDMAGUS_BATTLETALK_02)?",
             "QB18 allies: any? (no ally pop param exists).",
             "QB18 lose / time limit (header 30) / level sync (header 13) / player start position.",
         ]},
    44: {"quest": 66196, "launchTodo": 3, "resultTodo": 4, "yesNoScene": 10,
         "launchNote": "After ToDo 3 (talk to 1004621 佩恩特德・梅薩). SEQ_4 listeners are ACTOR1 and EOBJECT0 2001854; scene 10 runs YesNoQuestBattle(QUESTBATTLE0). Which listener runs scene 10 is not mapped (scene-map.json leaves it unassigned).",
         "pops": [
             ("INIT_POP_A", "enemy", "bodyguard A; QIB_HEAVYA battle talk asks the others to help (inferred: A first, then B and C)", [], None),
             ("INIT_POP_B", "enemy", "bodyguard B (inferred to join on QIB_HEAVYA_BATTLETALK_004)", [], None),
             ("INIT_POP_C", "enemy", "bodyguard C (inferred to join on QIB_HEAVYA_BATTLETALK_004)", [], None),
         ],
         "winTextKey": "QIB_TODO_001",
         "battleTalkPrefix": ["QIB_HEAVYA_BATTLETALK"],
         "mechanics": {},
         "questions": [
             "QB44 enemies: BNpcName of the three human bodyguards at Levels 4094987 / 4094990 / 4094992 (BNpcBase 960 / 961 / 962). Local sheet has many 保鑣 rows (e.g. 908 蠻橫的保鑣, 989 無禮的保鑣, 990 粗暴的保鑣, 991 骯髒的保鑣, 6089 保鑣); none is bound.",
             "QB44 waves: does A fight alone until QIB_HEAVYA_BATTLETALK_004 「過來幫忙啊！」 and then B and C join? At what HP?",
             "QB44 win: defeat all three, or only A? Lose / time limit (header 30) / level sync (header 21)?",
             "QB44 allies: any fighting ally? (LOC_ACTOR 佩恩特德・梅薩, 衣衫襤褸的女性, 安古斯特, 伊達, 桑克瑞德, 雅・修朵拉 are cutscene actors by name).",
             "QB44 start: where does the player start? Level type-5 markers LOC_POS_ACTOR0..2 (4176169-4176171) sit at the counter and near the pops; their role is unknown.",
         ]},
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def r3(v):
    return round(float(v), 3)


def main():
    battles = read_sheet(EXD, "QuestBattle", row_ids=set(QB))
    qcols = sorted(battles.columns, key=lambda c: c["sourceColumn"])
    header_cols = [c["name"] for c in qcols[:4]]          # source columns 0..3
    param_pairs = []
    for c in battles.columns:
        if c["sourceColumn"] >= 4 and c["sourceColumn"] < 224:
            val = next(v for v in battles.columns if v["sourceColumn"] == c["sourceColumn"] + 220)
            param_pairs.append((c["name"], val["name"]))

    def params(row):
        r = battles.rows[row]
        return {r[k]: r[v] for k, v in param_pairs if r[k]}

    qb_params = {i: params(i) for i in QB}
    level_ids = set()
    for i, p in qb_params.items():
        level_ids |= {v for k, v in p.items() if k.startswith(("INIT_POP", "INIT_P_POP", "LOC_POS"))}
    levels = read_sheet(EXD, "Level", row_ids=level_ids)
    L = lambda i: dict(zip(["x", "y", "z", "yaw", "radius", "object", "eventId", "map", "territory", "type"],
                           [levels.rows[i][f"Column{n}"] for n in range(10)]))
    bases = read_sheet(EXD, "BNpcBase", row_ids={L(i)["object"] for i in level_ids if L(i)["type"] == 9})
    name_ids = {n for b in QB.values() for p in b["pops"] for n in p[3]} | {qb_params[18]["BNPC_NAME_01"]}
    names = read_sheet(EXD, "BNpcName", row_ids=name_ids, source_columns={0})
    tts = read_sheet(EXD, "TerritoryType", row_ids={248, 270, 274, 351, 1038})
    enpc_ids = {v for p in qb_params.values() for k, v in p.items() if k.startswith(("LOC_ACTOR", "ACTOR"))}
    enpcs = read_sheet(EXD, "ENpcResident", row_ids=enpc_ids)
    actions = read_sheet(EXD, "Action", row_ids={qb_params[18]["DEF_ACTION_SAND_BREATH"]})
    statuses = read_sheet(EXD, "Status", row_ids={qb_params[18]["DEF_BLIND"]})
    resident_sheet = read_sheet(EXD, "QuestBattleResident", row_ids=set(QB))
    resident = {i: next(iter(resident_sheet.rows[i].values())) for i in QB}
    system_define = read_sheet(EXD, "QuestBattleSystemDefine")

    def tt(i):
        r = tts.rows[i]
        return {"territoryTypeId": i, "name": r["Column0"], "bg": r["Column1"],
                "questBattleColumn": r["Column13"], "intendedUse": r["Column19"]}

    def baked(bg):
        key = bg.split("/level/")[0].split("/")[-1]
        return key, (CACHE / key / "scene").is_dir()

    out = []
    sources = {"questBattleSheet": "named_tables/exd QuestBattle (installed TC)",
               "levelSheet": "named_tables/exd Level", "bnpcNameSheet": "named_tables/exd BNpcName column 0"}
    for qbid, spec in QB.items():
        quest = json.loads((PROJECT / f"data/story/msq/quests/{spec['quest']}.json").read_text("utf-8"))
        scenes = json.loads((PROJECT / f"data/story/scenes/{spec['quest']}.json").read_text("utf-8"))
        text = {e["key"]: e["text"] for k, v in quest["text"].items() if isinstance(v, list) for e in v if isinstance(e, dict) and "key" in e}
        hdr = [battles.rows[qbid][c] for c in header_cols]
        assert hdr[0] == spec["quest"], (qbid, hdr)
        p = qb_params[qbid]
        terr = next(t for t in quest["content"]["questBattles"] if t["questBattleId"] == qbid)["territoryIds"][0]
        t = tt(terr)
        assert t["questBattleColumn"] == qbid and t["intendedUse"] == 9, t
        bgkey, is_baked = baked(t["bg"])
        yes_no = next(s for s in scenes["scenes"] if s["scene"] == spec["yesNoScene"])
        assert any(st.get("method") == "YesNoQuestBattle" for st in yes_no["steps"])
        enemies, allies = [], []
        last_basis = None
        for key, role, wave, cands, basis in spec["pops"]:
            basis = basis or last_basis
            last_basis = basis
            lv = L(p[key])
            assert lv["type"] == 9 and lv["territory"] == terr, (key, lv)
            b = bases.rows[lv["object"]]
            cand = [{"bNpcNameId": n, "tcName": names.rows[n]["Column0"]} for n in cands]
            presumed = len(cands) == 1 and basis.startswith("presumed-text")
            entry = {"param": key, "levelId": p[key], "bNpcBaseId": lv["object"],
                     "bNpcNameId": cands[0] if presumed else None,
                     "tcName": names.rows[cands[0]]["Column0"] if presumed else None,
                     "bNpcNameCandidates": cand, "count": 1,
                     "position": [r3(lv["x"]), r3(lv["y"]), r3(lv["z"])], "yaw": r3(lv["yaw"]),
                     "identity": {"modelChara": b["Column3"], "scale": b["Column0"],
                                  "bnpcCustomize": b["Column4"], "npcEquip": b["Column5"]},
                     "group": wave,
                     "placementBasis": "local-sheet: QuestBattle " + str(qbid) + " " + key + " -> Level " + str(p[key]) + " (Type 9, Object = BNpcBase)",
                     "nameBasis": "presumed-text" if presumed else ("candidates" if cands else "unknown"),
                     "basis": "local-sheet" if presumed else "unknown",
                     "evidence": basis or "no local name evidence; BNpcBase -> BNpcName has no client link (main-scenario.md section 10)"}
            (allies if role == "ally" else enemies).append(entry)
        # name text is verbatim from the installed sheet (equal by construction; re-checked here)
        for e in enemies + allies:
            for c in e["bNpcNameCandidates"]:
                assert names.rows[c["bNpcNameId"]]["Column0"] == c["tcName"]
        mech = {}
        for k, sheet in spec["mechanics"].items():
            rid = p[k]
            label = (actions if sheet == "Action" else statuses).rows[rid]["Column0"]
            mech[k] = {"sheet": sheet, "id": rid, "tcName": label}
        talk = [{"key": k, "text": v} for k, v in text.items() if any(k.startswith(x) for x in spec["battleTalkPrefix"])]
        other = {k: v for k, v in p.items() if not k.startswith(("INIT_POP", "INIT_P_POP"))}
        loc_actors = {k: {"id": v, "name": enpcs.rows.get(v, {}).get("Column0", "")} for k, v in other.items()
                      if k.startswith(("LOC_ACTOR", "ACTOR")) and v in enpcs.rows}
        loc_pos = {k: dict(levelId=v, **{a: (r3(L(v)[a]) if isinstance(L(v)[a], float) else L(v)[a]) for a in ("x", "y", "z", "type", "territory")})
                   for k, v in other.items() if k.startswith("LOC_POS") and v in levels.rows}
        win_text = text.get(spec["winTextKey"])
        assert win_text, spec["winTextKey"]
        all_named = all(e["nameBasis"] == "presumed-text" for e in enemies)
        win_condition_known = False
        missing = list(spec["questions"])
        out.append({
            "kind": "quest-battle",
            "questId": spec["quest"], "questName": quest["name"], "order": quest["order"],
            "todoIndex": spec["resultTodo"], "launchTodoIndex": spec["launchTodo"],
            "launch": {"note": spec["launchNote"], "yesNoScene": spec["yesNoScene"],
                       "yesNoTitle": next((v for k, v in text.items() if k.endswith("INSTANCE_BATTLE_YESNO_TITLE")), None),
                       "basis": "local: decoded quest Lua (data/story/scenes) + quest text sheet"},
            "questBattleId": qbid, "territoryTypeId": terr, "territoryTypeName": t["name"], "bg": t["bg"],
            "territoryBasis": "local-sheet: Quest QUESTBATTLE0/TERRITORYTYPE0 params; TerritoryType " + str(terr) + " Column13 = " + str(qbid) + ", Column19 (intended use) = 9",
            "bakedInCache": is_baked, "bakedScene": bgkey,
            "enemies": enemies, "allies": allies,
            "win": {"text": win_text, "textKey": spec["winTextKey"], "condition": None,
                    "basis": "local text (QIB ToDo shown in the duty); exact condition unknown"},
            "lose": None,
            "timeLimitSeconds": None,
            "levelSync": None,
            "questBattleHeader": {"values": hdr[1:], "derivedMeaning": ["scene index (1 in 192/201 rows, 2 for a second battle of the same quest)",
                                                                      "time limit? (30 in 196/201 rows; unit unverified)",
                                                                      "level sync? (8 / 13 / 21 for quests of level 4 / 9 / 17, i.e. quest level + 4; unverified)"],
                                  "basis": "column meaning derived from value distribution; tools/story/tc-layout.json maps only Quest and the params"},
            "startPosition": None,
            "battleTalk": talk,
            "mechanics": mech,
            "otherParams": other, "namedActors": loc_actors, "markerLevels": loc_pos,
            # the QIB text names the target but not the exact condition (all enemies? boss only?)
            "complete": bool(enemies) and all_named and win_condition_known,
            "missing": missing,
        })
        out[-1]["questBattleResident"] = {"value": resident[qbid], "territoryTypeColumn11": tts.rows[terr]["Column11"],
                                          "note": "QuestBattleResident (single column) equals TerritoryType Column11 for this territory; meaning unknown"}
        if qbid == 44:
            out[-1]["resultNote"] = "66196 IsAcceptEvent also has an unconditional 'p3 == BASE_ID_TERRITORY_TYPE' branch, so listener 5020000 may complete on territory entry (e.g. on return) rather than only on the battle result; not resolved."
        if qbid == 18:
            out[-1]["otherParams"]["BNPC_NAME_01_text"] = names.rows[p["BNPC_NAME_01"]]["Column0"]

    # 66196 Copperbell instance (InstanceContent, not QuestBattle)
    q66196 = json.loads((PROJECT / "data/story/msq/quests/66196.json").read_text("utf-8"))
    ic = q66196["content"]["instanceContent"][0]
    t = tt(ic["territoryId"])
    bgkey, is_baked = baked(t["bg"])
    out.append({
        "kind": "instance-content", "questId": 66196, "questName": q66196["name"], "order": q66196["order"],
        "todoIndex": 2, "launchTodoIndex": 2,
        "instanceContentId": ic["instanceContentId"], "contentFinderConditionId": ic["cfcId"], "dutyName": ic["name"],
        "questBattleId": None, "territoryTypeId": ic["territoryId"], "bg": t["bg"],
        "bakedInCache": is_baked, "bakedScene": bgkey,
        "enemies": [], "allies": [], "win": None, "lose": None, "timeLimitSeconds": None, "levelSync": None, "levelRequired": ic["levelRequired"],
        "startPosition": None, "complete": False,
        "note": "ToDo 2 「突破銅鈴銅山」 (listener 5010000 duty entry; Level 4217168 in 1038). The bg is baked; the block is server-side (no original-route run for TT 1038). An adapted Copperbell route exists (windcut.quarry, labelled 本作改編; main-scenario.md section 8). Dungeon enemies belong to the dungeon pipeline, not to this file. InstanceContent boss BNpcBase " + str(ic["bossBNpcBase"]) + ".",
        "missing": ["server: an InstanceContent 3 run on the baked w1d1 scene (or an explicit decision to accept the labelled adaptation for this objective)"],
    })

    # 67168 / 69599: territory-entry events, not battles
    for qid, todo, seq in ((67168, 0, "SEQ_1"), (69599, 3, "SEQ_4")):
        q = json.loads((PROJECT / f"data/story/msq/quests/{qid}.json").read_text("utf-8"))
        sc = json.loads((PROJECT / f"data/story/scenes/{qid}.json").read_text("utf-8"))
        hook = [s for s in sc["hooks"]["IsAcceptEvent"]["steps"] if "BASE_ID_TERRITORY_TYPE" in (s.get("condition") or "")]
        assert hook and seq in hook[0]["condition"] and not q["content"]["questBattles"]
        t = tt(351)
        bgkey, is_baked = baked(t["bg"])
        lvl = q["objectives"]["todos"][todo]["levelDetails"][0]
        out.append({
            "kind": "territory-enter-event", "questId": qid, "questName": q["name"], "order": q["order"],
            "todoIndex": todo, "launchTodoIndex": todo, "questBattleId": None,
            "territoryTypeId": 351, "territoryTypeName": t["name"], "bg": t["bg"], "intendedUse": t["intendedUse"],
            "bakedInCache": is_baked, "bakedScene": bgkey,
            "enemies": [], "allies": [], "win": None, "lose": None, "timeLimitSeconds": None, "levelSync": None,
            "startPosition": None, "complete": True,
            "evidence": f"No QUESTBATTLE#/INSTANCEDUNGEON# param and no YesNoQuestBattle scene. IsAcceptEvent returns true for '{hook[0]['condition'][-80:]}' (decoded quest Lua): the step completes when the player enters TerritoryType 351 (石之家, intended use {t['intendedUse']}), and a cutscene scene plays. ToDo Level {lvl['levelId']} at {lvl['position']} in 351. Listener 5020000 is the generic content-result pseudo listener; the server's 'instanced-battle-no-route' category is a misclassification for this quest.",
            "missing": [] if is_baked else ["bake l1e1 (TerritoryType 351) and serve entry into it"],
            "bakeRequest": None if is_baked else f"{bgkey}: {t['bg']} (TerritoryType 351 石之家) is not in state/conversion-cache/territories",
        })

    doc = {"schemaVersion": 1, "generatedBy": "tools/story/build_quest_battles.py", "date": "2026-12-05",
           "scope": "Instanced steps that block the Ul'dah MSQ route in state.quests (66086, 65856, 66196, 67168, 69599).",
           "evidence": "engineering only: local sheets and decoded quest scripts; nothing run in the client or server",
           "fields": {
               "enemies[].basis": "local-sheet = name presumed from local text by the 推定 rule (unique BNpcName row equal to the QIB target text); unknown = name not bound. Placement is always local-sheet (Level row), never an LGB layout.",
               "enemies[].bNpcNameId": "set only for presumed-text; otherwise null and see bNpcNameCandidates",
               "complete": "true only if enemies + win condition are known with evidence; no quest battle qualifies yet",
               "todoIndex": "ToDo the server reports the block at (completed by the battle/entry result); launchTodoIndex = ToDo whose talk leads to the YesNo",
               "complete(territory-enter-event)": "true means no battle data is missing; the step is still blocked until the l1e1 bake (missing / bakeRequest)"},
           "sources": sources,
           "questBattleSystemDefine": {str(k): v for k, v in system_define.rows.items()},
           "localSapphireCopy": "work/spawn_refs/sapphire-620aed1 holds only per-field bnpc JSON (no quest-battle scripts, no w1t1 file); none of the INIT_POP Level ids or BNpcBase 933/885/883/549/960/961/962 occur in it. tools/job_audit/build_job_trials.py cites upstream src/scripts/instances/questbattles/ (not fetched; a lead only).",
           "battles": out}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for b in out:
        print(b["kind"], b["questId"], b.get("questBattleId"), b["territoryTypeId"], b["bakedInCache"], "complete" if b["complete"] else "incomplete",
              [(e["bNpcBaseId"], e["bNpcNameId"]) for e in b["enemies"]])


if __name__ == "__main__":
    main()
