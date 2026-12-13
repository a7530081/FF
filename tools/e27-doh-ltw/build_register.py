"""E27 lane doh-LTW: builds register.json and one definition file per quest from local data. Writes ONLY under --out.
Run: venv python -I -B -X utf8 tools/e27-doh-ltw/build_register.py --out <dir>   (<dir>/register.json, <dir>/<questId>.json)
ENGINEERING DATA: nothing was played. Labels: MEASURED (a sheet row or file:line was read), INFERRED, OPEN, REFERENCE (community data, not TC truth).
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

DEF_STATUS = ("DATA ONLY; inert (nothing loads it). Engineering data: nothing was run in the client or against a server. "
              "A quest is registerable only when `gates` is empty.")
UNIT = "張條個雙件副把組"


def npc_index():
    idx = {}
    for f in sorted((C.ROOT / "data/original-client/npcs").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for n in d.get("npcs", []):
            idx.setdefault(n["enpcBaseId"], []).append((d["territory"], n))
    return idx


def placement(idx, enpc, territory=None):
    rows = [(t, n) for t, n in idx.get(enpc, []) if territory in (None, t)]
    if not rows:
        return None
    t, n = rows[0]
    return {"territory": t, "instanceId": n["instanceId"], "levelRow": n.get("levelRow"), "position": n["position"],
            "source": f"data/original-client/npcs/{t}.json (ENpcResident/Level sheet export)", "label": "MEASURED"}


def recipe_view(S, rid):
    r = S["Recipe"][rid]
    gates = {k: r[k] for k in ("RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired", "StatusRequired",
                               "SecretRecipeBook", "MaxAdjustableJobLevel") if r[k]}
    for k in ("IsSpecializationRequired", "IsExpert"):
        if r[k]:
            gates[k] = True
    lvl = S["RecipeLevelTable"][r["RecipeLevelTable"]]["ClassJobLevel"]
    ings = [(r[f"Ingredient[{i}]"], r[f"AmountIngredient[{i}]"]) for i in range(8) if r[f"AmountIngredient[{i}]"] > 0]
    return {"recipeId": rid, "craftType": r["CraftType"], "craftName": S["CraftType"][r["CraftType"]]["Name"], "level": lvl,
            "result": r["ItemResult"], "amountResult": r["AmountResult"], "canHq": bool(r["CanHq"]), "gates": gates,
            "simple": not gates, "ingredients": ings}


def shop_index():
    shops = C.jload("data/original-client/items/shops.json")["shops"]
    by = {}
    for s in shops:
        for it in s["items"]:
            for sel in s.get("sellers", []):
                terr = sorted({t["territoryId"] for t in sel.get("sceneTerritories", [])})
                by.setdefault(it["item"], []).append({"shop": s["shop"], "seller": sel["name"], "sellerBase": sel["enpcBase"], "territories": terr, "price": it.get("price")})
    return by


def drop_index():
    loot = C.jload("data/original-client/items/loot.json")
    by = {}
    for r in loot["mobDropRelations"]:
        by.setdefault(r["item"], set()).add(r["bnpcNameTc"])
    return by


def gather_index(S):
    gi_item = {k: v["Item"] for k, v in S["GatheringItem"].items()}
    by = {}
    for pid, p in S["GatheringPoint"].items():
        b = S["GatheringPointBase"].get(p["GatheringPointBase"])
        if not b:
            continue
        for s in range(8):
            g = b[f"Item[{s}]"]
            if g and g in gi_item:
                by.setdefault(gi_item[g], []).append((pid, b["GatheringType"]))
    return by


def build_graph(S, roots):
    """Item graph: recipe per item by RecipeLookup (LTW column first, then the other classes), ingredients, and leaf sources."""
    shops, drops, gath = shop_index(), drop_index(), gather_index(S)
    lookup = S["RecipeLookup"]
    cols = ["LTW", "CRP", "BSM", "ARM", "GSM", "WVR", "ALC", "CUL"]
    graph = {}

    def node(item):
        if item in graph:
            return
        name = S["Item"].get(item, {}).get("Name")
        g = {"name": name, "recipe": None, "otherRecipes": []}
        graph[item] = g
        row = lookup.get(item)
        rids = [row[c] for c in cols if row and row.get(c)] if row else []
        rids = [r for r in rids if S["Recipe"].get(r, {}).get("ItemResult") == item]   # RecipeLookup cross-check against Recipe.ItemResult
        if rids:
            g["recipe"] = recipe_view(S, rids[0])
            g["otherRecipes"] = [{"recipeId": r, "craftName": S["CraftType"][S["Recipe"][r]["CraftType"]]["Name"]} for r in rids[1:]]
            for ing, _q in g["recipe"]["ingredients"]:
                node(ing)
        else:
            g["sources"] = {
                "gilShops": sorted(shops.get(item, []), key=lambda x: (x["shop"], x["sellerBase"]))[:6],
                "gilShopsLabel": "items/shops.json: TC sheet data, NOT verified in the client",
                "mobDrops": sorted(drops.get(item, []))[:8],
                "mobDropsLabel": "REFERENCE (community MobDrop table in items/loot.json, no probabilities, not TC truth)",
                "gatherPoints": len(gath.get(item, [])),
                "gatherTypes": sorted({S["GatheringType"][t]["Name"] for _p, t in gath.get(item, [])}),
            }
            g["sources"]["hasAnySource"] = bool(g["sources"]["gilShops"] or g["sources"]["mobDrops"] or g["sources"]["gatherPoints"])
    for r in roots:
        node(r)
    return graph


def hand_over_literals(qid):
    """NpcTrade calls of the decoded client script (MEASURED literals; the meaning of a bare number is OPEN)."""
    s = C.jload(f"data/story/scenes/{qid}.json")
    out = []
    for sc in s["scenes"]:
        for st in sc["steps"]:
            if st.get("method") == "NpcTrade":
                a = st["args"]
                d = {"scene": sc["scene"], "args": a[3:]}
                if isinstance(a[3], dict) and a[3].get("define", "").startswith("RITEM"):
                    d["form"] = f"{a[3]['define']} x{a[4]}"
                    d["qty"] = a[4]
                else:
                    d["form"] = "bare number; the items come from SetNpcTradeItem/GetNpcTradeItemInfo (Quest sheet); meaning of the number OPEN"
                out.append(d)
    return out


def journal_count(rec):
    for x in rec["text"]["journal"]:
        if x["key"].startswith("SEQ"):
            m = re.search(r"籌備(各)?(\d+)([%s])" % UNIT, x["text"])
            if m:
                return int(m.group(2)), x["key"]
    return None, None


def step_type(text, seq):
    if "下跪" in text:
        return "use-emote"
    if "交給" in text or "查看" in text:
        return "report" if seq == 255 else "deliver-item"
    if "報告" in text:
        return "report"
    if "對話" in text:
        return "talk" if seq != 255 else "report"
    return "unknown"


def quest_view(idx, q):
    rec = C.quest_record(q["id"])
    todos = {t["index"]: t for t in q["objectives"]["todos"]}
    steps = [{"seq": 0, "type": "accept", "todoText": None,
              "targets": [{"enpcBaseId": q["issuer"]["id"], "name": q["issuer"]["name"], "placement": placement(idx, q["issuer"]["id"], q["issuer"]["territoryId"])}]}]
    for seq_row in sorted(q["objectives"]["sequences"], key=lambda s: s["seq"]):
        seq = seq_row["seq"]
        for l in seq_row["listeners"]:
            if l["role"] != "target":
                continue
            t = todos[l["todoIndex"]]
            cur = [s for s in steps if s["seq"] == seq and s["todoText"] == t["text"]]
            if not cur:
                cur = [{"seq": seq, "type": step_type(t["text"], seq), "todoText": t["text"], "todoIndex": t["index"], "qty": t["qty"], "targets": []}]
                steps.append(cur[0])
            cur[0]["targets"].append({"enpcBaseId": l["id"], "name": l["name"], "placement": placement(idx, l["id"])})
    return rec, steps


def build(S):
    idx = npc_index()
    chain = C.story_chain()["chain"]
    by_id = {q["id"]: q for q in chain}
    ritems = {}
    for qid in C.CHAIN_IDS_LE50:
        rec = C.quest_record(qid)
        ritems[qid] = [c["value"] for c in rec["questParams"] if c["instruction"].startswith("RITEM")]
    roots = sorted({i for v in ritems.values() for i in v} | {5696})
    graph = build_graph(S, roots)
    rules_served, front_served = C.served_capabilities()
    ev = {
        "classIds": {"file": "src/Reimagined.Runs/ClientQuests.cs", "needle": '["GLA"] = 1, ["PGL"] = 2'},
        "categoryJobs": {"file": "src/Reimagined.Runs/ClientQuests.cs", "needle": "CategoryJobs => QuestCatalog.DohEnabled"},
        "acceptBlock": {"file": "src/Reimagined.Runs/ClientQuests.cs", "needle": "public string? AcceptBlock("},
        "handOver": {"file": "src/Reimagined.Runs/ClientQuests.cs", "needle": "public (bool Ok, string? Reason, QuestEntry? Entry) HandOver("},
        "guildJoin": {"file": "src/Reimagined.Runs/RunService.Quests.cs", "needle": "private QuestOutcome GuildJoin("},
        "tradeNoItem": {"file": "src/Reimagined.Runs/QuestTradeMulti.cs", "needle": 'return (false, "no-item", null);'},
        "craftWiring": {"file": "work/e26/plan/systems-wiring.md", "needle": "no CraftAttempt persistence"},
        "servedCaps": {"file": "src/Reimagined.Runs/ClientQuests.cs", "needle": "FrontServedCapabilities ="},
    }
    for v in ev.values():
        v["line"] = C.grep_line(v["file"], v["needle"])
    g_scene = {"id": "scene-map-missing", "state": "open", "label": "MEASURED", "evidence": [
        "data/original-client/quests/scenes/<id>.json absent for every LTW chain quest (the folder holds 522 maps of other quests)",
        "work/quest-data/cache/records.json and data/original-client/quests/index-quests.json hold none of the LTW quests (inputs of work/lane-scenes/scene_mapper.py and work/e25d/tools/build_playable_e25d.py)",
        "the story-side map (data/story/jobquests/LTW.json chain[].scene.map) is coarse: no per-step alignment"]}
    g_class = {"id": "class-12-not-modelled", "state": "open", "label": "MEASURED", "evidence": [
        f"{ev['classIds']['file']}:{ev['classIds']['line']} default class lookup excludes LTW. OF_DOH=1 enables ID 12 and category lookup only.",
        f"{ev['acceptBlock']['file']}:{ev['acceptBlock']['line']} AcceptBlock tests the SELECTED job's level; there is no LTW level, the chain's levels (5..50) would be judged against another class",
        "the class is granted by script param CLASSJOB 12 of quest 65641 (UNLOCK_IMAGE_CLASS_TAN, GEARSET_UNLOCK 1905); the Quest sheet has no ClassJobUnlock quest for ClassJob 12 (catalogue/job-quests.json classJobUnlockQuests is empty)"]}
    g_item = {"id": "item-not-obtainable-in-front", "state": "open", "label": "MEASURED+INFERRED", "evidence": [
        f"{ev['craftWiring']['file']}:{ev['craftWiring']['line']} crafting has no host/front verb, no CraftAttempt persistence, no recipe loader",
        f"{ev['handOver']['file']}:{ev['handOver']['line']} HandOver checks step and NPC only; the item must exist in the client bag for the client's NpcTrade window (INFERRED); nothing here enforces or removes it",
        "gil-shop purchase of the intermediate leathers exists only as sheet data (items/shops.json: not verified in the client)"]}
    g_flag = {"id": "hand-over-flag-default-off", "state": "open", "label": "MEASURED", "evidence": [
        "hand-over is served only with OF_QUEST_ALLOW_HANDOVER=1 on the host (work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES comment; ClientQuests.cs HandOver doc)"]}
    g_inspect = {"id": "inspect-then-hand-over-retention-open", "state": "open", "label": "OPEN", "evidence": [
        "the quest asks for the item once (journal 籌備1...) but two NpcTrade scenes follow (查看 then 交給); whether the first one returns the item is not in the data. The rules' HandOver removes nothing either way"]}
    g_prev = {"id": "guild-join-prerequisite-65724", "state": "open", "label": "MEASURED", "evidence": [
        "previous quest 65724 如何加入皮革師行會 is a guild-join dialogue (same shape as the nine in guild-join-results.json) but is not registered; its Quest.ClassJobUnlock is 0, so RunService.GuildJoin completes it and unlocks no class"]}
    defined, blocked, files = [], [], {}
    level_notes = [{"questId": qid, "questLevel": by_id[qid]["level"], "itemId": it, "item": S["Item"][it]["Name"], "recipeId": graph[it]["recipe"]["recipeId"], "recipeLevel": graph[it]["recipe"]["level"]}
                   for qid in C.CHAIN_IDS_LE50 for it in ritems[qid] if graph[it]["recipe"] and graph[it]["recipe"]["level"] > by_id[qid]["level"]]
    handover_only = {65745: [], 65642: [], 65671: [], 65599: [], 65587: ["inspect"], 65597: ["inspect"], 65600: ["inspect"], 65641: []}
    for qid in [C.GUILD_JOIN_QUEST] + C.CHAIN_IDS_LE50:
        if qid == C.GUILD_JOIN_QUEST:
            rec = C.quest_record(qid)
            gates = [g_scene, {"id": "guild-join-record-and-class-grant", "state": "open", "label": "MEASURED", "evidence": [
                "guild-join-results.json has no LTW row: register.json guildJoinProposal carries it (the front uses GUILD_JOIN_RESULT = 1 for every class, event_flow.py, so the row is reference only)",
                f"{ev['guildJoin']['file']}:{ev['guildJoin']['line']} GuildJoin unlocks a class only for Quest.ClassJobUnlock > 0 and a class present in catalog.Jobs: neither holds for ClassJob 12"]}]
            files[qid] = {
                "schema": "e27-doh-ltw-quest/1", "status": DEF_STATUS, "questId": qid, "nativeId": rec["nativeId"], "name": rec["name"], "level": rec["requirements"]["classJobLevel"],
                "genre": "(none: guild-join quest, category 所有職業)", "classJob": {"id": C.CLASSJOB, "abbr": "LTW", "name": S["ClassJob"][12]["Name"]},
                "requirements": {"previous": [], "classJobCategory": rec["requirements"]["classJobCategory"], "classJobUnlock": 0,
                                 "classJobUnlockLabel": "MEASURED: catalogue/job-quests.json LTW classJobUnlockQuests is empty"},
                "issuer": {"enpcBaseId": 1000352, "name": rec["issuer"]["name"], "placement": placement(idx, 1000352, 133)},
                "steps": [{"seq": 0, "type": "guild-join-dialogue", "todoText": None, "targets": [{"enpcBaseId": 1000352, "name": rec["issuer"]["name"], "placement": placement(idx, 1000352, 133)}]}],
                "capabilities": ["guild-join"], "servedOnly": True, "itemRequirements": [],
                "rewards": {"gil": 0, "items": [], "label": "MEASURED (Quest sheet export: none)"},
                "gates": gates,
                "evidenceLabels": {"dialogue": "MEASURED data/story/scenes/65724.json scene 0 (YesNo 你想學習製革嗎？; Yes branch returns {result: 7}, condition GetClassLevel(CLASS_JOB_TANNER))"},
            }
            defined.append({"questId": qid, "name": rec["name"], "file": f"{qid}.json", "capabilities": ["guild-join"], "gates": [g["id"] for g in gates]})
            continue
        q = by_id[qid]
        rec, steps = quest_view(idx, q)
        lits = hand_over_literals(qid)
        count, count_key = journal_count(rec)
        items = []
        for it in ritems[qid]:
            rv = graph[it]["recipe"]
            items.append({"itemId": it, "name": S["Item"][it]["Name"], "countFromJournal": count,
                          "countBasis": f"INFERRED from journal {count_key} text" if count is not None else "OPEN",
                          "hq": "OPEN (Quest sheet item columns were not decoded)",
                          "recipe": rv and {k: rv[k] for k in ("recipeId", "craftName", "level", "simple", "gates")},
                          "recipeLevelAboveQuestLevel": bool(rv and rv["level"] > q["level"])})
        caps = []
        if any(s["type"] == "deliver-item" or (s["type"] == "report" and "交給" in (s["todoText"] or "")) for s in steps):
            caps.append("hand-over")
        base = {
            "schema": "e27-doh-ltw-quest/1", "status": DEF_STATUS, "questId": qid, "nativeId": rec["nativeId"], "name": rec["name"], "level": q["level"],
            "genre": q["genre"], "classJob": {"id": C.CLASSJOB, "abbr": "LTW", "name": S["ClassJob"][12]["Name"]},
            "requirements": {"previous": [p["id"] for p in q["previousQuests"]], "previousJoin": q["previousQuestJoin"],
                             "classJobLevelRequired": rec["requirements"]["classJobLevel"], "classJobRequired": rec["requirements"]["classJobRequired"],
                             "classJobCategory": rec["requirements"]["classJobCategory"], "label": "MEASURED (Quest sheet export, data/story/quests/quests)"},
            "issuer": {"enpcBaseId": q["issuer"]["id"], "name": q["issuer"]["name"], "placement": placement(idx, q["issuer"]["id"], q["issuer"]["territoryId"])},
            "steps": steps, "capabilities": caps, "itemRequirements": items, "tradeScenes": lits, "journalItemRefs": C.journal_items(rec),
            "rewards": {"gil": q["reward"]["gil"], "expFactor": q["reward"]["expFactor"], "items": q["reward"]["items"], "optionalItems": q["reward"]["optionalItems"],
                        "unlockActions": q["unlocks"]["actions"], "unlockTraits": q["unlocks"]["traits"], "label": "MEASURED (Quest sheet export)"},
            "sceneEvidence": {"script": q["scene"]["script"], "scenes": q["scene"]["scenes"], "storyMap": q["scene"]["map"], "label": "MEASURED, coarse: not an e25 scene map"},
            "evidenceLabels": {"itemRefs": "MEASURED: journal rawHex SeString Item payloads decoded (tools/e27-doh-ltw/_common.py item_refs)", "placements": "MEASURED: npcs/<territory>.json"},
        }
        if qid in handover_only:
            gates = [g_scene, g_class] + ([g_item] if items else []) + [g_flag]
            if "inspect" in handover_only[qid]:
                gates.append(g_inspect)
            if qid == 65641:
                gates.append(g_prev)
            base["servedOnly"] = True
            base["gates"] = gates
            files[qid] = base
            defined.append({"questId": qid, "name": rec["name"], "file": f"{qid}.json", "capabilities": caps, "gates": [g["id"] for g in gates]})
        else:
            reasons = {
                65672: [{"id": "emote-unserved", "label": "MEASURED", "detail": "step 「對索索巴提做下跪的情感動作」 (ENpc 1000681, seq 255): capability emote is not in FrontServedCapabilities"}],
                65673: [{"id": "materia-meld-unwired", "label": "MEASURED+INFERRED", "detail": "the hand-over item 山羊革護腿 (3784) must carry a materia (journal: 任意1個魔晶石); no meld verb or item state in host or front"}],
                65601: [{"id": "hand-over-multi", "label": "MEASURED", "detail": "sequence 2 has three target NPCs (皮茉・奈爾赫 1000179, 勒里克 1000371, 娜戈・嘉宛塔爾 1003675) and three items (盜龍革半指護手 3651, 盜龍革皮盾 2270, 盜龍革項環 4360); which NPC takes which item is not in the data (OPEN). The token hand-over-multi is closed (QuestTradeMulti.cs, default off); trade-multi.json holds only the 66207 pilot"}],
                65602: [{"id": "materia-meld-unwired", "label": "MEASURED", "detail": "sequence 3 hands over 盜龍革皮衣 (3206) melded with 器識魔晶石參型 (5696)"},
                        {"id": "event-item-and-cutscene", "label": "MEASURED", "detail": "event item 蓋娃的項環 (EventItem 2000807) goes to 達伊德 1003676 first; cutscene 291 clstan50010 (a served capability, but its scene wiring is unmapped); four sequences over four NPCs"}],
            }[qid]
            blocked.append({"questId": qid, "name": rec["name"], "level": q["level"], "reasons": reasons, "itemRequirements": items, "tradeScenes": lits,
                            "steps": [{"seq": s["seq"], "type": s["type"], "todoText": s["todoText"], "targets": [t["name"] for t in s["targets"]]} for s in steps],
                            "commonGates": [g_scene["id"], g_class["id"]]})
    beyond = []
    for q in chain:
        if q["level"] > 50:
            rec = C.quest_record(q["id"])
            beyond.append({"questId": q["id"], "name": q["name"], "level": q["level"], "issuer": q["issuer"]["name"], "issuerTerritory": q["issuer"]["territoryId"],
                           "previous": [p["id"] for p in q["previousQuests"]],
                           "ritems": [{"itemId": c["value"], "name": S["Item"].get(c["value"], {}).get("Name")} for c in rec["questParams"] if c["instruction"].startswith("RITEM")],
                           "eventItems": [{"itemId": i["eventItemId"], "name": i["name"]} for i in q["itemsUsed"]],
                           "blocker": "outside the Lv1-50 scope; not analysed further (Heavensward territory 418/419 and secret-recipe-book items appear from 67611/67615)"})
    guild = {"questId": 65724, "name": "如何加入皮革師行會", "issuer": "蘭德爾", "issuerTerritory": 133, "issuerEnpcBaseId": 1000352,
             "sceneReturns": [{"cond": None, "args": json.dumps([{"select": {"if": "0 <= p1:GetClassLevel(CLASS_JOB_TANNER)", "then": {"result": 7}, "else": False}}])},
                              {"cond": None, "args": "[]"}],
             "evidence": "client-lua-static (data/story/scenes/65724.json scene 0 returns); proposal only, guild-join-results.json is not edited"}
    reg = {
        "schema": "e27-doh-ltw-register/1", "status": "DATA ONLY; inert (nothing loads this file); nothing was run in a client or server",
        "names": {"task": "製革匠", "tcClassJob12": S["ClassJob"][12]["Name"], "tcCraftType4": S["CraftType"][4]["Name"],
                  "note": "製革匠 is not a TC string; verbatim TC names are 皮革師 (ClassJob 12) and 皮革 (CraftType 4); quest genre 皮革師任務 (167)"},
        "classJob": S["ClassJob"][12], "craftType": {"id": 4, "name": S["CraftType"][4]["Name"]},
        "servedCapabilities": {"rulesSide": rules_served, "frontSide": front_served},
        "quests": [], "questsNote": "empty: every defined quest has the open gates scene-map-missing, class-12-not-modelled and hand-over-flag-default-off",
        "defined": defined, "blocked": blocked, "beyond50": beyond,
        "chainLe50": [{"questId": q, "name": by_id[q]["name"], "level": by_id[q]["level"]} for q in C.CHAIN_IDS_LE50],
        "guildJoinProposal": guild,
        "recipeLevelAboveQuestLevel": level_notes,
        "itemGraph": {str(k): v for k, v in sorted(graph.items())},
        "evidenceRefs": ev, "evidenceLabels": "MEASURED = sheet row / file:line read here; INFERRED = reasoning; OPEN = not answerable from local data; REFERENCE = community data",
    }
    return reg, files


def codex_compare(S):
    """Value checks of Codex's crafting/gathering packs against the sheets for the LTW case (diffs and gaps kept apart)."""
    out = {"diffs": [], "gaps": [], "facts": {}}
    base = C.ROOT / "work/codex/systems"
    sample = json.loads((base / "crafting/sample.json").read_text(encoding="utf-8"))
    for r in sample["rows"]:
        s = S["Recipe"][r["id"]]
        lvl = S["RecipeLevelTable"][s["RecipeLevelTable"]]["ClassJobLevel"]
        mats = [{"item": s[f"Ingredient[{i}]"], "quantity": s[f"AmountIngredient[{i}]"]} for i in range(8) if s[f"AmountIngredient[{i}]"]]
        got = {"craftType": r["craftType"], "level": r["level"], "result": r["result"], "quantity": r["quantity"], "materials": [{"item": m["item"], "quantity": m["quantity"]} for m in r["materials"]]}
        want = {"craftType": s["CraftType"], "level": lvl, "result": s["ItemResult"], "quantity": s["AmountResult"], "materials": mats}
        if got != want or S["CraftType"][s["CraftType"]]["Name"] != r["craftName"]:
            out["diffs"].append({"pack": "crafting", "recipe": r["id"], "sample": got, "sheet": want})
    out["facts"]["craftingSampleRecipes"] = [{"id": r["id"], "craftType": r["craftType"], "craftName": r["craftName"]} for r in sample["rows"]]
    ltw = {i: v for i, v in S["Recipe"].items() if v["CraftType"] == C.CRAFTTYPE}
    raises = [i for i, v in ltw.items() if any(v[f"AmountIngredient[{k}]"] < 0 or (v[f"AmountIngredient[{k}]"] and v[f"Ingredient[{k}]"] <= 1) for k in range(8))]
    empty = {v[f"Ingredient[{k}]"] for v in ltw.values() for k in range(8) if v[f"AmountIngredient[{k}]"] == 0}
    nonsimple = {i for i in ltw if recipe_view(S, i)["gates"]}
    out["facts"].update({"ltwRecipes": len(ltw), "codexExtractRaises": len(raises), "emptySlotItemValues": sorted(empty),
                         "ltwNonSimple": len(nonsimple), "ltwSimple": len(ltw) - len(nonsimple),
                         "dohDolJobIndex": {str(k): S["ClassJob"][k]["DohDolJobIndex"] for k in range(8, 16)},
                         "craftTypeNames": {str(k): v["Name"] for k, v in S["CraftType"].items()}})
    qr = {}
    for qid in C.CHAIN_IDS_LE50:
        for it in [c["value"] for c in C.quest_record(qid)["questParams"] if c["instruction"].startswith("RITEM")]:
            rid = S["RecipeLookup"][it]["LTW"]
            v = recipe_view(S, rid)
            qr[it] = {"recipe": rid, "level": v["level"], "gates": v["gates"], "quest": qid}
    out["facts"]["questRecipes"] = {str(k): v for k, v in sorted(qr.items())}
    out["facts"]["questRecipesRefusedByCodexStart"] = sorted(k for k, v in qr.items() if v["gates"])
    pts = json.loads((base / "gathering/sample.json").read_text(encoding="utf-8"))
    for p in pts["rows"]:
        sp = S["GatheringPoint"][p["id"]]
        sb = S["GatheringPointBase"][sp["GatheringPointBase"]]
        if (p["base"], p["territory"], p["type"], p["level"]) != (sp["GatheringPointBase"], sp["TerritoryType"], sb["GatheringType"], sb["GatheringLevel"]):
            out["diffs"].append({"pack": "gathering", "point": p["id"], "sample": [p["base"], p["territory"], p["type"], p["level"]],
                                 "sheet": [sp["GatheringPointBase"], sp["TerritoryType"], sb["GatheringType"], sb["GatheringLevel"]]})
        for m in p["members"]:
            gi = S["GatheringItem"][sb[f"Item[{m['slot']}]"]]
            if (m["gatherRow"], m["item"]) != (sb[f"Item[{m['slot']}]"], gi["Item"]) or S["Item"][gi["Item"]]["Name"] != m["name"]:
                out["diffs"].append({"pack": "gathering", "point": p["id"], "slot": m["slot"]})
    out["facts"]["gatheringSamplePoints"] = [{"id": p["id"], "typeName": p["typeName"]} for p in pts["rows"]]
    out["gaps"] = [
        "crafting sample holds recipes 1-3 (CraftType 1 鍛造) only: no LTW recipe row (CraftType 4) is covered by the pack",
        "no ClassJob -> CraftType mapping in the pack: Start() takes craftType from the caller; the sheet gives ClassJob.DohDolJobIndex 4 for ClassJob 12 and CraftType 4 = 皮革 (ordinal and the name prefix are INFERRED links)",
        "pack rule 'Simple' makes Start() refuse every recipe with a gate field (secret recipe book, Quest, ItemRequired, ...); see facts.questRecipesRefusedByCodexStart for the quest recipes",
        "no HQ, no materia (meld) and no inspect-then-return trade in the pack; LTW quests 65673/65602 need a melded item",
        "gathering pack: LTW gathers nothing. Hides, sinews and leathers have no gathering point (monster drops, gil shops or crafting); only crystals (2-19) and 明礬 are gathered. GatheringPoint rows are sheet rows, not placements",
    ]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="folder for register.json and <questId>.json")
    a = ap.parse_args()
    S = C.sheets()
    reg, files = build(S)
    reg["codex"] = codex_compare(S)
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        for qid, d in files.items():
            (out / f"{qid}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"defined": len(reg["defined"]), "blocked": len(reg["blocked"]), "beyond50": len(reg["beyond50"]), "items": len(reg["itemGraph"]),
                      "codexDiffs": len(reg["codex"]["diffs"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
