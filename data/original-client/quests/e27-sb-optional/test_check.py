"""Plain-assert tests for check.py (lane c5-sb-optional). Writes only to a temporary folder of the OS.
Usage: venv python -I -B -X utf8 test_check.py [--root REPO] [--sheets]"""
import json, sys, tempfile, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as K  # noqa: E402

argv = sys.argv[1:]
ROOT = Path(argv[argv.index("--root") + 1]).resolve() if "--root" in argv else HERE.parents[3]
SHEETS = "--sheets" in argv
results = []
INV = K.jl(HERE / "inventory.json")["quests"]
REG = K.jl(HERE / "register.json")


def copy_all(td):
    for f in HERE.glob("*.json"):
        shutil.copy(f, td / f.name)
    (td / "scenes").mkdir(exist_ok=True)
    for f in (HERE / "scenes").glob("*.json"):
        shutil.copy(f, td / "scenes" / f.name)


def run(name, mutate=None, expect_ok=False, sheets=False):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        copy_all(td)
        if mutate:
            reg = K.jl(td / "register.json"); inv = K.jl(td / "inventory.json")
            mutate(reg, inv, td)
            json.dump(reg, open(td / "register.json", "w", encoding="utf-8"), ensure_ascii=False)
            json.dump(inv, open(td / "inventory.json", "w", encoding="utf-8"), ensure_ascii=False)
        probs = K.check(ROOT, td, sheets)
    ok = (not probs) if expect_ok else bool(probs)
    results.append((name, ok, probs[:2]))


def q(inv, qid):
    return next(x for x in inv["quests"] if x["questId"] == qid)


def nr(reg, qid):
    return next(x for x in reg["notRegistered"] if x["questId"] == qid)


def pick(pred):
    return next(x["questId"] for x in INV if pred(x))


def drop_kind(reg, qid, kind):
    b = nr(reg, qid)
    b["blockers"] = [x for x in b["blockers"] if x["kind"] != kind]
    b["blockerKinds"] = sorted({x["kind"] for x in b["blockers"]})


with_terr = pick(lambda x: x["unservedTerritories"])
with_cap = pick(lambda x: x["unservedCapabilities"])
with_kill = pick(lambda x: any(st.get("kills") for st in x["steps"]))
with_del = pick(lambda x: "hand-over-step" in x["tags"])
with_exp = pick(lambda x: x["level"] > 60)
with_sys = pick(lambda x: x["systemNeeds"])
with_noend = pick(lambda x: not (x["issuer"] and x["issuer"].get("territoryId")))
with_incomplete = pick(lambda x: not x["stepListComplete"])
draft_id = next(x["questId"] for x in REG["notRegistered"] if x.get("definitionFile"))


def rename(reg, inv, td): q(inv, with_terr)["name"] += "X"
def drop_blockers(reg, inv, td): nr(reg, with_terr)["blockers"] = []; nr(reg, with_terr)["blockerKinds"] = []
def drop_territory_blocker(reg, inv, td): drop_kind(reg, with_terr, "territory")
def drop_system_blocker(reg, inv, td): drop_kind(reg, with_sys, "system")
def drop_noend_blocker(reg, inv, td): drop_kind(reg, with_noend, "no-npc-issuer")
def drop_incomplete_blocker(reg, inv, td): drop_kind(reg, with_incomplete, "incomplete-steps")
def drop_exp_blocker(reg, inv, td): drop_kind(reg, with_exp, "quest-exp-table")


def register_blocked(reg, inv, td):
    x = nr(reg, with_terr)
    reg["notRegistered"].remove(x)
    reg["quests"].append({"questId": with_terr, "name": x["name"]})
    (td / ("%d.json" % with_terr)).write_text("{}", encoding="utf-8")


def drop_scope_id(reg, inv, td): reg["scope"]["ids"] = reg["scope"]["ids"][:-1]
def add_main_id(reg, inv, td): reg["scope"]["ids"].append(67982); reg["scope"]["total"] += 1
def served_lie(reg, inv, td): reg["served"]["territories"] = sorted(reg["served"]["territories"] + [612])
def system_lie(reg, inv, td): reg["systemsChecked"]["beast-tribe-ledger"]["files"] = ["src/Reimagined.Runs/ClientQuests.cs"]


def kill_name(reg, inv, td):
    for st in q(inv, with_kill)["steps"]:
        for k in st.get("kills") or []:
            k["displayName"] = "研究所黑豺"


def cap_lie(reg, inv, td): q(inv, with_cap)["unservedCapabilities"] = []
def missing_quest(reg, inv, td): reg["notRegistered"] = [x for x in reg["notRegistered"] if x["questId"] != with_terr]
def tag_lie(reg, inv, td): q(inv, with_del)["tags"] = [t for t in q(inv, with_del)["tags"] if t != "hand-over-step"] or ["side-quest"]
def main_genre(reg, inv, td): q(inv, with_terr)["genreId"] = 6
def proposal_is_draft(reg, inv, td): reg["proposals"].append({"questId": draft_id})


def draft_unserved(reg, inv, td):
    x = nr(reg, draft_id)
    d = K.jl(td / x["definitionFile"]); d["capabilities"] = d["capabilities"] + ["quest-battle"]
    json.dump(d, open(td / x["definitionFile"], "w", encoding="utf-8"), ensure_ascii=False)


def draft_no_report(reg, inv, td):
    x = nr(reg, draft_id)
    d = K.jl(td / x["definitionFile"]); d["steps"] = [s for s in d["steps"] if s["seq"] != 255]
    json.dump(d, open(td / x["definitionFile"], "w", encoding="utf-8"), ensure_ascii=False)


def draft_missing(reg, inv, td): (td / nr(reg, draft_id)["definitionFile"]).unlink()


def draft_level_row(reg, inv, td):
    x = nr(reg, draft_id)
    d = K.jl(td / x["definitionFile"]); d["receiver"]["position"] = [0.0, 0.0, 0.0]
    json.dump(d, open(td / x["definitionFile"], "w", encoding="utf-8"), ensure_ascii=False)


def ext_short(reg, inv, td):
    p = td / "quest-exp-61-70.json"
    e = K.jl(p); e["expToNext"] = e["expToNext"][:-1]
    json.dump(e, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def ext_value(reg, inv, td):
    p = td / "quest-exp-61-70.json"
    e = K.jl(p); e["scaledQuestXp"][0] += 1
    json.dump(e, open(p, "w", encoding="utf-8"), ensure_ascii=False)


run("current lane data passes", expect_ok=True)
run("negative: a draft with an unserved capability is caught", draft_unserved)
run("negative: a draft without step 255 is caught", draft_no_report)
run("negative: a listed draft file that is missing is caught", draft_missing)
run("negative: renamed quest is caught", rename)
run("negative: blocked quest without blockers is caught", drop_blockers)
run("negative: missing territory blocker is caught", drop_territory_blocker)
run("negative: missing system blocker is caught", drop_system_blocker)
run("negative: missing no-npc-issuer blocker is caught", drop_noend_blocker)
run("negative: missing incomplete-steps blocker is caught", drop_incomplete_blocker)
run("negative: dropping the quest-exp-table blocker of a Lv>60 quest is caught", drop_exp_blocker)
run("negative: registering a quest in an unserved territory is caught", register_blocked)
run("negative: a shorter scope is caught", drop_scope_id)
run("negative: a main-scenario id in scope is caught", add_main_id)
run("negative: a main-scenario genre id in the inventory is caught", main_genre)
run("negative: claiming 612 served is caught", served_lie)
run("negative: claiming a system handler file that is not there is caught", system_lie)
run("negative: a kill display name from a BNpcBase id is caught", kill_name)
run("negative: hiding an unserved capability is caught", cap_lie)
run("negative: a quest missing from the register is caught", missing_quest)
run("negative: a hand-over-step tag that disagrees with the steps is caught", tag_lie)
run("negative: a proposal that is also a draft is caught", proposal_is_draft)
run("negative: a short quest-exp-61-70 table is caught", ext_short)
if SHEETS:
    run("current lane data passes against the TC sheets", expect_ok=True, sheets=True)

    def enpc_name(reg, inv, td):
        q(inv, with_terr)["issuer"]["name"] += "X"
    run("negative (sheets): wrong ENpc name is caught", enpc_name, sheets=True)
    run("negative (sheets): a draft position that is not the Level row is caught", draft_level_row, sheets=True)
    run("negative (sheets): a changed quest-exp-61-70 value is caught", ext_value, sheets=True)

bad = [r for r in results if not r[1]]
for name, ok, p in results:
    print("PASS" if ok else "FAIL", name, "" if ok else p)
print("c5-sb-optional tests: %d/%d" % (len(results) - len(bad), len(results)))
sys.exit(1 if bad else 0)
