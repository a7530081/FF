"""Write changed/data/original-client/quests/scenes/<questId>.json for the 521 ARR records + index + validation numbers.
Run: python -I -B build_scenes.py     (reads only; writes only under work/lane-scenes/changed and work/lane-scenes/results)"""
# E27 lane side-north: vendored copy of work/lane-scenes/build_scenes.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
import json, os, sys, collections, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene_mapper as M  # noqa: E402
import sapphire_ref as SR  # noqa: E402

OUT = Path(os.environ["E27SN_OUT"]) / "scenes"
RES = Path(os.environ["E27SN_OUT"]) / "res"
OUT.mkdir(parents=True, exist_ok=True)
RES.mkdir(parents=True, exist_ok=True)

CONF_RANK = {"structure": 4, "join": 3, "reference": 2, "order-exact": 2, "order-dp": 1, "none": 0}
# EventPlay scene flags (REFERENCE Kawari SceneFlags, docs/original-client-event-packets.md section 2): never measured on TC
FLAG_CUTSCENE = 0x400 | 0x800 | 0x1      # CONDITION_CUTSCENE | HIDE_UI | NO_DEFAULT_CAMERA


def returns_of(sc):
    out = []
    for s in sc.get("steps", []):
        if s.get("kind") == "return":
            out.append({"cond": s.get("condition"), "args": json.dumps(s.get("args"), ensure_ascii=False)})
    return out


# A native listener and a Lua prompt exist separately for these scenes.
# Until observed together, keep existing actor assignments out of battle dispatch.
UNVERIFIED_BATTLE_ENTRIES = {(65592, 10), (65612, 11), (65662, 13), (65886, 13),
                             (65975, 7), (66103, 8), (70127, 2)}


def prompt_binding(quest_id, scene, defines):
    symbols = set()
    for step in scene["steps"]:
        if step.get("kind") != "yes_no_battle":
            continue
        args = step.get("args") or []
        first = args[0] if args else None
        symbols.add(first.get("define") if isinstance(first, dict) else None)
    if not symbols:
        return None
    symbol = next(iter(symbols)) if len(symbols) == 1 else None
    battle_id = defines.get(symbol) if symbol and re.fullmatch(r"QUESTBATTLE\d+", symbol) else None
    result = {"define": symbol, "questBattleId": battle_id,
              "label": "client-lua-static (YesNoQuestBattle define) + client-sheet (QuestBattle row)"}
    if not battle_id or (int(quest_id), scene["scene"]) in UNVERIFIED_BATTLE_ENTRIES:
        result["label"] = "client-lua-static prompt + Quest script argument; actor-to-prompt link unverified"
        result["entryTriggerStatus"] = "unverified"
    return result


def apply_prompt_evidence(doc, quest_id, lua, defines):
    """Reconcile raw prompt arguments even when refining previously generated scene maps."""
    if not any(q == int(quest_id) for q, _ in UNVERIFIED_BATTLE_ENTRIES):
        return False
    raw = {s["scene"]: s for s in lua["scenes"]}
    changed = False
    for entry in doc["interactions"]:
        for scene in entry["scenes"]:
            n = scene["scene"]
            if (int(quest_id), n) not in UNVERIFIED_BATTLE_ENTRIES:
                continue
            value = prompt_binding(quest_id, raw[n], defines)
            if not value:
                raise ValueError(f"Expected a battle prompt for {quest_id} scene {n}")
            if scene.get("promptEvidence") != value or scene.get("startsQuestBattle") is not None:
                scene["promptEvidence"] = value
                scene["startsQuestBattle"] = None
                changed = True
        active = next((s["startsQuestBattle"] for s in entry["scenes"] if s.get("startsQuestBattle")), None)
        if entry.get("startsQuestBattle") != active:
            entry["startsQuestBattle"] = active
            changed = True
    for row in doc["unusedScenes"]:
        n = row["scene"]
        if (int(quest_id), n) in UNVERIFIED_BATTLE_ENTRIES:
            value = prompt_binding(quest_id, raw[n], defines)
            if not value:
                raise ValueError(f"Expected an unused battle prompt for {quest_id} scene {n}")
            if row.get("promptEvidence") != value:
                row["promptEvidence"] = value
                changed = True
    return changed


def method_counts(sc):
    c = collections.Counter(s.get("method") for s in sc.get("steps", []))
    return c


def role_of(x):
    if x["empty"]:
        return "empty-handler"
    if x["offer"]:
        return "offer"
    if x["accepted"] and not x["reward"]:
        return "accepted"
    if x.get("_declineReply"):
        return "declined"
    if x["reward"]:
        return "reward"
    if x["completed"]:
        return "completed"
    if x["battle"]:
        return "quest-battle-prompt"
    if x["trade"]:
        return "item-hand-over"
    if x["cutscene"]:
        return "cutscene"
    if x["fade"] and not x["talk"]:
        return "fade-transition"
    if x["talk"] and all(t.startswith(("SYSTEM", "POP_MESSAGE")) for t in x["speakers"]) and x["speakers"]:
        return "system-message"
    if x["talk"]:
        return "talk"
    return "other"


def play_plan(scenes_doc):
    """Conditions are on the RETURN values the client sends after each scene (710 family). Index 0 is the first Lua return value."""
    plan = []
    head = scenes_doc[0]["scene"] if scenes_doc else None
    prev = None
    for i, sd in enumerate(scenes_doc):
        if i == 0:
            plan.append({"scene": sd["scene"], "playAfter": None, "when": None})
        else:
            if scenes_doc[0]["role"] == "offer" and sd["role"] == "declined":
                after, when = head, {"returnIndex": 0, "op": "!=", "value": 1, "meaning": "offer declined"}
            elif prev["role"] in ("offer",) and sd["role"] in ("accepted", "fade-transition"):
                after, when = prev["scene"], {"returnIndex": 0, "op": "==", "value": 1, "meaning": "offer accepted"}
            elif prev["role"] == "item-hand-over":
                after, when = prev["scene"], {"returnIndex": 0, "op": "==", "value": 1, "meaning": "hand-over confirmed (ret#NpcTrade == 1 in the Lua)"}
            else:
                after, when = prev["scene"], {"returnIndex": None, "op": "any", "value": None, "meaning": "after the previous scene returns"}
            plan.append({"scene": sd["scene"], "playAfter": after, "when": when})
        if not (scenes_doc[0]["role"] == "offer" and sd["role"] == "declined"):
            prev = sd
    return plan


# Reference-tier overrides where the client structure alone leaves the opening quest ambiguous. Each entry is labelled and must be confirmed in the client.
OVERRIDES = {
    66130: {"why": "opening quest: the listener table has only seq-255 rows, so the order rule cannot separate the receiver from the four EObj rows",
            "source": "SapphireServer 3.3 ManWil001: onTalk Actor1 -> Scene00004, Scene00004Return -> Scene00005 (reference tier, emulator)",
            "set": [{"actorDefine": "ACTOR1", "sequence": 255, "scenes": [4, 5]}],
            "dropEobjOrderDp": True},
}
PLAYABLE_PATH = Path(os.environ["E27SN_REPO"]) / "data/original-client/quests/playable.json"


def reconcile(rec, res, playable_plan):
    """Carry the previous build's trusted step->scene mapping forward (structure / speaker-join on stepListComplete records).
    Returns a list of disagreement records. For the currently playable quests the previous scene list wins exactly."""
    dis = []
    plan_steps = {st["seq"]: [x["scene"] for x in st["scenes"]] for st in (playable_plan or {}).get("steps", [])}
    for st in rec["steps"]:
        sc = st.get("scenes")
        if not isinstance(sc, dict) or not sc.get("mapped") or st.get("seq") is None:
            continue
        bl = sc.get("basis") if isinstance(sc.get("basis"), list) else [sc.get("basis")]
        trusted = rec["completeness"].get("stepListComplete") and any(isinstance(b, str) and (b.startswith("structure") or b.startswith("speaker-join")) for b in bl)
        if not trusted:
            continue
        seq = st["seq"]
        mapped = list(sc["mapped"])
        pinned = plan_steps.get(seq)
        cands = [m for m in res["mappings"] if m["slot"]["seq"] == seq and m["slot"]["kind"] in ("offer", "npc", "eobj", "duty")]
        mine = {x for m in cands for x in m["scenes"]}
        if (pinned is not None and not set(pinned) <= mine and len(cands) <= 1) or (pinned is None and not (mine & set(mapped))):
            dis.append({"seq": seq, "previous": mapped, "mine": sorted(mine), "previousBasis": bl, "action": "previous-build carried forward" if len(cands) == 1 else "previous-build added" if not cands else "recorded only (several candidates)"})
            conf = "structure" if any(isinstance(b, str) and b.startswith("structure") for b in bl) else "join"
            others = {x for m in res["mappings"] if m["slot"]["seq"] != seq for x in m["scenes"]}
            if set(mapped) & others:
                dis[-1]["action"] = "recorded only (previous scenes already used by another interaction)"
            elif len(cands) == 1:
                cands[0].update(scenes=mapped, head=mapped[0], confidence=conf, basis=["previous-build"])
            elif not cands:
                tgt = next((a for a in st.get("actors", []) if a.get("role") in ("issuer", "target")), None)
                if tgt:
                    res["mappings"].append({"slot": {"slot": "previous", "seq": seq, "actor": tgt["id"], "kind": "npc" if seq else "offer", "row": -1,
                                                     "stepType": st["type"]}, "scenes": mapped, "head": mapped[0], "confidence": conf,
                                            "basis": ["previous-build"], "cost": 0.0})
    return dis


def apply_overrides(q, rec, res):
    ov = OVERRIDES.get(int(q))
    if not ov:
        return None
    defs = rec["defines"]
    if ov.get("dropEobjOrderDp"):
        res["mappings"] = [m for m in res["mappings"] if not (m["slot"]["kind"] == "eobj" and m["confidence"] == "order-dp")]
    for o in ov["set"]:
        aid = defs[o["actorDefine"]]
        res["mappings"] = [m for m in res["mappings"] if not (m["slot"]["actor"] == aid and m["slot"]["seq"] == o["sequence"])]
        res["mappings"] = [m for m in res["mappings"] if not set(m["scenes"]) & set(o["scenes"])]
        res["mappings"].append({"slot": {"slot": "override", "seq": o["sequence"], "actor": aid, "kind": "npc", "row": -1, "stepType": "report",
                                         "isReceiver": o["sequence"] == 255},
                                "scenes": o["scenes"], "head": o["scenes"][0], "confidence": "reference",
                                "basis": ["override:reference-sapphire"], "cost": 0.0})
    return {"why": ov["why"], "source": ov["source"]}


def event_item_vars(scene, defines):
    """GetEventItems hook (client-lua-static): per sequence which event item is shown and which quest variable byte holds its count.
    Returned so the server can set the variable in the 718 entry when it grants / takes the item."""
    h = (scene.get("hooks") or {}).get("GetEventItems")
    out = []
    if not h:
        return out
    for st in h["steps"]:
        a = st.get("args") or []
        if st.get("kind") != "return" or not a:
            continue
        cond = st.get("condition") or ""
        seqs = []
        for part in cond.split(" and "):
            part = part.strip()
            if part.startswith("not"):
                continue
            m = re.search(r"== SEQ_(\d+|FINISH)", part)
            if m:
                seqs.append(255 if m.group(1) == "FINISH" else int(m.group(1)))
        items = []
        for i in range(0, len(a) - 2, 3):
            d, e = a[i], a[i + 1]
            ex = e.get("expr", "") if isinstance(e, dict) else ""
            m = re.search(r"GetQuest(UI8[A-F][LH])", ex)
            if isinstance(d, dict) and "define" in d:
                items.append({"define": d["define"], "eventItemId": defines.get(d["define"]), "var": m.group(1) if m else None})
        if seqs and items:
            out.append({"sequence": seqs[-1], "items": items, "label": "client-lua-static"})
    return out


def build_one(q, rec, scene, by, playable_plan=None):
    res = M.map_quest(rec, scene)
    disagreements = reconcile(rec, res, playable_plan)
    override = apply_overrides(q, rec, res)
    defines = rec["defines"]
    inv = {v: k for k, v in defines.items() if re.match(r"(ACTOR|EOBJECT|LOC_ACTOR)\d+$", k)}
    infos = {sc["scene"]: M.scene_info(sc, defines) for sc in scene["scenes"]}
    scs = {sc["scene"]: sc for sc in scene["scenes"]}
    step_by_seq = {s["seq"]: s for s in rec["steps"] if s.get("seq") is not None}
    seqs = [s["seq"] for s in rec["steps"] if s.get("seq") is not None]
    names = {}
    for key in ("issuer", "receiver"):
        o = rec.get(key) or {}
        if o.get("id"):
            names[o["id"]] = o.get("name")
    for s in rec["steps"]:
        for a in s.get("actors", []):
            if a.get("id") and a.get("name"):
                names.setdefault(a["id"], a["name"])
    qb_ids = [b["questBattleId"] for b in rec.get("questBattles", [])]
    trade_by_actor = {}
    for s in rec["steps"]:
        for t in s.get("luaTradeItems") or []:
            trade_by_actor.setdefault((s["seq"], t.get("actorDefine")), []).extend(t.get("items", []))
    zone_terr = {}
    for s in rec["steps"]:
        for a in s.get("actors", []):
            if a.get("territoryId"):
                zone_terr.setdefault(s["seq"], set()).add(a["territoryId"])

    def scene_doc(n):
        x = infos[n]
        mc = method_counts(scs[n])
        fade_out_only = mc["FadeOut"] > mc["FadeIn"] + mc.get("WhiteFadeIn", 0)
        d = {"scene": n, "role": role_of(x), "returns": returns_of(scs[n]),
             "isCutscene": bool(x["cutscene"]), "cutscenes": x["cutIds"],
             "fadeOutWithoutFadeIn": bool(fade_out_only), "hasFade": bool(x["fade"]),
             "handsOverItems": bool(x["trade"]), "startsQuestBattle": None,
             "speakers": x["speakers"], "talkLines": x["talk"], "offer": x["offer"], "accepted": x["accepted"],
             "reward": x["reward"], "completed": x["completed"], "empty": x["empty"]}
        if x["battle"]:
            prompt = prompt_binding(q, scs[n], defines)
            if prompt.get("entryTriggerStatus") == "unverified":
                d["promptEvidence"] = prompt
            else:
                d["startsQuestBattle"] = prompt
        if x["cutscene"] or x["fade"]:
            d["suggestedSceneFlags"] = {"value": FLAG_CUTSCENE if x["cutscene"] else 0, "label": "REFERENCE (Kawari SceneFlags); not measured on TC"}
        return d

    mappings = []
    for m in res["mappings"]:
        s = m["slot"]
        seq = s["seq"]
        st = step_by_seq.get(seq)
        actor_define = inv.get(s["actor"])
        if len(m["scenes"]) > 1 and infos[m["scenes"][0]]["offer"]:
            last = m["scenes"][-1]
            if infos[last]["decline"] and not infos[last]["accepted"] and not infos[last]["offer"]:
                infos[last]["_declineReply"] = True
        scenes_doc = [scene_doc(n) for n in m["scenes"]]
        trade_items = []
        if any(sd["handsOverItems"] for sd in scenes_doc):
            trade_items = trade_by_actor.get((seq, actor_define)) or [
                i for (sq, ad), v in trade_by_actor.items() if sq == seq for i in v] or [
                {"define": i.get("define"), "eventItemId": i.get("eventItemId"), "name": i.get("name"), "basis": "INFERRED: the step's event items (no GetNpcTradeItems list)"}
                for i in (st or {}).get("luaEventItems") or []]
        completes = bool(st) and s["kind"] in ("offer", "npc", "eobj") and (
            (s["kind"] == "offer") or (st["type"] in ("talk", "deliver-item", "report", "accept-and-complete", "interact-eobj", "investigate")
                                       and (s["actor"] in [a.get("id") for a in st.get("actors", []) if a.get("role") in ("target", "issuer")])))
        nxt = None
        if st and seq in seqs:
            i = seqs.index(seq)
            nxt = seqs[i + 1] if i + 1 < len(seqs) else None
        mappings.append({
            "sequence": seq,
            "actor": {"id": s["actor"], "define": actor_define, "name": names.get(s["actor"]), "listenerKind": s["kind"],
                      "listenerRow": s["row"] if s["row"] >= 0 else None, "condition": s.get("cond")},
            "trigger": {"offer": "talk-issuer", "npc": "talk", "eobj": "interact-eobj", "area": "area-enter", "duty": "duty-entry",
                        "kill": "kill", "other": "other"}[s["kind"]],
            "stepType": st["type"] if st else None,
            "headScene": m["head"], "scenes": scenes_doc,
            "confidence": m["confidence"], "basis": m["basis"], "alignCost": m["cost"],
            "completesStep": completes, "nextSequenceOnComplete": nxt if completes else None,
            "playPlan": play_plan(scenes_doc),
            "hasCutscene": any(sd["isCutscene"] for sd in scenes_doc),
            "needsFadeOrZoneMove": any(sd["fadeOutWithoutFadeIn"] for sd in scenes_doc),
            "handsOverItems": bool(trade_items) or any(sd["handsOverItems"] for sd in scenes_doc),
            "tradeItems": [{"define": i.get("define"), "eventItemId": i.get("eventItemId"), "name": i.get("name")} for i in trade_items],
            "startsQuestBattle": next((sd["startsQuestBattle"] for sd in scenes_doc if sd["startsQuestBattle"]), None),
            "label": "client-sheet (slot) + client-lua-static (scene) + INFERRED (alignment)",
        })
    # kill / ambient slots without scenes (kept so the server knows they exist)
    used = {m["slot"]["slot"] for m in res["mappings"]}
    nos = []
    for s in res["slots"]:
        if s["slot"] not in used:
            nos.append({"sequence": s["seq"], "actor": {"id": s["actor"], "define": inv.get(s["actor"]), "name": names.get(s["actor"]), "listenerKind": s["kind"]},
                        "stepType": s.get("stepType"), "reason": "no scene aligned (kill/area listener, or ambient actor, or the numbering is ambiguous)"})
    unused = [{"scene": n, "role": role_of(infos[n])} for n in sorted(infos)
              if n not in {sd for m in res["mappings"] for sd in m["scenes"]}]
    apply_prompt_evidence({"interactions": mappings, "unusedScenes": unused}, q, scene, defines)
    # step-level readiness: every step that needs an NPC interaction has a mapping at >= order-exact
    need = [s for s in rec["steps"] if s.get("seq") is not None and s["type"] in ("accept", "talk", "report", "deliver-item", "accept-and-complete", "interact-eobj", "investigate", "quest-battle", "instance-entry", "guild-join-dialogue")]
    miss = []
    weak = []
    for st in need:
        ms = [m for m in mappings if m["sequence"] == st["seq"] and m["completesStep"]]
        if st["type"] in ("quest-battle", "instance-entry"):
            ms = [m for m in mappings if m["startsQuestBattle"] or m["trigger"] == "duty-entry"]
        if not ms:
            miss.append(st["seq"])
        elif max(CONF_RANK[m["confidence"]] for m in ms) < 2:
            weak.append(st["seq"])
    ref = SR.parse_quest(by[int(q)]) if int(q) in by else None
    doc = {
        "schema": "original-client-quest-scenes/1",
        "questId": int(q), "nativeId": rec["nativeId"], "name": rec["name"], "level": rec["level"],
        "method": "work/lane-scenes/scene_mapper.py (slot/unit monotone alignment); see PATCH.md",
        "evidence": {"slots": "client-sheet", "scenes": "client-lua-static", "alignment": "INFERRED",
                     "validationKeys": "SapphireServer 3.3 (reference tier) and previous build map; neither is TC 7.3 truth"},
        "sequences": sorted({m["sequence"] for m in mappings}, key=lambda v: (v == 255, v)),
        "interactions": sorted(mappings, key=lambda m: (m["sequence"] == 255, m["sequence"], m["actor"]["listenerRow"] if m["actor"]["listenerRow"] is not None else -1)),
        "noScene": nos,
        "unusedScenes": unused,
        "readiness": {"stepsWithoutMapping": miss, "stepsWithOrderDpOnly": weak,
                      "mappedForPlay": not miss and not weak,
                      "mappedButUnconfirmed": not miss and bool(weak)},
        "alignCost": res["alignCost"],
        "previousBuildDisagreements": disagreements,
        "override": override,
        "sapphireReferenceChain": (ref[1] if ref else None),
        "questBattleIds": qb_ids,
        "eventItemVars": event_item_vars(scene, defines),
    }
    return doc


PLAN = {}


def main():
    global PLAN
    PLAN = {x["questId"]: x for x in json.load(open(PLAYABLE_PATH, encoding="utf8"))["quests"]}
    recs = M.load_records()
    by = SR.load_methods()
    idx = []
    conf = collections.Counter()
    for q, rec in sorted(recs.items(), key=lambda kv: int(kv[0])):
        scene = M.load_scene(q)
        if not scene:
            idx.append({"questId": int(q), "error": "no decoded scene"})
            continue
        doc = build_one(q, rec, scene, by, PLAN.get(int(q)))
        for m in doc["interactions"]:
            conf[m["confidence"]] += 1
        json.dump(doc, open(OUT / f"{q}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
        idx.append({"questId": int(q), "name": rec["name"], "interactions": len(doc["interactions"]),
                    "mappedForPlay": doc["readiness"]["mappedForPlay"], "mappedButUnconfirmed": doc["readiness"]["mappedButUnconfirmed"],
                    "stepsWithoutMapping": doc["readiness"]["stepsWithoutMapping"], "weakSteps": doc["readiness"]["stepsWithOrderDpOnly"],
                    "hasCutscene": any(m["hasCutscene"] for m in doc["interactions"]),
                    "handsOverItems": any(m["handsOverItems"] for m in doc["interactions"]),
                    "startsQuestBattle": any(m["startsQuestBattle"] for m in doc["interactions"]) or bool(doc["questBattleIds"]),
                    "previousBuildDispatch": rec["completeness"].get("sceneDispatch"),
                    "previousStepListComplete": rec["completeness"].get("stepListComplete")})
    # validation
    tot, pq, pc, pco = M.evaluate(recs, by=by)
    val = {"keyB_sapphire_3_3_reference": {
        "referenceKeys": tot["ref"], "correct": tot["ok"], "recall": round(tot["ok"] / tot["ref"], 3),
        "predictedComparable": tot["pred"], "predictedCorrect": tot["okp"], "precision": round(tot["okp"] / tot["pred"], 3),
        "byConfidence": {k: {"correct": pco[k], "total": pc[k], "precision": round(pco[k] / pc[k], 3)} for k in pc},
        "quests": len(pq), "note": "heads only (first scene of a run); reference scripts are an emulator's 3.3 hand-written dispatch, incomplete in places"}}
    # split-half (rules were tuned on odd ids only for the two P_EMPTY penalties; even = held-out)
    for name, f in (("odd_ids", lambda r: int(r["questId"]) % 2 == 1), ("even_ids", lambda r: int(r["questId"]) % 2 == 0)):
        t, _, _, _ = M.evaluate(recs, filt=f, by=by)
        val["keyB_sapphire_3_3_reference"][name] = {"recall": round(t["ok"] / t["ref"], 3), "precision": round(t["okp"] / t["pred"], 3), "ref": t["ref"]}
    val["keyA_previous_build_112_complete"] = M.eval_previous_build(recs)
    val["interactionConfidenceCounts"] = dict(conf)
    # before / after dispatch counts
    n = len([i for i in idx if "name" in i])
    val["quests"] = n
    val["mappedForPlay"] = sum(1 for i in idx if i.get("mappedForPlay"))
    val["mappedButUnconfirmed"] = sum(1 for i in idx if i.get("mappedButUnconfirmed"))
    val["stillUnmapped"] = n - val["mappedForPlay"] - val["mappedButUnconfirmed"]
    val["previousBuild"] = {"stepListComplete": sum(1 for i in idx if i.get("previousStepListComplete")),
                            "sceneDispatch": dict(collections.Counter(str(i.get("previousBuildDispatch")) for i in idx))}
    json.dump({"schema": "original-client-quest-scenes-index/1", "quests": idx, "validation": val}, open(OUT / "index.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    json.dump(val, open(RES / "validation.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(json.dumps(val, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
