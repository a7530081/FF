"""Re-runnable checker for out/msq-2.0-plan.json.

Independent of the builder: names and ids are re-read from the installed TC EXD sheets with tools/job_audit/local_excel.read_sheet(row_ids=...)
(a different reader than the builder's tools/story/_msq_schema.py), Level rows and QuestBattle through the pinned schemas.
Run: python -I -B check_msq.py   -> prints failures=N and writes out/check-result.json
"""
import sys
sys.path.insert(0, "D:/Download/remake/work/lane-msq")
import collections, json  # noqa: E402
from common import *  # noqa: E402,F403
import local_excel as LE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
plan = jload(OUT / "msq-2.0-plan.json")
fails, warns, counts = [], [], collections.Counter()


def fail(msg):
    fails.append(msg)


def warn(msg):
    warns.append(msg)


# ---------------------------------------------------------------- collect references
refs = collections.defaultdict(dict)          # sheet -> id -> list of (where, claimed name)


def ref(sheet, i, name, where):
    if i is None:
        return
    refs[sheet].setdefault(i, []).append((where, name))


for q in plan["quests"]:
    w = "quest %d" % q["questId"]
    ref("Quest", q["questId"], q["name"], w)
    for p in q["requirements"]["previous"]:
        ref("Quest", p["id"], p["name"], w + " prerequisite")
    for n, nn in zip(q["unlocksNext"]["quests"], q["unlocksNext"]["names"]):
        ref("Quest", n, nn, w + " unlocksNext")
    for who in ("issuer", "receiver"):
        ref("ENpc", q[who]["id"], q[who]["name"], w + " " + who)
    for s in q["steps"]:
        ws = "%s seq %s" % (w, s["seq"])
        for t in s["targets"]:
            sheet = {"enpc": "ENpc", "eobj": "EObjName", "aetheryte": "Aetheryte"}[t["kind"]]
            ref(sheet, t["id"], t["name"], ws + " target")
        for t in s["presentActors"]:
            ref({"enpc": "ENpc", "eobj": "EObjName"}[t["kind"]], t["id"], t["name"], ws + " present")
        for k in s["kills"]:
            if k["bnpcNameId"]:
                ref("BNpcName", k["bnpcNameId"], k["name"], ws + " kill")
        for h in s["handOverItems"]:
            ref("EventItem", h["eventItemId"], h["name"], ws + " hand-over")
        for m in s["scenes"]["interactions"]:
            for t in m["tradeItems"]:
                ref("EventItem", t["eventItemId"], t["name"], ws + " scene trade")
        for i, n in zip((s.get("emote") or {}).get("ids", []), (s.get("emote") or {}).get("names", [])):
            ref("Emote", i, n, ws + " emote")
        for d in s.get("duty") or []:
            ref("CFC", d["cfcId"], d["name"], ws + " duty")
    for i in q["rewards"]["items"] + q["rewards"]["choiceItems"]:
        ref("Item", i["itemId"], i["name"], w + " reward")
    for u in q["rewards"]["unlocks"]:
        if u["kind"] == "emote":
            ref("Emote", u["id"], u["name"], w + " emote reward")
        if u["kind"] == "duty":
            ref("CFC", u["cfcId"], u["name"], w + " duty unlock")
        if u["kind"] == "aetheryte":
            ref("Aetheryte", u["aetheryteId"], u["name"], w + " aetheryte unlock")

# ---------------------------------------------------------------- names against the sheets (local_excel)
SHEETNAME = {"Quest": "Quest", "ENpc": "ENpcResident", "BNpcName": "BNpcName", "EObjName": "EObjName", "EventItem": "EventItem", "Item": "Item",
             "Emote": "Emote", "CFC": "ContentFinderCondition", "Aetheryte": "Aetheryte"}
BLANK_OK = {"ENpc", "EObjName"}          # ENpcResident / EObjName rows with a blank name exist in the sheet (generic actors, invisible triggers); the plan must then carry name null
place = LE.read_sheet(EXD, "PlaceName", None)
PLACE = {k: v["Column0"] for k, v in place.rows.items()}
for key, sheetname in SHEETNAME.items():
    ids = set(refs[key])
    if not ids:
        continue
    sh = LE.read_sheet(EXD, sheetname, None, row_ids=ids)
    for i, uses in refs[key].items():
        row = sh.rows.get(i)
        counts["id-checked:" + key] += 1
        if row is None:
            fail("%s id %s does not exist in %s (%s)" % (key, i, sheetname, uses[0][0]))
            continue
        if key == "Aetheryte":
            real = PLACE.get(row["Column14"]) or None     # Aetheryte.PlaceName = Column14 in local_excel header order (row 2 -> 52, row 9 -> 40, both PlaceName city ids)
        else:
            real = row["Column0"] or None
        for where, claimed in uses:
            counts["name-checked:" + key] += 1
            if (claimed or None) != real:
                if real is None and key in BLANK_OK:
                    fail("%s %s: sheet name blank but plan has %r (%s)" % (key, i, claimed, where))
                else:
                    fail("%s %s: plan name %r != sheet %r (%s)" % (key, i, claimed, real, where))
        if real is None:
            if key in BLANK_OK:
                counts["blank-in-sheet:" + key] += 1
            else:
                fail("%s id %s has a blank sheet name" % (key, i))

# ---------------------------------------------------------------- Level rows (positions/territory) and TerritoryType
level_claims = {}
for q in plan["quests"]:
    for who in ("issuer", "receiver"):
        t = q[who]
        if t.get("levelRow") and t.get("position") and t["positionTag"].startswith("sheet"):
            level_claims[t["levelRow"]] = (t["territory"], t["position"], "quest %d %s" % (q["questId"], who))
    for s in q["steps"]:
        for t in s["targets"]:
            if t.get("levelRow") and t.get("position") and t["positionTag"].startswith("sheet"):
                level_claims[t["levelRow"]] = (t["territory"], t["position"], "quest %d seq %s" % (q["questId"], s["seq"]))
        for k in s["kills"]:
            p = k.get("questSpawnPoint")
            if p and p.get("levelRow"):
                level_claims[p["levelRow"]] = (k["territory"], p["position"], "quest %d kill" % q["questId"])
lv = S.read(EXD, "Level", LEVEL_SCHEMA, rows=set(level_claims))
for lr, (terr, pos, where) in level_claims.items():
    counts["level-checked"] += 1
    r = lv.get(lr)
    if not r:
        fail("Level row %s missing (%s)" % (lr, where))
        continue
    if r["Territory"] != terr:
        fail("Level row %s territory %s != plan %s (%s)" % (lr, r["Territory"], terr, where))
    if max(abs(r["X"] - pos[0]), abs(r["Y"] - pos[1]), abs(r["Z"] - pos[2])) > 0.01:
        fail("Level row %s position differs (%s)" % (lr, where))
tt = LE.read_sheet(EXD, "TerritoryType", None)
tids = {t for q in plan["quests"] for t in q["territories"]}
for t in tids:
    counts["territory-checked"] += 1
    if t not in tt.rows:
        fail("territory %s not in TerritoryType" % t)

# ---------------------------------------------------------------- quest battles
qbs = S.read(EXD, "QuestBattle", SD / "QuestBattle.yml", want={"Quest"})
cat = {x["id"]: x for x in jload(ROOT / "data/original-client/catalogue/msq.json")["quests"]}
CFCC = {k: v["Content"] for k, v in S.read(EXD, "ContentFinderCondition", SD / "ContentFinderCondition.yml", want={"Content"}).items()}
for q in plan["quests"]:
    for b in q["questBattles"]:
        counts["questbattle-checked"] += 1
        r = qbs.get(b["questBattleId"])
        if r is None:
            ce = [x for x in cat.get(q["questId"], {}).get("questBattles", []) if x.get("arg") == b["questBattleId"]]
            if ce and CFCC.get(ce[0]["cfc"]) == b["questBattleId"]:
                warn("QuestBattle %s (quest %d): not a row of the exported QuestBattle sheet; it is ContentFinderCondition %s .Content (%s)" % (b["questBattleId"], q["questId"], ce[0]["cfc"], ce[0].get("cfcName")))
            else:
                fail("QuestBattle %s not in sheet and not a CFC.Content value (quest %d)" % (b["questBattleId"], q["questId"]))
        elif r["Quest"] != q["questId"]:
            warn("QuestBattle %s sheet Quest=%s differs from quest %d (linked via script parameter)" % (b["questBattleId"], r["Quest"], q["questId"]))

# ---------------------------------------------------------------- structure, tags, ordering
KINDS = {"accept", "report", "talk", "kill", "interact-eobj", "hand-over", "quest-battle", "duty-entry", "wait-at-location", "enter-area", "investigate", "emote", "attune-aetheryte", "unknown"}
ids = {q["questId"] for q in plan["quests"]}
core = [q for q in plan["quests"] if q["scope"].startswith("2.0")]
if len(core) != 219:
    fail("expected 219 core quests (218 + 66060), got %d" % len(core))
for q in plan["quests"]:
    w = "quest %d" % q["questId"]
    for key in ("name", "level", "requirements", "issuer", "receiver", "steps", "rewards", "capabilities", "territories", "unlocksNext"):
        if key not in q:
            fail("%s: missing key %s" % (w, key))
    if q["steps"][0]["kind"] != "accept":
        fail("%s: first step is not accept" % w)
    if q["steps"][-1]["seq"] != 255 or q["steps"][-1]["kind"] != "report":
        fail("%s: last step is not report/255" % w)
    for s in q["steps"]:
        counts["steps"] += 1
        if s["kind"] not in KINDS:
            fail("%s seq %s: unknown kind %s" % (w, s["seq"], s["kind"]))
        for k in s["kills"]:
            if not k["nameTag"] or not k["countTag"]:
                fail("%s seq %s: kill without tags" % (w, s["seq"]))
            if k["bnpcNameId"] and not k["name"]:
                fail("%s seq %s: BNpcName %s has no name" % (w, s["seq"], k["bnpcNameId"]))
        for t in s["targets"]:
            if "positionTag" not in t or "nameTag" not in t:
                fail("%s seq %s: target %s without tags" % (w, s["seq"], t["id"]))
        if s["status"] not in ("resolved", "partial", "unresolved"):
            fail("%s seq %s: bad status" % (w, s["seq"]))
        if s["status"] == "resolved" and s["missing"]:
            fail("%s seq %s: resolved with missing fields" % (w, s["seq"]))
    for p in q["requirements"]["previous"]:
        if q["scope"].startswith("2.0") and p["id"] not in ids and q["requirements"]["previousJoin"] != "any":
            fail("%s: prerequisite %d is not in the plan" % (w, p["id"]))
    if q["scope"].startswith("2.0") and q["requirements"]["previous"] and q["requirements"]["previousJoin"] == "any" and not any(p["id"] in ids for p in q["requirements"]["previous"]):
        fail("%s: no prerequisite (join any) is in the plan" % w)
for city, r in plan["cityRoutes"].items():
    pos = {x: i for i, x in enumerate(r)}
    for qid in r:
        q = next(x for x in plan["quests"] if x["questId"] == qid)
        pv = [p["id"] for p in q["requirements"]["previous"] if p["id"] in pos]
        if q["requirements"]["previousJoin"] == "all" or q["requirements"]["previousJoin"] == "AND":
            for p in pv:
                if pos[p] > pos[qid]:
                    fail("route %s: %d before its prerequisite %d" % (city, qid, p))
        elif pv and not any(pos[p] < pos[qid] for p in pv):
            fail("route %s: %d has no earlier prerequisite" % (city, qid))
    counts["route-quests:" + city] = len(r)
if 66060 not in plan["cityRoutes"]["uldah"] or 70058 not in plan["cityRoutes"]["uldah"]:
    fail("66060/70058 missing from the Ul'dah route")
# catalogue cross-check
cat = {x["id"]: x for x in jload(ROOT / "data/original-client/catalogue/msq.json")["quests"]}
for q in core:
    if q["questId"] in cat and cat[q["questId"]]["level"] != q["level"]:
        fail("quest %d level %s != catalogue %s" % (q["questId"], q["level"], cat[q["questId"]]["level"]))
# Quest sheet level (ClassJobLevel[0]) through the pinned schema
ql = S.read(EXD, "Quest", QUEST_SCHEMA, rows={q["questId"] for q in plan["quests"]}, want={"ClassJobLevel[0]", "Name"})
for q in plan["quests"]:
    counts["level-sheet-checked"] += 1
    if ql[q["questId"]]["ClassJobLevel[0]"] != q["level"]:
        fail("quest %d level %s != Quest sheet %s" % (q["questId"], q["level"], ql[q["questId"]]["ClassJobLevel[0]"]))

res = {"failures": len(fails), "warnings": len(warns), "counts": dict(counts), "failureList": fails[:200], "warningList": warns[:100]}
jdump(res, OUT / "check-result.json")
print("checked", dict(counts))
print("failures=%d warnings=%d" % (len(fails), len(warns)))
for f in fails[:25]:
    print("FAIL", f)
for f in warns[:10]:
    print("WARN", f)
