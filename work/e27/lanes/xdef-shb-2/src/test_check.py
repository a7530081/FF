"""Plain-assert tests for check.py (E28 lane xdef-shb-2). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
The real data must pass; each mutation (in memory only) must be reported. Writes nothing."""
import copy, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

args = sys.argv[1:]
npcs = os.environ.get("E28_NPCS")
if "--npcs" in args:
    i = args.index("--npcs")
    npcs = args[i + 1]
    del args[i:i + 2]
root = Path(args[0]) if args else HERE.parents[3]
base = C.load(root, HERE, npcs)
fails = []


def run(name, mutate, expect):
    ctx = copy.deepcopy({k: v for k, v in base.items() if k not in ("root", "lane", "npcsRoot")})
    ctx["root"], ctx["lane"], ctx["npcsRoot"] = base["root"], base["lane"], base["npcsRoot"]
    ctx["tables"] = {}
    if mutate:
        mutate(ctx)
    P = C.check(ctx)
    ok = (not P) if expect is None else any(expect in p for p in P)
    print(("ok  " if ok else "FAIL"), name, "" if ok else P[:3])
    if not ok:
        fails.append(name)


def D(ctx, q):
    return ctx["defs"][q]


def step(ctx, q, seq):
    return next(s for s in D(ctx, q)["steps"] if s["seq"] == seq)


run("real data passes", None, None)
run("wrong quest name", lambda c: D(c, 68861).__setitem__("name", "蛇行枝的生活X"), "name")
run("wrong level", lambda c: D(c, 68861).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 68861)["requirements"].__setitem__("previous", [68855]), "previous")
run("wrong issuer name", lambda c: D(c, 68861)["issuer"].__setitem__("name", "緋"), "name")
run("wrong target name", lambda c: step(c, 68861, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 68861)["issuer"].__setitem__("levelRow", 5852813), "Level row")
run("npc table claim flipped", lambda c: D(c, 68861)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(68870), "missing")
run("scene map dropped", lambda c: c["maps"].pop(68870), "scene maps missing")
run("slice order changed", lambda c: c["register"]["slice"]["ids"].reverse(), "slice ids")
run("slice swapped with slice 1 quest", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 68854), "slice ids")
run("scene not in script", lambda c: step(c, 68861, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 68861, 255)["interactions"][0]["scenes"].append(step(c, 68861, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 68861)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp" and not i.get("isAcceptPin")], "pinned flag")
run("closed capability hidden", lambda c: D(c, 68861).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 68861)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 68861)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 68861)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 68861)["definition"].__setitem__("complete", True), "complete/openCount")
run("served capability set drift", lambda c: c["frontCaps"].add("emote"), "capability sets differ")
run("register total wrong", lambda c: c["register"]["totals"].__setitem__("openItems", 0), "openItems")
run("step sequence dropped", lambda c: D(c, 68861)["steps"].pop(1), "step sequences")
run("quest-battle gate dropped", lambda c: D(c, 68873)["playGates"]["items"].__setitem__(slice(None), [g for g in D(c, 68873)["playGates"]["items"] if g["kind"] != "quest-battle-data"]), "quest battle")
run("area-ending quest loses its area row", lambda c: step(c, 69143, 255).__setitem__("areaRows", []), "last step")
run("scene map differs from definition", lambda c: c["maps"][68861]["interactions"].pop(), "differ")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
