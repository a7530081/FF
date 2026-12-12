"""E27 patch lane gap-data-3: corrected per-quest definitions for slice 3/6 (index % 6 == 2) of the MISSING DATA reason group.

Reads only local data (definitions-e25d, decoded quest scripts data/story/scenes, TC sheets, spawn datasets, world evidence pack).
Writes only inside work/e27/lanes/gap-data-3/ (stage/ mirror of the new repo files + gap-data-3.patch + register.json).
Run:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/gap-data-3/build_gap_data_3.py
"""
import copy, gzip, json, math, re, sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
LANE = ROOT / "work/e27/lanes/gap-data-3"
REL = "data/original-client/quests/e27-gap-data-3"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
AKU_PAIRS = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/bnpc_base_name_id_membership.csv"
SAPH = "work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl"
PAT = re.compile(r"have no scene mapping|has no BNpcName|has no placement|is not in the placement files|not placed")
# quests of the slice that already have a per-quest definition file in a msq-*/class-*/job-* lane patch
COVERED = {
    65854: "work/e27/lanes/class-MRD/01-data-e27-class-MRD.patch -> e27-class-MRD/65854.json; work/e27/lanes/job-WAR/job-WAR.patch -> e27-job-WAR/65854.json",
    65975: "work/e27/lanes/class-LNC/02-class-lnc-data.patch -> e27-class-LNC/65975.json",
    66102: "work/e27/lanes/class-PGL/class-pgl-data.patch -> e27-class-PGL/66102.json; work/e27/lanes/job-MNK/job-MNK.patch -> e27-job-MNK/66102.json",
    66587: "work/e27/lanes/job-WAR/job-WAR.patch -> e27-job-WAR/66587.json",
    66627: "work/e27/lanes/job-SMN/job-SMN-0001-quest-inventory.patch -> e27-job-SMN/66627.json",
}
NOT_COVERED_NOTE = {65888: "work/e27/lanes/class-THM/class-THM.patch register.json lists 65888 as blocked with definitionFile null (no per-quest definition); job-BLM only lists it under prerequisitesOutsideChain"}

E = dict(
    chain="client-lua-static: IsAcceptEvent chain of data/story/scenes/<q>.json walked in order, consecutive OnScene numbers per accepting (seq, actor)",
    speaker="client-lua-static: speaker key of the scene text (TEXT_<quest>_<SPEAKER>_...) joined to the actor name",
    sapphire="reference (Sapphire 3.3 onTalk, not TC 7.3): " + SAPH,
    empty="client-lua-static: the OnScene handler only returns (empty handler)",
)


def sel():
    st = json.loads((ROOT / "work/codex/arr-base/quest-status.json").read_text("utf-8"))
    grp = sorted([e for e in st if e["status"] == "OPEN" and PAT.search(e.get("reason") or "")], key=lambda e: e["id"])
    return st, grp, [e for i, e in enumerate(grp) if i % 6 == 2]


def ib(define, scenes, completes, basis, **extra):
    return dict(define=define, scenes=scenes, completes=completes, basis=basis, **extra)


# ---------------------------------------------------------------- per-quest scene specs (seq -> interactions replacing same-actor ones)
SPEC = {
    65665: dict(
        seqs={1: [ib("ACTOR1", [2], True, ["sapphire", "chain"])],
              2: [ib("ACTOR2", [4], True, ["speaker:KIKOKUA", "sapphire", "chain"]),
                  ib("ACTOR3", [7], True, ["speaker:KIKOKUB", "sapphire"]),
                  ib("ACTOR4", [10], True, ["speaker:KIKOKUC", "sapphire"]),
                  ib("ACTOR5", [13], True, ["speaker:CONJURERA", "sapphire"]),
                  ib("ACTOR6", [16], True, ["speaker:CONJURERB"], note="Sapphire reference plays Scene00013 for Actor6 too; scene 16 (CONJURERB) is otherwise unused and the three KIKOKU / two CONJURER keys match the three 鬼哭隊隊員 / two 幻術士 actors, so the reference is taken as a slip"),
                  ib("ACTOR7", [18], False, ["speaker:CONJURERC", "sapphire"], note="「請你……先救其他人」: talk before the five rescues; does not count")],
              5: [ib("ACTOR1", [24], True, ["sapphire"])]},
        eventAction=dict(seq=2, note="Sapphire reference starts an EventAction before each rescue scene (eventActionStart(..., EventAction, ...)); the script defines EVENT_ACTION_SEARCH=1 and EVENT_ACTION_=26; which one TC plays is OPEN")),
    65589: dict(
        seqs={2: [ib("ACTOR2", [4], True, ["speaker:ALIANNE", "chain"]),
                  ib("ACTOR3", [5], False, ["chain", "empty"]),
                  ib("ACTOR4", [6], False, ["speaker:CRYSTALSOLDIER00053", "chain"]),
                  ib("ACTOR5", [7], False, ["chain", "empty"]),
                  ib("ACTOR1", [8], False, ["speaker:ALPHINAUD", "chain"]),
                  ib("ACTOR6", [9], False, ["speaker:ILBERD", "chain"])],
              4: [ib("ACTOR8", [34], False, ["speaker:ALIANNE", "chain"]),
                  ib("ACTOR9", [35], False, ["chain", "empty"]),
                  ib("ACTOR10", [36], False, ["speaker:CRYSTALSOLDIER00053", "chain"]),
                  ib("ACTOR11", [37], False, ["chain", "empty"]),
                  ib("ACTOR12", [38], False, ["speaker:RHESHPOLAALI", "chain"])],
              5: [ib("ACTOR13", [39], True, ["speaker:ALIANNE", "chain"])]}),
    65748: dict(
        seqs={2: [ib("ACTOR2", [4], True, ["speaker:PERIMUHAURIMU/TSUBAME/Q1", "chain"]),
                  ib("ACTOR3", [5], False, ["chain", "empty"]), ib("ACTOR4", [6], False, ["chain", "empty"]), ib("ACTOR5", [7], False, ["chain", "empty"])],
              3: [ib("ACTOR6", [8], True, ["speaker:PERIMUHAURIMU", "chain"]),
                  ib("ACTOR7", [9], False, ["chain", "empty"]), ib("ACTOR8", [10], False, ["chain", "empty"]), ib("ACTOR9", [11], False, ["chain", "empty"]),
                  ib("ACTOR3", [12], False, ["chain", "empty"]), ib("ACTOR4", [13], False, ["chain", "empty"]), ib("ACTOR5", [14], False, ["chain", "empty"])],
              4: [ib("ACTOR10", [15], True, ["chain", "cutscene CUT_SCENE_00 ffxiv/jobnin/jobnin30010"]),
                  ib("ACTOR11", [16], False, ["chain", "empty"]), ib("ACTOR12", [17], False, ["chain", "empty"]), ib("ACTOR13", [18], False, ["chain", "empty"]),
                  ib("ACTOR7", [19], False, ["chain", "empty"]), ib("ACTOR8", [20], False, ["chain", "empty"]), ib("ACTOR9", [21], False, ["chain", "empty"])],
              5: [ib("ACTOR14", [22], True, ["speaker:OBORO", "chain"]), ib("ACTOR15", [23], False, ["speaker:TSUBAME", "chain"])],
              6: [ib("ACTOR16", [24], True, ["speaker:BYAKUBU", "chain"]), ib("ACTOR15", [25], False, ["speaker:TSUBAME", "chain"])],
              255: [ib("ACTOR17", [26, 27], True, ["speaker:OBORO", "chain"]), ib("ACTOR16", [28], False, ["speaker:BYAKUBU", "chain"]),
                    ib("ACTOR15", [29], False, ["speaker:TSUBAME", "chain"])]},
        chainCheck="30 scenes (0..29) = seq0 offer+accepted (2) + 27 accepting (seq, actor) pairs + reward continuation 27"),
    65888: dict(
        seqs={2: [ib("ACTOR2", [2], True, ["speaker:AKUMAA", "chain"], repeatScene=3),
                  ib("ACTOR3", [4], True, ["speaker:AKUMAB", "chain"], repeatScene=5),
                  ib("ACTOR4", [6], True, ["speaker:AKUMAC", "chain"], repeatScene=7)],
              4: [ib("ACTOR0", [13, 14], True, ["speaker:COCOBYGO", "chain"], note="scene 14 ends with 可可布奇 asking the player to come to 札爾神祠 when ready; the yes_no_battle scene 15 is not part of this step")],
              5: [ib("ACTOR5", [15], True, ["speaker:COCOBUKI", "chain", "yes_no_battle QUESTBATTLE0"]),
                  ib("ACTOR6", [16], False, ["speaker:COCOBYGO", "chain"]), ib("ACTOR7", [17], False, ["speaker:COCOBANI", "chain"]),
                  ib("ACTOR8", [18], False, ["speaker:COCOBEZI", "chain"]), ib("ACTOR9", [19], False, ["speaker:COCOBOHA", "chain"]),
                  ib("EOBJECT0", [20], False, ["chain", "empty"])]},
        note="the scene-21 empty handler is left unassigned"),
    66391: dict(
        seqs={2: [ib("EOBJECT8", [27], True, ["sapphire", "speaker:SYSTEM 吃光了<28>！"]),
                  ib("ACTOR1", [29], False, ["sapphire", "speaker:NPC"])],
              3: [ib("ACTOR8", [51], True, ["sapphire", "speaker:WHEISKAET"]),
                  ib("ACTOR5", [53], True, ["sapphire", "speaker:LANDENEL"], repeatScene=54, refFlag="UI8BH"),
                  ib("ACTOR4", [55], True, ["sapphire", "speaker:UODHNUN"], repeatScene=56, refFlag="UI8BL"),
                  ib("ACTOR6", [57], True, ["sapphire", "speaker:BRAYFLOX"], repeatScene=58, refFlag="UI8CH"),
                  ib("ACTOR7", [59], True, ["sapphire", "speaker:SHAMANILOHMANI"], repeatScene=61, refFlag="UI8CL"),
                  ib("ACTOR1", [63], False, ["sapphire", "speaker:NPC"])],
              255: [ib("ACTOR0", [75], True, ["sapphire", "speaker:YSHTOLA"]), ib("ACTOR1", [77], False, ["sapphire"]),
                    ib("ACTOR4", [79], False, ["sapphire", "speaker:UODHNUN"]), ib("ACTOR5", [80], False, ["sapphire", "speaker:LANDENEL"]),
                    ib("ACTOR6", [81], False, ["sapphire", "speaker:BRAYFLOX"]), ib("ACTOR7", [82], False, ["sapphire", "speaker:SHAMANILOHMANI"])]},
        drop={2: ["ACTOR2", "EOBJECT8:28"], 3: ["ACTOR2", "ACTOR3"], 255: ["ACTOR2", "ACTOR3"]},
        note="Sapphire reference has no scene for Actor2 (1006313) / Actor3 (1006315); their old order-dp interactions are dropped"),
    66894: dict(
        seqs={2: [ib("EOBJECT0", [9], False, ["chain", "empty"], note="the chain puts EVENTRANGE0 on scene 5 (popup 察覺到了敵人的氣息！), ENEMY0..2 on 6..8, EOBJECT0 on 9")],
              3: [ib("ACTOR2", None, True, ["chain", "empty"], sceneCandidates=[[12], [12, 13]]),
                  ib("ACTOR3", None, True, ["chain", "empty"], sceneCandidates=[[13], [14]])]},
        note="seq 3 has two accepting actors but four empty handlers 12..15: 1 scene each (12/13) or 2 each (12-13/14-15) cannot be told from static data; all four only return"),
    70127: dict(
        seqs={1: [ib("ACTOR0", [2, 3], True, ["speaker:MARCELAIN", "yes_no_battle QUESTBATTLE0", "chain"]),
                  ib("ACTOR1", [4], False, ["speaker:YSHTOLA", "chain"]), ib("ACTOR2", [5], False, ["speaker:YDA", "chain"]),
                  ib("ACTOR3", [6], False, ["speaker:PAPALYMO", "chain"]), ib("ACTOR4", [7], False, ["speaker:THANCRED", "chain"]),
                  ib("EOBJECT0", [8], False, ["chain", "empty"])],
              2: [ib("TERRITORYTYPE1", [9], False, ["chain", "cutscene CUT_SCENE_N_01 ffxiv/gaiuse/gaiuse60150"], trigger="enter-territory",
                     note="IsAcceptEvent seq 2: ENTER_TERRITORY of the PC into TERRITORYTYPE1 (155); whether this scene or the quest-battle result advances seq 2 -> 3 is OPEN")],
              3: [ib("ACTOR5", [10], True, ["speaker:ALPHINAUD", "chain"]), ib("ACTOR0", [11], False, ["speaker:MARCELAIN", "chain"]),
                  ib("ACTOR6", [12], False, ["speaker:CHAUNOLLET", "chain"]), ib("ACTOR7", [13], False, ["speaker:LOANNE", "chain"]),
                  ib("ACTOR8", [14], False, ["speaker:YSHTOLA", "chain"]), ib("ACTOR9", [15], False, ["speaker:YDA", "chain"]),
                  ib("ACTOR10", [16], False, ["speaker:PAPALYMO", "chain"]), ib("ACTOR11", [17], False, ["speaker:THANCRED", "chain"]),
                  ib("ACTOR12", [18], False, ["chain", "empty"]), ib("ACTOR13", [19], False, ["chain", "empty"]), ib("ACTOR14", [20], False, ["chain", "empty"]),
                  ib("ACTOR15", [21], False, ["chain", "empty"]), ib("ACTOR16", [22], False, ["chain", "empty"])],
              255: [ib("ACTOR17", [23], True, ["speaker:MINFILIA", "chain"]), ib("ACTOR0", [24], False, ["speaker:MARCELAIN", "chain"]),
                    ib("ACTOR6", [25], False, ["speaker:CHAUNOLLET", "chain"]), ib("ACTOR7", [26], False, ["speaker:LOANNE", "chain"]),
                    ib("ACTOR12", [27], False, ["chain", "empty"]), ib("ACTOR13", [28], False, ["chain", "empty"]), ib("ACTOR14", [29], False, ["chain", "empty"]),
                    ib("ACTOR15", [30], False, ["chain", "empty"]), ib("ACTOR16", [31], False, ["chain", "empty"])]},
        chainCheck="32 scenes (0..31): seq1 ACTOR0 heads 2 (prompt) + 3 (cutscene), seq2 has one scene (9) for the PC territory-enter event"),
    66039: dict(seqs={}),
}
# kill bindings: quest -> (seq, [ENEMY defines in kill-list order])
KILL_ROWS = {66039: (1, ["ENEMY0", "ENEMY1", "ENEMY2"]), 65589: (4, ["ENEMY%d" % i for i in range(3, 14)])}


def rd(p):
    return json.loads((ROOT / p).read_text("utf-8"))


def scene_kinds(story, n):
    sc = next((s for s in story["scenes"] if s["scene"] == n), None)
    return None if sc is None else sc


def speakers(sc):
    return sorted({st.get("speakerKey") for st in sc["steps"] if st.get("speakerKey")})


def is_empty(sc):
    return all(st["kind"] == "return" for st in sc["steps"])


def line_of(path, needle, start=0):
    for i, l in enumerate((ROOT / path).read_text("utf-8").splitlines(), 1):
        if i > start and needle in l:
            return i
    return None


def build():
    st, grp, sl = sel()
    status = {e["id"]: e for e in st}
    defs = {x["questId"]: x for x in rd("data/original-client/quests/definitions-e25d.json")["quests"]}
    enpc = read_sheet(EXD, "ENpcResident", source_columns={0}).rows
    eobj = read_sheet(EXD, "EObjName", source_columns={0}).rows
    bname = read_sheet(EXD, "BNpcName", source_columns={0}).rows
    level = read_sheet(EXD, "Level").rows
    mine = [e["id"] for e in sl if e["id"] not in COVERED]

    def lv(row):
        r = level[row]
        return dict(levelRow=row, object=r["Column5"], type=r["Column9"], territoryId=r["Column8"], mapId=r["Column7"],
                    position=[round(r["Column%d" % i], 3) for i in range(3)], radius=round(r["Column4"], 3))

    by_obj = {}
    for k, r in level.items():
        if r["Column9"] in (8, 45):
            by_obj.setdefault(r["Column5"], []).append(k)

    # observations (community capture, _TW_7_3_verified false) for the bases needing names
    obs = []
    with gzip.open(ROOT / AKU, "rt", encoding="utf8") as f:
        for i, l in enumerate(f, 1):
            d = json.loads(l)
            if (d["base_id"], d["zone_id"]) in (("3566", 156), ("187", 140)):
                obs.append(dict(line=i, id=d["id"], territoryId=d["zone_id"], base=int(d["base_id"]), nid=d["nid"],
                                position=[round(d["x"], 3), round(d["y"], 3), round(d["z"], 3)], verified=d["_TW_7_3_verified"]))

    out = {}
    for q in mine:
        r = copy.deepcopy(defs[q])
        story = rd("data/story/scenes/%d.json" % q)
        D = story["defines"]
        r["e27"] = dict(lane="gap-data-3", reasonGroup="MISSING DATA", status="closed", registrable=False,
                        sourceDefinition="data/original-client/quests/definitions-e25d.json questId %d" % q,
                        sourceScript="data/story/scenes/%d.json (%s)" % (q, story["source"]["gamePath"]),
                        codexReason=status[q]["reason"], corrections=[], resolved=[], open=[], liveCheck=[])
        spec = SPEC.get(q, {})
        # ---- interactions
        for seq, items in sorted(spec.get("seqs", {}).items()):
            step = next(s for s in r["steps"] if s["seq"] == seq)
            before = [(x.get("actorId"), x.get("headScene"), x.get("confidence")) for x in step["interactions"]]
            new = []
            for it in items:
                dv = D[it["define"]]
                aid = dv["value"]
                kind = "eobj" if it["define"].startswith("EOBJECT") else ("territory" if it["define"].startswith("TERRITORYTYPE") else "enpc")
                name = None
                if kind == "enpc":
                    name = (enpc.get(aid) or {}).get("Column0") or None
                elif kind == "eobj":
                    name = (eobj.get(aid) or {}).get("Column0") or None
                scenes = it["scenes"]
                x = dict(actorId=aid if kind != "territory" else None, actorDefine=it["define"], actorName=name,
                         trigger=it.get("trigger") or ("interact-eobj" if kind == "eobj" else "talk"),
                         headScene=scenes[0] if scenes else None, confidence="e27-inferred")
                if kind == "territory":
                    x["territoryTypeId"] = aid
                if scenes:
                    pp = []
                    for j, n in enumerate(scenes):
                        when = None
                        if j:
                            prev = scene_kinds(story, scenes[j - 1])
                            yn = any(s["kind"] == "yes_no_battle" for s in prev["steps"])
                            when = dict(returnIndex=None, op="any", value=None,
                                        meaning="after the battle prompt is accepted (INFERRED)" if yn else "after the previous scene returns")
                        pp.append(dict(scene=n, playAfter=scenes[j - 1] if j else None, when=when))
                    x["playPlan"] = pp
                    scs = [scene_kinds(story, n) for n in scenes]
                    x["hasCutscene"] = any(s["kind"] == "cutscene" for sc in scs for s in sc["steps"])
                    x["handsOverItems"] = any(s["kind"] == "trade" for sc in scs for s in sc["steps"])
                    qb = None
                    for sc in scs:
                        for s in sc["steps"]:
                            if s["kind"] == "yes_no_battle":
                                dn = s["args"][0]["define"]
                                qb = dict(define=dn, questBattleId=D[dn]["value"], label="client-lua-static (yes_no_battle define) in OnScene%05d" % sc["scene"])
                                if "TERRITORYTYPE0" in D and q == 70127:
                                    qb["battleTerritoryTypeId"] = D["TERRITORYTYPE0"]["value"]
                                    qb["battleTerritoryLabel"] = "client-lua-static define TERRITORYTYPE0 (MEASURED-static)"
                    x["startsQuestBattle"] = qb
                    x["speakers"] = sorted({k for sc in scs for k in speakers(sc)})
                    x["emptyHandlers"] = [sc["scene"] for sc in scs if is_empty(sc)]
                else:
                    x["playPlan"] = None
                    x["sceneCandidates"] = it["sceneCandidates"]
                    x["hasCutscene"] = False
                    x["handsOverItems"] = False
                    x["startsQuestBattle"] = None
                x["tradeItems"] = []
                x["completesStep"] = it["completes"]
                if "repeatScene" in it:
                    x["repeatScene"] = it["repeatScene"]
                    x["repeatLabel"] = ("reference (Sapphire 3.3 flag %s < 1 -> first scene, else repeat)" % it["refFlag"]) if it.get("refFlag") else "INFERRED (same speaker key, text repeated in the next sequence)"
                x["e27"] = dict(label="INFERRED", basis=[E.get(b, b) if not b.startswith("speaker:") else "%s; key %s" % (E["speaker"], b[8:]) for b in it["basis"]])
                if it.get("note"):
                    x["e27"]["note"] = it["note"]
                new.append(x)
            ids_new = {(x["actorId"]) for x in new if x["actorId"] is not None}
            drops = spec.get("drop", {}).get(seq, [])
            drop_ids, drop_pairs = set(), set()
            for dd in drops:
                if ":" in dd:
                    a, sn = dd.split(":")
                    drop_pairs.add((D[a]["value"], int(sn)))
                else:
                    drop_ids.add(D[dd]["value"])
            keep = [x for x in step["interactions"] if x.get("actorId") not in ids_new and x.get("actorId") not in drop_ids
                    and (x.get("actorId"), x.get("headScene")) not in drop_pairs]
            if q == 70127 and seq == 2:
                keep = []
            step["interactions"] = new + keep
            after = [(x.get("actorId"), x.get("headScene"), x.get("confidence")) for x in step["interactions"]]
            # step.scenes: scenes of the completing interactions
            sc_list = []
            for x in new:
                if x["completesStep"] and x["playPlan"]:
                    for p in x["playPlan"]:
                        sc = scene_kinds(story, p["scene"])
                        ks = {s["kind"] for s in sc["steps"]}
                        sc_list.append(dict(scene=p["scene"], offer="quest_offer" in ks, accepted="quest_accepted" in ks,
                                            reward="quest_reward" in ks, completed="quest_completed" in ks))
            if sc_list:
                step["scenes"] = sc_list
            r["e27"]["corrections"].append(dict(seq=seq, field="steps[].interactions", before=before, after=after, label="INFERRED"))
        # ---- placements of target ENpcs that had no territory
        for step in r["steps"]:
            for t in step["targetEnpc"]:
                if t.get("territoryId") is None:
                    rows = by_obj.get(t["enpcBaseId"], [])
                    if len(rows) == 1:
                        L = lv(rows[0])
                        t.update(territoryId=L["territoryId"], levelRow=L["levelRow"], position=L["position"],
                                 evidence="TC Level row %d (Type %d, Object %d) [e27 gap-data-3, MEASURED sheet row]" % (L["levelRow"], L["type"], L["object"]))
                        r["e27"]["corrections"].append(dict(seq=step["seq"], field="targetEnpc[%d] placement" % t["enpcBaseId"], before=None,
                                                            after=dict(territoryId=L["territoryId"], levelRow=L["levelRow"]), label="MEASURED",
                                                            source="TC Level row %d" % L["levelRow"]))
                    else:
                        r["e27"]["open"].append(dict(kind="placement", enpcBaseId=t["enpcBaseId"], levelRows=rows))
        out[q] = r

    # ---- kill bindings
    for q, (seq, enemies) in KILL_ROWS.items():
        r = out[q]
        D = rd("data/story/scenes/%d.json" % q)["defines"]
        step = next(s for s in r["steps"] if s["seq"] == seq)
        rows = [lv(D[e]["value"]) for e in enemies]
        spawn_file = "data/original-client/spawns/%d.json" % rows[0]["territoryId"]
        sp = rd(spawn_file)
        twins = {}
        for x in sp.get("separate", {}).get("levelSheet", []) if isinstance(sp.get("separate", {}).get("levelSheet"), list) else []:
            twins[x["levelRowId"]] = x.get("legacyTwin")
        step["e27EnemyRows"] = []
        for e, L in zip(enemies, rows):
            tw = twins.get(L["levelRow"])
            near = [o for o in obs if o["base"] == L["object"] and o["territoryId"] == L["territoryId"] and math.dist(o["position"], L["position"]) <= max(L["radius"], 6.0) + 0.01]
            ent = dict(define=e, **L, legacyTwin=tw, observationsWithinRadius=[dict(line=o["line"], id=o["id"], nid=o["nid"], position=o["position"],
                                                                                   distance=round(math.dist(o["position"], L["position"]), 2)) for o in near])
            step["e27EnemyRows"].append(ent)
        # resolve per base
        for k in step["kills"]:
            base = k["bnpcBaseId"]
            ents = [x for x in step["e27EnemyRows"] if x["object"] == base]
            tw_names = {x["legacyTwin"]["bnpcNameId"] for x in ents if x["legacyTwin"]}
            ob_names = {o["nid"] for x in ents for o in x["observationsWithinRadius"]}
            if k.get("bnpcNameId"):
                continue
            cand = set(tw_names or ob_names)
            if len(cand) == 1:
                nid = cand.pop()
                k["bnpcNameId"], k["bnpcName"] = nid, bname[nid]["Column0"]
                k["name"] = bname[nid]["Column0"]  # FINAL fix (REVIEW must-fix 1): the e25d alias field carried null; TC BNpcName text verbatim
                k["layoutLevelRows"] = [x["levelRow"] for x in ents]
                k["nameEvidence"] = "INFERRED (e27 gap-data-3: %s; see e27.resolved)" % ("Sapphire 3.3 legacy layout twin of the same instance id" if tw_names else "community observation within the Level row radius")
            else:
                k["nameEvidence"] = "OPEN (e27 gap-data-3: candidates %s)" % sorted(cand)
        # de-duplicate the binding notes
        done = set()
        for k in step["kills"]:
            base = k["bnpcBaseId"]
            if base in done or not k.get("nameEvidence", "").startswith("INFERRED"):
                continue
            done.add(base)
            ents = [x for x in step["e27EnemyRows"] if x["object"] == base]
            ev = [dict(label="MEASURED", source="TC Level rows %s: Type 9, Object (BNpcBase) %d, territory %d (script defines %s)" % ([x["levelRow"] for x in ents], base, ents[0]["territoryId"], [x["define"] for x in ents])),
                  dict(label="MEASURED", source="TC BNpcName row %d = %s" % (k["bnpcNameId"], k["bnpcName"]))]
            for x in ents:
                if x["legacyTwin"]:
                    ln = line_of(spawn_file, '"levelRowId": %d' % x["levelRow"])
                    ev.append(dict(label="INFERRED", source="%s:%s legacyTwin of Level row %d: groupKey %s, baseEqual %s, distance %sm, bnpcNameId %d (tier sapphire_33_reference, not TC)" % (
                        spawn_file, ln, x["levelRow"], x["legacyTwin"]["groupKey"], x["legacyTwin"]["baseEqual"], x["legacyTwin"]["distanceM"], x["legacyTwin"]["bnpcNameId"])))
                for o in x["observationsWithinRadius"]:
                    ev.append(dict(label="INFERRED", source="%s line %d (id %d): base %d, name id %d at %s, %sm from Level row %d (community capture, _TW_7_3_verified false)" % (
                        AKU, o["line"], o["id"], base, o["nid"], o["position"], o["distance"], x["levelRow"])))
            others = sorted({o["nid"] for o in obs if o["base"] == base} - {k["bnpcNameId"]})
            if others:
                ev.append(dict(label="MEASURED", source="the same base %d carries other names elsewhere in this territory (%s): the binding rests on the instance rows, not on the base" % (base, others)))
            r["e27"]["resolved"].append(dict(kind="kill-name", seq=seq, bnpcBaseId=base, bnpcNameId=k["bnpcNameId"], name=k["bnpcName"], label="INFERRED", evidence=ev))
        for k in step["kills"]:
            if not k.get("bnpcNameId"):
                r["e27"]["open"].append(dict(kind="kill-name", seq=seq, bnpcBaseId=k["bnpcBaseId"]))
    return grp, sl, out


# ---------------------------------------------------------------- resolution summaries, open items, live checks
RESULT = {
    65589: dict(result="partly resolved", resolved=["seq 2 scene map (ACTOR2 阿麗亞娜 -> 4, completes); seq 2/4 shifted neighbours corrected; seq 5 confirmed (39)",
                                                   "seq 4 kill name base 3566 -> 3179 第六大隊魔導先鋒 (community observation at Level row 5045957)"],
                open=["seq 3/4 event-enemy spawn and counting (K2), capability event-enemies (not this lane)"],
                live="quest 65589 seq 2: talk to 阿麗亞娜 (1009962, Level 5045511, 糾纏濕地林) and confirm scene 4 plays and seq -> 3; seq 4: read the nameplate of the enemy spawned at Level row 5045957 (expected 第六大隊魔導先鋒)"),
    65665: dict(result="resolved (INFERRED)", resolved=["seq 2 five rescue targets -> 4/7/10/13/16 (1000512 now mapped), 負傷的魔道士 seq 2 -> 18 (non-counting)", "seq 1 -> 2 and seq 5 -> 24 confirmed by the Sapphire reference"],
                open=["event action played before each rescue scene (EVENT_ACTION_SEARCH=1 vs EVENT_ACTION_=26)", "quest battle seq 4 (capability quest-battle)"],
                live="quest 65665 seq 2: talk to 膽怯的鬼哭隊隊員 (1000512, Level 1475678) and 剛毅的幻術士 (1000515): confirm scenes 4 and 13 play with the KIKOKUA / CONJURERA lines and UI8AL rises by 1 each; note the cast bar action id"),
    65748: dict(result="resolved (INFERRED)", resolved=["seq 4 不可思議的農婦 1010611 -> cutscene scene 15 (completes)", "seq 2/3 shifted maps corrected (1010607 -> 8, 1010606 -> 7)", "placements of 1010603/1010607/1010611 from TC Level rows"],
                open=[], live="quest 65748 seq 3: talk to 佩利姆・哈烏利姆 (1010607, Level 5327240) and confirm scene 8 (PERIMUHAURIMU + NINJA00212 lines) plays; seq 4: talk to 1010611 (Level 5327272, territory 139) and confirm cutscene jobnin30010 plays and seq -> 5"),
    65888: dict(result="resolved (INFERRED)", resolved=["seq 5 可可布奇 1002310 -> scene 15 (yes_no_battle QB 42, completes); seq 4 ends at scene 14", "seq 2 scholars -> 2/4/6 (repeat 3/5/7); placements of 1002307/1002308/1002309 from TC Level rows"],
                open=["EObj 2001757 has no Level row and no EObjName text (placement OPEN; scene 20 is an empty handler)", "quest battle 42 (capability quest-battle)",
                      "data/original-client/quest-battles/index.json records the QB 42 entry as seq 4 / 可可比格 / scene 15; this definition disagrees (seq 5 / 可可布奇 at 札爾神祠); the integrator decides"],
                live="quest 65888 seq 4: hand the papers to 可可比格 and confirm the step ends after scene 14 without a battle prompt; seq 5: talk to 可可布奇 (1002310, Level 4009278, territory 145) and confirm the yes/no battle prompt for QB 42"),
    66039: dict(result="resolved (INFERRED)", resolved=["kill name base 187 -> 901 棱柱礦爬蟲 at Level rows 3952090/3952281/3952286 (Sapphire legacy layout twin per instance)"],
                open=["eobj-triggered spawn of the three ENEMY rows and the UI8AH count of 2 (capability eobj-interact / event-enemies, not this lane)"],
                live="quest 66039 seq 1: interact with 礦石所在地 2001368 and read the nameplate of the spawned enemy (expected 棱柱礦爬蟲; the journal writes 稜柱)"),
    66391: dict(result="resolved (INFERRED)", resolved=["seq 3 five heroes mapped: 維斯凱特 51, 朗德內爾 53/54, 烏・歐德・努恩 55/56, 布雷福洛克斯 57/58, 夏馬尼・洛馬尼 59/61", "seq 2 三大美味 2002598 -> 27 (was 28, an empty handler)", "Actor2/Actor3 order-dp interactions dropped"],
                open=["seq 3 per-hero flags (Sapphire UI8BH/BL/CH/CL) and the UI8AH todo count are reference only"],
                live="quest 66391 seq 3: talk to 朗德內爾 (1006317) first and confirm scene 53 (「膽量」 line) plays, then again and confirm 54; seq 2: interact with 三大美味 2002598 and confirm 「吃光了」 (scene 27)"),
    66894: dict(result="open", resolved=["seq 2 EOBJECT0 2003590 -> 9 (was 5, the EVENTRANGE0 popup)", "seq 1 order confirmed by the chain (ACTOR1 2/3, ACTOR0 4)"],
                open=["seq 3 corpse scenes: 12/13 or 12-13/14-15 (all empty handlers); headScene left null with sceneCandidates", "event action before the corpse scenes (EVENT_ACTION_PROCESS_MIDDLE=16 / _LONG=17)"],
                live="quest 66894 seq 3: with our server sending scene 12 for 士兵的遺體 1008684 (Level 4628578) and 13 for 1008685 (Level 4628579), confirm the client plays each without error (empty handlers), UI8AL reaches 2 and seq -> 255; the official numbering itself cannot be observed on a local server"),
    70127: dict(result="resolved (INFERRED)", resolved=["seq 1 馬瑟蘭 -> scene 2 (yes_no_battle QB 5063, level gate < 50) then 3 (cutscene bosdra00010)", "seq 2 PC enters territory 155 -> scene 9 (cutscene gaiuse60150)", "battle territory TerritoryType 1068 (script define TERRITORYTYPE0)"],
                open=["QuestBattle row 5063 is not in the local QuestBattle sheet; battle content (enemies 0 in quest-battles/index.json) OPEN", "capability quest-battle",
                      "seq 2 -> 3 trigger: quest-battle result or the territory-enter scene 9"],
                live="quest 70127 seq 1: talk to 馬瑟蘭 (1006454) and confirm the yes/no battle prompt (scene 2), then whether cutscene bosdra00010 (scene 3) plays before or after the zone move to 1068"),
}


def finish(grp, sl, out):
    blocked = []
    for q, r in sorted(out.items()):
        R = RESULT[q]
        r["e27"]["result"] = R["result"]
        r["e27"]["summary"] = R["resolved"]
        r["e27"]["open"] = [dict(kind="text", detail=t) for t in R["open"]] + r["e27"]["open"]
        r["e27"]["liveCheck"] = R["live"]
        if SPEC.get(q, {}).get("note"):
            r["e27"]["note"] = SPEC[q]["note"]
        if SPEC.get(q, {}).get("chainCheck"):
            r["e27"]["chainCheck"] = SPEC[q]["chainCheck"]
        if SPEC.get(q, {}).get("eventAction"):
            r["e27"]["eventAction"] = SPEC[q]["eventAction"]
        if q in NOT_COVERED_NOTE:
            r["e27"]["coverageNote"] = NOT_COVERED_NOTE[q]
        blocked.append(dict(questId=q, name=r["name"], level=r["level"], file="e27-gap-data-3/%d.json" % q, result=R["result"],
                            capabilities=r.get("capabilities"), open=R["open"], liveCheck=R["live"]))
    reg = dict(schema="e27-gap-data-3-register/1", lane="gap-data-3", enabled=False,
               note="INERT: nothing reads this file. register[] is empty: every quest stays closed until the live checks pass. blocked[] lists the corrected definitions with their remaining open items.",
               selection=dict(source="work/codex/arr-base/quest-status.json",
                              rule="status == OPEN and reason matches /%s/; sorted by id; index %% 6 == 2" % PAT.pattern,
                              groupSize=len(grp), groupIds=[e["id"] for e in grp], slice=[e["id"] for e in sl]),
               covered=[dict(questId=q, by=v) for q, v in sorted(COVERED.items())],
               register=[], blocked=blocked)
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
    files = [("%s/%d.json" % (REL, q), dump(r)) for q, r in sorted(out.items())]
    files.append(("%s/register.json" % REL, dump(reg)))
    files.append(("%s/check_gap_data_3.py" % REL, (LANE / "check_gap_data_3.py").read_text("utf-8")))
    for rel, text in files:
        p = LANE / "stage" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, "utf-8", newline="\n")
    (LANE / "register.json").write_text(dump(reg), "utf-8", newline="\n")
    (LANE / "gap-data-3.patch").write_text(patch_for(files), "utf-8", newline="\n")
    print("group", len(grp), "slice", [e["id"] for e in sl], "covered", sorted(COVERED), "written", sorted(out))


if __name__ == "__main__":
    main()
