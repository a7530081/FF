"""lane-jobquests checker.  Re-reads the installed TC sheets with a DIFFERENT reader (tools/story/_msq_schema) than the builder
(tools/job_audit/local_excel for ClassJob/Action/Trait/ClassJobCategory) and verifies names verbatim, ids resolve, the macro marker is
absent, the loader contract of Reimagined.Runs.QuestCatalog.Load holds and the unlock rules agree with the plan files.
Run: python -I -B check_jobquests.py      -> prints counts and failures; exit 1 when failures > 0.  Writes out/check-result.json only."""
import sys, json, glob, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
sys.path.insert(0, str(ROOT / "tools/story"))
sys.stdout.reconfigure(encoding="utf-8")
import _msq_schema as S  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
UI8 = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"]
QS = S.read(EXD, "Quest", ROOT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
            want={"Name", "PreviousQuest", "ActionReward", "ClassJobUnlock", "ClassJobLevel[0]", "OtherReward"})
ENPC = S.read(EXD, "ENpcResident", ROOT / "tools/engine_route/town_schemas/ENpcResident.yml", want={"Singular"})
BNPC = S.read(EXD, "BNpcName", None, want={"Column0"})
EOBJ = S.read(EXD, "EObjName", None, want={"Column0"})
ITEM = S.read(EXD, "Item", None, want={"Column9"})
EITEM = S.read(EXD, "EventItem", None, want={"Column0"})
ACTION = S.read(EXD, "Action", None, want={"Column0"})
TRAIT = S.read(EXD, "Trait", None, want={"Column0"})
CLASSJOB = S.read(EXD, "ClassJob", None)

fails = []
counts = {}


def fail(m):
    fails.append(m)


def cnt(k, n=1):
    counts[k] = counts.get(k, 0) + n


def nm(table, key, field):
    r = table.get(key)
    return r[field] if r else None


def check_name(kind, table, field, ident, name, where):
    cnt("name-checks:" + kind)
    got = nm(table, ident, field)
    if got is None:
        fail("%s: %s id %s does not resolve" % (where, kind, ident)); return
    if got != name:
        fail("%s: %s %s name %r != sheet %r" % (where, kind, ident, name, got))
    if "〔" in (name or "") or "〕" in (name or ""):
        fail("%s: %s %s name carries the unresolved-macro marker" % (where, kind, ident))


plan_files = sorted(glob.glob(str(OUT / "jobquests-*.json")))
all_q = {}
for f in plan_files:
    d = json.load(open(f, encoding="utf8"))
    for q in d["quests"]:
        if q["questId"] in all_q:
            fail("quest %s appears in two plan files" % q["questId"])
        all_q[q["questId"]] = q
        w = "quest %s %s" % (q["questId"], q["name"])
        check_name("Quest", QS, "Name", q["questId"], q["name"], w)
        # loader contract (src/Reimagined.Runs/ClientQuests.cs QuestCatalog.Load)
        for key in ("questId", "name", "level", "requirements", "issuer", "receiver", "steps", "rewards"):
            if key not in q:
                fail("%s: missing %s" % (w, key))
        rq = q["requirements"]
        for key in ("categoryName", "previous", "previousJoin"):
            if key not in rq:
                fail("%s: requirements.%s missing" % (w, key))
        for role in ("issuer", "receiver"):
            a = q[role]
            if not a or not isinstance(a.get("enpcBaseId"), int):
                fail("%s: %s has no enpcBaseId" % (w, role)); continue
            if a.get("kind") == "EObj":
                check_name("EObjName", EOBJ, "Column0", a["enpcBaseId"], a["name"], w + " " + role)
            else:
                check_name("ENpcResident", ENPC, "Singular", a["enpcBaseId"], a["name"], w + " " + role)
        for p in rq["previous"]:
            if p not in QS:
                fail("%s: previous quest %s does not resolve" % (w, p))
        for pn in rq.get("previousNamed", []):
            check_name("Quest(prev)", QS, "Name", pn["id"], pn["name"], w)
        if QS[q["questId"]]["ClassJobLevel[0]"] != q["level"]:
            fail("%s: level %s != sheet %s" % (w, q["level"], QS[q["questId"]]["ClassJobLevel[0]"]))
        for s in q["steps"]:
            for key in ("seq", "type", "targetEnpc", "kills"):
                if key not in s:
                    fail("%s step: missing %s" % (w, key))
            for t in s["targetEnpc"]:
                if not isinstance(t.get("enpcBaseId"), int):
                    fail("%s seq %s: target without id" % (w, s["seq"])); continue
                check_name("ENpcResident", ENPC, "Singular", t["enpcBaseId"], t["name"], "%s seq %s target" % (w, s["seq"]))
            for e in s.get("targetEobj", []):
                if e.get("name"):
                    check_name("EObjName", EOBJ, "Column0", e["eobjBaseId"], e["name"], "%s seq %s eobj" % (w, s["seq"]))
            for k in s["kills"] + s.get("killsUnbound", []):
                if k.get("bnpcNameId"):
                    check_name("BNpcName", BNPC, "Column0", k["bnpcNameId"], k["name"], "%s seq %s kill" % (w, s["seq"]))
            for k in s["kills"]:
                if k["counter"] not in UI8:
                    fail("%s seq %s: bound kill with counter %r" % (w, s["seq"], k["counter"]))
                if not isinstance(k["bnpcNameId"], int) or k["qty"] < 1:
                    fail("%s seq %s: bad kill entry" % (w, s["seq"]))
            for h in s.get("handOver", []):
                for i, n in zip(h["eventItemIds"], h["names"]):
                    check_name("EventItem", EITEM, "Column0", i, n, "%s seq %s hand-over" % (w, s["seq"]))
        rw = q["rewards"]
        for lst in ("items", "optionalItems"):
            for i in rw[lst]:
                check_name("Item", ITEM, "Column9", i["itemId"], i["name"], "%s reward %s" % (w, lst))
        for a in rw["actionRewards"]:
            check_name("Action", ACTION, "Column0", a["actionId"], a["name"], w + " actionReward")
        for t in rw["traitRewards"]:
            check_name("Trait", TRAIT, "Column0", t["traitId"], t["name"], w + " traitReward")
        # reward actions vs the quest row
        ar = QS[q["questId"]]["ActionReward"]
        if ar and ar not in [a["actionId"] for a in rw["actionRewards"]]:
            fail("%s: Quest.ActionReward %s missing from actionRewards" % (w, ar))
        cj = rw.get("unlocksClassJobAsClass")
        if cj and QS[q["questId"]]["ClassJobUnlock"] != cj["classJob"]:
            fail("%s: ClassJobUnlock %s != sheet %s" % (w, cj["classJob"], QS[q["questId"]]["ClassJobUnlock"]))
        # Python mirror of QuestCatalog.Load (every GetInt32/GetInt64/GetString/EnumerateArray the C# reads) and of the keys event_flow.QuestPlans indexes
        def isint(v):
            return isinstance(v, int) and not isinstance(v, bool)
        if not (isint(q["questId"]) and isinstance(q["name"], str) and isint(q["level"])):
            fail("%s: loader: questId/name/level types" % w)
        if not (isinstance(rq["categoryName"], str) and isinstance(rq["previousJoin"], str) and all(isint(p) for p in rq["previous"])):
            fail("%s: loader: requirements types" % w)
        if rq.get("startClassJobId") is not None and not isint(rq["startClassJobId"]):
            fail("%s: loader: startClassJobId type" % w)
        seqs = [s["seq"] for s in q["steps"]]
        if not all(isint(x) for x in seqs):
            fail("%s: loader: step seq not an int (%s)" % (w, seqs))
        if len(set(seqs)) != len(seqs):
            fail("%s: duplicate step seq %s" % (w, seqs))
        if seqs != sorted(seqs, key=lambda x: (x == 255, x)):
            fail("%s: step seqs not in sheet order (255 last): %s" % (w, seqs))
        for s in q["steps"]:
            if not isinstance(s["type"], str) or not isinstance(s["targetEnpc"], list) or not isinstance(s["kills"], list):
                fail("%s seq %s: loader: step shapes" % (w, s["seq"]))
            for t in s["targetEnpc"]:
                if not isint(t["enpcBaseId"]):
                    fail("%s seq %s: targetEnpc id" % (w, s["seq"]))
            for k in s["kills"]:
                if not (isint(k["bnpcNameId"]) and isinstance(k["name"], str) and isint(k["qty"]) and isinstance(k["counter"], str)):
                    fail("%s seq %s: loader: kill types" % (w, s["seq"]))
            # QuestPlans (event_flow.py): step.scenes / step.interactions[].completesStep, actorId, playPlan[].scene
            for it in s.get("interactions", []):
                if not (isint(it["actorId"]) and isinstance(it["completesStep"], bool) and all(isint(p["scene"]) for p in it["playPlan"])):
                    fail("%s seq %s: QuestPlans interaction shape" % (w, s["seq"]))
            for sc in s.get("scenes", []):
                if not (isint(sc["scene"]) and all(k in sc for k in ("offer", "accepted", "reward", "completed"))):
                    fail("%s seq %s: QuestPlans scene shape" % (w, s["seq"]))
        if not (isint(q["rewards"]["gil"]) and isint(q["rewards"]["expFactor"]) and all(isint(i["itemId"]) and isint(i["count"]) for i in q["rewards"]["items"] + q["rewards"]["optionalItems"])):
            fail("%s: loader: rewards types" % w)
        for qb in q.get("questBattles", []):
            if not isint(qb["questBattleId"]):
                fail("%s: questBattle id" % w)
        if any(s["type"] == "quest-battle" and s["seq"] is None for s in q["steps"]):
            fail("%s: pseudo quest-battle step with null seq left in steps" % w)
        if q["playableNow"] != (not q["blockedBy"]):
            fail("%s: playableNow inconsistent with blockedBy" % w)
        for b in q["blockedBy"]:
            if b not in q["capabilities"]:
                fail("%s: blocker %s not in capabilities" % (w, b))
cnt("quests", len(all_q))
for f in plan_files:
    d = json.load(open(f, encoding="utf8"))
    for k, v in d.get("aliases", {}).items():
        if not (k.isdigit() and all(isinstance(x, int) for x in v)):
            fail("%s: alias entry %r malformed" % (Path(f).name, k))
    cnt("plan-files")

# coverage: every quest of the existing class/job files is present
for f in glob.glob(str(ROOT / "data/original-client/quests/class-*.json")):
    for o in json.load(open(f, encoding="utf8"))["order"]:
        if o["questId"] not in all_q:
            fail("quest %s (%s) of %s missing from the plan files" % (o["questId"], o["name"], Path(f).name))

# unlock rules
R = json.load(open(OUT / "unlock-rules.json", encoding="utf8"))
for b in R["baseClasses"]:
    cj = b["classJob"]
    row = CLASSJOB[cj]
    if row["Column1"] != b["abbr"] or row["Column0"] != b["nameTC"]:
        fail("base class %s: name/abbr mismatch with ClassJob sheet" % b["abbr"])
    g = b["guildJoinQuest"]
    if not g:
        fail("base class %s: no guild-join quest" % b["abbr"]); continue
    check_name("Quest", QS, "Name", g["id"], g["name"], "guild-join " + b["abbr"])
    if QS[g["id"]]["ClassJobUnlock"] != cj:
        fail("guild-join %s: sheet ClassJobUnlock %s != %s" % (g["id"], QS[g["id"]]["ClassJobUnlock"], cj))
    for u in b["classJobUnlockQuests"]:
        if QS[u["id"]]["ClassJobUnlock"] != cj:
            fail("class unlock quest %s does not unlock class %s" % (u["id"], cj))
    if b["starterWeapon"]:
        check_name("Item", ITEM, "Column9", b["starterWeapon"]["itemId"], b["starterWeapon"]["name"], "starter weapon " + b["abbr"])
    cnt("base-classes")
for j in R["jobs"] + R["laterJobs"]:
    row = CLASSJOB[j["classJob"]]
    w = "job " + j["abbr"]
    if row["Column1"] != j["abbr"] or row["Column0"] != j["nameTC"]:
        fail("%s: name/abbr mismatch" % w)
    uq = j["unlockQuest"]["id"]
    check_name("Quest", QS, "Name", uq, j["unlockQuest"]["name"], w)
    # the unlock quest id and soul crystal id must appear among the S-reader ClassJob row values (different reader, column names unknown)
    vals = list(row.values())
    if uq not in vals:
        fail("%s: unlock quest %s not found in ClassJob row (S reader)" % (w, uq))
    sc = j["soulCrystal"]["itemId"]
    if sc not in vals:
        fail("%s: soul crystal %s not found in ClassJob row (S reader)" % (w, sc))
    check_name("Item", ITEM, "Column9", sc, j["soulCrystal"]["name"], w + " soul crystal")
    if "之證" not in j["soulCrystal"]["name"]:
        fail("%s: soul crystal name has no 之證" % w)
    if uq in all_q:
        if sc not in [i["itemId"] for i in all_q[uq]["rewards"]["items"]] and not all_q[uq]["rewards"]["otherReward"]:
            fail("%s: unlock quest rewards neither crystal item nor OtherReward" % w)
    else:
        fail("%s: unlock quest %s is not in the plan files" % (w, uq))
    cnt("jobs")
for g in R["questGrantedActions"]:
    check_name("Action", ACTION, "Column0", g["actionId"], g["name"], "granted action")
    check_name("Quest", QS, "Name", g["quest"]["id"], g["quest"]["name"], "granted action quest")
    if g["quest"]["inPlanFiles"]:
        have = [a["actionId"] for a in all_q[g["quest"]["id"]]["rewards"]["actionRewards"]]
        if g["actionId"] not in have:
            fail("granted action %s not in plan quest %s actionRewards" % (g["actionId"], g["quest"]["id"]))
    cnt("granted-actions")
for t in R["questGrantedTraits"]:
    check_name("Trait", TRAIT, "Column0", t["traitId"], t["name"], "granted trait")
    cnt("granted-traits")
# unlock-rule actions per ARR quest equal the plan files'
n_plan = sum(len(q["rewards"]["actionRewards"]) for q in all_q.values())
n_rules = len([g for g in R["questGrantedActions"] if g["quest"]["inPlanFiles"]])
if n_plan != n_rules:
    fail("action reward count mismatch plan %d vs rules %d" % (n_plan, n_rules))
cnt("action-rewards-in-plan-files", n_plan)

res = dict(failures=len(fails), failureList=fails[:200], counts=counts)
json.dump(res, open(OUT / "check-result.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(json.dumps(counts, ensure_ascii=False))
print("failures", len(fails))
for m in fails[:60]:
    print(" -", m)
sys.exit(1 if fails else 0)
