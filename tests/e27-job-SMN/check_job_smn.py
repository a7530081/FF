"""Checker for the job-SMN lane data (data/original-client/quests/e27-job-SMN). Stdlib only, read-only.
Run from anywhere: python tests/e27-job-SMN/check_job_smn.py [repo_root]
Engineering check of data consistency against the existing sheets-derived files; it says nothing about client behaviour."""
import json, os, subprocess, sys, tempfile

root = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
Q = os.path.join(root, "data/original-client/quests")
E = sys.argv[2] if len(sys.argv) > 2 else os.path.join(Q, "e27-job-SMN")  # optional override: directory holding the generated files (pre-apply test)
fails = []


def ok(cond, msg):
    if not cond:
        fails.append(msg)


def load(p):
    with open(p, encoding="utf8") as f:
        return json.load(f)


cls = {q["questId"]: q for q in load(os.path.join(Q, "class-ACN-SMN-SCH.json"))["quests"]}
order = load(os.path.join(Q, "class-ACN-SMN-SCH.json"))["order"]
defs = {q["questId"]: q for q in load(os.path.join(Q, "definitions-e25d.json"))["quests"]}
cov = {q["questId"]: q for q in load(os.path.join(Q, "coverage-arr-e25d.json"))["quests"]}
play = {q["questId"] for q in load(os.path.join(Q, "playable.json"))["quests"]}
from pathlib import Path
import re
ROOT = Path(root)
src = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding="utf8")
SERVED = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", src, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
rules = set(re.findall(r'"([^"]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", cs).group(1)))
if not SERVED or rules != SERVED:
    raise SystemExit("front and rules capability lists disagree")
served = SERVED

index = load(os.path.join(E, "index.json"))
register = load(os.path.join(E, "register.json"))
ids = [q["questId"] for q in index["quests"]]
ok(len(ids) == len(set(ids)) == index["count"], "index count/uniqueness")

# completeness: every SMN job quest and every ACN class quest of Lv20-30 is present
smn = {o["questId"] for o in order if o["abbr"] == "SMN"}
acn = {o["questId"] for o in order if o["abbr"] == "ACN" and 20 <= o["level"] <= 30}
ok(smn <= set(ids), "missing SMN job quests: %s" % sorted(smn - set(ids)))
ok(acn <= set(ids), "missing ACN Lv20-30 quests: %s" % sorted(acn - set(ids)))

ARRANGE = 0
for qid in ids:
    p = os.path.join(E, "%d.json" % qid)
    ok(os.path.exists(p), "no file for %d" % qid)
    if not os.path.exists(p):
        continue
    o = load(p)
    d, c, v = defs[qid], cls[qid], cov[qid]
    df = o["definition"]
    ok(df["questId"] == qid and df["name"] == c["name"] == d["name"], "%d name/id" % qid)
    ok(df["level"] == c["level"], "%d level" % qid)
    ok(df["requirements"]["previous"] == [x["id"] for x in c["requirements"]["previousQuests"]], "%d previous differs from class sheet" % qid)
    ok(df["issuer"]["name"] == c["issuer"]["name"] and df["receiver"]["name"] == c["receiver"]["name"], "%d issuer/receiver" % qid)
    ok([s["seq"] for s in o["steps"]] == [s["seq"] for s in d["steps"]], "%d step seq list" % qid)
    ok(o["steps"][-1]["seq"] == 255 and o["steps"][-1]["type"] == "report", "%d last step is not the 255 report" % qid)
    ra = o["rewards"]["action"]
    ok((ra or {}).get("id") == (c["rewards"]["action"] or {}).get("id"), "%d reward action" % qid)
    ok(o["rewards"]["expFactor"] == c["rewards"]["expFactor"], "%d expFactor" % qid)
    ok(sorted(x["name"] for x in o["rewards"]["items"]) == sorted(x["name"] for x in c["rewards"]["items"]), "%d reward items" % qid)
    # quest battles / instances agree with the definition
    ok([b["questBattleId"] for b in o["questBattles"]] == [b["questBattleId"] for b in d["questBattles"]], "%d quest battle ids" % qid)
    ok([i["cfcId"] for i in o["instances"]] == [i["cfcId"] for i in d["instances"]], "%d instance ids" % qid)
    for b in o["questBattles"]:
        ok(b.get("file") is not None, "%d quest battle %s has no file" % (qid, b["questBattleId"]))
        ok("reference candidate only" in b.get("labels", {}).get("names", ""), "%d QB names must be labelled reference candidate" % qid)
    # capability honesty
    inv = o["inventory"]
    ok(inv["servedCapabilities"] == sorted(served), "%d stale served set" % qid)
    for qb in d["questBattles"]:
        ok(f"OPEN: QB {qb['questBattleId']} entry and completion unverified" in inv["blockers"], "%d missing battle hold" % qid)
    ok(inv["capabilities"] == v["capabilities"], "%d capabilities differ from coverage" % qid)
    ok(inv["unservedCapabilities"] == [x for x in v["capabilities"] if x not in served], "%d unserved caps" % qid)
    ok(inv["alreadyInPlayableJson"] == (qid in play), "%d playable flag" % qid)
    ok(qid not in register["register"], "%d registered although held" % qid) if (inv["unservedCapabilities"] or inv["blockers"]) else None
    ok(o["status"].startswith("inventory-only"), "%d status label" % qid)
    ARRANGE += 1

# register rules: registered ids must have no unserved capability, no blocker, not already listed
ok(register["register"] == [], "SMN register must remain empty")
for qid in register["register"]:
    inv = load(os.path.join(E, "%d.json" % qid))["inventory"]
    ok(not inv["unservedCapabilities"] and not inv["blockers"] and not inv["alreadyInPlayableJson"], "%d illegal register entry" % qid)
ok(set(register["register"]) == set(register["computedRegistrable"]), "register differs from computedRegistrable")
ok({h["questId"] for h in register["held"]} | set(register["computedRegistrable"]) == set(ids), "held + registrable != all ids")

# determinism: the builder regenerates the same bytes (CRLF/LF-insensitive)
def same_text(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read().replace(b"\r\n", b"\n") == fb.read().replace(b"\r\n", b"\n")

tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "e27-job-SMN", "build_job_smn.py")
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", tools, root, tmp], check=True, stdout=subprocess.DEVNULL)
    regen = os.path.join(tmp, "data/original-client/quests/e27-job-SMN")
    for n in sorted(os.listdir(regen)):
        # compare bytes with line endings normalised: git apply under core.autocrlf=true writes CRLF
        ok(os.path.exists(os.path.join(E, n)) and same_text(os.path.join(regen, n), os.path.join(E, n)), "regenerated %s differs" % n)
    ok(sorted(os.listdir(regen)) == sorted(os.listdir(E)), "file set differs from regenerated")

if fails:
    print("FAIL (%d):" % len(fails))
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("OK: %d quest files, %d held, %d registrable" % (ARRANGE, len(register["held"]), len(register["register"])))
