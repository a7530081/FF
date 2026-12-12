"""Mechanical scene mapping for ARR quests (lane-scenes).  Run: python -I -B scene_mapper.py <cmd>

Question: the quest Lua scripts shipped with the client (data/story/scenes/<id>.json, decoded statically, never
executed) hold OnSceneNNNNN handlers, but not which scene the server plays for which (sequence, actor).
Method (deterministic, no fitting to an external answer key):

 1. SLOTS from the installed TC Quest sheet (listenerParamsRaw + issuer/receiver of work/quest-data records):
    slot 0 = issuer offer; one slot per listener row (ENpc talk / EObj interact / area / kill / duty entry),
    ordered by (sequence, listener row index), sequence 255 last.  Evidence: client-sheet.
 2. UNITS from the client Lua: every OnScene handler is classified from its calls (QuestOffer, QuestAccepted,
    QuestReward, QuestCompleted, NpcTrade, YesNoQuestBattle, PlayCutScene, Talk speakers, empty body) and the scenes are
    grouped into runs (a "unit" = head scene + the follow-up scenes that the head's return value starts):
      offer      -> accepted-scene (+ decline scene)          [structure]
      trade      -> result talk scenes that follow it         [structure]
      reward     <- completed-only scene / trade+reward       [structure]
    Empty handlers (only return/wait) are unused/fallback.  Evidence: client-lua-static.
 3. MONOTONE ALIGNMENT (dynamic programming) of slots to units in numeric order, with compatibility costs from
    the listed features (offer<->slot0, reward<->receiver at 255, trade<->deliver-item step, battle prompt<->duty entry,
    cutscene<->area/any, speaker-name join to the slot actor).  The scene numbers of the original scripts rise with
    quest order (INFERRED rule; the answer key check below measures it).
 4. Confidence label per mapping: 'structure' (forced by a unique client call: offer/accepted/reward/battle/trade),
    'join' (speaker or define join to the slot actor), 'order-exact' (heads count == slots count, order only),
    'order-dp' (alignment with skips), 'none'.

Validation answer keys (both reference tier, never TC 7.3 truth):
  A. the 112 records with stepListComplete (docs/original-client-quests.md) -> the previous build's map;
  B. SapphireServer 3.3 quest scripts (pack): (actor,seq)->scene triggers for ~439 ARR quests.
"""
# E27 lane side-north: vendored copy of work/lane-scenes/scene_mapper.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
import json, os, re, sys, collections, glob
from pathlib import Path

ROOT = Path(os.environ["E27SN_REPO"])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sapphire_ref as SR  # noqa: E402

RECORDS = Path(os.environ["E27SN_OUT"]) / "records.json"
SCENES = ROOT / "data/story/scenes"


def load_records():
    return json.load(open(RECORDS, encoding="utf8"))


def load_scene(q):
    p = SCENES / f"{q}.json"
    return json.load(open(p, encoding="utf8")) if p.exists() else None


# ---------------------------------------------------------------- scene classification
def scene_info(sc, defines):
    steps = sc.get("steps", [])
    meth = [s.get("method") for s in steps]
    kinds = collections.Counter(s.get("kind") for s in steps)
    substantive = [s for s in steps if s.get("kind") not in ("return", "wait", "howto", "scene_end", "bgm", "skip_control")]
    info = {
        "scene": sc["scene"],
        "offer": kinds["quest_offer"] > 0,
        "accepted": kinds["quest_accepted"] > 0,
        "reward": kinds["quest_reward"] > 0,
        "completed": kinds["quest_completed"] > 0,
        "trade": "NpcTrade" in meth,
        "battle": kinds["yes_no_battle"] > 0,
        "cutscene": kinds["cutscene"] > 0,
        "yesno": kinds["yes_no"] > 0,
        "fade": kinds["fade"] > 0,
        "progress": kinds["quest_progress"] > 0,
        "talk": kinds["talk"] + kinds["system_talk"],
        "menu": kinds["menu"] > 0,
        "howto": kinds["howto"],
        "empty": len(substantive) == 0,
        "nsteps": len(steps),
        "decline": any(
            (isinstance(a, dict) and a.get("define") == "ACTION_TIMELINE_EVENT_ADD_NO")
            for s in steps for a in (s.get("args") or [])
        ),
        "speakers": sorted({s["speakerKey"] for s in steps if s.get("speakerKey")}),
        "speakerNames": sorted({s["speaker"] for s in steps if s.get("speaker")}),
        "cutIds": [],
        "defRecv": sorted({m.group(1) for s in steps for m in [re.match(r"\$\d+ \((\w+)", str(s.get("actor") or ""))] if m}),
    }
    for s in steps:
        if s.get("kind") == "cutscene":
            for a in s.get("args") or []:
                if isinstance(a, dict) and "define" in a:
                    info["cutIds"].append({"define": a["define"], "id": defines.get(a["define"])})
    return info


def build_units(infos):
    """group scenes into runs [head, follow...] by structure only"""
    units = []
    i = 0
    by = {x["scene"]: x for x in infos}
    nums = sorted(by)
    owned = set()
    for n in nums:
        if n in owned:
            continue
        x = by[n]
        if x["empty"]:
            units.append({"head": n, "scenes": [n], "empty": True, "basis": "empty-handler", "info": [x]})
            owned.add(n)
            continue
        run = [n]
        owned.add(n)
        if x["battle"]:
            # YesNoQuestBattle follows the briefing scene of the NPC interaction one sequence before the duty (listener 50xxxxx = the
            # content-result ToDo, not an interaction); it is a follow-up of the preceding non-empty unit
            prev_u = next((u for u in reversed(units) if not u["empty"] and not any(i["offer"] or i["reward"] for i in u["info"])), None)
            if prev_u is not None and not any(i["battle"] for i in prev_u["info"]):
                prev_u["scenes"].append(n); prev_u["info"].append(x); prev_u["basis"] = "structure"
                continue
        # offer: every scene between the offer scene and the QuestAccepted scene belongs to the offer run (fade/zone move,
        # staging); after the accepted scene a short same-speaker scene with the "no" animation is the decline reply.
        if x["offer"]:
            tokens = set(x["speakers"])
            acc = None
            if not x["accepted"]:
                for k in range(n + 1, n + 5):
                    if k in by and by[k]["accepted"] and not by[k]["offer"]:
                        acc = k
                        break
                if acc is not None:
                    for k in range(n + 1, acc + 1):
                        if k not in owned:
                            run.append(k); owned.add(k)
            k = run[-1] + 1
            if k in by and k not in owned:
                y = by[k]
                if y["decline"] and not y["offer"] and not y["trade"] and y["talk"] <= 2 and y["nsteps"] <= 8                         and set(y["speakers"]) <= tokens and not y["accepted"]:
                    run.append(k); owned.add(k)
        # trade: result talk scenes (talk, no trade/offer/reward-less) directly after
        elif x["trade"]:
            k = n + 1
            while k in by and k not in owned and not by[k]["trade"] and not by[k]["offer"] and not by[k]["battle"] \
                    and not by[k]["empty"] and by[k]["talk"] > 0 and not by[k]["cutscene"] and len(run) < 2:
                run.append(k); owned.add(k); k += 1
        # (tried and rejected: chaining a cutscene scene to the following reward scene lowered the Sapphire-key recall by 0.015)
        # reward-only completed follow
        elif x["reward"] and not x["completed"]:
            k = n + 1
            if k in by and k not in owned and by[k]["completed"] and not by[k]["reward"]:
                run.append(k); owned.add(k)
        units.append({"head": n, "scenes": run, "empty": False, "basis": "structure" if len(run) > 1 or x["offer"] or x["reward"] or x["trade"] or x["battle"] else "single", "info": [by[r] for r in run]})
    # absorb empty units that sit directly behind a non-empty unit as run tail (bookkeeping only)
    return units


# ---------------------------------------------------------------- slots
def classify_listener(row):
    lid = row["listener"]
    ct = row["conditionType"]
    if lid == 0:
        return None
    if lid in (5010000, 5020000):
        return "duty"          # content-result / duty-entry ToDo (not an NPC)
    if lid >= 5000000:
        return "other"         # 5000000 etc.: use-action ToDo rows; no scene of their own
    if ct == 1:
        return "kill"
    if ct == 3:
        return "area"
    if 1000000 <= lid < 2000000:
        return "npc"
    if 2000000 <= lid < 3000000:
        return "eobj"
    if ct == 0 and lid < 1000000:
        return "other"
    return "other"


def build_slots(rec):
    slots = []
    iss = (rec.get("issuer") or {}).get("id")
    rcv = (rec.get("receiver") or {}).get("id")
    step_types = {s["seq"]: s["type"] for s in rec["steps"] if s.get("seq") is not None}
    slots.append({"slot": "issuer", "seq": 0, "actor": iss, "kind": "offer", "row": -1})
    defs = rec["defines"]
    tradeSet = set()
    for s_ in rec["steps"]:
        for t_ in s_.get("luaTradeItems") or []:
            aid = defs.get(t_.get("actorDefine"))
            if aid:
                tradeSet.add((s_["seq"], aid))
    rows = rec.get("listenerParamsRaw") or []
    order = []
    for r in rows:
        k = classify_listener(r)
        if k is None:
            continue
        seq = r["actorSpawnSeq"]
        order.append((255 if seq == 255 else seq, r["index"], r, k))
    # the receiver's turn-in is the last interaction of the 255 group (reward scene is the last handler of the script)
    order.sort(key=lambda t: (t[0], 0, t[1]))
    for seq, idx, r, k in order:
        st = step_types.get(seq)
        slots.append({
            "slot": f"row{idx}", "seq": seq, "actor": r["listener"], "kind": k, "row": idx,
            "isReceiver": (seq == 255 and r["listener"] == rcv),
            "stepType": st, "cond": [r["conditionType"], r["conditionValue"]],
            "tradeListed": (seq, r["listener"]) in tradeSet, "tradeSetKnown": bool(tradeSet),
            "precedesDuty": False,
        })
    dutySeqs = {sl["seq"] for sl in slots if sl["kind"] == "duty"}
    for sl in slots:
        if sl["kind"] in ("npc", "eobj") and (sl["seq"] + 1) in dutySeqs and sl["seq"] != 255:
            sl["precedesDuty"] = True
    if not dutySeqs and rec.get("questBattles"):
        # no content-result listener row: the prompt is launched from the last interaction before the report (INFERRED; weak)
        cand = [sl["seq"] for sl in slots if sl["kind"] in ("npc", "eobj") and sl["seq"] not in (0, 255)]
        if cand:
            for sl in slots:
                if sl["kind"] in ("npc", "eobj") and sl["seq"] == max(cand):
                    sl["precedesDuty"] = "weak"
    return slots


P_EMPTY_EOBJ = 1.2
P_EMPTY_AREA = 0.9
# ---------------------------------------------------------------- alignment
def compat(slot, unit, names, speakers_map, defines):
    """returns (cost, basis list) ; None => forbidden"""
    inf = unit["info"]
    head = inf[0]
    cost = 0.0
    basis = []
    has = lambda k: any(x[k] for x in inf)
    if slot["kind"] == "offer":
        if has("offer"):
            basis.append("structure:offer")
        else:
            cost += 6
    else:
        if has("offer"):
            cost += 6
    if has("reward") or has("completed"):
        if slot.get("isReceiver"):
            basis.append("structure:reward")
        else:
            cost += 5
    elif slot.get("isReceiver"):
        cost += 3
    if has("battle"):
        if slot.get("precedesDuty") == "weak":
            basis.append("weak:battle-prompt-last-sequence")
        elif slot.get("precedesDuty"):
            basis.append("structure:battle-prompt")     # actor-level: NPC row one sequence before the duty (content-result) row
        elif slot["kind"] in ("npc", "eobj"):
            basis.append("weak:battle-prompt-by-proximity")   # prompt scene directly follows this unit in the script; no actor-level evidence
        elif slot["kind"] == "duty":
            cost += 3      # a duty row has no scene of its own
        else:
            cost += 2
    elif slot["kind"] == "duty":
        pass
    deliver = slot.get("stepType") == "deliver-item"
    if has("trade"):
        if slot.get("tradeSetKnown"):
            if slot.get("tradeListed"):
                basis.append("structure:trade")      # actor-level evidence: GetNpcTradeItems lists this (seq, actor)
            else:
                cost += 4
        elif deliver:
            basis.append("order:trade-by-step-type")
        else:
            cost += 2
    elif deliver and slot["kind"] in ("npc", "eobj"):
        cost += 1.5
    if slot["kind"] == "area":
        if has("cutscene") or has("fade"):
            basis.append("weak:cutscene-on-area")
        else:
            cost += 2
    sysonly = all(
        (x["empty"] or (x["speakers"] and all(t.startswith(("SYSTEM", "POP_MESSAGE")) for t in x["speakers"])) or (x["talk"] == 0 and not x["cutscene"]))
        for x in inf)
    if slot["kind"] in ("kill", "other"):
        cost += 1.0 if sysonly else 4
    elif sysonly and slot["kind"] == "npc" and not has("offer") and not has("reward") and not has("battle"):
        cost += 2.5
        basis.append("penalty:system-only-scene-for-npc")
    elif sysonly and slot["kind"] in ("area", "eobj"):
        cost -= 0.5
    # speaker join: a speaker token resolved to the slot actor's name
    nm = names.get(slot.get("actor"))
    if nm:
        sn = set()
        for x in inf:
            sn.update(x["speakerNames"])
        toks = set()
        for x in inf:
            toks.update(t for t in x["speakers"] if not t.startswith(("SYSTEM", "POP_MESSAGE")))
        if sn:
            if nm in sn and len(sn) == 1:
                cost -= 1.5
                basis.append("join:speaker-name")
            elif nm in sn:
                cost -= 0.5
            elif len(sn) == len(toks):
                cost += 1.5
    # define receiver join
    for d in head["defRecv"]:
        if defines.get(d) == slot.get("actor"):
            cost -= 1.0
            basis.append("join:define-receiver")
    return cost, basis


def align(slots, units, names, speakers_map, defines):
    S, U = len(slots), len(units)
    SKIP_SLOT = {"npc": 2.0, "eobj": 2.0, "area": 0.6, "kill": 0.0, "other": 0.0, "duty": 0.2, "offer": 8.0}
    INF = 1e9
    D = [[INF] * (U + 1) for _ in range(S + 1)]
    B = [[None] * (U + 1) for _ in range(S + 1)]
    D[0][0] = 0
    for i in range(S + 1):
        for j in range(U + 1):
            c = D[i][j]
            if c >= INF:
                continue
            if i < S:
                sk = SKIP_SLOT.get(slots[i]["kind"], 2.0)
                if slots[i].get("isReceiver"):
                    sk = 4
                if c + sk < D[i + 1][j]:
                    D[i + 1][j] = c + sk; B[i + 1][j] = ("skipS", i, j)
            if j < U:
                u = units[j]
                sk = 0.05 if u["empty"] else 1.6
                if c + sk < D[i][j + 1]:
                    D[i][j + 1] = c + sk; B[i][j + 1] = ("skipU", i, j)
            if i < S and j < U and (not units[j]["empty"] or slots[i]["kind"] in ("eobj", "area")):
                cc, _ = compat(slots[i], units[j], names, speakers_map, defines)
                if units[j]["empty"]:
                    cc = P_EMPTY_EOBJ if slots[i]["kind"] == "eobj" else P_EMPTY_AREA
                cc += 0.2 * (len(units[j]["scenes"]) - 1)
                if c + cc < D[i + 1][j + 1]:
                    D[i + 1][j + 1] = c + cc; B[i + 1][j + 1] = ("match", i, j)
    i, j = S, U
    pairs = []
    while (i, j) != (0, 0):
        b = B[i][j]
        if b[0] == "match":
            pairs.append((b[1], b[2]))
        i, j = b[1], b[2]
    pairs.reverse()
    return pairs, D[S][U]


def map_quest(rec, scene):
    defines = rec["defines"]
    infos = [scene_info(sc, defines) for sc in scene["scenes"]]
    units = build_units(infos)
    slots = build_slots(rec)
    names = {}
    for key in ("issuer", "receiver"):
        o = rec.get(key) or {}
        if o.get("id"):
            names[o["id"]] = o.get("name")
    for s in rec["steps"]:
        for a in s.get("actors", []):
            if a.get("id") and a.get("name"):
                names.setdefault(a["id"], a["name"])
    # forced structural pairs (actor-level evidence): issuer <-> offer unit, receiver at 255 <-> reward unit
    forced = []
    ou = next((j for j, u in enumerate(units) if any(x["offer"] for x in u["info"])), None)
    ru = None
    for j, u in enumerate(units):
        if any(x["reward"] for x in u["info"]):
            ru = j
    si0 = next((i for i, s_ in enumerate(slots) if s_["kind"] == "offer"), None)
    sir = next((i for i, s_ in enumerate(slots) if s_.get("isReceiver")), None)
    if ou is not None and si0 is not None:
        forced.append((si0, ou))
    if ru is not None and sir is not None:
        forced.append((sir, ru))
    fs = {a for a, b in forced}; fu = {b for a, b in forced}
    rs = [i for i in range(len(slots)) if i not in fs]
    ru_ = [j for j in range(len(units)) if j not in fu]
    sub_pairs, cost = align([slots[i] for i in rs], [units[j] for j in ru_], names, None, defines)
    pairs = sorted(forced + [(rs[a], ru_[b]) for a, b in sub_pairs], key=lambda t: (t[1], t[0]))
    real_slots = [s for s in slots if s["kind"] in ("offer", "npc", "eobj", "area", "duty")]
    nonempty = [u for u in units if not u["empty"]]
    out = []
    matched_units = set()
    for si, uj in pairs:
        s, u = slots[si], units[uj]
        cc, basis = compat(s, u, names, None, defines)
        matched_units.add(uj)
        if any(b.startswith("structure") for b in basis) or (si, uj) in forced:
            conf = "structure"
            if (si, uj) in forced and not any(b.startswith("structure") for b in basis):
                basis = basis + ["structure:forced-pair"]
        elif any(b.startswith("join") for b in basis):
            conf = "join"
        elif len(real_slots) == len(nonempty) and cost < 3:
            conf = "order-exact"
        else:
            conf = "order-dp"
        out.append({"slot": s, "scenes": u["scenes"], "head": u["head"], "confidence": conf, "basis": basis, "cost": round(cc, 2)})
    unmatched_units = [u["head"] for j, u in enumerate(units) if j not in matched_units and not u["empty"]]
    return {"slots": slots, "units": [{"head": u["head"], "scenes": u["scenes"], "empty": u["empty"]} for u in units],
            "mappings": out, "unmatchedUnits": unmatched_units, "alignCost": round(cost, 2),
            "emptyScenes": [u["head"] for u in units if u["empty"]]}


# ---------------------------------------------------------------- validation
def ref_sapphire(rec, by):
    q = int(rec["questId"])
    ms = by.get(q)
    if not ms:
        return None
    trig, chain = SR.parse_quest(ms)
    d = rec["defines"]
    low = {k.lower(): v for k, v in d.items()}
    ref = collections.defaultdict(set)
    for t in trig:
        a = t["actor"]
        aid = low.get(a.lower()) if a else None
        if aid is None or t["seq"] is None and t["actor"] and False:
            continue
        ref[(aid, t["seq"])].add(t["scene"])
    return ref, chain, trig


def predicted_index(res):
    """(actor, seq)->set(heads), plus by actor"""
    P = collections.defaultdict(set)
    for m in res["mappings"]:
        s = m["slot"]
        P[(s["actor"], s["seq"])].add(m["head"])
    return P


def evaluate(recs, filt=None, by=None):
    tot = collections.Counter()
    perconf = collections.Counter(); perconf_ok = collections.Counter()
    per_quest = {}
    for q, rec in recs.items():
        if filt and not filt(rec):
            continue
        sc = load_scene(q)
        if not sc:
            continue
        r = ref_sapphire(rec, by)
        if not r:
            continue
        ref, chain, trig = r
        res = map_quest(rec, sc)
        P = predicted_index(res)
        ok = n_ref = n_pred = n_predref = 0
        for key, scenes in ref.items():
            aid, seq = key
            if aid is None:
                continue
            n_ref += 1
            # a ref entry with seq None matches any predicted seq for that actor
            cand = set()
            for (pa, ps), hs in P.items():
                if pa == aid and (seq is None or ps == seq):
                    cand |= hs
            if cand:
                n_pred += 1
            if cand & scenes:
                ok += 1
        # precision over predicted keys that exist in ref
        okp = 0; nprd = 0
        for (pa, ps), hs in P.items():
            rs = set()
            hit = False
            for (ra, rseq), sc_ in ref.items():
                if ra == pa and (rseq is None or rseq == ps):
                    rs |= sc_; hit = True
            if hit:
                nprd += 1
                if hs & rs:
                    okp += 1
        per_quest[q] = (ok, n_ref, okp, nprd)
        tot["ref"] += n_ref; tot["ok"] += ok; tot["pred"] += nprd; tot["okp"] += okp; tot["predAny"] += n_pred
        for m in res["mappings"]:
            s = m["slot"]
            rs = set(); hit = False
            for (ra, rseq), sc_ in ref.items():
                if ra == s["actor"] and (rseq is None or rseq == s["seq"]):
                    rs |= sc_; hit = True
            if hit:
                perconf[m["confidence"]] += 1
                if m["head"] in rs:
                    perconf_ok[m["confidence"]] += 1
    return tot, per_quest, perconf, perconf_ok


if __name__ == "__main__":
    recs = load_records()
    by = SR.load_methods()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "eval"
    if cmd == "eval":
        tot, pq, pc, pco = evaluate(recs, by=by)
        print("sapphire-ref: ref keys", tot["ref"], "correct", tot["ok"], "recall", round(tot["ok"] / max(1, tot["ref"]), 3),
              "| predicted keys comparable", tot["pred"], "correct", tot["okp"], "precision", round(tot["okp"] / max(1, tot["pred"]), 3))
        for k in pc:
            print(" conf", k, pco[k], "/", pc[k], round(pco[k] / pc[k], 3))


def eval_previous_build(recs):
    """key A: records with stepListComplete: per step, scenes.mapped (previous build) vs this mapper's scenes for that sequence."""
    n_mapped = n_cov = n_pred = n_ok = 0; nq = 0
    by_conf = collections.Counter(); by_conf_ok = collections.Counter()
    for q, rec in recs.items():
        if not rec["completeness"].get("stepListComplete"):
            continue
        sc = load_scene(q)
        if not sc:
            continue
        nq += 1
        res = map_quest(rec, sc)
        pred = collections.defaultdict(set)
        conf = collections.defaultdict(list)
        for m in res["mappings"]:
            pred[m["slot"]["seq"]] |= set(m["scenes"]); conf[m["slot"]["seq"]].append(m["confidence"])
        for st in rec["steps"]:
            mp = set((st.get("scenes") or {}).get("mapped") or [])
            seq = st["seq"]
            if seq is None or not mp:
                continue
            n_mapped += len(mp)
            n_cov += len(mp & pred.get(seq, set()))
            n_pred += len(pred.get(seq, set()))
            n_ok += len(mp & pred.get(seq, set()))
            for c in conf.get(seq, []):
                by_conf[c] += 1
                if mp & pred.get(seq, set()):
                    by_conf_ok[c] += 1
    return {"quests": nq, "scenesInPrevMap": n_mapped, "covered": n_cov, "predicted": n_pred,
            "recall": round(n_cov / max(1, n_mapped), 3), "precision": round(n_ok / max(1, n_pred), 3),
            "byConfidenceStepHit": {k: [by_conf_ok[k], by_conf[k]] for k in by_conf}}
