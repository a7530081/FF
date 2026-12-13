"""Checker for the open-grand-company lane. Reads only repo files + this folder. Run: python -I -B -X utf8 check_open_grand_company.py"""
import glob, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT", HERE.parents[2]))
sys.path.insert(0, str(HERE))
import gc_rules as R  # noqa: E402

fails = []; n = 0


def check(name, ok, detail=""):
    global n
    n += 1
    if not ok:
        fails.append(f"{name}: {detail}")


T = R.TABLE
check("20 rank rows 0..19", [r["rank"] for r in T["ranks"]] == list(range(20)))
caps = [r["maxSealsCol0"] for r in T["ranks"]]
check("caps non-decreasing, last == item stack", caps == sorted(caps) and caps[-1] == 200000 == R.SEAL_HARD_CAP, caps)
for g, nm in ((1, "黑渦團"), (2, "雙蛇黨"), (3, "不滅隊")):
    check(f"GC {g} name", T["grandCompanies"][str(g)]["name"] == nm)
    check(f"seal {g}", nm in T["grandCompanies"][str(g)]["seal"]["name"] and T["grandCompanies"][str(g)]["seal"]["itemId"] == 19 + g)
check("rank 1 names", [R.rank_name(g, 1, False) for g in (1, 2, 3)] == ["二等甲兵", "二等牙兵", "二等鬥兵"])
check("rank 19 names", [R.rank_name(g, 19, True) for g in (1, 2, 3)] == ["提督", "蛇將", "鬥聖"])
check("promotion quests only rows 8,9", {r["rank"] for r in T["ranks"] if any(r["questByGc"].values())} == {8, 9})
check("promotion quest 66664 requires rank 7", T["ranks"][8]["questFacts"]["1"]["requiresRank"] == 7 and T["ranks"][9]["questFacts"]["3"]["requiresRank"] == 8)
check("24 gated quests, 21 with GC", len(T["gcGatedQuests"]) == 24 and sum(1 for q in T["gcGatedQuests"] if q["grandCompany"]) == 21, len(T["gcGatedQuests"]))
# NPCs re-verified against the committed placement files
idx = {}
for f in glob.glob(str(REPO / "data/original-client/npcs/*.json")):
    try:
        d = json.loads(Path(f).read_text("utf-8"))
    except Exception:
        continue
    for npc in d.get("npcs", []):
        idx[(d["territory"], npc["enpcBaseId"])] = npc
check("6 GC npcs", len(T["gcNpcs"]) == 6)
for r in T["gcNpcs"]:
    npc = idx.get((r["territoryId"], r["enpcBaseId"]))
    check(f"npc {r['enpcBaseId']} placed", npc is not None and npc["name"] == r["name"] and npc["position"] == r["position"], r["name"])
check("GC shop handler ids", sorted(h["handlerId"] for r in T["gcNpcs"] for h in r["handlers"] if h["kind"] == "GCShop") == [1441793, 1441794, 1441795])
# rules
st = R.new_state()
check("no seals before enlist", R.add_seals(st, 100) == 0)
check("enlist 雙蛇黨", R.enlist(st, 2) and st["rank"]["2"] == 1 and not R.enlist(st, 1))
check("cap clip", R.add_seals(st, 999999) == 10000 and st["seals"]["2"] == 10000)
try:
    R.promotion_cost(1, "x"); check("bad basis refused", False)
except ValueError:
    check("bad basis refused", True)
check("promote current", R.promote(st, set(), "current") and st["rank"]["2"] == 2 and st["seals"]["2"] == 8000)
st2 = R.new_state(); R.enlist(st2, 3); st2["rank"]["3"] = 7; st2["seals"]["3"] = 40000
ok, why = R.can_promote(st2, set(), "current")
check("rank 7 -> 8 blocked until 66666 done", not ok and why == "quest-66666-not-done", why)
check("rank 7 -> 8 after quest", R.promote(st2, {66666}, "current") and st2["rank"]["3"] == 8)
# inert
# Only the disabled adapter may reference the GC rules path.
adapter = REPO / "work/original-client-run/e27_grand_company_wire.py"
hits = [p for p in (list((REPO / "src").rglob("*.cs")) + list(adapter.parent.glob("*.py")))
        if p != adapter and "e27-open-grand-company" in p.read_text("utf-8", "ignore")]
check("inert: no extra lane imports", not hits, hits)
reg = json.loads((HERE / "register.json").read_text("utf-8"))
check("register default off", reg["defaultEnabled"] is False and reg.get("register") == [] and reg["lane"] == "open-grand-company")
print("FAIL" if fails else "OK", n, "checks")
for f in fails:
    print(" -", f)
sys.exit(1 if fails else 0)
