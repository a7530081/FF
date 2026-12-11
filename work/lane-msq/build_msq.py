"""Build the A Realm Reborn 2.0 main-scenario playable plan (all three starting cities) from data already extracted by earlier lanes.

Inputs (read only): data/original-client/{catalogue,quests,quest-battles,npcs,spawns,travel,duties}, data/territories/served-index.json,
work/quest-data/cache/records.json (the record file msq-arr.json was cut from), data/story/quests/quests/<id>.json (text sheet name),
installed TC EXD sheets via tools/story/_msq_schema.py, world-evidence-pack tables (labelled evidence-pack).
Output: work/lane-msq/out/msq-2.0-plan.json (+ territory-info.json). Nothing is run in a client; no extraction is repeated.
Tags on every resolved field: sheet / script / client-layout / evidence-pack(path) / inferred / missing.
"""
import sys
sys.path.insert(0, "D:/Download/remake/work/lane-msq")
import collections, gzip, json, os  # noqa: E402
from pathlib import Path  # noqa: E402
from common import *  # noqa: E402,F403

sys.stdout.reconfigure(encoding="utf-8")
PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
MAX_LEVEL_GATE = 20     # work/lane-scenes/build_playable_scenes.py MAX_LEVEL (selection threshold, implementation_choice)

# ------------------------------------------------------------------------------------------------ load
cat_doc = jload(DQ.parent / "catalogue/msq.json")
CAT = {q["id"]: q for q in cat_doc["quests"]}
ARR = jload(DQ / "msq-arr.json")
ARRQ = {q["questId"]: q for q in ARR["quests"]}
REC = jload(ROOT / "work/quest-data/cache/records.json")
for qid, q in ARRQ.items():
    assert REC[str(qid)]["steps"] == q["steps"], qid   # msq-arr.json is a cut of records.json
ROUTES = ARR["routes"]
CITY_NAME = {"uldah": "Ul'dah", "gridania": "Gridania", "limsa": "Limsa Lominsa"}
SCENES = {}
for p in (DQ / "scenes").glob("*.json"):
    if p.stem.isdigit():
        SCENES[int(p.stem)] = jload(p)
QB_INDEX = jload(DQ.parent / "quest-battles/index.json")
QB = {}
for p in (DQ.parent / "quest-battles").glob("*.json"):
    if p.stem.isdigit():
        QB[int(p.stem)] = jload(p)
PLAYABLE = jload(DQ / "playable.json")
PLAYABLE_IDS = {q["questId"] for q in PLAYABLE["quests"]}
SERVED_INDEX = jload(ROOT / "data/territories/served-index.json")["territories"]
DUTY_DATA = {d["cfc"] for d in jload(DQ.parent / "duties/index.json")["duties"]}

NPC_FILES = {}
NPC_BY_BASE = collections.defaultdict(list)       # enpcBaseId -> [(territory file, npc entry)]
EOBJ_BY_BASE = collections.defaultdict(list)
for p in (DQ.parent / "npcs").glob("*.json"):
    if not p.stem.isdigit():
        continue
    d = jload(p)
    NPC_FILES[int(p.stem)] = d
    for n in d["npcs"]:
        NPC_BY_BASE[n["enpcBaseId"]].append((int(p.stem), n))
    for e in d["eobjs"]:
        EOBJ_BY_BASE[e["eobjBaseId"]].append((int(p.stem), e))
SPAWN = {}
SPAWN_NAMES = collections.defaultdict(set)         # territory -> BNpcName ids placed by the spawn dataset (candidate tier)
for p in (DQ.parent / "spawns").glob("*.json"):
    if p.stem.isdigit():
        d = jload(p)
        SPAWN[int(p.stem)] = True
        for grp in d.get("ambient", []) + d.get("candidateClusters", []):
            bn = grp["bnpcName"]["id"]
            bn = bn["value"] if isinstance(bn, dict) else bn
            if bn:
                SPAWN_NAMES[int(p.stem)].add(int(bn))

# ------------------------------------------------------------------------------------------------ id collection for sheet reads
want_items, want_eitems = set(), set()
for q in list(ARRQ.values()) + [REC["66060"]]:
    rw = q["rewards"]
    for k in ("items", "optionalItems"):
        for i in rw[k]:
            want_items.add(i["itemId"])
    for s in q["steps"]:
        for i in s.get("luaEventItems", []) or []:
            want_eitems.add(i["eventItemId"])
        for g in s.get("luaTradeItems", []) or []:
            for i in g["items"]:
                want_eitems.add(i["eventItemId"])
for sd in SCENES.values():
    for m in sd["interactions"]:
        for t in m.get("tradeItems", []):
            want_eitems.add(t["eventItemId"])

# ------------------------------------------------------------------------------------------------ sheets (re-read from the installed TC sheets)
print("reading sheets ...")
SH = {}
SH["Quest"] = {k: v["Name"] for k, v in S.read(EXD, "Quest", QUEST_SCHEMA, want={"Name"}).items()}
_en = S.read(EXD, "ENpcResident", ENPC_SCHEMA, want={"Singular", "Title"})
SH["ENpc"] = {k: v["Singular"] for k, v in _en.items()}
SH["ENpcTitle"] = {k: v["Title"] for k, v in _en.items()}
SH["BNpcName"] = {k: v["Column0"] for k, v in S.read(EXD, "BNpcName", None, want={"Column0"}).items()}
SH["EObjName"] = {k: v["Column0"] for k, v in S.read(EXD, "EObjName", None, want={"Column0"}).items()}
SH["EventItem"] = {k: v["Column0"] for k, v in S.read(EXD, "EventItem", None, rows={x for x in want_eitems if x} | {0}, want={"Column0"}).items()}
SH["Item"] = {k: v["Column9"] for k, v in S.read(EXD, "Item", None, rows={x for x in want_items if x} | {0}, want={"Column9"}).items()}
SH["Emote"] = {k: v["Column0"] for k, v in S.read(EXD, "Emote", None, want={"Column0"}).items()}
SH["PlaceName"] = {k: v["Name"] for k, v in S.read(EXD, "PlaceName", SD / "PlaceName.yml", want={"Name"}).items()}
_ae = S.read(EXD, "Aetheryte", None, want={"Column8"})
SH["Aetheryte"] = {k: SH["PlaceName"].get(v["Column8"]) for k, v in _ae.items()}
_cfc = S.read(EXD, "ContentFinderCondition", SD / "ContentFinderCondition.yml", want={"Name", "TerritoryType", "Content"})
SH["CFC"] = {k: v["Name"] for k, v in _cfc.items()}
SH["CFCterr"] = {k: v.get("TerritoryType") for k, v in _cfc.items()}
_ic = S.read(EXD, "InstanceContent", SD / "InstanceContent.yml", want={"ContentFinderCondition"})
SH["IC2CFC"] = {k: v["ContentFinderCondition"] for k, v in _ic.items()}
_tt = S.read(EXD, "TerritoryType", SD / "TerritoryType.yml", want={"Name", "Bg", "PlaceName", "ContentFinderCondition", "QuestBattle"})
SH["TT"] = _tt
_qbs = S.read(EXD, "QuestBattle", SD / "QuestBattle.yml", want={"Quest", "TimeLimit", "LevelSync"})
SH["QuestBattle"] = _qbs
_qro = S.read(EXD, "QuestRewardOther", None)
SH["QuestRewardOther"] = {k: v.get("Column0") or v.get("Column1") for k, v in _qro.items()}
print("sheets read")


def nm(sheet, i):
    v = SH[sheet].get(i)
    return v if v else None


# ------------------------------------------------------------------------------------------------ pack tables (evidence-pack tier)
EXP_PACK = {}
with gzip.open(PACK / "stats_quest_reward_parameters_tw.jsonl.gz", "rt", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        EXP_PACK[int(r["quest_id"])] = r
EXP_SRC = "evidence-pack(work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_quest_reward_parameters_tw.jsonl.gz: param_grow_scaled_quest_xp, community equation, not TC-verified)"

# ------------------------------------------------------------------------------------------------ territory info
TERR_CACHE = {}


def terr_info(t):
    if t in TERR_CACHE:
        return TERR_CACHE[t]
    row = SH["TT"].get(t)
    info = {"territory": t, "name": None, "bg": None, "bgCode": None, "servedExact": None, "servedViaSibling": None, "servedKind": None,
            "canonical": None, "npcData": None, "spawnData": None, "inTerritoryMapOfZoneC": t in ZONE_C_MAP}
    if row:
        info["name"] = nm("PlaceName", row["PlaceName"])
        info["territoryName"] = row["Name"]
        info["bg"] = row["Bg"]
        info["bgCode"] = bg_code(row["Bg"])
        e = SERVED_INDEX.get(info["bgCode"]) if info["bgCode"] else None
        if e and e.get("served"):
            info["servedKind"] = e["served"]
            info["canonical"] = e["territoryId"]
            info["servedExact"] = (e["territoryId"] == t)
            info["servedViaSibling"] = (e["territoryId"] != t and t in (e.get("siblings") or []))
            info["servedIndexSiblingListed"] = t in (e.get("siblings") or [])
        else:
            info["servedKind"] = None
            info["notServedReason"] = (e or {}).get("notServedReason") or ("bg %s not in served-index" % info["bgCode"] if not e else "served=null")
        c = info["canonical"] or t
        info["npcData"] = c in NPC_FILES
        info["spawnData"] = c in SPAWN
    TERR_CACHE[t] = info
    return info


ZONE_C_MAP = {128: 11, 129: 12, 130: 13, 131: 14, 132: 2, 133: 3, 138: 18, 140: 20, 141: 21, 145: 22, 146: 23, 147: 24, 148: 4, 152: 5}   # work/original-client-run/zone_c.py:77


def terr_served(t):
    """Territory usable by the server today: the exact id or a bg-sibling of a served pack (sibling = inferred)."""
    i = terr_info(t)
    if i["servedKind"] is None:
        return False, "not served"
    if i["servedExact"]:
        return True, "exact"
    if i["servedViaSibling"]:
        return True, "sibling-of-%d (inferred)" % i["canonical"]
    return False, "bg served as %d but this id is not listed as its sibling" % i["canonical"]


# ------------------------------------------------------------------------------------------------ text sheet references (sheet tier)
def quest_text_refs(qid):
    """{todoIndex: [(sheet,row)]} and journal refs from the TC quest text sheet (raw SeString macro 0x28)."""
    p = ROOT / ("data/story/quests/quests/%d.json" % qid)
    if not p.exists():
        return {}, {}
    sh = (jload(p).get("text") or {}).get("sheet")
    if not sh:
        return {}, {}
    try:
        t = S.read(EXD, sh, None)
    except Exception:  # noqa: BLE001
        return {}, {}
    todo, seq = {}, {}
    for k in sorted(t):
        v = t[k]
        key = v.get("Column0", "")
        refs = sheet_refs(v.get("Column1RawHex", ""))
        ti = todo_index(key)
        if ti is not None:
            todo[ti] = {"text": v.get("Column1"), "refs": refs}
        else:
            m = re.search(r"_SEQ_(\d\d)$", key)
            if m:
                seq[int(m.group(1))] = {"text": v.get("Column1"), "refs": refs}
    return todo, seq


# ------------------------------------------------------------------------------------------------ small builders
RANK = {"structure": 4, "join": 3, "reference": 2, "order-exact": 2, "order-dp": 1, "none": 0}


def tagged(v, tag):
    return {"value": v, "tag": tag}


def pos_tag(label):
    return {"client-sheet": "sheet", "INFERRED": "inferred", "unknown": "missing", None: "missing"}.get(label, label or "missing")


def enpc_target(a):
    i = a["id"]
    o = {"kind": "enpc", "id": i, "name": nm("ENpc", i), "nameTag": "sheet" if nm("ENpc", i) else "missing(ENpcResident row is blank)",
         "title": SH["ENpcTitle"].get(i) or None, "role": a.get("role")}
    if a.get("position") and a.get("territoryId"):
        o.update(territory=a["territoryId"], position=a["position"], levelRow=a.get("levelId"), radius=a.get("radius"), positionTag="sheet(Level)")
    elif a.get("placementCandidates"):
        o.update(candidates=a["placementCandidates"], positionTag="inferred(Level rows whose Object == id)")
        c = a["placementCandidates"]
        if len(c) == 1:
            o.update(territory=c[0]["territoryId"], position=c[0]["position"], levelRow=c[0]["levelId"], positionTag="inferred(single Level row with Object == id)")
    else:
        pl = NPC_BY_BASE.get(i)
        if pl:
            terr, n = pl[0]
            o.update(territory=terr, position=n["position"], positionTag="client-layout(data/original-client/npcs/%d.json)" % terr,
                     otherTerritories=sorted({t for t, _ in pl} - {terr}) or None)
        else:
            o["positionTag"] = "missing"
    if o.get("territory") is not None:
        pl = NPC_BY_BASE.get(i, [])
        canon = terr_info(o["territory"]).get("canonical") or o["territory"]
        o["spawnPlacedInServerDataset"] = any(t == canon for t, _ in pl)
    return o


def eobj_target(a, area_rows):
    i = a["id"]
    o = {"kind": "eobj", "id": i, "name": nm("EObjName", i), "nameTag": "sheet" if nm("EObjName", i) else "missing(EObjName blank)", "role": a.get("role")}
    pl = EOBJ_BY_BASE.get(i)
    if a.get("position") and a.get("territoryId"):
        o.update(territory=a["territoryId"], position=a["position"], positionTag="sheet(Level)")
    elif pl:
        o["placements"] = [{"territory": t, "position": e["position"], "instanceId": e["instanceId"]} for t, e in pl][:6]
        o["positionTag"] = "client-layout(data/original-client/npcs/*.json eobjs)"
        o["territory"] = pl[0][0]
    elif area_rows:
        r = area_rows[0]
        o.update(territory=r["territoryId"], area={"position": r["position"], "radius": r["radius"], "levelRow": r["levelId"], "levelType": r["levelType"]},
                 positionTag="inferred(ToDo area Level row only; object position unknown)")
    else:
        o["positionTag"] = "missing"
    return o


def aetheryte_target(a):
    i = a["id"]
    o = {"kind": "aetheryte", "id": i, "name": nm("Aetheryte", i), "nameTag": "sheet(Aetheryte.PlaceName)" if nm("Aetheryte", i) else "missing", "role": a.get("role")}
    if a.get("position"):
        o.update(territory=a["territoryId"], position=a["position"], positionTag="sheet(Level)")
    else:
        o["positionTag"] = "missing"
    return o


def present_list(actors):
    out = []
    for a in actors:
        if a.get("role") not in ("present", "present-indexed"):
            continue
        if a["kind"] == "ENpcResident":
            out.append({"kind": "enpc", "id": a["id"], "name": nm("ENpc", a["id"])})
        elif a["kind"] == "EObj":
            out.append({"kind": "eobj", "id": a["id"], "name": nm("EObjName", a["id"])})
    return out


def scene_block(qid, seq):
    sd = SCENES.get(qid)
    if not sd:
        return {"interactions": [], "tag": "missing(no scenes file)"}
    its = [m for m in sd["interactions"] if m["sequence"] == seq]
    out = []
    for m in its:
        out.append({"actor": {"id": m["actor"]["id"], "name": m["actor"]["name"], "kind": m["actor"]["listenerKind"]},
                    "trigger": m["trigger"], "headScene": m["headScene"], "confidence": m["confidence"],
                    "tag": ("script+sheet (%s)" % m["confidence"]) if RANK.get(m["confidence"], 0) >= 2 else "inferred(order-dp)",
                    "scenes": [{"scene": s["scene"], "role": s["role"], "isCutscene": s["isCutscene"], "cutscenes": s.get("cutscenes"),
                                "handsOverItems": s["handsOverItems"], "startsQuestBattle": s["startsQuestBattle"],
                                "needsFade": s.get("fadeOutWithoutFadeIn")} for s in m["scenes"]],
                    "playPlan": m["playPlan"], "hasCutscene": m["hasCutscene"], "needsFadeOrZoneMove": m["needsFadeOrZoneMove"],
                    "handsOverItems": m["handsOverItems"],
                    "tradeItems": [{"eventItemId": t["eventItemId"], "name": nm("EventItem", t["eventItemId"]), "tag": "script+sheet"} for t in m.get("tradeItems", [])],
                    "startsQuestBattle": m["startsQuestBattle"], "completesStep": m["completesStep"]})
    return {"interactions": out, "unmapped": not out}


KIND_OF = {"accept": "accept", "report": "report", "talk": "talk", "kill": "kill", "interact-eobj": "interact-eobj", "deliver-item": "hand-over",
           "quest-battle": "quest-battle", "instance-entry": "duty-entry", "wait-at-location": "wait-at-location", "enter-area": "enter-area",
           "investigate": "investigate", "use-emote": "emote", "attune-aetheryte": "attune-aetheryte", "unknown": "unknown"}


def build_step(qid, q, st, todo_text, cat_q):
    seq = st["seq"]
    kind = KIND_OF[st["type"]]
    also = [KIND_OF.get(x, x) for x in st.get("alsoTypes", []) if x != st["type"]]
    area_rows = [r for t in st.get("todos", []) for r in t.get("areaLevelRows", [])]
    S_ = {"seq": seq, "kind": kind, "alsoKinds": also, "typeBasis": st.get("typeWhy") or st.get("summary"), "typeTag": "inferred(work/quest-data classify_step from listener rows + Lua structure)"}
    S_["journalText"] = (st.get("journalText") or {}).get("text")
    S_["journalTextTag"] = "sheet (row-to-sequence mapping inferred)" if S_["journalText"] else "missing"
    S_["todos"] = [{"index": t["todoIndex"], "text": t["text"], "qty": t["qty"], "textTag": "sheet", "qtyTag": "sheet" if t["qty"] else "missing(ToDoQty 0)",
                    "areaLevelRows": t.get("areaLevelRows")} for t in st.get("todos", [])]
    targets, missing, partial = [], [], []
    for a in st.get("actors", []):
        r = a.get("role")
        if r in ("present", "present-indexed", "enemy", "enemy-target", "enemy-group", "content-result"):
            continue
        if a["kind"] == "ENpcResident":
            targets.append(enpc_target(a))
        elif a["kind"] == "EObj":
            targets.append(eobj_target(a, area_rows))
        elif a["kind"] == "Aetheryte":
            targets.append(aetheryte_target(a))
    # drop duplicate (id, role)
    seen, tt = set(), []
    for t in targets:
        k = (t["kind"], t["id"], t["role"])
        if k not in seen:
            seen.add(k)
            tt.append(t)
    S_["targets"] = tt
    S_["presentActors"] = present_list(st.get("actors", []))
    # ---- kills
    kills = []
    for k in st.get("kill", []) or []:
        ti = k.get("todoIndex")
        tref = todo_text.get(ti, {}).get("refs", []) if ti is not None else []
        text_names = [r for s_, r in tref if s_ == "BNpcName"]
        nid, ntag, ncomment = None, "missing", None
        if text_names:
            nid, ntag = text_names[0], "sheet(ToDo text SeString BNpcName macro)"
        elif k.get("bnpcNameId"):
            nid = k["bnpcNameId"]
            ntag = "evidence-pack(data/story/msq/enemy-bindings.json: 3.x spawn capture matched by Level row)" if k.get("bnpcNameLabel") == "pack-reference" else "inferred(listener ConditionType 1 value read as BNpcName row)"
        # disagreement note
        if text_names and k.get("bnpcNameId") and k["bnpcNameId"] != text_names[0]:
            ncomment = "TODO-text macro BNpcName %d differs from listener/binding %d" % (text_names[0], k["bnpcNameId"])
        qty = next((t["qty"] for t in st.get("todos", []) if t["todoIndex"] == ti), None)
        cnt, ctag = None, "missing"
        if qty:
            cnt, ctag = qty, "sheet(ToDoQty)"
        elif k.get("luaCounterMax"):
            cnt, ctag = k["luaCounterMax"], "script(GetTodoArgs max)"
        det = k.get("layoutLevelRowDetail") or {}
        terr = det.get("territoryId")
        if terr is None:
            for r in area_rows:
                terr = r["territoryId"]
                break
        spawned = None
        if nid and terr:
            canon = terr_info(terr).get("canonical") or terr
            spawned = nid in SPAWN_NAMES.get(canon, set())
        kills.append({"bnpcBaseId": k["bnpcBaseId"], "bnpcNameId": nid, "name": nm("BNpcName", nid) if nid else None, "nameTag": ntag, "nameNote": ncomment,
                      "listenerNameId": k.get("bnpcNameId"), "count": cnt, "countTag": ctag, "todoIndex": ti, "territory": terr,
                      "questSpawnPoint": ({"levelRow": det.get("levelId"), "position": det.get("position"), "radius": det.get("radius"), "tag": "sheet(Level; ConditionType 3 row)"} if det else None),
                      "spawnedInServerDataset": spawned, "spawnDatasetTag": "client-layout empty; legacy_layout_candidate/observation (data/original-client/spawns)" if spawned is not None else None})
    S_["kills"] = kills
    # ---- hand-over
    ho = []
    for g in st.get("luaTradeItems") or []:
        for i in g["items"]:
            ho.append({"actorDefine": g.get("actorDefine"), "eventItemId": i["eventItemId"], "name": nm("EventItem", i["eventItemId"]), "tag": "script(Lua trade call)+sheet(EventItem)"})
    S_["handOverItems"] = ho
    # ---- emote
    if st.get("emoteIds"):
        S_["emote"] = {"ids": st["emoteIds"], "names": [nm("Emote", i) for i in st["emoteIds"]], "tag": "sheet(Emote id matched by name from ToDo text)/inferred"}
    # ---- duty
    if kind == "duty-entry":
        duties = []
        for ins in q.get("instances", []):
            duties.append({"instanceContentId": ins["instanceContentId"], "cfcId": ins["cfcId"], "name": nm("CFC", ins["cfcId"]), "territory": ins["territoryId"],
                           "dutyDataset": ins["cfcId"] in DUTY_DATA, "tag": "sheet(Quest INSTANCEDUNGEON# -> InstanceContent -> CFC)"})
        if not duties:
            for d in cat_q.get("requiresDuties", []):
                duties.append({"instanceContentId": d.get("icId"), "cfcId": d["cfc"], "name": nm("CFC", d["cfc"]), "territory": SH["CFCterr"].get(d["cfc"]),
                               "dutyDataset": d["cfc"] in DUTY_DATA, "tag": "sheet(catalogue requiresDuties; role inferred)"})
        S_["duty"] = duties or None
        if not duties:
            S_["dutyNote"] = "missing: Quest sheet has the duty-entry listener (5010000) but no INSTANCEDUNGEON# / QUESTBATTLE# parameter (catalogue gap 1)"
    # ---- quest battle
    if kind == "quest-battle":
        b = {"questBattleId": st.get("questBattleId"), "entryScenes": st.get("entryScenes"), "tag": "sheet(Quest QUESTBATTLE# param)"}
        if b["questBattleId"] is None and len(q.get("questBattles", [])) == 1:
            b["questBattleId"] = q["questBattles"][0]["questBattleId"]
            b["tag"] = "inferred(the quest has exactly one QUESTBATTLE# parameter; this step is the battle prompt scene)"
        if st.get("placementCandidate"):
            b["placement"] = st["placementCandidate"]
        qd = QB.get(b["questBattleId"])
        if qd:
            e = qd.get("entry") or {}
            b["battleDoc"] = {"file": "data/original-client/quest-battles/%d.json" % b["questBattleId"], "timeLimit": (qd.get("sheet") or {}).get("timeLimit"), "levelSync": (qd.get("sheet") or {}).get("levelSync"),
                              "territoryTypeIds": (qd.get("territory") or {}).get("territoryTypeIds"), "tag": "sheet(QuestBattle) ; time-limit unit inferred",
                              "entry": ({"questSequence": e.get("questSequence"), "headScene": e.get("headScene"), "promptScene": e.get("promptScene"), "confidence": e.get("confidence"),
                                         "actor": (e.get("actor") or {}).get("id"), "tag": "script+sheet (%s)" % e.get("confidence") if RANK.get(e.get("confidence"), 0) >= 2 else "inferred(order-dp)"} if e else None),
                              "enemyPlacements": len(((qd.get("enemies") or {}).get("layout")) or []), "allyPlacements": len(((qd.get("allies") or {}).get("layout")) or []),
                              "winLose": "adapted (no source): see battle file"}
        if seq is None:
            b["entrySequenceNote"] = "no sequence states which step launches the battle (sheet/Lua do not say); placement is inferred"
        S_["questBattle"] = b
    # ---- attune
    if kind == "attune-aetheryte":
        S_["attune"] = [{"aetheryteId": t["id"], "name": t["name"], "territory": t.get("territory")} for t in tt if t["kind"] == "aetheryte"]
    # ---- cutscenes
    cs = st.get("cutscenes") or []
    S_["cutscenes"] = [{"cutsceneId": c, "tag": "script(Lua) + sheet(Cutscene)"} if isinstance(c, int) else c for c in cs]
    S_["scenes"] = scene_block(qid, seq)
    return S_


def step_capabilities(S_, qlevel):
    caps = {}

    def need(c, why):
        caps.setdefault(c, []).append(why)
    k = S_["kind"]
    its = S_["scenes"]["interactions"]
    if k == "interact-eobj":
        need("eobj-interaction", "EObj %s" % ",".join("%s(%s)" % (t["id"], t["name"]) for t in S_["targets"] if t["kind"] == "eobj"))
    if k == "emote":
        need("emote-step", "emote %s" % (S_.get("emote") or {}).get("names"))
    if k == "attune-aetheryte" or "attune-aetheryte" in S_["alsoKinds"]:
        need("aetheryte-attune", "aetheryte %s" % [t["id"] for t in S_["targets"] if t["kind"] == "aetheryte"])
    if k == "duty-entry":
        need("duty-entry", "duty %s" % ([d["cfcId"] for d in S_["duty"]] if S_.get("duty") else "unresolved (no CFC id)"))
    if k == "quest-battle":
        need("quest-battle", "QuestBattle %s" % (S_.get("questBattle") or {}).get("questBattleId"))
        en = ((S_.get("questBattle") or {}).get("battleDoc") or {}).get("entry")
        if not en or RANK.get(en.get("confidence"), 0) < 2:
            need("scene-map-unconfirmed", "quest battle entry scene %s" % ("not placed" if not en else "mapped by order alone (order-dp)"))
    if k in ("wait-at-location", "enter-area", "investigate"):
        need("area-trigger", "%s: client range/territory start has no route (event_flow.py:945)" % k)
    if k == "unknown":
        need("other-unclassified-step", "step type not classified by work/quest-data")
    if S_["handOverItems"] or any(m["handsOverItems"] for m in its) or k == "hand-over":
        need("hand-over", "items %s" % [i["name"] for i in S_["handOverItems"]])
    if any(m["hasCutscene"] for m in its) or S_["cutscenes"]:
        need("cutscene-play", "cutscenes %s" % [c.get("cutsceneId") if isinstance(c, dict) else c for c in S_["cutscenes"]])
    if any(m["needsFadeOrZoneMove"] for m in its):
        need("zone-move-scene", "fade-out scene without fade-in (zone change by script)")
    for m in its:
        if m["startsQuestBattle"] and k != "quest-battle":
            need("quest-battle", "scene starts QuestBattle %s" % m["startsQuestBattle"])
    for kl in S_["kills"]:
        if kl["bnpcNameId"] is None:
            need("kill-name-unresolved", "BNpcBase %d: no BNpcName in sheet/pack" % kl["bnpcBaseId"])
        elif kl["spawnedInServerDataset"] is False or (kl["spawnedInServerDataset"] is None and kl["territory"] is None):
            need("kill-credit-unspawned-bnpcname", "BNpcName %s %s not placed in territory %s by the spawn dataset" % (kl["bnpcNameId"], kl["name"], kl["territory"]))
        if kl["count"] is None:
            need("kill-count-missing", "BNpcBase %d: ToDoQty 0 and no Lua counter max" % kl["bnpcBaseId"])
    # scene confidence
    if not its and k in ("accept", "talk", "report", "hand-over"):
        need("scene-map-unconfirmed", "no scene interaction mapped for seq %s" % S_["seq"])
    for m in its:
        if RANK.get(m["confidence"], 0) < 2:
            need("scene-map-unconfirmed", "scene mapping by order alone (order-dp) for actor %s" % m["actor"]["id"])
    # territory served
    ts = set()
    for t in S_["targets"]:
        if t.get("territory") is not None:
            ts.add(t["territory"])
    for kl in S_["kills"]:
        if kl["territory"] is not None:
            ts.add(kl["territory"])
    for d in S_.get("duty") or []:
        if d.get("territory"):
            ts.add(d["territory"])
    for tid in (((S_.get("questBattle") or {}).get("battleDoc") or {}).get("territoryTypeIds")) or []:
        ts.add(tid)
    for tid in sorted(ts):
        ok, how = terr_served(tid)
        if not ok:
            need("zone-not-served", "territory %d %s: %s" % (tid, terr_info(tid).get("name"), how))
    for t in S_["targets"]:
        if t["kind"] == "enpc" and t.get("territory") is not None and t.get("spawnPlacedInServerDataset") is False and t["role"] in ("issuer", "target"):
            need("npc-placement-missing", "ENpc %d %s not in data/original-client/npcs for territory %d" % (t["id"], t["name"], t["territory"]))
        if t["kind"] == "enpc" and t.get("territory") is None:
            need("npc-placement-missing", "ENpc %d %s has no placement in the Level sheet or the npcs dataset" % (t["id"], t["name"]))
    return caps, sorted(ts)


def step_status(S_, caps):
    """resolved: every field sheet/script/client-layout; partial: some inferred/evidence-pack; unresolved: something missing."""
    miss, part = [], []
    for t in S_["targets"]:
        if t["role"] in ("issuer", "target", "area-target"):
            if t["name"] is None and t["kind"] != "aetheryte":
                part.append("name blank in sheet: %s %s" % (t["kind"], t["id"]))
            pt = t.get("positionTag", "missing")
            if pt == "missing":
                miss.append("position %s %s" % (t["kind"], t["id"]))
            elif pt.startswith("inferred"):
                part.append("position inferred %s %s" % (t["kind"], t["id"]))
    for kl in S_["kills"]:
        if kl["bnpcNameId"] is None:
            miss.append("BNpcName for BNpcBase %d" % kl["bnpcBaseId"])
        elif not kl["nameTag"].startswith("sheet"):
            part.append("BNpcName %s via %s" % (kl["bnpcNameId"], kl["nameTag"].split("(")[0]))
        if kl["count"] is None:
            miss.append("kill count BNpcBase %d" % kl["bnpcBaseId"])
    if S_["kind"] == "duty-entry" and not S_.get("duty"):
        miss.append("duty (CFC) id")
    if S_["kind"] == "quest-battle" and not (S_.get("questBattle") or {}).get("questBattleId"):
        miss.append("QuestBattle id")
    if S_["kind"] == "quest-battle" and S_["seq"] is None:
        part.append("battle entry sequence inferred")
    if S_["kind"] == "quest-battle" and (S_.get("questBattle") or {}).get("tag", "").startswith("inferred"):
        part.append("QuestBattle id inferred from the single parameter")
    if S_["kind"] == "quest-battle":
        en = ((S_.get("questBattle") or {}).get("battleDoc") or {}).get("entry")
        if not en:
            miss.append("battle entry scene mapping")
        elif RANK.get(en.get("confidence"), 0) < 2:
            part.append("scene order-dp (battle entry)")
    if S_["kind"] in ("accept", "report", "talk", "hand-over"):
        its = S_["scenes"]["interactions"]
        if not its:
            miss.append("scene mapping")
        for m in its:
            if RANK.get(m["confidence"], 0) < 2:
                part.append("scene order-dp")
    if S_["kind"] == "interact-eobj" and not any(t["kind"] == "eobj" and not t["positionTag"].startswith("missing") for t in S_["targets"]):
        miss.append("EObj placement")
    if S_["kind"] == "emote" and not (S_.get("emote") or {}).get("ids"):
        miss.append("emote id")
    st = "unresolved" if miss else "partial" if part else "resolved"
    return st, miss, sorted(set(part))


# ------------------------------------------------------------------------------------------------ quest builder
def reward_block(qid, q, cq):
    rw = q["rewards"]
    out = {"gil": tagged(rw["gil"], "sheet"), "expFactor": tagged(rw["expFactor"], "sheet")}
    pk = EXP_PACK.get(qid)
    if pk and pk.get("param_grow_scaled_quest_xp") not in (None, ""):
        out["expAmount"] = {"value": int(pk["param_grow_scaled_quest_xp"]), "tag": EXP_SRC}
    else:
        out["expAmount"] = {"value": None, "tag": "missing(no sheet value; ParamGrow formula not recovered)"}
    out["items"] = [{"itemId": i["itemId"], "name": nm("Item", i["itemId"]), "count": i["count"], "stain": i.get("stain"), "tag": "sheet"} for i in rw["items"]]
    out["choiceItems"] = [{"itemId": i["itemId"], "name": nm("Item", i["itemId"]), "count": i["count"], "tag": "sheet"} for i in rw["optionalItems"]]
    out["unlocks"] = []
    if rw.get("action"):
        out["unlocks"].append({"kind": "action", "value": rw["action"], "tag": "sheet"})
    if rw.get("emote"):
        out["unlocks"].append({"kind": "emote", "id": rw["emote"]["id"], "name": nm("Emote", rw["emote"]["id"]), "tag": "sheet"})
    for g in rw.get("generalActions") or []:
        out["unlocks"].append({"kind": "general-action", "value": g, "tag": "sheet"})
    for s in rw.get("systemRewards") or []:
        out["unlocks"].append({"kind": "system", "questRewardOtherId": s["questRewardOtherId"], "name": s.get("name"), "tag": "sheet(QuestRewardOther)" if s.get("name") else "sheet id only; name blank"})
    for u in rw.get("unlocks") or []:
        if u["kind"] == "instance":
            out["unlocks"].append({"kind": "duty", "cfcId": u["cfcId"], "name": nm("CFC", u["cfcId"]), "tag": "script(derived: INSTANCEDUNGEON# + UNLOCK_ADD_NEW_CONTENT_TO_CF)"})
        elif u["kind"] == "aetheryte":
            out["unlocks"].append({"kind": "aetheryte", "aetheryteId": u["aetheryteId"], "name": nm("Aetheryte", u["aetheryteId"]), "tag": "script(derived: AETHERYTE# param)"})
    if rw.get("instanceContentUnlock"):
        out["unlocks"].append({"kind": "duty-unlock-column", "value": rw["instanceContentUnlock"], "tag": "sheet"})
    if rw.get("gcTypeReward"):
        out["unlocks"].append({"kind": "grand-company", "value": rw["gcTypeReward"], "tag": "sheet"})
    if rw.get("otherReward"):
        out["unlocks"].append({"kind": "other", "value": rw["otherReward"], "tag": "sheet"})
    for u in q.get("unlockParams", []):
        if u["instruction"].startswith(("REWARD_MOUNT", "UNLOCK_", "REWARD_", "SCREEN")) and not u["instruction"].startswith("UNLOCK_ADD_NEW_CONTENT"):
            out["unlocks"].append({"kind": "script-param", "instruction": u["instruction"], "value": u["value"], "tag": "script (Quest sheet ScriptInstruction; meaning inferred from the name)"})
    return out


def build_quest(qid, scope):
    q = REC[str(qid)]
    cq = CAT.get(qid) or {}
    todo_text, _ = quest_text_refs(qid)
    steps, caps_all, terrs = [], collections.defaultdict(list), set()
    for st in q["steps"]:
        S_ = build_step(qid, q, st, todo_text, cq)
        caps, ts = step_capabilities(S_, q["level"])
        status, miss, part = step_status(S_, caps)
        S_["capabilities"] = sorted(caps)
        S_["capabilityDetail"] = caps
        S_["status"] = status
        S_["missing"] = miss
        S_["partial"] = part
        S_["territories"] = ts
        terrs |= set(ts)
        for c, w in caps.items():
            caps_all[c].append({"seq": S_["seq"], "why": w})
        steps.append(S_)
    rewards = reward_block(qid, q, cq)
    # quest-level capabilities
    if rewards["choiceItems"]:
        caps_all["reward-choice"].append({"seq": 255, "why": ["%d choice items" % len(rewards["choiceItems"])]})
    if cq.get("classJobUnlock") or (q["requirements"].get("startClassVariant")):
        caps_all["guild-join-class-variant"].append({"seq": None, "why": ["classJobUnlock=%s startClassVariant=%s" % (cq.get("classJobUnlock"), q["requirements"].get("startClassVariant"))]})
    if q["level"] > MAX_LEVEL_GATE:
        caps_all["level-gate"].append({"seq": None, "why": ["quest level %d > selection maxLevel %d (build_playable_scenes.py MAX_LEVEL; implementation_choice)" % (q["level"], MAX_LEVEL_GATE)]})
    for u in rewards["unlocks"]:
        if u["kind"] in ("duty", "aetheryte", "emote", "system", "action", "general-action", "script-param"):
            caps_all["reward-unlock-apply"].append({"seq": 255, "why": [u["kind"]]})
            break
    prev = []
    for p in q["requirements"]["previousQuests"]:
        if p and p.get("id"):
            prev.append({"id": p["id"], "name": nm("Quest", p["id"]), "tag": "sheet"})
    accept_checks = q["requirements"].get("acceptChecks") or []
    kinds = collections.Counter()
    for s in steps:
        kinds[s["kind"]] += 1
    rec = {
        "questId": qid, "name": nm("Quest", qid), "nameTag": "sheet", "nativeId": q["nativeId"], "level": q["level"], "levelTag": "sheet(ClassJobLevel[0])",
        "scope": scope, "patch": cq.get("patch"), "catalogueOrder": cq.get("order"), "startBranch": cq.get("startBranch"),
        "genre": q["genre"], "journalCategory": q["journalCategory"], "placeName": q["placeName"],
        "requirements": {"previous": prev, "previousJoin": q["requirements"]["previousQuestJoin"], "previousTag": "sheet",
                         "classJobCategory": q["requirements"]["classJobCategory"], "startClassVariant": q["requirements"].get("startClassVariant"),
                         "grandCompany": q["requirements"].get("grandCompany"), "acceptChecks": accept_checks, "questLock": q["requirements"].get("questLock")},
        "issuer": enpc_target(dict(q["issuer"], role="issuer")), "receiver": enpc_target(dict(q["receiver"], role="receiver")),
        "steps": steps, "rewards": rewards,
        "duties": {"requires": cq.get("requiresDuties"), "requiresViaGate": cq.get("requiresDutiesViaGate"), "unlocks": cq.get("unlocksDuties")},
        "questBattles": [{"questBattleId": b["questBattleId"], "territoryIds": b.get("territoryIds"), "linkedQuest": b.get("linkedQuest"),
                          "entryScenes": (b.get("entryScenes") or {}).get("scenes"), "tag": "sheet(QUESTBATTLE#) + script(entry scenes)",
                          "battleFile": "data/original-client/quest-battles/%d.json" % b["questBattleId"] if b["questBattleId"] in QB else None} for b in q.get("questBattles", [])],
        "cutscenesDeclared": [{"cutsceneId": c.get("cutsceneId"), "scene": c.get("scene"), "cutbPath": c.get("cutbPath"), "pathTag": "sheet(Cutscene)" if c.get("cutbPath") else "missing",
                               "tag": "script(Lua cutscene call)"} for c in q.get("cutscenes", [])],
        "territories": sorted(terrs), "stepKindCounts": dict(kinds),
        "capabilities": sorted(caps_all), "blockedBy": [{"capability": c, "steps": v} for c, v in sorted(caps_all.items())],
        "scenesFile": "data/original-client/quests/scenes/%d.json" % qid if qid in SCENES else None,
        "alreadyInPlayableJson": qid in PLAYABLE_IDS,
        "completeness": q.get("completeness", {}).get("stepListComplete"),
    }
    return rec


# ------------------------------------------------------------------------------------------------ order and scopes
ids_20 = [q["id"] for q in cat_doc["quests"] if q["patch"] == "2.0"]
ids_post = [q["id"] for q in cat_doc["quests"] if q["patch"].startswith("2.") and q["patch"] != "2.0"]
assert len(ids_20) == 218, len(ids_20)
route_union = set()
for city in ROUTES:
    route_union |= set(ROUTES[city])
assert set(ids_20) <= route_union, sorted(set(ids_20) - route_union)
LEGACY = 66060
order = []
for qid in ids_20:
    if qid == 70058:
        order.append(LEGACY)
    order.append(qid)
quests = []
for qid in order:
    scope = "2.0-msq" if qid != LEGACY else "2.0-finale-legacy-twin (Quest row 66060, not in ScenarioTree; 70058 carries QST_ACCEPT_CHECK 66060)"
    quests.append(build_quest(qid, scope))
for qid in ids_post:
    quests.append(build_quest(qid, "post-2.0 (2.1-2.5) extra"))
by_id = {q["questId"]: q for q in quests}

# unlocks: next quests
nexts = collections.defaultdict(list)
for q in quests:
    for p in q["requirements"]["previous"]:
        nexts[p["id"]].append(q["questId"])
for q in quests:
    q["unlocksNext"] = {"quests": sorted(nexts.get(q["questId"], [])), "tag": "sheet(PreviousQuest of the later quest)"}
    q["unlocksNext"]["names"] = [nm("Quest", i) for i in q["unlocksNext"]["quests"]]

# per city routes (2.0 + legacy twin)
cities = {}
for city, r in ROUTES.items():
    lst = []
    for qid in r:
        if qid in by_id and by_id[qid]["scope"].startswith("2.0"):
            if qid == 70058:
                lst.append(LEGACY)
            lst.append(qid)
    cities[city] = lst
for q in quests:
    q["cities"] = [c for c, l in cities.items() if q["questId"] in l]

# sanity: every prerequisite exists in the plan, route order respects prerequisites
for city, lst in cities.items():
    pos = {x: i for i, x in enumerate(lst)}
    for qid in lst:
        for p in by_id[qid]["requirements"]["previous"]:
            if p["id"] in pos:
                assert pos[p["id"]] < pos[qid], (city, qid, p["id"])

# ------------------------------------------------------------------------------------------------ write
doc = {"schema": "original-client-msq-plan/1", "status": "engineering data; nothing was run in a client or server; see work/lane-msq/README.md",
       "built": "2026-12-07", "scope": "A Realm Reborn main scenario 2.0 (catalogue patch key 2.0, 218 quests) + legacy twin 66060 + 80 post-2.0 extras flagged scope",
       "tagLegend": {"sheet": "installed TC EXD sheet", "script": "decoded client quest Lua / Quest sheet script params (static)", "client-layout": "installed client level/layout data via data/original-client/npcs",
                     "evidence-pack": "world-evidence-pack (untrusted reference tier)", "inferred": "derived by a written rule", "missing": "no local source"},
       "cityRoutes": cities, "cityNames": CITY_NAME, "order": order, "quests": quests}
jdump(doc, OUT / "msq-2.0-plan.json", indent=None)
terr_doc = {t: terr_info(t) for t in sorted({t for q in quests for t in q["territories"]} | {t for q in quests for t in [q["issuer"].get("territory"), q["receiver"].get("territory")] if t})}
jdump(terr_doc, OUT / "territory-info.json")
print("quests", len(quests), "steps", sum(len(q["steps"]) for q in quests))
print("plan written", (OUT / "msq-2.0-plan.json").stat().st_size)
