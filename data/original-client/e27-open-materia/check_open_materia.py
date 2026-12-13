"""Static checker for the e27 open-materia data (no TC sheets needed: compares the emitted JSON with committed repo data).
REPO_ROOT=<repo> python -I -B -X utf8 check_open_materia.py"""
import ast
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("REPO_ROOT") or HERE.parents[2]).resolve()
n = 0
fails = []


def check(label, ok, detail=""):
    global n
    n += 1
    if not ok:
        fails.append(f"{label}: {detail}")


def J(p):
    return json.loads(Path(p).read_text("utf-8"))


mat = J(HERE / "materia-table.json")
check("33 materia rows", len(mat["rows"]) == 33, len(mat["rows"]))
items = {r["id"]: r for r in J(ROOT / "data/original-client/items/items.json")["rows"]}
miss = [g["itemId"] for r in mat["rows"] for g in r["grades"] if g["itemId"] in items and items[g["itemId"]]["name"] != g["itemName"]]
check("materia item names equal items.json where present", not miss, miss[:5])
blank = [g["itemId"] for r in mat["rows"] for g in r["grades"] if not g["itemName"]]
check("only item 6938 (materia row 27 grade 2) has an empty TC name (OPEN: blank row in the Item sheet)", blank == [6938], blank)
check("materia items sit in ItemUICategory 58", all(g["itemUICategory"] in (58, 83) for r in mat["rows"] for g in r["grades"] if g["itemId"] != 6938))
check("row 7 信力 has the 12 measured values 1,2,3,4,6,16,8,24,12,36,18,54",
      [g["value"] for g in next(r for r in mat["rows"] if r["materiaRow"] == 7)["grades"]] == [1, 2, 3, 4, 6, 16, 8, 24, 12, 36, 18, 54])
rates = J(HERE / "meld-rate-tables.json")
cc = rates["crossChecks"]
check("MateriaGrade cols 2..9 equal MateriaJoinRate rows", all(cc["gradeCols2to9EqualJoinRateCols0to7_perRow"].values()))
check("MateriaJoinRate equals GatherCraft", all(cc["joinRateEqualsGatherCraft"].values()))
ga = J(HERE / "general-actions.json")
check("GA 7/8 col 4 equal 4/1", all(ga["crossChecks"].values()))
check("GA 12/13/14 names", [ga["rows"][k]["name"] for k in ("12", "13", "14")] == ["鑲嵌魔晶石", "鑲嵌魔晶石II", "精製魔晶石"])
check("GA candidate links 11/12/13", [ga["rows"][k]["column4_candidateUnlockLink"] for k in ("12", "13", "14")] == [11, 12, 13])
slots = J(HERE / "item-materia-slots.json")
check("slot groups sum", sum(len(v) for v in slots["groups"].values()) == slots["itemsWithSlotsOrCol87"])
check("sample: 秘銀頭冠（綠松石） 2800 has 2 slots, 彌達斯治癒長衣 14600 has 2 slots without col87", 2800 in slots["groups"]["slots=2,col87=1"] and 14600 in slots["groups"]["slots=2,col87=0"])
addon = J(HERE / "addon-texts.json")["rows"]
check("Addon 4400 / 4410 / 499 verbatim", addon["4400"] == "精製魔晶石" and addon["4410"] == "精煉度未達到100%的裝備無法進行精製。" and addon["499"] == "精煉度")
uq = J(HERE / "unlock-quests.json")
for q in uq["quests"]:
    sq = J(ROOT / f"data/story/quests/quests/{q['questId']}.json")
    check(f"quest {q['questId']} name", q["name"] == sq["name"])
    for role in ("issuer", "target"):
        if q[role]:
            found = False
            for t in (129, 131, 133, 141, 212):
                f = ROOT / f"data/original-client/npcs/{t}.json"
                if f.exists() and any(x["enpcBaseId"] == q[role]["enpcBaseId"] and x["name"] == q[role]["name"] for x in J(f)["npcs"]):
                    found = True
            check(f"quest {q['questId']} {role} {q[role]['name']} is placed in an npcs file", found)
check("66176 listener 5010000 present", any(l[0] == 5010000 for s in next(q for q in uq["quests"] if q["questId"] == 66176)["listeners"] for l in s["listeners"]))
playable = {q["questId"] for q in J(ROOT / "data/original-client/quests/playable.json")["quests"]}
check("only 65808 is in playable.json", [q["questId"] for q in uq["quests"] if q["questId"] in playable] == [65808])
served = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=[^{]*\{([^}]*)\}", (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8")).group(1)))
expected = {"guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-var-sync", "quest-battle", "event-abort-cleanup"}
front = (ROOT / "work/original-client-run/event_flow.py").read_text("utf8")
decl = re.search(r"(?m)^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]*\})", front)
check("front and rules capability snapshot", decl and ast.literal_eval(decl.group(1)) == served == expected, served)
check("recorded capability snapshot", all(cap in uq["label"] for cap in expected))
def disabled(candidate):
    return all(candidate.get(k) is False for k in ("enabled", "registered", "live"))

d25 = J(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"][0]
for qid in (66174, 66999):
    c = J(HERE / f"candidates/{qid}.json")
    d = c["definition"]
    check(f"candidate {qid} disabled", disabled(c) and qid not in playable and d["questId"] == qid)
    for flag in ("enabled", "registered", "live"):
        check(f"reject {qid} {flag}", not disabled(dict(c, **{flag: True})))
    check(f"candidate {qid} top-level keys equal e25d entry", set(d) == set(d25), set(d) ^ set(d25))
    check(f"candidate {qid} step keys equal", all(set(s) == set(d25["steps"][0]) for s in d["steps"]))
    check(f"candidate {qid} capabilities all served", set(d["capabilities"]) <= served)
    check(f"candidate {qid} routeOrder not invented", d["routeOrder"] is None)
reg = J(HERE / "register.json")
check("register empty", reg.get("enabled") is False and reg.get("register") == [])
check("registered paths equal local evidence only", {p["path"] for p in reg["data"]} ==
      {p.relative_to(HERE.parents[2]).as_posix() for p in HERE.rglob("*.json") if p.name != "register.json"})
if fails:
    print("FAIL", len(fails), "of", n)
    for f in fails:
        print(" -", f)
    sys.exit(1)
print(f"OK {n} checks")
