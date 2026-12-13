"""Plain-assert tests for check.py (E27 lane x-hw-1). Run: python -I -B -X utf8 data/original-client/quests/e27-x-hw-1/test_check.py [repo root]
The real data must pass; each mutation (in memory only) must be reported. Writes nothing."""
import copy, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[3]
base = C.load(root)
fails = []


def run(name, mutate, expect):
    ctx = copy.deepcopy({k: v for k, v in base.items() if k not in ("root", "lane")})
    ctx["root"], ctx["lane"] = base["root"], base["lane"]
    ctx["tables"] = {}
    if mutate:
        mutate(ctx)
    P = C.check(ctx)
    ok = (not P) if expect is None else any(expect in p for p in P)
    print(("ok  " if ok else "FAIL"), name, "" if ok else P[:3])
    if not ok:
        fails.append(name)


def q(ctx, i):
    return next(x for x in ctx["inventory"]["quests"] if x["id"] == i)


def nr(ctx, i):
    return next(x for x in ctx["register"]["notRegistered"] if x["id"] == i)


run("real data passes", None, None)
run("wrong quest name", lambda c: q(c, 67116).__setitem__("name", "前往伊修加爾德X"), "name")
run("wrong level", lambda c: q(c, 67150).__setitem__("level", 50), "level")
run("wrong previous", lambda c: q(c, 67133).__setitem__("previous", [67125]), "previous")
run("wrong actor name", lambda c: q(c, 67136)["actors"][1].__setitem__("name", "胴"), "actor")
run("slice order changed", lambda c: c["register"]["slice"]["ids"].reverse(), "slice ids")
run("blocker removed", lambda c: nr(c, 67117).__setitem__("blockerKinds", []), "miss re-derived")
run("blocker list dropped", lambda c: c["register"]["notRegistered"].pop(0), "partition")
run("territory served flag", lambda c: c["inventory"]["territories"][-1].__setitem__("served", "field"), "served flag")
run("unserved list incomplete", lambda c: c["register"]["territoriesNotServed"].pop(), "territoriesNotServed")
run("closed capability on registered entry", lambda c: c["entries"][67136]["capabilities"].append("instance-duty"), "capability not served")
run("registered target moved", lambda c: c["entries"][67136]["steps"][1]["targetEnpc"][0].__setitem__("levelRow", 1), "not at Level row")
run("registered target wrong name", lambda c: c["entries"][67136]["steps"][1]["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "differs from ENpcResident")
run("scene map shifted", lambda c: c["maps"][67136]["interactions"][2]["scenes"][0].__setitem__("scene", 4), "IsAcceptEvent alignment")
run("order-dp confidence", lambda c: c["entries"][67136]["steps"][1]["interactions"][0].__setitem__("confidence", "order-dp"), "confidence")
run("entry head scene differs from map", lambda c: c["entries"][67136]["steps"][1]["interactions"][0].__setitem__("headScene", 5), "differs from the scene map")
run("test grant dropped", lambda c: c["entries"][67136].__setitem__("needsTestGrant", []), "needsTestGrant")
run("missing playable key", lambda c: c["entries"][67136].pop("sceneMapFile"), "misses playable keys")
run("served capability set drift", lambda c: c["frontCaps"].add("emote"), "capability sets differ")
run("speaker contradiction", lambda c: c["maps"][67136]["e27"]["speakerContradictions"].append({"scene": 3}), "speaker contradictions")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
