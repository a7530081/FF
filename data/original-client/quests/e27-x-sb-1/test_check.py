"""Plain-assert tests for check.py (lane x-sb-1). Writes only to a temporary folder of the OS.
Usage: venv python -I -B -X utf8 test_check.py [--root REPO] [--sheets]"""
import json, sys, copy, tempfile, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as K  # noqa: E402

argv = sys.argv[1:]
ROOT = Path(argv[argv.index("--root") + 1]).resolve() if "--root" in argv else HERE.parents[3]
SHEETS = "--sheets" in argv
results = []


def run(name, mutate=None, expect_ok=False, sheets=False):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for f in ("register.json", "inventory.json"):
            shutil.copy(HERE / f, td / f)
        copy_drafts(td)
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


def rename(reg, inv, td):
    q(inv, 67982)["name"] = "跨越長城X"


def drop_blockers(reg, inv, td):
    nr(reg, 67984)["blockers"] = []; nr(reg, 67984)["blockerKinds"] = []


def drop_territory_blocker(reg, inv, td):
    b = nr(reg, 67985)
    b["blockers"] = [x for x in b["blockers"] if x["kind"] != "territory"]
    b["blockerKinds"] = sorted({x["kind"] for x in b["blockers"]})


def register_blocked(reg, inv, td):
    x = nr(reg, 67983)
    reg["notRegistered"].remove(x)
    reg["quests"].append({"questId": 67983, "name": "跟隨莉瑟"})
    (td / "67983.json").write_text("{}", encoding="utf-8")


def wrong_slice(reg, inv, td):
    reg["scope"]["ids"] = reg["scope"]["ids"][:-1]


def served_lie(reg, inv, td):
    reg["served"]["territories"] = sorted(reg["served"]["territories"] + [612])


def kill_name(reg, inv, td):
    for st in q(inv, 67989)["steps"]:
        for k in st.get("kills") or []:
            k["displayName"] = "研究所黑豺"


def cap_lie(reg, inv, td):
    q(inv, 67989)["unservedCapabilities"] = []


def missing_quest(reg, inv, td):
    reg["notRegistered"] = [x for x in reg["notRegistered"] if x["questId"] != 68016]


def copy_drafts(td):
    for f in HERE.glob("[0-9]*.json"):
        shutil.copy(f, td / f.name)
    (td / "scenes").mkdir(exist_ok=True)
    for f in (HERE / "scenes").glob("*.json"):
        shutil.copy(f, td / "scenes" / f.name)


def draft_unserved(reg, inv, td):
    x = next(x for x in reg["notRegistered"] if x.get("definitionFile"))
    d = K.jl(td / x["definitionFile"]); d["capabilities"] = d["capabilities"] + ["quest-battle"]
    json.dump(d, open(td / x["definitionFile"], "w", encoding="utf-8"), ensure_ascii=False)


def draft_missing(reg, inv, td):
    x = next(x for x in reg["notRegistered"] if x.get("definitionFile"))
    (td / x["definitionFile"]).unlink()


def draft_level_row(reg, inv, td):
    x = next(x for x in reg["notRegistered"] if x.get("definitionFile"))
    d = K.jl(td / x["definitionFile"]); d["receiver"]["position"] = [0.0, 0.0, 0.0]
    json.dump(d, open(td / x["definitionFile"], "w", encoding="utf-8"), ensure_ascii=False)


run("current lane data passes", expect_ok=True)
run("negative: a draft with an unserved capability is caught", draft_unserved)
run("negative: a listed draft file that is missing is caught", draft_missing)
run("negative: renamed quest is caught", rename)
run("negative: blocked quest without blockers is caught", drop_blockers)
run("negative: missing territory blocker is caught", drop_territory_blocker)
run("negative: registering a quest in an unserved territory is caught", register_blocked)
run("negative: a shorter slice is caught", wrong_slice)
run("negative: claiming 612 served is caught", served_lie)
run("negative: a kill display name from a BNpcBase id is caught", kill_name)
run("negative: hiding an unserved capability is caught", cap_lie)
run("negative: a slice quest missing from the register is caught", missing_quest)
if SHEETS:
    run("current lane data passes against the TC sheets", expect_ok=True, sheets=True)

    def eobj_name(reg, inv, td):
        for st in q(inv, 67989)["steps"]:
            for a in st["targets"]:
                if a["kind"] == "ENpcResident":
                    a["name"] = a["name"] + "X"; return
        q(inv, 67989)["issuer"]["name"] += "X"
    run("negative (sheets): wrong ENpc name is caught", eobj_name, sheets=True)
    run("negative (sheets): a draft position that is not the Level row is caught", draft_level_row, sheets=True)

bad = [r for r in results if not r[1]]
for name, ok, p in results:
    print("PASS" if ok else "FAIL", name, "" if ok else p)
print("x-sb-1 tests: %d/%d" % (len(results) - len(bad), len(results)))
sys.exit(1 if bad else 0)
