"""doh-ALC checker (read-only).  python -I -B -X utf8 check_doh_alc.py [--root REPO] [--data DIR] [--no-sheets] [--json] [--codex]
Checks the delivered definition files, register.json and alc-requirements.json against the repo data (quest/scene JSON, event_flow.py,
ClientQuests.cs) and, unless --no-sheets, against the installed TC sheets by rebuilding alc-requirements.json and comparing it byte-for-byte.
--codex additionally re-derives the facts about Codex's crafting/gathering packs (work/codex/systems) that register.json/STATUS.md state."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import alc_lib as L
import build_doh_alc as B

LAYOUT = "data/original-client/quests/e27-doh-ALC"


def served_capabilities(root):
    ev = (root / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    py = set(re.findall(r"'([\w-]+)'", re.search(r"SUPPORTED_CAPABILITIES = \{([^}]*)\}", ev).group(1)))
    cs = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    cs_set = set(re.findall(r'"([\w-]+)"', re.search(r"FrontServedCapabilities = new HashSet<string>[^{]*\{([^}]*)\}", cs).group(1)))
    return py, cs_set


def run(root, data, with_sheets=True, codex=False):
    L.ROOT = root
    res = []
    def chk(name, ok, detail=""):
        res.append({"check": name, "ok": bool(ok), "detail": detail})
    py, cs = served_capabilities(root)
    chk("served capability sets agree (event_flow.py == ClientQuests.cs)", py == cs, f"{sorted(py)} vs {sorted(cs)}")
    reg = L.jload(data / "register.json")
    chk("register.json servedCapabilities equals the code", sorted(reg["servedCapabilities"]) == sorted(py))
    defs = {}
    for f in sorted(data.glob("[0-9]*.json")):
        d = L.jload(f)
        defs[d["questId"]] = d
        chk(f"{f.name}: file name = questId", f.stem == str(d["questId"]))
    chk("definition set equals build_doh_alc.DEF_QUESTS", sorted(defs) == sorted(B.DEF_QUESTS), str(sorted(defs)))
    for qid, d in defs.items():
        q, s = B.stepdoc(root, qid)
        chk(f"{qid}: name/nativeId/level verbatim from data/story", (d["name"], d["nativeId"], d["level"]) == (q["name"], q["nativeId"], q["requirements"]["classJobLevel"]), d["name"])
        chk(f"{qid}: previous quests", d["requirements"]["previous"] == [p["id"] for p in q["requirements"]["previousQuests"]])
        scenes = {x["scene"]: x for x in L.scene_summary(s)}
        used = [sc["scene"] for st in d["steps"] for sc in st["scenes"]]
        chk(f"{qid}: every referenced scene exists in the decoded Lua", all(n in scenes for n in used), str(used))
        hand = [st for st in d["steps"] if any(i["handsOverItems"] for i in st["interactions"])]
        for st in hand:
            plan = st["interactions"][0]["playPlan"]
            chk(f"{qid}: hand-over scene is an NpcTrade and the follow-up scene pays the reward", any(k[1] == "NpcTrade" for k in scenes[plan[0]["scene"]]["kinds"]) and any(k[0] == "quest_reward" for k in scenes[plan[1]["scene"]]["kinds"]))
        chk(f"{qid}: hand-over flag matches itemRequirements/inventory tag", bool(hand) == (B.NEW_TAG in d["capabilities"]))
        chk(f"{qid}: carries a closed capability tag (never offered if loaded)", any(c not in py for c in d["capabilities"]), str(d["capabilities"]))
        chk(f"{qid}: e27 flags all false", d["e27"]["enabled"] is False and d["e27"]["registered"] is False and d["e27"]["live"] is False)
        chk(f"{qid}: no eventItemId carries a real Item id", all("eventItemId" not in t for st in d["steps"] for i in st["interactions"] for t in i["tradeItems"]))
        chk(f"{qid}: itemRequirements re-derived from the Lua", d["e27"]["itemRequirements"] == B.item_requirements(root, qid, q, s))
    for r in reg["register"]:
        d = defs.get(r)
        chk(f"register {r}: defined, every capability served, no inventory hand-over", d is not None and all(c in py for c in d["capabilities"]) and not d["e27"]["itemRequirements"], "")
    chk("register entries are a subset of the definitions", set(reg["register"]) <= set(defs))
    chk("register.json quests cover the 13 ALC quests to Lv50", sorted(x["questId"] for x in reg["quests"]) == sorted(L.ALC_QUESTS))
    chk("closed quests without a definition each carry a reason", all(x["reason"] for x in reg["quests"] if x["definitionFile"] is None))
    cat = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    base = re.search(r"CombatClassIds\s*=\s*new Dictionary<string, int>\s*\{(.*?)\};", cat, re.S)
    categories = re.search(r"CombatCategories\s*=\s*new Dictionary<string, string\[\]>[^{]*\{(.*?)\};", cat, re.S)
    chk("default class and category maps exclude ALC", base and categories and '"ALC"' not in base[1] + categories[1])
    chk("ALC lookup requires OF_DOH", ('ClassJobIds => DohEnabled ? AllClassIds : CombatClassIds' in cat
             and 'CategoryJobs => QuestCatalog.DohEnabled ? AllCategories : CombatCategories' in cat
             and 'GetEnvironmentVariable("OF_DOH") == "1"' in cat
             and '("ALC", 14, "' in cat))
    chk("premise: HandOver does not read inventory", "HandOver(ClientQuestLog log, QuestDef q, int npc)" in cat and "Inventory" not in cat[cat.index("public (bool Ok, string? Reason, QuestEntry? Entry) HandOver"):cat.index("public List<(int QuestId, QuestEntry Entry, bool Advanced)> Kill")])
    gj = L.jload(root / "data/original-client/quests/guild-join-results.json")
    chk("premise: guild-join-results.json has no ALC row", "ALC" not in gj["classes"])
    req = L.jload(data / "alc-requirements.json")
    nosheet = B.build_requirements(root, with_sheets=False)
    chk("alc-requirements quest rows equal the Lua/quest-data derivation", all(req["quests"][q]["name"] == v["name"] and [(r["slot"], r["item"], r["filter"], r["qty"]) for r in req["quests"][q]["itemRequirements"]] == [(r["slot"], r["item"], r["filter"], r["qty"]) for r in v["itemRequirements"]] for q, v in nosheet["quests"].items()))
    chk("HQ filter on 66119 66120 66183 66184 66185 66186 (client Lua)", all(any(r["filter"] == "HQ" for r in req["quests"][str(q)]["itemRequirements"]) for q in (66119, 66120, 66183, 66184, 66185, 66186)))
    chk("66116 needs 12 (client Lua)", req["quests"]["66116"]["itemRequirements"][0]["qty"] == 12)
    if with_sheets:
        fresh = B.build_requirements(root, with_sheets=True)
        chk("alc-requirements.json equals a rebuild from the installed TC sheets", json.dumps(fresh, ensure_ascii=False, sort_keys=True) == json.dumps(req, ensure_ascii=False, sort_keys=True))
        c = req["craft"]
        chk("ClassJob 14 = ALC with DohDolJobIndex 6 = CraftType 6 鍊金", c["classJobRow"]["Abbreviation"] == "ALC" and c["classJobRow"]["DohDolJobIndex"] == 6 and c["craftTypes"]["6"] == "鍊金")
        chk("every RITEM has an ALC recipe, ungated, CanHq", all(r["alcRecipes"] and all(x["simple"] and x["canHq"] for x in r["alcRecipes"]) for v in req["quests"].values() for r in v["itemRequirements"]))
        rid = {i["itemId"] for d in defs.values() for i in d["rewards"]["items"] + d["rewards"]["optionalItems"]}
        names = L.table("Item", ["Name"], rid)
        chk("definition reward item names equal the Item sheet (verbatim)", all(i["name"] == names[i["itemId"]]["Name"] for d in defs.values() for i in d["rewards"]["items"] + d["rewards"]["optionalItems"]), "%d items" % len(rid))
    if codex:
        cx = root / "work/codex/systems"
        facts = codex_facts(cx)
        for k, v in facts.items():
            chk("codex: " + k, v[0], v[1])
    return res


def codex_facts(cx):
    out = {}
    rec = L.jload(cx / "crafting/out/recipes.json")["rows"]
    out["crafting sample has no ALC recipe (CraftType 6)"] = (all(r["craftType"] != 6 for r in rec), "sample recipe ids %s craftTypes %s" % ([r["id"] for r in rec], sorted({r["craftType"] for r in rec})))
    patch = (cx / "crafting/crafting.patch").read_text(encoding="utf-8")
    out["crafting patch has no ClassJob to CraftType mapping (craftType is a caller argument)"] = ("ClassJob" not in patch and "Start(CraftAttempt attempt, ClientInventory bag, int recipeId, int craftType, int level)" in patch, "")
    out["crafting patch settles NQ only (CompleteNormal; Simple recipes only)"] = ("CompleteNormal" in patch and "Only a trusted, completed normal-quality" in patch, "")
    g = (cx / "gathering/gathering.patch").read_text(encoding="utf-8")
    out["gathering Open compares node.Type with a caller toolType and refuses any bonus/subcategory node"] = ("node.Type != toolType" in g and "special-node-unverified" in g, "")
    pts = L.jload(cx / "gathering/out/points.json")["rows"]
    out["gathering sample covers 3 points of types %s only" % sorted({p["type"] for p in pts})] = (len(pts) == 3, "ids %s" % [p["id"] for p in pts])
    return out


def main():
    a = sys.argv
    root = Path(a[a.index("--root") + 1]) if "--root" in a else L.ROOT_DEFAULT
    data = Path(a[a.index("--data") + 1]) if "--data" in a else root / LAYOUT
    res = run(root, data, "--no-sheets" not in a, "--codex" in a)
    bad = [r for r in res if not r["ok"]]
    if "--json" in a:
        print(json.dumps({"checks": len(res), "failures": bad}, ensure_ascii=False, indent=1))
    else:
        for r in bad:
            print("FAIL", r["check"], r["detail"])
        print("checks: %d, failures: %d, registered: %s" % (len(res), len(bad), L.jload(data / "register.json")["register"]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
