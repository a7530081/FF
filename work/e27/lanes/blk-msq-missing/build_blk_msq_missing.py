"""E27 BLOCKER lane blk-msq-missing.

1. Writes the three 2.0 main-story definitions that no lane covers (66280 蠻神拉姆, 66282 從森林歸來, 66053 陰雲籠罩) in the
   definitions-e25d plan() shape (same keys as data/original-client/quests/definitions-e25d.json entries) plus an `e27` evidence block.
   definitions-e25d skips them only because work/quest-data/cache/records.json has completeness.stepsTyped == false for them
   (their 5010000 / 5020000 steps are typed "unknown"); this builder types those steps and binds every scene.
2. Re-examines the 34 "missing-data" quests of work/e27/lanes/arr-quest-status-v2.json (with Codex work/codex/takeover2/missing-34 and
   gap-definitions as clue data only) and writes reexamine-34.json: per missing datum the result (RESOLVED-INFERRED / CANDIDATE / OPEN),
   the exact datum still missing, and the evidence.

Reads only local data. Writes only inside work/e27/lanes/blk-msq-missing/ (stage/ mirror + patch + register copy).
Run:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/blk-msq-missing/build_blk_msq_missing.py
"""
import copy, glob, gzip, json, math, re, sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
LANE = ROOT / "work/e27/lanes/blk-msq-missing"
REL = "data/original-client/quests/e27-blk-msq-missing"
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

SAPH = "work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl"
AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
V2 = "work/e27/lanes/arr-quest-status-v2.json"
MSQ = (66053, 66280, 66282)


def rd(p):
    return json.loads((ROOT / p).read_text("utf-8"))


def line_of(path, needle):
    with open(ROOT / path, encoding="utf-8") as f:
        for i, l in enumerate(f, 1):
            if needle in l:
                return i
    return None


def saph_line(qid, method):
    return line_of(SAPH, '"record_id":"%s:%s:' % (CLASS[qid], method))


ROWS = {}
CLASS = {66053: "ManFst313", 66280: "GaiUsa402", 66282: "GaiUsa404"}

# ---------------------------------------------------------------- sheets (MEASURED)
ENPC = read_sheet(EXD, "ENpcResident", source_columns={0}).rows
EOBJ = read_sheet(EXD, "EObjName", source_columns={0}).rows
BNAME = read_sheet(EXD, "BNpcName", source_columns={0}).rows
EMOTE = read_sheet(EXD, "Emote", row_ids={22}).rows
EVITEM = read_sheet(EXD, "EventItem", row_ids={2000596}).rows
LEVEL = read_sheet(EXD, "Level").rows
QUEST = read_sheet(EXD, "Quest", row_ids=set(MSQ) | {65583, 65592, 65610, 65612, 65628, 65662, 65684, 65800, 65801, 65854, 65855, 65886, 65887,
                                                       65889, 65975, 65992, 66098, 66102, 66103, 66585, 66587, 66601, 66611, 66613, 66614,
                                                       66617, 66627, 66629, 66894, 70058, 70127}).rows


def lv(row):
    r = LEVEL[row]
    return dict(levelRow=row, object=r["Column5"], type=r["Column9"], territoryId=r["Column8"], mapId=r["Column7"],
                position=[round(r["Column%d" % i], 3) for i in range(3)], radius=round(r["Column4"], 3))


BY_OBJ = {}
for _k, _r in LEVEL.items():
    BY_OBJ.setdefault(_r["Column5"], []).append(_k)


def enpc_name(i):
    return (ENPC.get(i) or {}).get("Column0", "")


def enpc_ref(i, evidence_extra=None, row=None):
    rows = [row] if row and row in LEVEL and LEVEL[row]["Column5"] == i else [k for k in BY_OBJ.get(i, []) if LEVEL[k]["Column9"] == 8]
    if len(rows) == 1:
        L = lv(rows[0])
        return dict(enpcBaseId=i, name=enpc_name(i), territoryId=L["territoryId"], levelRow=L["levelRow"], position=L["position"],
                    evidence="client-sheet (TC Level row %d Type 8 Object %d; ENpcResident %d name) [e27 blk-msq-missing, MEASURED]" % (L["levelRow"], i, i))
    return dict(enpcBaseId=i, name=enpc_name(i), territoryId=None, levelRow=None, position=None,
                evidence=evidence_extra or "no TC Level row (Type 8) for this ENpc: placement OPEN")


# ---------------------------------------------------------------- scene helpers (client-lua-static)
def scene(story, n):
    return next(s for s in story["scenes"] if s["scene"] == n)


def kinds(sc):
    return {s["kind"] for s in sc["steps"]}


def speakers(sc):
    out = set()
    for s in sc["steps"]:
        if s["method"] == "Talk":
            a = s["args"][2]
            if isinstance(a, dict) and str(a.get("define", "")).startswith("TEXT_"):
                out.add(a["define"].split("_")[3])
        if s["method"] == "SystemTalk":
            out.add("SYSTEM")
    return sorted(out)


def is_empty(sc):
    return all(s["kind"] == "return" for s in sc["steps"])


def cutscenes(story, sc):
    D = story["defines"]
    out = []
    for s in sc["steps"]:
        if s["method"] == "PlayCutScene":
            dn = s["args"][0]["define"]
            out.append(dict(define=dn, cutsceneId=D[dn]["value"], file=D[dn].get("cutscene")))
    return out


def flat_scenes(story, nums):
    out = []
    for n in nums:
        k = kinds(scene(story, n))
        out.append(dict(scene=n, offer="quest_offer" in k, accepted="quest_accepted" in k, reward="quest_reward" in k, completed="quest_completed" in k))
    return out


# ---------------------------------------------------------------- MSQ specs
# Each interaction: (define, scenes, completes, trigger, basis keys, when-list for continuation scenes, note)
B = dict(
    offer="client-lua-static: OnScene00000 QuestOffer + OnScene00001 QuestAccepted (structure)",
    chain="client-lua-static: listener rows (work/quest-data/cache/records.json listenerParamsRaw, client-sheet) merged with the IsAcceptEvent hook order of data/story/scenes/<q>.json; consecutive OnScene numbers per accepting (seq, actor); scene count matches exactly",
    empty="client-lua-static: the OnScene handler only returns (empty handler)",
)


def ib(define, scenes, completes, trigger, basis, when=None, note=None):
    return dict(define=define, scenes=scenes, completes=completes, trigger=trigger, basis=basis, when=when or [], note=note)


SPEC = {
    66053: dict(
        chainCheck="11 scenes (0..10) = offer 0 + accepted 1 + 8 accepting (seq, actor) pairs [seq1 ACTOR1; seq2 territory, ACTOR2..5; seq3 ACTOR6; seq255 ACTOR7] + reward continuation 10",
        steps={
            0: dict(type="accept", items=[ib("ACTOR0", [0, 1], True, "talk-issuer", ["offer", "saph:onTalk", "saph:Scene00000Return"],
                                             when=[dict(returnIndex=0, op="==", value=1, meaning="offer accepted")])]),
            1: dict(type="talk", items=[ib("ACTOR1", [2], True, "talk", ["chain", "saph:onTalk", "saph:Scene00002Return"],
                                           note="speaker keys RASHAHT + MINFILIA (linkpearl, LOC_TALKSHAPE1); RASHAHT has no name join in data/story/scenes speakers, the actor is bound by the chain and the Sapphire reference (Actor1 / Seq1 -> Scene00002 -> Seq2)")]),
            2: dict(type="enter-area", items=[
                ib("TERRITORYTYPE0", [3], True, "enter-territory", ["chain", "saph:onEnterTerritory", "saph:Scene00003Return"],
                   note="IsAcceptEvent SEQ_2 first branch accepts BASE_ID_TERRITORY_TYPE (territory-entry event); TERRITORYTYPE0 = 212 砂之家; scene 3 is only FadeIn(FADE_SHORT). Reference: onEnterTerritory -> Scene00003 -> sendEventNotice + Seq3"),
                ib("ACTOR2", [4], False, "talk", ["chain", "saph:onTalk", "speaker:NPCA"], note="ambient (Sapphire Scene00004Return is empty)"),
                ib("ACTOR3", [5], False, "talk", ["chain", "saph:onTalk", "speaker:NPCB"], note="ambient (Sapphire Scene00005Return is empty)"),
                ib("ACTOR4", [6], False, "talk", ["chain", "empty"], note="empty handler; Sapphire onTalk Actor4 has no scene"),
                ib("ACTOR5", [7], False, "talk", ["chain", "empty"], note="empty handler; Sapphire onTalk Actor5 has no scene")],
                areaTodo=1),
            3: dict(type="talk", items=[ib("ACTOR6", [8], True, "talk", ["chain", "saph:onTalk", "saph:Scene00008Return"],
                                           note="records.json types this step 'investigate' from the ToDo text 調查周圍; the target is ENpcResident 1007467, so it is typed talk here (INFERRED). The script defines EVENT_ACTION_SEARCH = 1: whether an event action (search cast bar) plays before scene 8 is OPEN")]),
            255: dict(type="report", items=[ib("ACTOR7", [9, 10], True, "talk", ["chain", "saph:onTalk", "saph:Scene00009Return", "saph:Scene00010Return"],
                                               when=[dict(returnIndex=0, op="==", value=1, meaning="menu choice 3 played QuestReward (client returns result 11 only on choice 3; choices 1/2 return 0 and end the event) -- reference Scene00009Return result(0) == 1 -> Scene00010 (INFERRED)")],
                                               note="scene 9 is a 3-choice Menu (TEXT_MANFST313_00517_Q1_000_050); only choice 3 reaches QuestReward; scene 10 plays cutscene 248 then QuestCompleted")]),
        }),
    66280: dict(
        chainCheck="12 scenes (0..11) = offer 0 + accepted 1 + 9 accepting pairs [seq1 ACTOR1, EOBJECT0, ACTOR2, ACTOR3, ACTOR4; seq255 ACTOR5, ACTOR2, ACTOR3, ACTOR4] + trade continuation 8",
        steps={
            0: dict(type="accept", items=[ib("ACTOR0", [0, 1], True, "talk-issuer", ["offer", "saph:onTalk", "saph:Scene00000Return", "saph:Scene00001Return"],
                                             when=[dict(returnIndex=0, op="==", value=1, meaning="offer accepted")],
                                             note="scene 1 plays cutscene 242 (manfst30710) then QuestAccepted")],
                    eventItemGrant=True),
            1: dict(type="use-emote", items=[
                ib("EOBJECT0", [3], True, "use-emote", ["chain", "saph:onEmote", "saph:Scene00003Return"],
                   note="scene 3 = landscape camera LOC_POS_CAM1 (Level 4334898) + SystemTalk TEXT_GAIUSA402_00744_SYSTEM_000_010; chain puts EOBJECT0 (2001957 指定地點) on scene 3 and the reference plays Scene00003 on emote EmoteLookout in Seq1, then SeqFinish. Which event carries the emote (the EObj event or the player range event ACTOR1) is OPEN"),
                ib("ACTOR1", [2], False, "range", ["chain", "empty"],
                   note="ACTOR1 = 5010000 (player); listener row 1 conditionType 4 conditionValue 4323294 = EVENTRANGE0 (Level Type 49, territory 152). IsAcceptEvent accepts it while UI8AL < 1; scene 2 is an empty handler"),
                ib("ACTOR2", [4], False, "talk", ["chain", "empty"]),
                ib("ACTOR3", [5], False, "talk", ["chain", "empty"]),
                ib("ACTOR4", [6], False, "talk", ["chain", "empty"])],
                eobjTarget=2001957, areaTodo=0, emote=22),
            255: dict(type="report", items=[
                ib("ACTOR5", [7, 8], True, "talk", ["chain", "saph:onTalk", "saph:Scene00007Return", "saph:Scene00008Return"],
                   when=[dict(returnIndex=0, op="==", value=1, meaning="hand-over confirmed (ret#NpcTrade == 1 in the client Lua; reference Scene00007Return result(0) == 1 -> Scene00008)")],
                   note="scene 7 NpcTrade of ITEM0 2000596 x1 (GetNpcTradeItemInfo for SEQ_FINISH / ACTOR5); scene 8 QuestReward -> QuestCompleted, otherwise CancelNpcTrade"),
                ib("ACTOR2", [9], False, "talk", ["chain", "empty"]),
                ib("ACTOR3", [10], False, "talk", ["chain", "empty"]),
                ib("ACTOR4", [11], False, "talk", ["chain", "empty"])],
                trade=True)}),
    66282: dict(
        chainCheck="5 scenes (0..4) = offer 0 + accepted 1 + seq1 ACTOR1 2 + seq2 territory entry 3 + seq255 ACTOR2 4. The client script has no IsAcceptEvent hook, so seq 2 rests on the listener row (5020000, actorSpawnSeq 2) and the Sapphire reference only",
        steps={
            0: dict(type="accept", items=[ib("ACTOR0", [0, 1], True, "talk-issuer", ["offer", "saph:onTalk", "saph:Scene00000Return"],
                                             when=[dict(returnIndex=0, op="==", value=1, meaning="offer accepted")])]),
            1: dict(type="talk", items=[ib("ACTOR1", [2], True, "talk", ["speaker:TATARU", "saph:onTalk", "saph:Scene00002Return"])]),
            2: dict(type="enter-area", items=[ib("TERRITORYTYPE0", [3], True, "enter-territory", ["saph:onEnterTerritory", "saph:Scene00003Return"],
                                                  note="no IsAcceptEvent hook in the client script; reference: onEnterTerritory (Seq2) -> Scene00003 -> sendEventNotice + SeqFinish. Scene 3 plays cutscene 96 (manfst30810). TERRITORYTYPE0 = 212 砂之家")],
                    areaTodo=1),
            255: dict(type="report", items=[ib("ACTOR2", [4], True, "talk", ["speaker:MINFILIA", "saph:onTalk", "saph:Scene00004Return"])])}),
}


def basis_text(qid, b):
    if b.startswith("saph:"):
        m = b[5:]
        return "reference (Sapphire 3.3 %s::%s, not TC 7.3): %s:%s" % (CLASS[qid], m, SAPH, saph_line(qid, m))
    if b.startswith("speaker:"):
        return "client-lua-static: speaker key %s of the scene text (TEXT_<quest>_<SPEAKER>_...)" % b[8:]
    return B[b]


def route_order(chain, qid):
    """plan(): route.setdefault over uldah, gridania, limsa -> the first route index (an int)"""
    for k in ("uldah", "gridania", "limsa"):
        if qid in chain["routes"][k]:
            return chain["routes"][k].index(qid)
    return None


def build_msq(qid):
    rec = rd("work/quest-data/cache/records.json")[str(qid)]
    story = rd("data/story/scenes/%d.json" % qid)
    D = story["defines"]
    spec = SPEC[qid]
    qrow = QUEST[qid]
    # sanity: names and chain
    assert qrow["Column0"] == rec["name"], (qid, qrow["Column0"], rec["name"])
    used = sorted(n for st in spec["steps"].values() for it in st["items"] for n in it["scenes"])
    assert used == list(range(len(story["scenes"]))), (qid, used)
    ROWS.clear()
    for a in [rec["issuer"], rec["receiver"]] + [a for s in rec["steps"] for a in s.get("actors", [])]:
        if a.get("id") and a.get("levelId"):
            ROWS.setdefault(a["id"], a["levelId"])
    steps = []
    open_items, resolved = [], []
    for seq, st in sorted(spec["steps"].items(), key=lambda kv: (kv[0] == 255, kv[0])):
        rs = next(s for s in rec["steps"] if s.get("seq") == seq)
        its = []
        for it in st["items"]:
            dn = it["define"]
            val = D[dn]["value"]
            if dn.startswith("TERRITORYTYPE"):
                aid, name = None, None
            elif dn.startswith("EOBJECT"):
                aid, name = val, (EOBJ.get(val) or {}).get("Column0", "")
            elif val == 5010000:
                aid, name = val, None
            else:
                aid, name = val, enpc_name(val)
            scs = [scene(story, n) for n in it["scenes"]]
            pp = []
            for j, n in enumerate(it["scenes"]):
                pp.append(dict(scene=n, playAfter=it["scenes"][j - 1] if j else None, when=it["when"][j - 1] if j else None))
            x = dict(actorId=aid, actorDefine=dn, actorName=name, trigger=it["trigger"], headScene=it["scenes"][0],
                     confidence="structure" if it["trigger"] == "talk-issuer" else "e27-inferred", playPlan=pp,
                     hasCutscene=any("cutscene" in kinds(sc) for sc in scs), handsOverItems=any("trade" in kinds(sc) for sc in scs),
                     tradeItems=[], startsQuestBattle=None, completesStep=it["completes"],
                     speakers=sorted({k for sc in scs for k in speakers(sc)}), emptyHandlers=[sc["scene"] for sc in scs if is_empty(sc)],
                     cutscenes=[c for sc in scs for c in cutscenes(story, sc)])
            if dn.startswith("TERRITORYTYPE"):
                x["territoryTypeId"] = val
            if x["handsOverItems"]:
                x["tradeItems"] = [dict(define="ITEM0", eventItemId=D["ITEM0"]["value"], name=EVITEM[D["ITEM0"]["value"]]["Column0"], count=1,
                                        evidence="client-lua-static GetNpcTradeItemInfo {1=ITEM0, 2=1} for SEQ_FINISH / ACTOR5; EventItem sheet name")]
            x["e27"] = dict(label="MEASURED-static" if it["trigger"] == "talk-issuer" else "INFERRED", basis=[basis_text(qid, b) for b in it["basis"]])
            if it["note"]:
                x["e27"]["note"] = it["note"]
            its.append(x)
        # targets
        tgt = []
        for it in st["items"]:
            dn = it["define"]
            if dn.startswith("ACTOR") and it["completes"] and D[dn]["value"] != 5010000:
                tgt.append(enpc_ref(D[dn]["value"], row=ROWS.get(D[dn]["value"])))
        present = []
        for it in st["items"]:
            dn = it["define"]
            if dn.startswith("ACTOR") and not it["completes"] and D[dn]["value"] != 5010000:
                ref = enpc_ref(D[dn]["value"])
                if ref["territoryId"] is None:
                    lay = layout_place(D[dn]["value"])
                    if lay:
                        ref.update(lay)
                present.append(ref)
        todos = [dict(index=t["todoIndex"], text=t["text"], qty=t["qty"], counter=(t.get("luaCounter") or {}).get("var"),
                      counterMax=(t.get("luaCounter") or {}).get("max")) for t in rs.get("todos", [])]
        step = dict(seq=seq, type=st["type"], targetEnpc=tgt, todos=todos, kills=[],
                    scenes=flat_scenes(story, next(i["scenes"] for i in st["items"] if i["completes"])),
                    interactions=its, targetEobj=[], areaRows=[], journalText=(rs.get("journalText") or {}).get("text"))
        if present:
            step["presentEnpc"] = present
        if st.get("eobjTarget"):
            e = st["eobjTarget"]
            rows = [k for k in BY_OBJ.get(e, []) if LEVEL[k]["Column9"] == 45]
            L = lv(rows[0])
            step["targetEobj"] = [dict(eobjId=e, name=EOBJ[e]["Column0"], territoryId=L["territoryId"], levelRow=L["levelRow"], position=L["position"],
                                       radius=L["radius"], evidence="client-sheet (TC Level row %d Type 45 Object %d; EObjName) [MEASURED]" % (L["levelRow"], e))]
        if "areaTodo" in st:
            t = next(t for t in rs["todos"] if t["todoIndex"] == st["areaTodo"])
            step["areaRows"] = [dict(todoIndex=t["todoIndex"], rows=t["areaLevelRows"])]   # records rows as passed by plan() (levelId / levelType)
        if st.get("emote"):
            step["emoteIds"] = [st["emote"]]
            step["emoteNames"] = {str(st["emote"]): EMOTE[st["emote"]]["Column0"]}
            rng = D["EVENTRANGE0"]["value"]
            step["eventRange"] = dict(define="EVENTRANGE0", **lv(rng), listenerRow=1, evidence="client-sheet listener row 1 (5010000, conditionType 4, conditionValue %d) + TC Level row [MEASURED]" % rng)
        steps.append(step)
    # rewards (client-sheet Quest row, re-read)
    items = [dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in rec["rewards"]["items"]]
    rew = dict(gil=qrow["Column1389"], expFactor=rec["rewards"]["expFactor"], expAmount=None, items=items, optionalItems=[], systemRewards=[],
               evidence="client-sheet (TC Quest row %d: gil Column1389%s)" % (qid, "; item Column1392 = 30362, count Column1418 = 33" if items else ""))
    assert rew["gil"] == rec["rewards"]["gil"]
    if items:
        assert qrow["Column1392"] == items[0]["itemId"] and qrow["Column1418"] == items[0]["count"]
    caps = set()
    for s in steps:
        if s["type"] == "enter-area":
            caps.add("eobj-interact")
        if s["type"] == "use-emote":
            caps.add("emote")
        for x in s["interactions"]:
            if x["hasCutscene"] and (x["completesStep"] or s["seq"] in (0, 255)):
                caps.add("cutscene")
            if x["handsOverItems"]:
                caps.add("hand-over")
    req = dict(categoryName=rec["requirements"]["classJobCategory"]["name"], categoryId=rec["requirements"]["classJobCategory"]["id"],
               startClassJobId=None, previous=[p["id"] for p in rec["requirements"]["previousQuests"] if p],
               previousJoin=rec["requirements"]["previousQuestJoin"], evidence="client-sheet")
    assert req["previous"] == [qrow["Column1462"]]
    chain = rd("data/story/msq/chain.json")
    d = dict(questId=qid, name=qrow["Column0"], nativeId=rec["nativeId"], level=qrow["Column1477"], genre=rec["genre"],
             groups=[m["group"] + ":" + m["name"] for m in rec["memberships"]], requirements=req,
             issuer=enpc_ref(rec["issuer"]["id"], row=ROWS.get(rec["issuer"]["id"])), receiver=enpc_ref(rec["receiver"]["id"], row=ROWS.get(rec["receiver"]["id"])), steps=steps, rewards=rew,
             sceneDispatch="e27-inferred", clientEvidenceComplete=False, routeOrder=route_order(chain, qid),
             questBattles=[], instances=[], capabilities=sorted(caps), tier="C" if "hand-over" in caps else "B", sceneMapFile="scenes/%d.json" % qid, sceneSchema=2,
             gates=[])
    # e27 block
    e = dict(lane="blk-msq-missing", status="closed", registrable=False,
             whyNotInDefinitionsE25d="work/quest-data/cache/records.json completeness.stepsTyped == false (steps typed 'unknown': %s); work/e25d/tools/build_playable_e25d.py line %d skips such records" % (
                 [s["seq"] for s in rec["steps"] if s.get("type") == "unknown"], line_of("work/e25d/tools/build_playable_e25d.py", 'if not r["completeness"].get("stepsTyped")')),
             sourceScript="data/story/scenes/%d.json (%s)" % (qid, story["source"]["gamePath"]),
             sourceRecord="work/quest-data/cache/records.json key %d" % qid, chainCheck=spec["chainCheck"],
             codexClue="work/codex/takeover2/gap-definitions/%d.json (proposal data; compared, not copied)" % qid, open=[], liveCheck=None,
             routeOrderByRoute={k: chain["routes"][k].index(qid) for k in ("uldah", "gridania", "limsa")},
             sceneMapNote="steps[].interactions here supersede the alignment in data/original-client/quests/scenes/%d.json (that map has order-dp / unmapped entries for these steps)" % qid)
    if qid == 66280:
        e["eventItemGrant"] = dict(seq=0, after="scene 1 (QuestAccepted)", eventItemId=2000596, name=EVITEM[2000596]["Column0"], count=1, var="UI8BH", label="INFERRED",
                                   rule="no new capability token: the hand-over rule does not hold event items (src/Reimagined.Runs/ClientQuests.cs:%s); the server only needs UI8BH = 1 after accept so the client lists the letter (data/original-client/quests/scenes/66280.json eventItemVars already names ITEM0 / UI8BH)" % line_of("src/Reimagined.Runs/ClientQuests.cs", "(EventItem 2000xxx, e.g. 65839) that the TC inventory model does not hold"),
                                   evidence=["client-lua-static GetEventItems returns ITEM0 with count GetQuestUI8BH in SEQ_0 / SEQ_1 / SEQ_FINISH",
                                             "client-sheet TC Quest row 66280 Column4 = 2000596",
                                             "reference (Sapphire 3.3 GaiUsa402::Scene00001Return quest.setUI8BH(1)): %s:%s" % (SAPH, saph_line(qid, "Scene00001Return"))])
        e["open"] += ["seq 1: which event carries the emote 張望 (EObj 2001957 event -> scene 3, or the player range event ACTOR1 -> empty scene 2); the existing use-emote rule expects an ENpc target",
                      "seq 0: the server must give EventItem 2000596 x1 (UI8BH = 1) on accept; the grant itself is INFERRED from the reference",
                      "ACTOR2..4 1007651/1007652/1007653: ENpcResident name empty and no TC Level row (placement OPEN, ambient only)"]
        e["liveCheck"] = "quest 66280: accept from 科姆希奧 (1000580, Level 1146516) -> cutscene 242 and 風精靈族的親筆信 in the key-item list; at 指定地點 (Level 4269047, territory 152) use /張望 (emote 22) and confirm scene 3 (landscape camera + system text) plays and seq -> 255; hand the letter to 沃爾賽勒 (1000168) and confirm trade scene 7 then reward scene 8"
    if qid == 66282:
        e["open"] += ["seq 2: the client script has no IsAcceptEvent hook; the territory-entry trigger and scene 3 rest on the listener row (5020000, actorSpawnSeq 2) and the reference only",
                      "seq 1: 塔塔露 1003785 has a single TC Level row 3985698 in territory 140 (西薩納蘭), while the ToDo reads 和砂之家的塔塔露對話"]
        e["liveCheck"] = "quest 66282: accept from 沃爾賽勒 (1000168) -> scene 1 (linkpearl call); talk to 塔塔露 (1003785, Level 3985698, territory 140) -> scene 2; enter 砂之家 (territory 212) and confirm cutscene 96 (scene 3) plays and seq -> 255; talk to 敏菲利亞 (1006688, Level 4259223) -> reward scene 4"
    if qid == 66053:
        e["open"] += ["seq 3: EVENT_ACTION_SEARCH = 1 is defined; whether an event action plays before scene 8 is OPEN",
                      "seq 255: scene 9 menu: only choice 3 reaches QuestReward; the server must re-offer the talk after choices 1/2",
                      "seq 2: 1007688 / 1007689 have an empty ENpcResident name and no placement (ambient, empty handlers 6 / 7)"]
        e["liveCheck"] = "quest 66053: talk to 爾・阿夏 (1003281, Level 4101423, territory 128) -> scene 2 (linkpearl call); enter 砂之家 (territory 212) -> scene 3 and seq -> 3; talk to 諾拉克希亞 (1007467, Level 4309225) -> cutscenes 246/98/247 (scene 8); at 伊琉德 (1006355, Level 4260832, territory 145) choose the third menu answer -> reward and cutscene 248 (scene 10)"
    e["open"].append("no capability token here is in the served set {cutscene, guild-join, hand-over, scene-zone-move}: %s" % sorted(caps - {"cutscene", "hand-over"}))
    d["e27"] = e
    return d


def layout_place(i):
    """ENpcs without a Level row: the layout placement in data/original-client/npcs/<T>.json (client layout, not a Level row)."""
    for f in sorted((ROOT / "data/original-client/npcs").glob("*.json")):
        t = f.read_text("utf-8")
        if '"enpcBaseId":%d,' % i not in t and '"enpcBaseId": %d,' % i not in t:
            continue
        d = json.loads(t)
        for n in d["npcs"]:
            if n["enpcBaseId"] == i:
                return dict(territoryId=d["territory"], levelRow=None, position=[round(v, 3) for v in n["position"]],
                            evidence="client layout (data/original-client/npcs/%s instanceId %s, layer %s) [MEASURED layout, not a Level row]" % (f.name, n.get("instanceId"), n.get("layer")))
    return None


# ---------------------------------------------------------------- re-examination of the 34
def parse_patch(p):
    out, cur, buf = {}, None, []
    for l in open(p, encoding="utf-8"):
        if l.startswith("diff --git"):
            if cur:
                out[cur] = "".join(buf)
            cur, buf = None, []
        elif l.startswith("+++ b/"):
            cur = l[6:].strip()
        elif cur and l.startswith("+"):
            buf.append(l[1:])
    if cur:
        out[cur] = "".join(buf)
    return out


def lane_defs(ids):
    res = {}
    pats = sorted(glob.glob(str(ROOT / "work/e27/lanes/*/FINAL/*.patch")))
    for p in pats:
        for rel, txt in parse_patch(p).items():
            m = re.search(r"/(\d+)\.json$", rel)
            if not m or int(m.group(1)) not in ids:
                continue
            try:
                d = json.loads(txt)
            except Exception:  # noqa: BLE001
                continue
            res.setdefault(int(m.group(1)), []).append((Path(p).relative_to(ROOT).as_posix(), rel, d))
    return res


def iter_steps(d):
    if isinstance(d.get("definition"), dict):
        d = d["definition"]
    return d.get("steps") or []


def lane_has_scene(d, seq, actor):
    for s in iter_steps(d):
        if s.get("seq") != seq:
            continue
        for x in s.get("interactions") or []:
            if x.get("actorId") == actor and x.get("headScene") is not None:
                return x.get("headScene"), x.get("confidence")
    return None


def lane_kill_name(d, base):
    for s in iter_steps(d):
        for k in s.get("kills") or []:
            if k.get("bnpcBaseId") == base and k.get("bnpcNameId"):
                return k["bnpcNameId"]
    return None


def kill_rows(qid, bases):
    story = rd("data/story/scenes/%d.json" % qid)
    out = []
    for k, v in sorted(story["defines"].items()):
        if k.startswith("ENEMY") and isinstance(v.get("value"), int) and v["value"] in LEVEL:
            L = lv(v["value"])
            if L["type"] == 9 and (bases is None or L["object"] in bases):
                out.append(dict(define=k, **L))
    return out


_OBS = {}


def obs_for(bases):
    need = set(bases) - set(_OBS)
    if need:
        for b in need:
            _OBS[b] = []
        with gzip.open(ROOT / AKU, "rt", encoding="utf8") as f:
            for i, l in enumerate(f, 1):
                d = json.loads(l)
                try:
                    b = int(d["base_id"])
                except (TypeError, ValueError):
                    continue
                if b in need:
                    _OBS[b].append(dict(line=i, id=d["id"], territoryId=d["zone_id"], nid=d["nid"], position=[round(d["x"], 3), round(d["y"], 3), round(d["z"], 3)],
                                        verified=d.get("_TW_7_3_verified")))
    return _OBS


_TW = {}


def twin(t, row):
    if t not in _TW:
        p = ROOT / ("data/original-client/spawns/%d.json" % t)
        tw = {}
        if p.exists():
            d = json.loads(p.read_text("utf-8"))
            for x in d.get("separate", {}).get("levelSheet", []) or []:
                tw[x["levelRowId"]] = x.get("legacyTwin")
        _TW[t] = tw
    return _TW[t].get(row)


def kill_finding(qid, seqs, bases, listener_base=None):
    rows = kill_rows(qid, bases)
    obs = obs_for([r["object"] for r in rows] or bases)
    out = []
    for r in rows:
        tw = twin(r["territoryId"], r["levelRow"])
        near = [o for o in obs[r["object"]] if o["territoryId"] == r["territoryId"] and math.dist(o["position"], r["position"]) <= max(r["radius"], 6.0) + 0.01]
        cand = {tw["bnpcNameId"]} if tw and tw.get("bnpcNameId") else set()
        ncand = {o["nid"] for o in near}
        ev = [dict(label="MEASURED", source="TC Level row %d: Type 9, Object (BNpcBase) %d, territory %d, radius %s (script define %s)" % (r["levelRow"], r["object"], r["territoryId"], r["radius"], r["define"]))]
        if tw:
            ev.append(dict(label="INFERRED", source="data/original-client/spawns/%d.json:%s legacyTwin of Level row %d: groupKey %s, baseEqual %s, distance %sm, bnpcNameId %s (tier sapphire_33_reference, not TC)" % (
                r["territoryId"], line_of("data/original-client/spawns/%d.json" % r["territoryId"], '"levelRowId": %d' % r["levelRow"]), r["levelRow"], tw.get("groupKey"), tw.get("baseEqual"), tw.get("distanceM"), tw.get("bnpcNameId"))))
        for o in near:
            ev.append(dict(label="INFERRED", source="%s line %d (id %d): base %d, name id %d, %sm from Level row %d (community capture, _TW_7_3_verified %s)" % (
                AKU, o["line"], o["id"], r["object"], o["nid"], round(math.dist(o["position"], r["position"]), 2), r["levelRow"], o["verified"])))
        allc = cand | ncand
        if len(allc) == 1:
            nid = allc.pop()
            res = dict(result="RESOLVED-INFERRED", bnpcNameId=nid, name=BNAME[nid]["Column0"])
            ev.append(dict(label="MEASURED", source="TC BNpcName row %d = %s" % (nid, BNAME[nid]["Column0"])))
        else:
            res = dict(result="OPEN", candidates=sorted(allc), missing="BNpcName of Level row %d (base %d): %s" % (r["levelRow"], r["object"], "no legacy twin and no observation" if not allc else "sources disagree %s" % sorted(allc)))
        others = sorted({o["nid"] for o in obs[r["object"]]} - {res.get("bnpcNameId")})
        if others:
            ev.append(dict(label="MEASURED", source="the same base %d carries other name ids elsewhere in the observations (%s): bound per Level row, not per base" % (r["object"], others[:8])))
        out.append(dict(levelRow=r["levelRow"], define=r["define"], bnpcBaseId=r["object"], territoryId=r["territoryId"], position=r["position"], **res, evidence=ev))
    return out


SCENE_GAP = {65583: [2, 4], 65628: [2, 3, 4, 5, 6], 65800: [5], 65854: [2], 65887: [3], 65889: [4], 65975: [2], 65992: [3, 5], 66098: [4], 66102: [4],
             66103: [4], 66585: [3], 66587: [4], 66614: [3], 66627: [3], 66894: [3], 70058: [6], 70127: [2]}
KILL_GAP = {65610: [724, 725, 726], 65684: [2864, 2865, 2866], 65801: [1240, 1241, 1242], 65855: [9], 66098: [139], 66601: [348, 81, 345],
            66611: [182], 66613: [1935, 1936], 66617: [1938], 66629: [1946, 1947]}
QB_GAP = {65592: 55, 65612: 3, 65662: 90, 65886: 40, 65975: 10, 66103: 34, 70127: 5063}

QB_NOTES = {
    65592: dict(result="CANDIDATE", note="prompt scene 10 (YesNoQuestBattle QUESTBATTLE1 = 55, MEASURED-static). data/original-client/quests/scenes/65592.json puts scene 10 under seq 4 EOBJECT1 2000089 荒亂的庭院 (order-dp); the IsAcceptEvent hook lists only seq 5 EOBJECT2 2000978 沾滿血的豬牙 / EOBJECT3 2002613. Missing datum: the (seq, actor) whose event plays scene 10"),
    65612: dict(result="OPEN", note="no client scene prompts QUESTBATTLE1 (= 3): both YesNoQuestBattle calls (scenes 2 and 11) use QUESTBATTLE0 (= 2). Missing datum: what starts QuestBattle 3 (a server-side start after seq 2 EOBJECT1 2000709 is a guess, not data)"),
    65662: dict(result="CANDIDATE", note="prompt scene 13 (YesNoQuestBattle QUESTBATTLE0 = 90, speaker VKEBBE); scene 13 is unmapped. 維・凱碧 is ACTOR1 1010198 / ACTOR3 1010211 / ACTOR4 1010213; ACTOR4 listens in seq 5, 6, 7. Missing datum: which of these (seq, actor) events plays scene 13"),
    65886: dict(result="CANDIDATE", note="prompt scene 13 (YesNoQuestBattle QUESTBATTLE0 = 40, no speaker). The main tree already binds it: src/Reimagined.Runs/ClassAdvance.cs:%s (Battles [40], EntryScenes [13], goal seq 4 wait-at-location 2001470 = EOBJECT0 指定地點; ClassAdvance.Find is disabled by default). Not re-verified in the client"),
    65975: dict(result="CANDIDATE", note="prompt scene 7 (YesNoQuestBattle QUESTBATTLE1 = 10). data/original-client/quests/scenes/65975.json maps scene 7 to seq 2 ACTOR2 1000450 (order-dp) but leaves startsQuestBattle null; setting it is a data fix, the order-dp alignment still needs a client check"),
    66103: dict(result="CANDIDATE", note="prompt scene 8 (YesNoQuestBattle QUESTBATTLE1 = 34). data/original-client/quests/scenes/66103.json maps scene 8 to seq 3 ACTOR1 1003830 哈蒙 (order-dp) with startsQuestBattle null; the IsAcceptEvent seq 3 order is ACTOR1, EOBJECT0, so scene 8 may belong to EOBJECT0. Missing datum: the actor of scene 8"),
    70127: dict(result="CANDIDATE", note="gap-data-3 binds seq 1 馬瑟蘭 1006454 -> scene 2 (YesNoQuestBattle QUESTBATTLE0 = 5063); QuestBattle row 5063 is not in the local QuestBattle sheet. Codex missing-34 clue: IsAcceptDirectorResult in seq 1 names InstanceContent 5063 (CFC 885, territory 1068), i.e. an instance, not a QuestBattle row. Missing datum: the instance entry/return rule"),
}


def scene_gap_finding(qid, seq, lanes):
    sm = rd("data/original-client/quests/scenes/%d.json" % qid)
    story = rd("data/story/scenes/%d.json" % qid)
    un = []
    seen = set()
    for n in sm["noScene"]:
        if n["sequence"] != seq:
            continue
        a = n["actor"]
        key = (a.get("id"), a.get("define"))
        if key in seen:
            continue
        seen.add(key)
        nm = enpc_name(a["id"]) if a.get("id") and a["id"] < 2000000 and a["id"] >= 1000000 else None
        held = []
        for lp, rel, d in lanes:
            h = lane_has_scene(d, seq, a.get("id"))
            if h:
                held.append(dict(file=lp, path=rel, headScene=h[0], confidence=h[1]))
        un.append(dict(define=a.get("define"), actorId=a.get("id"), name=nm, listenerKind=a.get("listenerKind"), laneBindings=held))
    unused = [dict(scene=u["scene"], role=u["role"], speakers=speakers(scene(story, u["scene"])), empty=is_empty(scene(story, u["scene"]))) for u in sm["unusedScenes"]]
    return dict(seq=seq, unmappedActors=un, unusedScenes=unused)


SINGLE = {
    (65800, 5): (8, "the IsAcceptEvent hook lists seq 5 ACTOR3 then EOBJECT0, consistent with scene 8 before scene 9"),
    (65854, 2): (3, "the IsAcceptEvent hook lists seq 2 ACTOR2 then EOBJECT0"),
    (65889, 4): (25, "odd order: the IsAcceptEvent hook lists ACTOR9 under seq 3, not seq 4, so the scene-to-seq placement needs a client check"),
}
GAP_RESULT = {
    (70127, 2): ("RESOLVED-INFERRED", "work/e27/lanes/gap-data-3/FINAL/gap-data-3.patch e27-gap-data-3/70127.json: seq 2 PC enters TERRITORYTYPE1 155 -> scene 9 (cutscene gaiuse60150); kept, not duplicated"),
    (66894, 3): ("OPEN", "gap-data-3 70127/66894 analysis kept: two corpses share four empty handlers 12..15 (12/13 or 12-13/14-15); all candidates are empty handlers"),
}


def reexamine():
    v2 = {q["id"]: q for q in rd(V2)["quests"]}
    miss = sorted(q for q, e in v2.items() if e["state"] == "missing-data")
    assert len(miss) == 34, len(miss)
    lanes = lane_defs(set(miss))
    codex = rd("work/codex/takeover2/missing-34/snapshot.json") if (ROOT / "work/codex/takeover2/missing-34/snapshot.json").exists() else None
    out = []
    for q in miss:
        e = v2[q]
        ent = dict(questId=q, name=QUEST[q]["Column0"], v2State=e["state"], v2Missing=[r for r in e["remaining"] if r.startswith("缺資料")],
                   laneDefinitions=[dict(file=lp, path=rel) for lp, rel, _ in lanes.get(q, [])], findings=[])
        assert ent["name"] == e["name"], (q, ent["name"], e["name"])
        if q in MSQ:
            ent["findings"].append(dict(kind="definition", result="RESOLVED-INFERRED", file="%s/%d.json" % (REL, q),
                                        note="full definition written by this lane (scene chain INFERRED; see e27.open)"))
        for seq in SCENE_GAP.get(q, []):
            f = scene_gap_finding(q, seq, lanes.get(q, []))
            if (q, seq) in GAP_RESULT:
                f["result"], f["note"] = GAP_RESULT[(q, seq)]
            elif f["unmappedActors"] and all(a["laneBindings"] for a in f["unmappedActors"]):
                f["result"] = "RESOLVED-BY-LANE"
                f["note"] = "every unmapped actor of this seq has a headScene in a lane FINAL definition (see laneBindings); not re-verified here"
            elif (q, seq) in SINGLE:
                a1 = [a for a in f["unmappedActors"] if not a["laneBindings"]]
                f["result"] = "CANDIDATE"
                f["candidateScene"] = SINGLE[(q, seq)][0]
                f["note"] = "one unmapped actor (%s %s %s) and one unassigned scene (%d, empty handler): candidate by elimination only (INFERRED); %s" % (
                    a1[0]["define"], a1[0]["actorId"], a1[0]["name"], SINGLE[(q, seq)][0], SINGLE[(q, seq)][1])
            else:
                cands = [u["scene"] for u in f["unusedScenes"]]
                allempty = all(u["empty"] for u in f["unusedScenes"])
                f["result"] = "OPEN"
                f["note"] = ("missing datum: the OnScene number the server sends for %s in seq %d; the unassigned scenes %s are %s" % (
                    ", ".join("%s %s%s" % (a["define"], a["actorId"], (" " + a["name"]) if a["name"] else "") for a in f["unmappedActors"] if not a["laneBindings"]),
                    seq, cands, "all empty handlers (no speaker key, no cutscene), so static data cannot pick one" if allempty else "not all empty"))
            f["kind"] = "scene-mapping"
            ent["findings"].append(f)
        if q in KILL_GAP:
            bases = KILL_GAP[q]
            rows = kill_finding(q, None, None if q == 65855 else bases)
            if q == 65855:
                rows = [r for r in rows if r["levelRow"] in (3631814, 3631816, 3631818)]
            held = {b: [lp for lp, _, d in lanes.get(q, []) if lane_kill_name(d, b)] for b in bases}
            f = dict(kind="kill-name", bases=bases, rows=rows, laneNames={str(b): v for b, v in held.items() if v})
            if not rows:
                f["result"] = "OPEN"
                f["note"] = "no script ENEMYn define resolves to a Type 9 Level row of these bases"
            else:
                f["result"] = "RESOLVED-INFERRED" if all(r["result"] == "RESOLVED-INFERRED" for r in rows) else "OPEN"
            if q == 65855:
                f["note"] = ("the listener value is 9 (records listenerParamsRaw rows 5/8/11, conditionType 3, conditionValue = Level rows 3631814/3631816/3631818), "
                             "but those Level rows carry Object 12 / 2 / 179 (TC Level sheet). The names are bound per Level row; whether 9 is a base or a type code is OPEN")
            if q == 65684:
                f["note"] = "no legacy twin and no AkuTrack sighting for bases 2864/2865/2866; gap-data-6 lists Garland pairing candidates 3185 / 2686 / 3020 that disagree (work/e27/lanes/gap-data-6/STATUS.md:%s)" % line_of("work/e27/lanes/gap-data-6/STATUS.md", "BNpcBase 2864/2865/2866 no BNpcName")
            if q == 65610:
                f["note"] = ("AkuTrack nid 3182 sightings sit on the Level rows (0.0-7.1 m); the same bases also show nid 1989 神秘的襲擊者 in territory 155, but every such sighting is more than 400 m from these rows. "
                             "gap-data-4 also lists 5214 像是旅行商人的男子 / 5215 像是護衛的男子 as name candidates with no local link to these rows (work/e27/lanes/gap-data-4/STATUS.md:%s)" % line_of("work/e27/lanes/gap-data-4/STATUS.md", "65610 剿滅特別行動隊 | BNpcName"))
            if q == 66098:
                f["note"] = "class-PGL FINAL already binds base 139 -> 950 毒水蜥 (work/e27/lanes/class-PGL/FINAL/class-PGL-data.patch); job-MNK still lists it OPEN"
            ent["findings"].append(f)
        if q in QB_GAP:
            n = QB_NOTES[q]
            note = n["note"] % line_of("src/Reimagined.Runs/ClassAdvance.cs", "65886=>new(") if q == 65886 else n["note"]
            ent["findings"].append(dict(kind="quest-battle-entry", questBattleId=QB_GAP[q], result=n["result"], note=note))
        rs = [f["result"] for f in ent["findings"]]
        ent["result"] = "RESOLVED-INFERRED" if rs and all(r.startswith("RESOLVED") for r in rs) else ("PARTLY" if any(r.startswith("RESOLVED") or r == "CANDIDATE" for r in rs) else "OPEN")
        out.append(ent)
    return out


KILL_DEFS = (65610, 65801, 65855, 66601, 66611, 66613, 66617, 66629)


def build_kill_def(q, finding):
    """definitions-e25d entry with the kill names bound per Level row (INFERRED); every other field and gate kept."""
    d = copy.deepcopy(next(x for x in rd("data/original-client/quests/definitions-e25d.json")["quests"] if x["questId"] == q))
    rows = {r["levelRow"]: r for r in finding["rows"]}
    rec = rd("work/quest-data/cache/records.json")[str(q)]
    order = [r["levelRow"] for r in finding["rows"]]
    corr, used = [], {}
    for st in d["steps"]:
        for k in st["kills"]:
            before = dict(bnpcBaseId=k["bnpcBaseId"], bnpcNameId=k["bnpcNameId"], levelRow=(k.get("eventEnemy") or {}).get("levelRow"))
            if q == 65855:   # one listener row per sequence (records listenerParamsRaw rows 5/8/11, conditionType 3)
                row = next(l["conditionValue"] for l in rec["listenerParamsRaw"] if l["listener"] == 9 and l["actorSpawnSeq"] == st["seq"])
            else:
                cands = [r for r in order if rows[r]["bnpcBaseId"] == k["bnpcBaseId"]]
                i = used.get(k["bnpcBaseId"], 0)
                used[k["bnpcBaseId"]] = i + 1
                if k.get("bnpcNameId") and i == 0 and (k.get("eventEnemy") or {}).get("levelRow") in cands and rows.get(k["eventEnemy"]["levelRow"], {}).get("bnpcNameId") == k["bnpcNameId"]:
                    continue   # already bound in e25d (66611 seq 3)
                if i >= len(cands):
                    continue
                row = cands[i]
            r = rows[row]
            if r["result"] != "RESOLVED-INFERRED":
                continue
            L = lv(row)
            k["bnpcBaseId"] = r["bnpcBaseId"]
            k["bnpcNameId"], k["name"] = r["bnpcNameId"], r["name"]
            k["nameEvidence"] = "INFERRED (e27 blk-msq-missing: per Level row %d; see e27.resolved)" % row
            k["eventEnemy"] = dict(levelRow=row, placement=dict(levelId=row, territoryId=L["territoryId"], mapId=L["mapId"], position=L["position"], radius=L["radius"],
                                                               levelType=L["type"], object=L["object"]), evidence="client-sheet listener (ToDo 255) + TC Level row (MEASURED); name INFERRED")
            if q == 65855:
                k["listenerValue"] = 9
            corr.append(dict(seq=st["seq"], before=before, after=dict(bnpcBaseId=k["bnpcBaseId"], bnpcNameId=k["bnpcNameId"], name=k["name"], levelRow=row), label="INFERRED"))
    bound = {c["before"]["bnpcBaseId"] for c in corr}
    d["gates"] = [g for g in d["gates"] if not any(g == "kill target BNpcBase %d has no BNpcName" % b for b in bound)]
    d["e27"] = dict(lane="blk-msq-missing", status="closed", registrable=False, sourceDefinition="data/original-client/quests/definitions-e25d.json questId %d" % q,
                    change="kill names only (per Level row); all other fields copied from definitions-e25d", corrections=corr,
                    resolved=[dict(kind="kill-name", levelRow=r["levelRow"], bnpcBaseId=r["bnpcBaseId"], bnpcNameId=r.get("bnpcNameId"), name=r.get("name"), label="INFERRED", evidence=r["evidence"]) for r in finding["rows"]],
                    note=finding.get("note"), open=["the other gates in `gates` (scene order, K2 kill+talk rule, capabilities) are not touched by this lane"],
                    liveCheck="quest %d: read the nameplates of the enemies spawned at Level rows %s and compare with %s" % (q, order, sorted({r.get("name") for r in finding["rows"]})))
    return d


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
    defs = {q: build_msq(q) for q in MSQ}
    rex = reexamine()
    kdefs = {}
    for e in rex:
        if e["questId"] in KILL_DEFS:
            f = next(f for f in e["findings"] if f["kind"] == "kill-name")
            if f["result"] == "RESOLVED-INFERRED":
                kdefs[e["questId"]] = build_kill_def(e["questId"], f)
                f["file"] = "%s/%d.json" % (REL, e["questId"])
    counts = {}
    for e in rex:
        counts[e["result"]] = counts.get(e["result"], 0) + 1
    reg = dict(schema="e27-blk-msq-missing-register/1", lane="blk-msq-missing", enabled=False,
               note="INERT: nothing reads this file. register[] is empty: the three definitions stay closed until their live checks pass and the front serves their capabilities.",
               register=[], blocked=[dict(questId=q, name=d["name"], level=d["level"], file="e27-blk-msq-missing/%d.json" % q, capabilities=d["capabilities"],
                                          open=d["e27"]["open"], liveCheck=d["e27"]["liveCheck"]) for q, d in sorted(defs.items())],
               killNameDefinitions=[dict(questId=q, name=d["name"], file="e27-blk-msq-missing/%d.json" % q, remainingGates=d["gates"]) for q, d in sorted(kdefs.items())],
               reexamine=dict(file="e27-blk-msq-missing/reexamine-34.json", counts=counts))
    files = [("%s/%d.json" % (REL, q), dump(d)) for q, d in sorted(list(defs.items()) + list(kdefs.items()))]
    files.append(("%s/reexamine-34.json" % REL, dump(dict(schema="e27-blk-msq-missing-reexamine/1", source=V2, codexClues=["work/codex/takeover2/missing-34", "work/codex/takeover2/gap-definitions"],
                                                              labels="RESOLVED-INFERRED: local static data binds it (no client check). RESOLVED-BY-LANE: a lane FINAL definition already binds it. CANDIDATE: datum located, binding still needs a client check or a choice. OPEN: the exact datum is named in note/missing",
                                                              counts=counts, quests=rex))))
    files.append(("%s/register.json" % REL, dump(reg)))
    files.append(("%s/check_blk_msq_missing.py" % REL, (LANE / "check_blk_msq_missing.py").read_text("utf-8")))
    for rel, text in files:
        p = LANE / "stage" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, "utf-8", newline="\n")
    (LANE / "register.json").write_text(dump(reg), "utf-8", newline="\n")
    (LANE / "blk-msq-missing.patch").write_text(patch_for(files), "utf-8", newline="\n")
    print(json.dumps(dict(definitions=sorted(defs), killNameDefinitions=sorted(kdefs), reexamine=counts), ensure_ascii=False))


if __name__ == "__main__":
    main()
