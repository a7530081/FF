"""Build quest step tables for the original-client server (DATA ONLY).

Run:  work/original-client-study/venv/Scripts/python.exe -I -B work/quest-data/build_quest_steps.py
Reads (read-only): TC EXD sheets via tools/story/_msq_schema, data/story/** (existing decoded Lua + per-quest records),
the world-evidence pack under work/world-evidence-pack, work/quest-data/cache/aku_subset.json (built by build_aku_cache.py).
Writes only: data/original-client/quests/*.json and work/quest-data/cache/*.

Evidence labels (see common.py): client-sheet, client-lua-static, pack-reference, video-observation, INFERRED, unknown.
Nothing here has been run in the client.
"""
# E27 lane side-north: vendored copy of work/quest-data/build_quest_steps.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
from __future__ import annotations
import collections
import csv
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, Path(__file__).resolve().parent.as_posix())
from common import *  # noqa: F401,F403
import scope
import lua_hooks as H

GENERATOR = "work/quest-data/build_quest_steps.py"
SCHEMA_VERSION = 1


def ev(**kw):
    for v in kw.values():
        assert v in LABELS, v
    return kw


# ------------------------------------------------------------------------------------------------ loaders
class Ctx:
    pass


def load_ctx():
    c = Ctx()
    c.quests = load_quests()
    c.sheet_quest = rd("Quest")
    c.level = rd("Level")
    c.enpc = rd("ENpcResident")
    c.bnpcname = rd("BNpcName", schema=False, want={"Column0"})
    c.item = rd("Item", schema=False, want={"Column9"})
    c.eitem = rd("EventItem", schema=False, want={"Column0"})
    c.eobjname = rd("EObjName", schema=False, want={"Column0"})
    c.qro = rd("QuestRewardOther", schema=False)
    c.gact = rd("GeneralAction", schema=False, want={"Column0"})
    c.action = S.read(EXD, "Action", None, want={"Column0"})
    emote = rd("Emote", schema=False, want={"Column0"})
    c.emoteByName = collections.defaultdict(list)
    for k, v in emote.items():
        if v["Column0"]:
            c.emoteByName[v["Column0"]].append(k)
    c.actionByName = collections.defaultdict(list)
    for k, v in c.action.items():
        if v["Column0"]:
            c.actionByName[v["Column0"]].append(k)
    c.sceneMap = jload(PROJECT / "data/story/quests/scene-map.json")["quests"]
    c.aku = jload(CACHE / "aku_subset.json")
    # quest battle evidence
    qbl = collections.defaultdict(list)
    for line in open(PACK / "v3/research_completion/quest_battle_completion/normalized/questbattle_parameter_level_links_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        qbl[r["quest_battle_id"]].append(r)
    c.qbLinks = qbl
    cand = collections.defaultdict(list)
    with open(PACK / "v4-arr-field/FFXIV_TW_7_3_QuestBattle_Action_Candidates_2026-12-06.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cand[int(r["quest_battle_id"])].append(r)
    c.qbActions = cand
    c.qbLayoutEvidence = {}
    for line in open(PACK / "v4-arr-field/research_arr_followup/integration/questbattle_layout_evidence_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        for qb in r["quest_battle_ids"]:
            c.qbLayoutEvidence.setdefault(qb, {})[r["layout_id"]] = r
    c.v4quest = {}
    for line in open(PACK / "v4-arr-field/research_arr_followup/integration/quest_evidence_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        c.v4quest[r["quest_id"]] = r
    c.sapphire = collections.defaultdict(list)
    for line in open(PACK / "v4-arr-field/research_arr_followup/arr_server_sources/normalized/quest_state_write_source_lines_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        c.sapphire[r["quest_id"]].append(r)
    c.sapphireEnemy = collections.defaultdict(list)
    for line in open(PACK / "v4-arr-field/research_arr_followup/arr_server_sources/normalized/reviewed_quest_enemy_contracts_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        c.sapphireEnemy[r["quest_id"]].append(r)
    nd = PACK / "v4-arr-field/research_arr_followup/observation_modules/normalized"
    c.qroute = collections.defaultdict(list)       # quest_row_id -> combat/duty steps of the community route (Questionable)
    with gzip.open(nd / "quest_route_combat_and_duty_steps_all.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            c.qroute[r["quest_row_id"]].append(r)
    c.qrouteFiles = {}
    for line in open(nd / "quest_route_files_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        c.qrouteFiles[r["quest_row_id"]] = r
    c.qrouteSteps = collections.defaultdict(list)  # full steps exist only for the 18 target quests
    for line in open(nd / "arr_thm_blm_route_steps_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        c.qrouteSteps[r["quest_row_id"]].append(r)
    # video observations
    vr = PACK / "v5-runtime"
    c.videoCasts = collections.defaultdict(list)    # episode -> rows
    with open(vr / "integration/video_observed_enemy_casts.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            c.videoCasts[int(r["episode"])].append(r)
    c.videoSummary = collections.defaultdict(list)
    with open(vr / "integration/video_enemy_action_observation_summary.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            c.videoSummary[int(r["episode"])].append(r)
    c.videoEpisodes = {}
    for e in jload(vr / "battle_videos/BILIBILI_EPISODE_SOURCE_INDEX.json"):
        c.videoEpisodes[e["part"]] = e
    c.questToEpisodes = collections.defaultdict(list)
    for part, e in c.videoEpisodes.items():
        for qid in e.get("quest_id_candidates", []):
            c.questToEpisodes[qid].append(part)
    # msq quest-battle prior records (engineering, from our earlier build)
    eb = jload(PROJECT / "data/story/msq/enemy-bindings.json")["quests"]
    c.enemyBind = {int(k): list(v["enemies"].values()) for k, v in eb.items()}
    pdir = PACK / "v4-arr-field/research_arr_followup/script_scope"
    c.packTodoPred = collections.defaultdict(list)
    for line in open(pdir / "normalized/target_todo_counter_predicate_compact_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        m = re.match(r"\((\d+) <= (GetQuestUI8\w\w)\(", r["returned_expression_readable"])
        for qid_ in r["target_quest_ids"]:
            c.packTodoPred[qid_].append({"todoIndex": (r["parameter2_equality_literals_in_true_branches"] or [None])[0], "expression": r["returned_expression_readable"],
                                         "counterVar": m.group(2).replace("GetQuestUI8", "UI8") if m else None, "threshold": int(m.group(1)) if m else None,
                                         "sourceLine": r["source_start_line"], "recordId": r["record_id"], "label": L_PACK,
                                         "note": "client IsTodoChecked return expression; the sequence guard and earlier returns (program order) are in the pack's full predicate record, not repeated here"})
    c.qbMsq = {b["questBattleId"]: b for b in jload(PROJECT / "data/story/msq/quest-battles.json")["battles"]}
    c.qbSurvey = {b["questBattleId"]: b for b in jload(PROJECT / "data/story/msq/quest-battle-survey.json")["battles"]}
    return c


# ------------------------------------------------------------------------------------------------ helpers
def level_row(ctx, levelId):
    r = ctx.level.get(levelId)
    if not r:
        return None
    return {"levelId": levelId, "territoryId": r["Territory"], "mapId": r["Map"], "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)],
            "yaw": round(r["Yaw"], 4), "radius": round(r["Radius"], 3), "levelType": r["Type"], "object": r["Object"], "eventId": r["EventId"]}


def aku_check(ctx, kind, baseId, territoryId, pos):
    """Cross-check a Level-sheet position with AkuTrack observations (international client, positions where an actor was SEEN)."""
    rows = ctx.aku["data"].get(kind, {}).get(str(baseId))
    if not rows:
        return {"status": "no-observation", "label": L_PACK, "note": "base id not present in the AkuTrack subset for this object type"}
    same = [r for r in rows if r[0] == territoryId]
    out = {"label": L_PACK, "observationsTotal": len(rows), "observationsInTerritory": len(same),
           "otherTerritories": sorted({r[0] for r in rows if r[0] != territoryId})[:8]}
    if not same:
        out["status"] = "no-observation-in-territory"
        return out
    nz = [r for r in same if not (r[2] == 0 and r[3] == 0 and r[4] == 0)]
    if not nz:
        out["status"] = "no-observation-in-territory"
        return out
    ds = sorted(((pos_dist(pos, r[2:5]), r) for r in nz), key=lambda t: t[0])
    d, r = ds[0]
    out["nearestDistance"] = round(d, 2)
    out["nearestPosition"] = r[2:5]
    out["status"] = "agrees" if d <= 3.0 else ("near" if d <= 15.0 else "DISAGREES")
    return out


def npc_ref(ctx, kind, eid, placement, territory_hint=None):
    """Actor reference with sheet name check + AkuTrack cross-check."""
    ref = {"id": eid, "kind": kind}
    if kind == "ENpcResident":
        r = ctx.enpc.get(eid)
        ref["name"] = r["Singular"] if r else None
        ref["title"] = r["Title"] if r and r["Title"] else None
        ref["nameLabel"] = L_SHEET if r else L_UNKNOWN
    elif kind == "EObj":
        r = ctx.eobjname.get(eid)
        ref["name"] = r["Column0"] if r and r["Column0"] else None
        ref["nameLabel"] = L_SHEET if ref["name"] else L_UNKNOWN
    else:
        ref["name"] = None
    if placement:
        ref["territoryId"] = placement.get("territoryId")
        ref["territoryName"] = placement.get("territoryName")
        ref["levelId"] = placement.get("levelId")
        ref["position"] = placement.get("position")
        ref["radius"] = placement.get("radius")
        ref["levelType"] = placement.get("levelType")
        ref["placementLabel"] = L_SHEET
        if kind in ("ENpcResident", "EObj") and placement.get("position"):
            ref["akutrack"] = aku_check(ctx, "EventNpc" if kind == "ENpcResident" else "EventObj", eid, placement["territoryId"], placement["position"])
    else:
        ref["placementLabel"] = L_UNKNOWN
    return ref


def raw_listeners(ctx, qid):
    r = ctx.sheet_quest.get(qid)
    out = []
    if not r:
        return out
    for i in range(64):
        l = r.get(f"QuestListenerParams[{i}].Listener", 0)
        if not l:
            continue
        out.append({"index": i, "listener": l, "conditionType": r.get(f"QuestListenerParams[{i}].ConditionType", 0),
                    "conditionValue": r.get(f"QuestListenerParams[{i}].ConditionValue", 0),
                    "actorSpawnSeq": r.get(f"QuestListenerParams[{i}].ActorSpawnSeq", 0), "actorDespawnSeq": r.get(f"QuestListenerParams[{i}].ActorDespawnSeq", 0),
                    "questUInt8A": r.get(f"QuestListenerParams[{i}].QuestUInt8A", 0), "behavior": r.get(f"QuestListenerParams[{i}].Behavior", 0)})
    return out


def todo_rows(ctx, qid):
    r = ctx.sheet_quest.get(qid)
    out = []
    if not r:
        return out
    for i in range(24):
        seq = r.get(f"TodoParams[{i}].ToDoCompleteSeq", 0)
        qty = r.get(f"TodoParams[{i}].ToDoQty", 0)
        locs = [r.get(f"TodoParams[{i}].ToDoLocation[{j}]", 0) for j in range(8)]
        locs = [x for x in locs if x]
        if seq or qty or locs:
            out.append({"index": i, "completeSeq": seq, "qty": qty, "locations": locs, "countableNum": r.get(f"TodoParams[{i}].CountableNum", 0)})
    return out


# ------------------------------------------------------------------------------------------------ steps
STEP_TYPES = ["accept", "report", "talk", "interact-eobj", "wait-at-location", "attune-aetheryte", "enter-area", "kill", "quest-battle", "instance-entry",
              "cutscene", "deliver-item", "investigate", "use-emote-or-action", "unknown"]


def classify_step(seq, listeners, todos_in, scene_infos, qctx, ctx=None):
    """Return (type, alsoTypes, why, evidence, extra). Never invents: unknown stays unknown.
    Types derived from the listener kinds are client-sheet facts; refinements from ToDo text (emote, action, deliver, investigate) are INFERRED."""
    txt = " ".join((t.get("text") or "") for t in todos_in)
    comps = []   # (priority, type, why, label)
    extra = {}
    kinds = collections.Counter()
    for l in listeners:
        kinds[(l["kind"], l["role"])] += 1
    if seq == 255:
        return "report", [], "sequence 255 = report/turn-in (QuestReward scene)", L_SHEET, extra
    specials = [l for l in listeners if l["kind"] == "special"]
    if any(l["id"] in (5010000, 5020000) for l in specials):
        comps.append((0, "quest-battle" if qctx["hasQuestBattle"] else "instance-entry" if qctx["hasInstance"] else "unknown",
                      "special listener 5010000 (duty/battle entry) / 5020000 (content result)", L_SHEET))
    if any(k[0] == "BNpcBase" and k[1] in ("enemy", "enemy-target") for k in kinds):
        comps.append((1, "kill", "BNpcBase listener(s) with an enemy role in this sequence", L_SHEET))
    m_emote = re.search(r"做「([^」]+)」的情感動作|使用「([^」]+)」表情|做出「([^」]+)」", txt)
    m_act = re.search(r"使用「([^」]+)」", txt)
    if m_emote:
        nm = next(g for g in m_emote.groups() if g)
        extra["emoteName"] = nm
        extra["emoteIds"] = ctx.emoteByName.get(nm, []) if ctx else []
        comps.append((2, "use-emote", f"ToDo text asks for the emote 「{nm}」 on a target", L_INFER))
    elif m_act and (any(l["kind"] == "special" and l["id"] == 5000000 for l in listeners) or any(k[1] == "area-target" for k in kinds)):
        nm = m_act.group(1)
        extra["actionName"] = nm
        extra["actionIds"] = ctx.actionByName.get(nm, []) if ctx else []
        comps.append((2, "use-action-at-location", f"ToDo text asks to use 「{nm}」 at a location", L_INFER))
    if kinds.get(("Aetheryte", "target")):
        comps.append((5, "attune-aetheryte", "ToDo target is an Aetheryte (Level type 12)", L_SHEET))
    eobj = [l for l in listeners if l["kind"] == "EObj" and l["role"] in ("target", "area-target")]
    if eobj:
        if "等待" in txt:
            comps.append((6, "wait-at-location", "EObj target whose ToDo text says to wait at the location", L_INFER))
        else:
            comps.append((6, "interact-eobj", "EObj listener (target or in-area object)", L_SHEET))
    npc = [l for l in listeners if l["kind"] == "ENpcResident" and l["role"] in ("target", "area-target")]
    if npc and not m_emote:
        if re.search("交給|交付|交出|提交", txt):
            comps.append((3, "deliver-item", "ToDo text says to hand something over" + (" and a mapped scene performs NpcTrade" if any(si.get("npcTrade") for si in scene_infos) else ""), L_INFER))
        elif re.search("調查|檢查|搜索|查看", txt):
            comps.append((4, "investigate", "ENpcResident target whose ToDo text says to investigate/examine", L_INFER))
        else:
            comps.append((7, "talk", "ENpcResident listener with target/area-target role", L_SHEET if any(l["role"] == "target" for l in npc) else L_INFER))
    if not comps and any(k[1] == "area-target" for k in kinds):
        comps.append((8, "enter-area", "only area (Level type 51) targets; completes by reaching the location", L_INFER))
    if not comps and any(l["id"] == 5000000 for l in specials):
        comps.append((8, "enter-area", "enemy-group pseudo listener (5000000) with a layout Level row: an encounter/event is staged at a location; no further typing in the sheet", L_INFER))
    if not comps:
        return "unknown", [], "no typed listener in this sequence (only 'present' actors)", L_UNKNOWN, extra
    comps.sort(key=lambda c: c[0])
    seen = []
    for c in comps:
        if c[1] not in seen:
            seen.append(c[1])
    return comps[0][1], seen[1:], comps[0][2], comps[0][3], extra


def build_steps(ctx, q, scene, hooks, sm, raw_l, qctx):
    qid = q["id"]
    steps = []
    seqs = q["objectives"]["sequences"]
    todos = {t["index"]: t for t in q["objectives"]["todos"]}
    todos_sheet = {t["index"]: t for t in todo_rows(ctx, qid)}
    sm_steps = collections.defaultdict(list)
    for s in (sm or {}).get("steps", []):
        sm_steps[s["todoIndex"]].append(s)
    scenes_by_no = {s["scene"]: s for s in (scene or {}).get("scenes", [])}
    defines = (scene or {}).get("defines", {})
    sinfo = {no: H.scene_summary(s, defines) for no, s in scenes_by_no.items()}
    issuer = q["issuer"]
    # sequence 0: accept
    acc_scenes = ((sm or {}).get("accept") or {}).get("scenes", [])
    steps.append({"seq": 0, "type": "accept", "summary": "accept the quest from the issuer", "actors": [{"role": "issuer", **npc_ref(ctx, "ENpcResident", issuer["id"], issuer.get("placement"))}],
                  "todos": [], "scenes": {"mapped": acc_scenes, "basis": ((sm or {}).get("accept") or {}).get("basis"), "calls": [sinfo[s] for s in acc_scenes if s in sinfo]},
                  "evidence": ev(type=L_SHEET, actors=L_SHEET, scenes=L_LUA if acc_scenes else L_UNKNOWN)})
    sc_actor_by_id = {a["id"]: a for a in q.get("scriptActors", [])}
    for sq in seqs:
        seq = sq["seq"]
        ls = sq["listeners"]
        if seq == 0:
            for l in ls:
                if l["kind"] in ("ENpcResident", "EObj") and l["id"] != issuer["id"]:
                    steps[0]["actors"].append({"role": l["role"], **npc_ref(ctx, l["kind"], l["id"], None)})
            continue
        tidx = sorted({l["todoIndex"] for l in ls if l.get("todoIndex") not in (None, 255)} | ({l["todoIndex"] for l in ls if seq == 255 and l.get("role") == "target"}))
        tds = [todos[i] for i in tidx if i in todos]
        mapped = []
        basis = set()
        for i in tidx:
            for s in sm_steps.get(i, []):
                for sc in s.get("scenes", []):
                    if sc not in mapped:
                        mapped.append(sc)
                if s.get("basis"):
                    basis.add(s["basis"])
        if seq == 255:
            rep = ((sm or {}).get("turnIn") or {}).get("scene")
            if rep is not None and rep not in mapped:
                mapped.append(rep)
            basis.add((((sm or {}).get("turnIn") or {}).get("basis") or "structure: QuestReward call").split(":")[0])
        infos = [sinfo[s] for s in mapped if s in sinfo]
        typ, also, why, tlabel, xtra = classify_step(seq, ls, tds, infos, qctx, ctx)
        actors = []
        for l in ls:
            if l["kind"] == "special":
                actors.append({"role": l["role"], "id": l["id"], "kind": "special", "name": None, "note": l.get("name") or "pseudo listener (enemy group / duty entry / content result)"})
                continue
            place = None
            for td in tds:
                for ld in td["levelDetails"]:
                    if ld.get("object") == l["id"]:
                        place = ld
                        break
                if place:
                    break
            a = npc_ref(ctx, l["kind"], l["id"], place)
            a["role"] = l["role"]
            if l["kind"] == "BNpcBase":
                a["name"] = None
                a["nameLabel"] = L_UNKNOWN
            if not place and l["kind"] in ("ENpcResident", "EObj"):
                cands = (sc_actor_by_id.get(l["id"]) or {}).get("placementCandidates", [])
                if cands:
                    a["placementCandidates"] = [{"levelId": cc["levelId"], "territoryId": cc["territoryId"], "position": cc["position"]} for cc in cands][:6]
                    a["placementLabel"] = L_INFER
                    a["placementNote"] = "no ToDo Level row for this actor in this sequence; candidates = Level rows whose Object equals the actor id (derived)"
            actors.append(a)
        step = {"seq": seq, "type": typ, "alsoTypes": also, "typeWhy": why, "actors": actors, "todos": []}
        step.update(xtra)
        for td in tds:
            tobj = {"todoIndex": td["index"], "text": td.get("text"), "textLabel": L_SHEET, "textHasBNpcNameMacro": "〔" in (td.get("text") or ""), "qty": td["qty"], "completesSeq": td["completesSeq"],
                    "areaLevelRows": [{k: ld[k] for k in ("levelId", "territoryId", "position", "radius", "levelType", "object")} for ld in td["levelDetails"]]}
            ta = [h for h in hooks["todoArgs"] if h["todoIndex"] == td["index"] and h["counterVar"]]
            if ta:
                tobj["luaCounter"] = {"var": ta[0]["counterVar"], "max": ta[0]["max"], "label": L_LUA}
            tc = [h for h in hooks["isTodoChecked"] if h["todoIndex"] == td["index"]]
            if tc:
                tobj["luaIsTodoChecked"] = {"returns": tc[0]["returns"], "label": L_LUA, "lossy": True, "note": "project decode of IsTodoChecked returns true where the client code is N <= GetQuestUI8xx(...); see packIsTodoChecked for the real expression (19 target quests only)"}
            step["todos"].append(tobj)
        if typ == "kill":
            kills = []
            for l in ls:
                if l["kind"] != "BNpcBase" or l["role"] not in ("enemy", "enemy-target"):
                    continue
                rl = [x for x in raw_l if x["listener"] == l["id"]]
                nid = None
                for x in rl:
                    if x["conditionType"] == 1 and x["conditionValue"] in ctx.bnpcname:
                        nid = x["conditionValue"]
                ltd = l.get("todoIndex")
                td_own = todos.get(ltd) if ltd not in (None, 255) else None
                ta = [h for h in hooks["todoArgs"] if h["seq"] == seq and h["todoIndex"] == ltd and h["counterVar"]] if td_own else []
                hk = [h for h in hooks["isAcceptEvent"] if h["actorValue"] == l["id"] and h["seq"] == seq and h["counterVar"]]
                k = {"bnpcBaseId": l["id"], "bnpcBaseLabel": L_SHEET, "rawListenerRows": rl, "todoIndex": ltd,
                     "toDoQty": td_own["qty"] if td_own else None,
                     "luaCounterVar": ta[0]["counterVar"] if ta else None, "luaCounterMax": ta[0]["max"] if ta else None, "luaLabel": L_LUA if ta else L_UNKNOWN,
                     "luaAcceptEventThreshold": hk[0]["thresholdAtLeast"] if hk else None}
                if k["luaCounterMax"] is not None and k["toDoQty"]:
                    k["counterMaxAgreesWithToDoQty"] = (k["luaCounterMax"] == k["toDoQty"])
                if nid:
                    k["bnpcNameId"] = nid
                    k["bnpcName"] = ctx.bnpcname[nid]["Column0"]
                    k["bnpcNameLabel"] = L_INFER
                    k["bnpcNameNote"] = "Quest listener ConditionType=1 value read as a BNpcName row id (value is a valid BNpcName row; meaning of ConditionType 1 is derived, not documented)"
                else:
                    ct3 = [x for x in rl if x["conditionType"] == 3]
                    if ct3:
                        k["layoutLevelRow"] = ct3[0]["conditionValue"]
                        k["layoutLabel"] = L_INFER
                        lr = level_row(ctx, ct3[0]["conditionValue"])
                        if lr:
                            k["layoutLevelRowDetail"] = lr
                    k["bnpcNameId"] = None
                    k["bnpcNameLabel"] = L_UNKNOWN
                    cands = [x for e in q.get("enemies", []) if e.get("bnpcBaseId") == l["id"] for x in e.get("bnpcNameCandidates", [])]
                    if cands:
                        k["bnpcNameCandidates"] = [{"bnpcNameId": x["bnpcNameId"], "name": x["name"], "territoryId": x["territoryId"], "label": L_PACK} for x in cands]
                bind = [e for e in ctx.enemyBind.get(qid, []) if (k.get("layoutLevelRow") and e.get("layoutInstanceId") == k["layoutLevelRow"])]
                if not bind and not k.get("layoutLevelRow"):
                    bind = [e for e in ctx.enemyBind.get(qid, []) if e.get("bNpcBaseId") == l["id"] and e.get("status", "").startswith("name-bound")]
                if bind:
                    e = bind[0]
                    k["bindingReference"] = {"source": "data/story/msq/enemy-bindings.json", "joinedBy": "layoutInstanceId == Level row" if k.get("layoutLevelRow") else "bNpcBaseId",
                                             "status": e.get("status"), "bnpcNameId": e.get("bnpcNameId"), "tcName": e.get("tcName"), "label": L_PACK,
                                             "note": "BNpcName bound through a 3.x spawn capture whose base and position match the Level row (reference data, not the TC client)"}
                    if e.get("bnpcNameId") and not k.get("bnpcNameId"):
                        k["bnpcNameId"] = e["bnpcNameId"]
                        k["bnpcName"] = ctx.bnpcname[e["bnpcNameId"]]["Column0"] if e["bnpcNameId"] in ctx.bnpcname else e.get("tcName")
                        k["bnpcNameLabel"] = L_PACK
                    elif e.get("bnpcNameId") and k.get("bnpcNameId") and e["bnpcNameId"] != k["bnpcNameId"]:
                        k["bindingReference"]["disagreesWithListener"] = k["bnpcNameId"]
                kills.append(k)
            step["kill"] = kills
            qtys = sorted({t["qty"] for t in tds if t["qty"]})
            step["killCountPerTarget"] = qtys[0] if len(qtys) == 1 else qtys
        if typ in ("deliver-item",) or any(t["seq"] == seq for t in hooks["tradeItems"]):
            ti = [t for t in hooks["tradeItems"] if t["seq"] in (seq, None)]
            if ti:
                step["luaTradeItems"] = [{"items": [{**i, "name": (ctx.eitem.get(i["eventItemId"]) or {}).get("Column0")} for i in t["items"]], "actorDefine": t["actorDefine"], "label": L_LUA} for t in ti]
        ei = [e for e in hooks["eventItems"] if e["seq"] == seq]
        if ei:
            step["luaEventItems"] = [{"define": i["define"], "eventItemId": i["eventItemId"], "name": (ctx.eitem.get(i["eventItemId"]) or {}).get("Column0"), "label": L_LUA} for e in ei for i in e["items"]]
        step["scenes"] = {"mapped": mapped, "basis": sorted(basis) if basis else None, "calls": infos}
        step["evidence"] = ev(type=tlabel, actors=L_SHEET, todos=L_SHEET, scenes=(L_LUA if mapped else L_UNKNOWN))
        if basis and not basis <= {"structure"}:
            step["evidence"]["scenes"] = L_INFER
        steps.append(step)
    return steps, sinfo


# ------------------------------------------------------------------------------------------------ quest battles
def build_quest_battles(ctx, q, scene, sinfo):
    out = []
    qid = q["id"]
    for qb in q["content"]["questBattles"]:
        qbid = qb["questBattleId"]
        b = {"questBattleId": qbid, "instruction": qb.get("instruction"), "territoryIds": qb.get("territoryIds"), "linkedQuest": qb.get("linkedQuest"), "label": L_SHEET}
        entry = [s for s, si in sinfo.items() if any(e["questBattleId"] == qbid for e in si.get("questBattleEntry", []))]
        b["entryScenes"] = {"scenes": entry, "label": L_LUA if entry else L_UNKNOWN}
        enemies = []
        for r in ctx.qbLinks.get(qbid, []):
            lr = level_row(ctx, r["level_row_id"])
            e = {"param": r["symbol"], "levelRowId": r["level_row_id"], "levelType": r["level_type"], "bnpcBaseOrObject": r["level_object_raw"],
                 "territoryTypeId": r["level_territory_type_id"], "position": lr["position"] if lr else None, "yaw": lr["yaw"] if lr else None,
                 "radius": lr["radius"] if lr else None, "label": L_PACK, "labelNote": "QuestBattle param value == Level row id, cross-checked by the pack (EXACT_SCRIPT_VALUE_EQUALS_LEVEL_ROW_ID_WITH_TERRITORY_CROSSCHECK); Level row read from the TC sheet here"}
            if lr and lr["object"] != r["level_object_raw"]:
                e["levelObjectDisagrees"] = lr["object"]
            enemies.append(e)
        b["layoutRows"] = enemies
        names = []
        for lay_id, ev_ in (ctx.qbLayoutEvidence.get(qbid) or {}).items():
            for v in ev_.get("variants", [])[:1]:
                names.append({"layoutId": lay_id, "bnpcBaseId": v.get("bnpc_base_id"), "bnpcNameId": v.get("bnpc_name_id"), "nameTc": v.get("name_tw"),
                              "actorLevel": v.get("actor_level"), "label": L_PACK, "note": "emulator layout (Sapphire data/bnpcs) matched to the Level row; name must be re-checked against BNpcName"})
        if names:
            b["layoutIdentityCandidates"] = names
        msqb = ctx.qbMsq.get(qbid)
        if msqb:
            b["priorBuild"] = {"source": "data/story/msq/quest-battles.json", "enemies": [{k: e.get(k) for k in ("param", "levelId", "bNpcBaseId", "bNpcNameId", "tcName", "nameBasis", "group")} for e in msqb.get("enemies", [])], "label": L_PACK,
                               "note": "our earlier engineering build; BNpcName binding there is the objective-text rule (推定), not client evidence"}
        acts = []
        for r in ctx.qbActions.get(qbid, []):
            acts.append({"param": r["symbol"], "slot": int(r["slot"]), "actionId": int(r["raw_value"]) if r["raw_value"].lstrip("-").isdigit() else None,
                         "actionNameTc": r["action_name_tw"], "actionRowExists": r["actual_action_row_exists"] == "True",
                         "owner": "UNKNOWN", "schedule": "UNKNOWN", "probability": "UNKNOWN", "label": L_PACK,
                         "note": "QuestBattle DEF_ACTION_* parameter name + existing Action row; which enemy uses it, when and how often is not in any source"})
        if acts:
            b["enemyActionCandidates"] = acts
        eps = ctx.questToEpisodes.get(qid, [])
        if eps:
            b["videoObservedCasts"] = []
            for ep in eps:
                e = ctx.videoEpisodes[ep]
                rows = ctx.videoCasts.get(ep, [])
                summ = ctx.videoSummary.get(ep, [])
                b["videoObservedCasts"].append({
                    "episode": ep, "title": e.get("title"), "sourceUrl": e.get("source_url"), "label": L_VIDEO,
                    "limits": "2015 CN client footage, not TC 7.3; names are simplified-Chinese transliteration (must be re-checked against TC BNpcName/Action); intervals are observed, not configured",
                    "summary": [{"actorObserved": s["actor_name_display"], "actorLevel": s["actor_level_display"], "actionObserved": s["action_name_display_zhcn"],
                                 "castCount": int(s["observed_cast_event_count"]), "firstVisibleSeconds": json.loads(s["first_visible_nominal_seconds"]) if s["first_visible_nominal_seconds"].startswith("[") else s["first_visible_nominal_seconds"],
                                 "episodeLevelContextOnly": True} for s in summ],
                })
        out.append(b)
    return out


# ------------------------------------------------------------------------------------------------ record
def sheet_names_for_rewards(ctx, q):
    rw = q["rewards"]
    items = [{"itemId": i["itemId"], "name": i["name"], "count": i["count"], "stain": i.get("stain", 0), "label": L_SHEET} for i in rw["items"]]
    opt = [{"itemId": i["itemId"], "name": i["name"], "count": i["count"], "stain": i.get("stain", 0), "label": L_SHEET, "choice": True} for i in rw["optionalItems"]]
    sysr = []
    for sid in rw.get("systemReward") or []:
        r = ctx.qro.get(sid)
        sysr.append({"questRewardOtherId": sid, "name": r["Column1"] if r else None, "icon": r["Column0"] if r else None, "label": L_SHEET})
    ga = [{"generalActionId": g["id"], "name": g["name"], "label": L_SHEET} for g in rw.get("generalActions") or []]
    return {"gil": rw["gil"], "gilLabel": L_SHEET, "expFactor": rw["expFactor"], "expFactorLabel": L_SHEET, "expAmount": None,
            "expAmountNote": "EXP amount needs the ParamGrow formula, not recovered; only ExpFactor is a sheet value", "items": items, "optionalItems": opt,
            "action": rw.get("action"), "emote": rw.get("emote"), "generalActions": ga, "systemRewards": sysr,
            "otherReward": rw.get("otherReward"), "instanceContentUnlock": rw.get("instanceContentUnlock"), "gcTypeReward": rw.get("gcTypeReward"),
            "unlocks": rw.get("unlocks", []), "label": L_SHEET}


def kind_of(i):
    return "EObj" if 2000000 <= i < 3000000 else "ENpcResident"


def receiver_ref(ctx, q):
    pl = q["target"].get("placement")
    r = npc_ref(ctx, kind_of(q["target"]["id"]), q["target"]["id"], pl)
    if not pl and q["target"]["id"] == q["issuer"]["id"] and q["issuer"].get("placement"):
        r = npc_ref(ctx, kind_of(q["target"]["id"]), q["target"]["id"], q["issuer"]["placement"])
        r["placementLabel"] = L_INFER
        r["placementNote"] = "no ToDo Level row for the receiver; same ENpc id as the issuer, so the issuer's Level row is reused"
    return r


def journal_rows(ctx, q):
    """TC journal text rows SEQ_00.. of the quest text sheet, read directly from the EXD export (independent of data/story)."""
    sh = (q.get("text") or {}).get("sheet")
    if not sh:
        return []
    try:
        t = S.read(EXD, sh, None)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for k in sorted(t):
        key = t[k].get("Column0", "")
        m = re.search(r"_SEQ_(\d\d)$", key)
        if m:
            out.append(t[k].get("Column1", ""))
    while out and out[-1] == "":
        out.pop()
    return out


def build_record(ctx, qid, memberships, jobq):
    q = ctx.quests[qid]
    sr = ctx.sheet_quest[qid]
    scene = load_scene(qid)
    hooks = H.parse_hooks(scene)
    sm = ctx.sceneMap.get(str(qid))
    raw_l = raw_listeners(ctx, qid)
    qctx = {"hasQuestBattle": bool(q["content"]["questBattles"]), "hasInstance": bool(q["content"]["instanceContent"])}
    steps, sinfo = build_steps(ctx, q, scene, hooks, sm, raw_l, qctx)
    qbs = build_quest_battles(ctx, q, scene, sinfo)
    if len(steps) == 1:
        any_offer = any(si.get("questOffer") for si in sinfo.values())
        any_reward = any(si.get("questReward") for si in sinfo.values())
        if any_offer and any_reward:
            steps[0]["type"] = "accept-and-complete"
            steps[0]["summary"] = "no ToDo/sequences: scenes call QuestOffer and QuestReward (client Lua)"
            steps[0]["evidence"]["type"] = L_LUA
        elif not any_offer and not any_reward:
            steps[0]["type"] = "guild-join-dialogue"
            steps[0]["summary"] = ("no ToDo/sequences and no QuestOffer/QuestReward: a talk scene with a YesNo prompt (class-guild information); the class change itself is server logic. "
                                   "Typed from the call pattern (YesNo, IsQuestAcceptQualified, GetClassLevel seen in the pack's call counts for 65719)")
            steps[0]["evidence"]["type"] = L_INFER
            steps[0]["scenes"] = {"mapped": sorted(sinfo), "basis": ["only scene(s) of the script"], "calls": [sinfo[k] for k in sorted(sinfo)]}
    jt = journal_rows(ctx, q)
    ords = sorted({st["seq"] for st in steps if isinstance(st.get("seq"), int)}, key=lambda v: (v == 255, v))
    for st in steps:
        if isinstance(st.get("seq"), int) and ords.index(st["seq"]) < len(jt):
            st["journalText"] = {"text": jt[ords.index(st["seq"])], "textLabel": L_SHEET, "mappingLabel": L_INFER,
                                 "mapping": "SEQ_nn text row = nn-th distinct sequence in ascending order with 255 last (verified by hand on 65882 only)"}
    # scene ownership: a scene counts as placed only if exactly one step maps it
    owners = collections.defaultdict(list)
    for i_, s_ in enumerate(steps):
        sc_ = s_.get("scenes")
        if isinstance(sc_, dict):
            for no in sc_["mapped"]:
                owners[no].append(i_)
    shared_scenes = sorted(no for no, o in owners.items() if len(set(o)) > 1)
    # quest-battle entry placement: (1) scene-map places the entry scene in exactly one step; (2) else the sheet's own 5010000 quest-battle step,
    # when there is exactly one such step and one quest battle (join by uniqueness, INFERRED); (3) else an explicit unplaced step
    placed = {}
    qb_steps = [s_ for s_ in steps if s_.get("type") == "quest-battle" and s_.get("seq") is not None]
    for b in qbs:
        hit = sorted({i_ for no in b["entryScenes"]["scenes"] for i_ in owners.get(no, [])})
        if len(hit) == 1 and not (set(b["entryScenes"]["scenes"]) & set(shared_scenes)):
            steps[hit[0]].setdefault("questBattleEntry", []).append(b["questBattleId"])
            placed[b["questBattleId"]] = "scene-map"
        elif len(qb_steps) == 1 and len(qbs) == 1:
            qb_steps[0].setdefault("questBattleEntry", []).append(b["questBattleId"])
            qb_steps[0]["questBattleEntryPlacement"] = {"basis": "the sheet has exactly one duty-entry (5010000) step and the quest has exactly one QuestBattle; joined by uniqueness", "label": L_INFER,
                                                         "entryScenes": b["entryScenes"]["scenes"]}
            placed[b["questBattleId"]] = "sheet-step-unique"
    for b in qbs:
        if b["questBattleId"] not in placed:
            steps.insert(len(steps) - 1 if steps and steps[-1]["seq"] == 255 else len(steps), {
                "seq": None, "type": "quest-battle", "typeWhy": "QUESTBATTLE param (client sheet) + YesNoQuestBattle scene (client Lua) exist; the sequence/actor that launches the scene is not stated by any local source",
                "questBattleId": b["questBattleId"], "entryScenes": b["entryScenes"]["scenes"], "placementCandidate": {"afterSeq": max([x["seq"] for x in steps if isinstance(x.get("seq"), int) and x["seq"] != 255] or [0]), "label": L_INFER,
                                       "basis": "last non-report sequence; quest battles in these quests are launched from a YesNoQuestBattle scene reached before the report; not verified"},
                "placementNote": "the sequence/actor that plays the entry scene is not stated by any local source",
                "evidence": ev(type=L_SHEET, placement=L_UNKNOWN)})
    instances = [{"instanceContentId": ic["instanceContentId"], "cfcId": ic["cfcId"], "name": ic["name"], "territoryId": ic["territoryId"], "contentType": ic.get("contentType"),
                  "levelRequired": ic.get("levelRequired"), "label": L_SHEET} for ic in q["content"]["instanceContent"]]
    cutscenes = []
    for s in (scene or {}).get("scenes", []):
        for st in s["steps"]:
            if st["kind"] == "cutscene":
                for cid, f in zip(st.get("cutsceneIds", []), st.get("cutsceneFiles", [])):
                    cutscenes.append({"cutsceneId": cid, "scene": s["scene"], "file": f, "label": L_LUA})
    # uniqueness
    seen = set()
    cut_u = []
    for c in cutscenes:
        k = (c["cutsceneId"], c["scene"])
        if k not in seen:
            seen.add(k)
            cut_u.append(c)
    for c in cut_u:
        cs = next((x for x in q["cutscenes"] if x["cutsceneId"] == c["cutsceneId"]), None)
        c["cutbPath"] = cs["path"] if cs else None
        c["pathLabel"] = L_SHEET if cs else L_UNKNOWN
        # attach cutscene to the step that maps this scene
        for s_ in steps:
            sc_ = s_.get("scenes")
            if isinstance(sc_, dict) and c["scene"] in sc_["mapped"] and c["scene"] not in shared_scenes:
                s_.setdefault("cutscenes", []).append(c["cutsceneId"])
                c["attachedByScene"] = True
        if c["scene"] in shared_scenes:
            c["attachedByScene"] = False
            c["note"] = "scene is mapped by more than one step: which step plays it is ambiguous, not attached"
    # scene dispatch status
    sm_basis = (sm or {}).get("basis")
    content_unassigned = (sm or {}).get("unassignedScenes", []) if sm and not sm.get("noUnassignedContent") else []
    if not sm:
        dispatch = "unknown"
    elif sm.get("complete") and sm_basis == "structure":
        dispatch = "structure"
    elif sm.get("complete") and sm_basis == "speaker-join":
        dispatch = "speaker-join"
    elif sm.get("complete"):
        dispatch = "inferred"
    else:
        dispatch = "incomplete"
    # completeness: every step typed, actors bound with positions, counts for kills known, dispatch not unknown/inferred/incomplete
    typed = all(s["type"] != "unknown" for s in steps)
    bound = True
    for s in steps:
        for a in s.get("actors", []):
            if a.get("kind") in ("ENpcResident", "EObj", "Aetheryte") and not a.get("position") and a.get("role") in ("target", "issuer", "area-target"):
                bound = False
    kills_ok = all((not s.get("kill")) or all(k.get("bnpcNameId") or k.get("layoutLevelRow") for k in s["kill"]) for s in steps)
    qb_ok = all(b["questBattleId"] in placed for b in qbs)
    qb_strict = all(placed.get(b["questBattleId"]) == "scene-map" for b in qbs)
    no_shared = not shared_scenes
    comp = {"stepsTyped": typed, "actorsBound": bound, "killTargetsBound": kills_ok, "questBattleEntryPlaced": qb_ok, "questBattleEntryByScene": qb_strict, "sceneSharedBetweenSteps": shared_scenes,
            "sceneDispatch": dispatch, "unassignedContentScenes": content_unassigned,
            "stepListComplete": bool(typed and bound and kills_ok and qb_ok and no_shared and dispatch in ("structure", "speaker-join")),
            "clientEvidenceComplete": bool(typed and bound and kills_ok and qb_strict and no_shared and dispatch == "structure"),
            "battleBehaviourComplete": False if (qbs or any(s["type"] == "kill" for s in steps)) else None,
            "definition": "stepListComplete = every step typed, issuer/targets have a Level-sheet position, every kill target has a BNpcName (ConditionType 1) or layout Level row (ConditionType 3), every QuestBattle entry is placed in a step, no scene is mapped by two steps, and scene dispatch is structure or speaker-join. clientEvidenceComplete additionally requires dispatch == structure and every quest-battle entry placed by the scene map (not by uniqueness). battleBehaviourComplete is never true: enemy skill schedules are not in any source."}
    missing = []
    if dispatch in ("unknown", "incomplete", "inferred"):
        missing.append(f"scene dispatch is {dispatch}: the client scripts do not state which scene the server plays for which interaction")
    if not kills_ok:
        missing.append("kill target without BNpcName/layout binding")
    if shared_scenes:
        missing.append(f"scene(s) {shared_scenes} are mapped by more than one step: which step plays them is ambiguous")
    if not bound:
        missing.append("an issuer/target actor has no Level-sheet position")
    if qbs:
        missing.append("quest battle: enemy skill schedule, waves, win/lose and timer are not in any source")
    if any(s["type"] == "kill" for s in steps):
        missing.append("kill steps: when the server credits a kill (counter increments) has no source; thresholds come from ToDoQty and Lua GetTodoArgs")
    comp["missing"] = missing
    # packs
    pack = {}
    if qid in ctx.v4quest:
        v4 = ctx.v4quest[qid]
        pack["v4EvidenceMatrix"] = {"scopeRole": v4["scope_role"], "completeEnemySchedule": v4["client_evidence"].get("complete_enemy_schedule_status"),
                                    "serverKillCredit": v4["client_evidence"].get("server_kill_credit_status"), "todoCounterPredicateIds": v4["client_evidence"].get("todo_counter_predicate_ids"),
                                    "unresolved": v4.get("unresolved"), "label": L_PACK}
    if qid in ctx.sapphire:
        pack["sapphireStateWrites"] = [{"method": r["method"], "line": r["line"], "statement": r["raw_statement_line"].strip(), "file": r["source_file"]} for r in ctx.sapphire[qid]]
        pack["sapphireStateWritesNote"] = "Sapphire (emulator, international 3.x) quest script statements that write quest state; reference only, not TC behaviour"
    if qid in ctx.sapphireEnemy:
        pack["sapphireEnemyContracts"] = [{k: r.get(k) for k in ("contract_id", "source_consumer_namespace", "source_consumer_id", "source_counter_required", "source_counter_field", "source_callback_explicit_seq_guard")} for r in ctx.sapphireEnemy[qid]]
    if qid in ctx.qrouteSteps:
        pack["questionableRoute"] = [{"sequence": r["sequence"], "stepIndex": r["step_index"], "interaction": r["interaction_type"], "territoryId": r["territory_id"], "dataId": r["step_object_data_id"],
                                      "position": r["position"], "positionIsPlayerWaypoint": True} for r in ctx.qrouteSteps[qid]]
        pack["questionableRouteNote"] = "community automation route (ffxiv-tc-port/Questionable d8c5406); waypoints are player paths, not spawn points"
    elif qid in ctx.qroute:
        pack["questionableCombatDutySteps"] = [{"sequence": r["sequence"], "stepIndex": r["step_index"], "interaction": r["interaction_type"], "territoryId": r["territory_id"]} for r in ctx.qroute[qid]]
    if qid in ctx.packTodoPred:
        qty_by_idx = {t["todoIndex"]: t["qty"] for st_ in steps for t in st_.get("todos", [])}
        pp = []
        for r_ in ctx.packTodoPred[qid]:
            r2 = dict(r_)
            if r2["threshold"] is not None and r2["todoIndex"] in qty_by_idx:
                r2["sheetToDoQty"] = qty_by_idx[r2["todoIndex"]]
                r2["agreesWithSheetToDoQty"] = (r2["threshold"] == qty_by_idx[r2["todoIndex"]] or (qty_by_idx[r2["todoIndex"]] == 0 and r2["threshold"] == 1))
            pp.append(r2)
        pack["packIsTodoChecked"] = pp
    # requirements
    rq = q["requirements"]
    prev = [{"id": p["id"], "name": ctx.quests[p["id"]]["name"] if p["id"] in ctx.quests else p["name"]} for p in rq["previousQuests"]]
    rec = {
        "questId": qid, "nativeId": q["nativeId"], "name": q["name"], "level": rq["classJobLevel"],
        "genre": q["journal"]["genre"], "journalCategory": q["journal"]["category"], "section": q["journal"]["section"], "expansion": q["expansion"]["name"],
        "placeName": q["placeName"]["name"], "inMsq": q["inMsq"], "memberships": memberships,
        "requirements": {"classJobCategory": rq["classJobCategory"], "classJobCategory1": rq["classJobCategory1"], "classJobRequiredId": rq["classJobRequired"],
                         "startClassVariant": rq["startClassVariant"], "grandCompany": rq["grandCompany"], "grandCompanyRank": rq["grandCompanyRank"],
                         "previousQuests": prev, "previousQuestJoin": rq["previousQuestJoinMeaning"], "questLock": rq["questLock"], "acceptChecks": rq["acceptChecks"],
                         "label": L_SHEET, "note": "previous quests are Quest columns 9/11/12 (PreviousQuest[0..2]); column 10 is not a prerequisite"},
        "issuer": npc_ref(ctx, kind_of(q["issuer"]["id"]), q["issuer"]["id"], q["issuer"].get("placement")),
        "receiver": receiver_ref(ctx, q),
        "rewards": sheet_names_for_rewards(ctx, q),
        "unlockParams": q.get("unlockParams", []),
        "steps": steps,
        "luaBindings": {k: hooks[k] for k in ("isAcceptEvent", "todoArgs", "isTodoChecked", "eventItems", "tradeItems") if hooks[k]},
        "scenesSummary": [sinfo[k] for k in sorted(sinfo)],
        "questBattles": qbs, "instances": instances, "cutscenes": cut_u,
        "defines": {k: v["value"] for k, v in (scene or {}).get("defines", {}).items() if "value" in v and not k.startswith(("TEXT_", "ACTION_TIMELINE"))},
        "listenerParamsRaw": raw_l, "packEvidence": pack, "completeness": comp,
        "evidence": ev(name=L_SHEET, level=L_SHEET, previousQuests=L_SHEET, issuer=L_SHEET, receiver=L_SHEET, rewards=L_SHEET, steps=L_SHEET, luaBindings=L_LUA, scenesSummary=L_LUA,
                       questBattles=L_PACK, cutscenes=L_LUA, packEvidence=L_PACK),
    }
    if jobq:
        rec["jobQuest"] = jobq
    return rec


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ctx = load_ctx()
    sc = scope.all_scope(ctx.quests)
    # job-quest unlock info per quest from data/story/jobquests
    jobinfo = {}
    for ab in ("GLA PLD PGL MNK MRD WAR LNC DRG ARC BRD CNJ WHM THM BLM ACN SMN SCH ROG NIN").split():
        d = jload(PROJECT / f"data/story/jobquests/{ab}.json")
        for c in d["chain"]:
            u = c.get("unlocks") or {}
            info = {"abbr": ab, "phase": c["phase"], "order": c["order"], "unlockActions": u.get("actions", []), "unlockTraits": u.get("traits", []),
                    "unlocksJob": u.get("job"), "soulCrystal": u.get("soulCrystal"), "jobCertificate": u.get("jobCertificate"), "label": L_SHEET}
            jobinfo.setdefault(c["id"], []).append(info)
            for a in c.get("alternatives") or []:
                jobinfo.setdefault(a, [])
    records = {}
    for qid, mem in sc["ids"].items():
        memb = [{"group": g, "name": n, **({"role": x["role"], "phase": x["phase"], "abbr": x["abbr"]} if g == "class" and x else {}), **({"role": x["role"], "note": x["note"]} if g == "unlock" and x else {})} for g, n, x in mem]
        records[qid] = build_record(ctx, qid, memb, jobinfo.get(qid))
    OUT.mkdir(parents=True, exist_ok=True)
    # ------------------------------------------------------------------ write group files
    def primary(qid):
        gs = [m["group"] for m in records[qid]["memberships"]]
        return "class" if "class" in gs else ("msq" if "msq" in gs else "unlock")

    files = {}
    for fam, v in sc["classes"].items():
        ids = [x["id"] for x in v["quests"]]
        recs = [records[i] for i in ids if primary(i) == "class"]
        files[f"class-{fam}.json"] = {"group": "class", "family": fam, "extraNotStartingClass": v["extra"], "order": [{"questId": x["id"], "role": x["role"], "phase": x["phase"], "abbr": x["abbr"],
                                      "name": records[x["id"]]["name"], "level": records[x["id"]]["level"], "file": f"class-{fam}.json" if primary(x["id"]) == "class" else None} for x in v["quests"]], "quests": recs}
    msq_ids = sorted({i for lst in sc["msq"]["routes"].values() for i in lst})
    files["msq-arr.json"] = {"group": "msq", "expansion": "新生艾奧傑亞", "routes": sc["msq"]["routes"], "convergenceSuffix": sc["msq"]["convergence"],
                             "convergenceNote": "longest common suffix of the three ARR routes (limsa, gridania, uldah); first quest = convergence point",
                             "quests": [records[i] for i in msq_ids if primary(i) == "msq"]}
    uf = {}
    for grp, lst in sc["unlocks"].items():
        uf[grp] = [{"questId": x["id"], "role": x["role"], "note": x["note"], "name": records[x["id"]]["name"], "level": records[x["id"]]["level"],
                    "recordIn": {"class": "class-*", "msq": "msq-arr.json", "unlock": "unlocks.json"}[primary(x["id"])]} for x in lst]
    files["unlocks.json"] = {"group": "unlock", "sets": uf, "quests": [records[i] for i in sorted(records) if primary(i) == "unlock"]}
    head = {"schemaVersion": SCHEMA_VERSION, "generatedBy": GENERATOR, "installedBuild": "2026.11.05.0000.0000", "status": "DATA ONLY; nothing here was run in the client or the server",
            "evidenceLabels": sorted(LABELS)}
    sizes = {}
    for name, body in files.items():
        out = {**head, **body}
        p = OUT / name
        p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        sizes[name] = p.stat().st_size
    json.dump({"quests": len(records), "perFile": sizes}, open(CACHE / "build-summary.json", "w"), indent=1)
    # keep the full record dict for the index/check scripts
    json.dump({str(k): v for k, v in records.items()}, open(CACHE / "records.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("records", len(records), "files", sizes)


if __name__ == "__main__":
    main()
