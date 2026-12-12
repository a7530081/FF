"""Build the doh-BSM data files (inert) from the project's local data. Writes ONLY under --out.

  python -I -B -X utf8 gen_inputs.py --out <gen>            (records, scene maps, plan() definitions; scratch)
  python -I -B -X utf8 build_doh_bsm.py --gen <gen> --out <dir>/e27-doh-BSM

Outputs: <id>.json per quest (the plan() definition + an `e27` block), scenes/<id>.json (scene map, unchanged generator output),
requirements.json (item requirements, recipe trees, material availability), codex-compare.json, register.json.
Evidence labels: MEASURED = a local sheet row / a decoded client Lua line (file named); INFERRED = a rule written next to it;
OPEN = nothing local settles it.
"""
from __future__ import annotations

import argparse
import copy
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doh_bsm_common as C  # noqa: E402
import codex_compare as X  # noqa: E402

LANE = "doh-BSM"
SERVED_RE = re.compile(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}")
EVENT_RE = re.compile(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}")


def served_capabilities():
    cs = (C.ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    py = (C.ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    a = sorted(re.findall(r'"([a-z-]+)"', SERVED_RE.search(cs).group(1)))
    b = sorted(re.findall(r"'([a-z-]+)'", EVENT_RE.search(py).group(1)))
    return a, b


# ------------------------------------------------------------------ client Lua: item requirements (decoded, static; nothing executed)
SEQ_RE = re.compile(r"and p2 == (SEQ_\w+) and p3 == (ACTOR\d)\s*$")
SLOT_RE = re.compile(r"(\d+)=\{1=(RITEM\d), 2=(\d+), 3=(true|false), 4=(\d+), 5=(\d+), 6=(\d+), 7=(\d+), 8=(\d+)\}")
FILTER_RE = re.compile(r"GetNumOfItems\((RITEM\d), (NUM_OF_ITEMS_FILTER_\w+), false, true((?:, \d+)*)\)")


def seq_no(token, defines):
    if token == "SEQ_FINISH":
        return 255
    return int(token.split("_")[1])


def lua_trades(qid, defines_by_name):
    """Per (seq, npc): the items the NpcTrade window asks for, decoded from the quest Lua (data/story/scenes/<id>.json)."""
    sc = C.jload(C.ROOT / ("data/story/scenes/%d.json" % qid))
    defs = sc["defines"]
    item_of = {k: v["value"] for k, v in defs.items() if k.startswith("RITEM")}
    actor_of = {k: v["value"] for k, v in defs.items() if re.fullmatch(r"ACTOR\d", k)}
    hooks = sc["hooks"]
    filters = {}
    for hk in ("GetTodoArgs", "GetListenItems", "IsQualified"):
        for st in hooks.get(hk, {}).get("steps", []):
            for a in st.get("args", []):
                text = a.get("expr", "") if isinstance(a, dict) else ""
                for m in FILTER_RE.finditer(text + " " + (st.get("condition") or "")):
                    tail = [int(x) for x in m.group(3).replace(" ", "").split(",") if x]
                    filters[m.group(1)] = {"filter": m.group(2), "tail": tail}
    out = []
    for st in hooks.get("GetNpcTradeItemInfo", {}).get("steps", []):
        if not st.get("args"):
            continue
        m = SEQ_RE.search(st.get("condition") or "")
        if not m:
            raise ValueError("%d: unparsed GetNpcTradeItemInfo condition %r" % (qid, st.get("condition")))
        slots = []
        for s in SLOT_RE.finditer(st["args"][0]["expr"]):
            n, ritem, cnt, hq, p4, p5, p6, p7, p8 = s.groups()
            slots.append({"slot": int(n), "define": ritem, "itemId": item_of[ritem], "count": int(cnt), "hqRequired": hq == "true",
                          "materiaArgs": [int(p4), int(p5), int(p6), int(p7), int(p8)]})
        out.append({"seq": seq_no(m.group(1), defs), "npcDefine": m.group(2), "enpcBaseId": actor_of[m.group(2)], "slots": slots,
                    "form": "GetNpcTradeItemInfo", "filters": {k: v for k, v in filters.items() if k in {s["define"] for s in slots}}})
    if not out:
        # direct form: NpcTrade(mode, nil, nil, RITEMn, count, hq)  (65830)
        for scn in sc["scenes"]:
            for st in scn["steps"]:
                if st.get("method") == "NpcTrade" and len(st.get("args", [])) >= 6 and isinstance(st["args"][3], dict) and "define" in st["args"][3]:
                    d = st["args"][3]["define"]
                    out.append({"seq": None, "npcDefine": None, "enpcBaseId": None, "scene": scn["scene"],
                                "slots": [{"slot": 1, "define": d, "itemId": item_of[d], "count": st["args"][4], "hqRequired": bool(st["args"][5]),
                                           "materiaArgs": []}],
                                "form": "NpcTrade(mode,nil,nil,item,count,hq)", "filters": {k: v for k, v in filters.items() if k == d}})
    return out


def trade_scene_check(qid, doc):
    """Interactions of the scene map that hand items over: (seq, actor id, head scene, confidence)."""
    res = []
    for m in doc["interactions"]:
        if m["handsOverItems"]:
            res.append({"seq": m["sequence"], "enpcBaseId": m["actor"]["id"], "headScene": m["headScene"], "confidence": m["confidence"]})
    return res


# ------------------------------------------------------------------ requirements.json
class Sheets:
    def __init__(self):
        self.recipe = C.table("Recipe")
        self.item = C.table("Item", ["Name", "StackSize"])
        self.rlt = C.table("RecipeLevelTable", ["ClassJobLevel"])
        self.ct = C.table("CraftType", ["Name"])
        self.gi = C.table("GatheringItem")
        self.gpb = C.table("GatheringPointBase")
        self.gp = C.table("GatheringPoint")
        self.gt = C.table("GatheringType", ["Name"])
        self.cj = C.table("ClassJob", ["Name", "Abbreviation", "DohDolJobIndex", "ItemStartingWeapon"])
        self.by_result = defaultdict(list)
        for rid, r in self.recipe.items():
            if r["ItemResult"]:
                self.by_result[r["ItemResult"]].append(rid)
        self.gi_by_item = defaultdict(list)
        for rid, g in self.gi.items():
            if g["Item"]:
                self.gi_by_item[g["Item"]].append(rid)
        self.base_by_gi = defaultdict(list)
        for bid, b in self.gpb.items():
            for i in range(8):
                if b["Item[%d]" % i]:
                    self.base_by_gi[b["Item[%d]" % i]].append(bid)
        self.pts_by_base = defaultdict(list)
        for pid, p in self.gp.items():
            self.pts_by_base[p["GatheringPointBase"]].append(pid)


def recipe_row(S, rid):
    r = S.recipe[rid]
    mats = [{"itemId": r["Ingredient[%d]" % i], "name": S.item[r["Ingredient[%d]" % i]]["Name"], "count": r["AmountIngredient[%d]" % i]}
            for i in range(8) if r["AmountIngredient[%d]" % i]]
    gates = {k: r[k] for k in ("RequiredQuality", "Quest", "StatusRequired", "ItemRequired", "RequiredCraftsmanship", "RequiredControl", "SecretRecipeBook",
                              "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel") if r[k]}
    return {"recipeId": rid, "craftType": r["CraftType"], "craftName": S.ct[r["CraftType"]]["Name"], "level": S.rlt[r["RecipeLevelTable"]]["ClassJobLevel"],
            "result": {"itemId": r["ItemResult"], "name": S.item[r["ItemResult"]]["Name"], "count": r["AmountResult"]}, "materials": mats,
            "canHq": r["CanHq"], "isSecondary": r["IsSecondary"], "gates": gates, "label": "MEASURED Recipe sheet row %d" % rid}


def availability(S, item_id, shops, loot):
    vend = {}
    for sh in shops:
        if any(i["item"] == item_id for i in sh["items"]):
            for se in sh["sellers"]:
                terr = sorted({t["territoryId"] for t in se.get("sceneTerritories", [])} | {t["id"] for t in se.get("territories", [])})
                vend[(se["enpcBase"], se["name"])] = terr
    gather = []
    for g in S.gi_by_item.get(item_id, []):
        for b in S.base_by_gi.get(g, []):
            pts = S.pts_by_base.get(b, [])
            gather.append({"gatheringItemRow": g, "base": b, "type": S.gpb[b]["GatheringType"], "typeName": S.gt[S.gpb[b]["GatheringType"]]["Name"],
                           "gatheringLevel": S.gpb[b]["GatheringLevel"], "pointRows": len(pts),
                           "territories": sorted({S.gp[p]["TerritoryType"] for p in pts})})
    drops = sorted({(r["bnpcName"], r["bnpcNameTc"]) for r in loot if r["item"] == item_id})
    near = sorted([(e, n, t) for (e, n), t in vend.items() if set(t) & {128, 129}])
    return {"vendors": {"count": len(vend), "inLimsa128or129": [{"enpcBaseId": e, "name": n, "territories": t} for e, n, t in near[:6]],
                        "label": "shops.json: TC sheet data, NOT verified in the client"},
            "gathering": {"rows": gather, "label": "MEASURED GatheringItem/GatheringPointBase/GatheringPoint rows; a point row is NOT a placement (OPEN)"},
            "mobDrops": {"count": len(drops), "first": [{"bnpcNameId": a, "name": b} for a, b in drops[:5]],
                         "label": "loot.json LuminaSupplemental.MobDrop: community data, no rates, NOT MEASURED"}}


def build_requirements(S, trades_by_quest):
    shops = C.jload(C.ROOT / "data/original-client/items/shops.json")["shops"]
    loot = C.jload(C.ROOT / "data/original-client/items/loot.json")["mobDropRelations"]
    items = {}

    def tree(item_id, depth=0):
        if item_id in items:
            return
        rid_all = S.by_result.get(item_id, [])
        entry = {"itemId": item_id, "name": S.item[item_id]["Name"], "recipes": [recipe_row(S, r) for r in rid_all],
                 "availability": availability(S, item_id, shops, loot)}
        items[item_id] = entry
        if depth >= 5:
            entry["truncated"] = True
            return
        for r in entry["recipes"]:
            for m in r["materials"]:
                if m["itemId"] > 19:     # 2-19 are the crystals (Item sheet rows 2-19, checked)
                    tree(m["itemId"], depth + 1)
                else:
                    items.setdefault(m["itemId"], {"itemId": m["itemId"], "name": S.item[m["itemId"]]["Name"], "crystal": True, "recipes": [],
                                                   "availability": availability(S, m["itemId"], shops, loot)})
    needed = {s["itemId"] for tr in trades_by_quest.values() for t in tr for s in t["slots"]}
    for it in sorted(needed):
        tree(it)
    # the quest rewards that are ingredients of a later quest item
    for rid in (2349,):
        tree(rid)
    return {"schema": "e27-doh-BSM-requirements/1",
            "status": "DATA ONLY. Recipe/GatheringItem/GatheringPointBase/GatheringPoint rows = MEASURED sheets; shops = TC sheet data not client-verified; mob drops = community data",
            "classJob": {"id": C.BSM_CLASSJOB, "craftTypeRow": C.BSM_CRAFTTYPE},
            "items": {str(k): items[k] for k in sorted(items)}}


# ------------------------------------------------------------------ per quest definitions
def classify(qid, defn, doc, trades):
    """Capabilities this quest really needs, blockers, corrections. Everything is derived from the data in hand."""
    served, _ = served_capabilities()
    needs = set(defn["capabilities"])
    corrections, blockers = [], []
    hand = trade_scene_check(qid, doc)
    if hand:
        needs.add("hand-over")
    # 65837: plan() types seq 2 'investigate' from the ToDo text (查看), but the Lua asks an NpcTrade at the ENpc (SEQ_2/ACTOR1)
    for st in defn["steps"]:
        if st["type"] == "investigate" and any(h["seq"] == st["seq"] and h["enpcBaseId"] == st["targetEnpc"][0]["enpcBaseId"] for h in hand if st["targetEnpc"]):
            corrections.append({"seq": st["seq"], "field": "type", "from": "investigate", "to": "deliver-item",
                                "why": "the quest Lua hands items over to ENpc %d at SEQ_%d (GetNpcTradeItemInfo + NpcTrade, scene %d); no EObj is involved (targetEobj is empty)"
                                       % (st["targetEnpc"][0]["enpcBaseId"], st["seq"], next(m["headScene"] for m in doc["interactions"] if m["sequence"] == st["seq"])),
                                "label": "MEASURED data/story/scenes/%d.json hooks + scene map" % qid})
            needs.discard("eobj-interact")
    needs = sorted(needs)
    for cap in needs:
        if cap not in served:
            blockers.append("capability %r is not served by the front (FrontServedCapabilities)" % cap)
    weak = doc["readiness"]["stepsWithOrderDpOnly"]
    if weak:
        blockers.append("steps %s are mapped by order alone (order-dp): measure in the client first (scene map readiness.stepsWithOrderDpOnly)" % weak)
    if doc["readiness"]["stepsWithoutMapping"]:
        blockers.append("steps %s have no scene mapping" % doc["readiness"]["stepsWithoutMapping"])
    return needs, corrections, blockers, hand


COMMON_BLOCKERS = [
    {"id": "no-doh-job-model", "text": "the rules have no BSM job: QuestCatalog.ClassJobIds has no BSM, QuestRules.CategoryJobs has no 鍛造師 key (so the category does not restrict) and AcceptBlock reads the level of the SELECTED combat job",
     "label": "MEASURED src/Reimagined.Runs/ClientQuests.cs:89-91,358,367-373"},
    {"id": "hand-over-takes-nothing", "text": "QuestRules.HandOver neither reads nor removes inventory ('nothing is removed', event items only): registering a RITEM quest would let any character finish it without the item",
     "label": "MEASURED src/Reimagined.Runs/ClientQuests.cs:548-563"},
    {"id": "npctrade-carrier-m2", "text": "the NpcTrade answer carrier is unmeasured (M2) and the front only offers hand-over quests with OF_QUEST_ALLOW_HANDOVER=1",
     "label": "MEASURED work/original-client-run/event_flow.py:349-362,398"},
]


def build_quest(defn, doc, trades, hand, needs, corrections, blockers, req_items, S):
    qid = defn["questId"]
    out = copy.deepcopy(defn)
    caps = set(out["capabilities"])
    if corrections and not any(st.get("targetEobj") for st in out["steps"]):
        caps.discard("eobj-interact")               # the only reason for the tag was the mistyped step (see corrections)
    out["capabilities"] = sorted(caps | set(needs))
    out["tier"] = "C" if "hand-over" in out["capabilities"] else out["tier"]
    for st in out["steps"]:                         # apply the type correction (recorded in e27.corrections)
        for c in corrections:
            if c["seq"] == st["seq"]:
                st["type"] = c["to"]
    # plan() fills tradeItems with an ITEM0 placeholder (eventItemId null) for 65834/65838; the real items are RITEM (e27.itemRequirements)
    adj = []
    for st in out["steps"]:
        for m in st["interactions"]:
            if m["handsOverItems"] and m["tradeItems"] and all(t.get("eventItemId") is None for t in m["tradeItems"]):
                adj.append({"seq": st["seq"], "dropped": "tradeItems placeholder %s (eventItemId null)" % [t["define"] for t in m["tradeItems"]]})
                m["tradeItems"] = []
    item_reqs = []
    for t in trades:
        seq, npc = t["seq"], t["enpcBaseId"]
        if seq is None:    # direct NpcTrade form: bind to the one handing-over interaction
            h = hand[0]
            seq, npc = h["seq"], h["enpcBaseId"]
        name = next((n["name"] for st in out["steps"] if st["seq"] == seq for n in st["targetEnpc"] if n["enpcBaseId"] == npc), None)
        slots = []
        for s in t["slots"]:
            slots.append({"slot": s["slot"], "define": s["define"], "itemId": s["itemId"], "name": S.item[s["itemId"]]["Name"], "count": s["count"],
                          "hqRequired": s["hqRequired"], "materiaArgs": s["materiaArgs"]})
        totals = defaultdict(int)
        for s in slots:
            totals[s["itemId"]] += s["count"]
        item_reqs.append({"seq": seq, "enpcBaseId": npc, "npcName": name, "slots": slots, "totals": [{"itemId": k, "name": S.item[k]["Name"], "count": v} for k, v in totals.items()],
                          "filters": t["filters"], "form": t["form"],
                          "label": "MEASURED client Lua data/story/scenes/%d.json (GetNpcTradeItemInfo / NpcTrade / GetNumOfItems); the filter names are verbatim, their meaning is INFERRED (NQ_OR_HQ / NQ_AND_HQ: either quality, FILTER_HQ: HQ only)" % qid})
    out["e27"] = {
        "lane": LANE, "enabled": False, "registered": False, "live": False,
        "status": "inert data: nothing in the repo loads data/original-client/quests/e27-doh-BSM; nothing was run in the client or the server",
        "classJob": {"id": C.BSM_CLASSJOB, "abbr": "BSM", "nameTc": "鍛造師", "note": "the task label 鍛鐵匠 is not the TC name; ClassJob row 9 = 鍛造師 (MEASURED)"},
        "requiredCapabilities": needs, "itemRequirements": item_reqs,
        "requiredItemRecipes": sorted({s["itemId"] for ir in item_reqs for s in ir["slots"]}),
        "corrections": corrections, "tradeItemsAdjustments": adj, "blockers": blockers, "commonBlockers": [b["id"] for b in COMMON_BLOCKERS],
        "sceneMap": {"file": "scenes/%d.json" % qid, "readiness": doc["readiness"],
                     "label": "scene map = work/lane-scenes build_one output (client-lua-static + sheet slots, alignment INFERRED); order-dp steps are never counted as playable"},
        "questLuaTradeScenes": hand, "open": open_items(out, item_reqs)}
    return out


def open_items(out, item_reqs):
    o = []
    if out["rewards"]["optionalItems"]:
        o.append("reward choice: %d optionalItems (choose one in the client's reward window); no capability for the window exists in the rules or the front" % len(out["rewards"]["optionalItems"]))
    if len(item_reqs) > 1:
        o.append("whether the first hand-over (seq %d, the NPC only 'looks at' the items per the journal) consumes the items or returns them; the Lua shows the same NpcTrade for both NPCs" % item_reqs[0]["seq"])
    if any(s["hqRequired"] for r in item_reqs for s in r["slots"]):
        o.append("HQ items: the rules' crafting pack yields NQ only and no HQ chance is measured, so no local path produces the required HQ item")
    o.append("EXP: only ExpFactor %s is a sheet value; the EXP amount is OPEN" % out["rewards"]["expFactor"])
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    gen, out = Path(a.gen), Path(a.out)
    if out == C.ROOT or C.ROOT in out.parents:
        raise SystemExit("write to a scratch dir, not into the repo: " + str(out))
    defs = {q["questId"]: q for q in C.jload(gen / "definitions.json")["quests"]}
    S = Sheets()
    served, event = served_capabilities()
    trades_all, quests = {}, {}
    for qid in C.CHAIN:
        doc = C.jload(gen / "scenes" / ("%d.json" % qid))
        trades_all[qid] = lua_trades(qid, None)
    req = build_requirements(S, trades_all)
    for qid in C.CHAIN:
        doc = C.jload(gen / "scenes" / ("%d.json" % qid))
        needs, corrections, blockers, hand = classify(qid, defs[qid], doc, trades_all[qid])
        quests[qid] = build_quest(defs[qid], doc, trades_all[qid], hand, needs, corrections, blockers, req["items"], S)
        C.jdump(quests[qid], out / ("%d.json" % qid))
        C.jdump(doc, out / "scenes" / ("%d.json" % qid))
    # 65721 (guild join) in the E21 guild-join shape
    j = build_join(defs[C.JOIN], C.jload(gen / "scenes" / ("%d.json" % C.JOIN)))
    C.jdump(j, out / ("%d.json" % C.JOIN))
    C.jdump(C.jload(gen / "scenes" / ("%d.json" % C.JOIN)), out / "scenes" / ("%d.json" % C.JOIN))
    C.jdump(req, out / "requirements.json")
    C.jdump(X.compare(S, quests, req), out / "codex-compare.json")
    C.jdump(build_register(quests, j, served, event), out / "register.json")
    print("wrote %d quest files, requirements (%d items), codex-compare, register -> %s" % (len(quests) + 1, len(req["items"]), out))


def build_join(defn, doc):
    """65721 in the shape of the other guild-join quests (work/e21/gen_guild_joins.py, see playable.json 65719): dispatch INFERRED."""
    out = copy.deepcopy(defn)
    st = out["steps"][0]
    for m in st["interactions"]:
        m["confidence"] = "join"
    out["sceneDispatch"] = "incomplete"
    out["receiver"]["evidence"] = "INFERRED"
    out["e27"] = {"lane": LANE, "enabled": False, "registered": False, "live": False,
                  "status": "inert data (guild-join, E21 shape of 65719). The scene-map confidence was order-dp for the single scene; it is set to 'join' only because a guild-join quest has exactly one scene and the E21 generator does the same for the nine installed guild quests",
                  "requiredCapabilities": ["guild-join"], "itemRequirements": [], "corrections": [{"field": "interactions[].confidence", "from": "order-dp", "to": "join",
                  "why": "same treatment as the nine guild-join quests in playable.json (work/e21/gen_guild_joins.py); the only scene of the script holds the YesNo"}],
                  "blockers": ["QuestGuildJoin unlocks only classes in QuestCatalog.ClassJobIds (no BSM): completing it records the quest but unlocks no class (RunService.Quests.cs:259-266)",
                               "guild-join-results.json has no row for 65721 (its YesNo is gated by GetClassLevel(CLASS_JOB_BLACKSMITH), client Lua scene 0); the front answers 1 for every guild (event_flow.GUILD_JOIN_RESULT)"],
                  "commonBlockers": [], "sceneMap": {"file": "scenes/65721.json", "readiness": doc["readiness"]}}
    return out


def build_register(quests, join, served, event):
    elig = [{"questId": join["questId"], "name": join["name"], "capabilities": join["capabilities"], "enabled": False,
             "holdReason": "completes the guild join but unlocks no BSM class (no BSM job model); register only if recording the join is wanted"}]
    held, blocked = [], []
    for qid in C.CHAIN:
        q = quests[qid]
        e = q["e27"]
        row = {"questId": qid, "name": q["name"], "level": q["level"], "capabilities": q["capabilities"], "itemRequirements": [
            {"seq": r["seq"], "npc": r["npcName"], "totals": r["totals"], "hq": any(s["hqRequired"] for s in r["slots"])} for r in e["itemRequirements"]]}
        unserved = [c for c in q["capabilities"] if c not in served]
        weak = e["sceneMap"]["readiness"]["stepsWithOrderDpOnly"]
        if not e["itemRequirements"] and not unserved and not weak:
            row["holdReason"] = "talk only (accept + report): servable once BSM exists as a job for the class gate; no items"
            elig.append({**row, "enabled": False})
        else:
            row["blockers"] = e["blockers"] + ["real-item hand-over: see commonBlockers"] * bool(e["itemRequirements"])
            (blocked if (weak or unserved) else held).append(row)
    blocked.append({"questId": 67543, "name": "鍛造師與管家", "level": 50, "blockers": [
        "expansion 蒼天伊修加爾德 (not a 2.0 quest); previous quests 65838 and the MSQ quest 65964 希望的燈火 (庫爾札斯中央高地, Lv50, ARR main story); steps in territory 419 伊修加爾德上層 and 128",
        "no definition was authored: outside the 2.0 route; the placements of NPCs 1012509/1012510 (弗勒蒙丹) in territory 419 were not checked (OPEN)"],
        "label": "MEASURED data/story/quests/quests/67543.json + 65964.json (requirements.previousQuests, territories)"})
    return {"schema": "e27-doh-BSM-register/1",
            "status": "INERT. Nothing loads this folder. `register` is EMPTY on purpose: see eligibleIfIntegratorAccepts / held / blocked",
            "servedCapabilities": {"ClientQuests.FrontServedCapabilities": served, "event_flow.SUPPORTED_CAPABILITIES": event, "equal": served == event},
            "register": [],
            "eligibleIfIntegratorAccepts": elig, "heldRealItemHandOver": held, "blocked": blocked,
            "commonBlockers": COMMON_BLOCKERS,
            "integratorNotes": ["every entry has enabled=false; definition files carry the full plan() shape plus an `e27` block (extra key, ignored by loaders)",
                                "scene maps are under scenes/ in the installed shape (quests/scenes/<id>.json) and are NOT installed anywhere"]}


if __name__ == "__main__":
    main()
