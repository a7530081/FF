"""Plain-assert tests for check.py (E28 lane xdef-shb-4). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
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
run("wrong quest name", lambda c: D(c, 69546).__setitem__("name", "找回你的心X"), "name")
run("wrong level", lambda c: D(c, 69550).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 69550)["requirements"].__setitem__("previous", [69545]), "previous")
run("wrong issuer name", lambda c: D(c, 69549)["issuer"].__setitem__("name", "阿莉塞"), "name")
run("wrong target name", lambda c: step(c, 69546, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 69546)["issuer"].__setitem__("levelRow", 8537314), "Level row")
run("npc table claim flipped", lambda c: D(c, 69546)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(69550), "missing")
run("scene map dropped", lambda c: c["maps"].pop(69550), "scene maps missing")
run("slice order changed", lambda c: c["register"]["slice"]["ids"].reverse(), "slice ids")
run("67181 swapped into the slice", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 67181), "slice ids")
run("scene not in script", lambda c: step(c, 69546, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 69546, 255)["interactions"][0]["scenes"].append(step(c, 69546, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 69299)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("kill name wrong", lambda c: step(c, 69308, 2)["kills"][0]["names"][0].__setitem__("name", "冰元精"), "BNpcName")
run("closed capability hidden", lambda c: D(c, 69301).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 69546)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 69299)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 69299)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 69299)["definition"].__setitem__("complete", True), "complete/openCount")
run("served capability set drift", lambda c: c["frontCaps"].add("emote"), "capability sets differ")
run("register total wrong", lambda c: c["register"]["totals"].__setitem__("openItems", 0), "openItems")
run("step sequence dropped", lambda c: D(c, 69546)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][69546]["interactions"].pop(), "differ")
run("area-target NPC moved", lambda c: step(c, 69314, 1)["targetEnpc"][0].__setitem__("levelRow", 8370815), "Level row")
run("area-target table claim flipped", lambda c: step(c, 69314, 1)["targetEnpc"][0]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("EObj issuer claim flipped", lambda c: D(c, 69312)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "re-derived presence")
run("eobj claim flipped", lambda c: step(c, 69303, 2)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok"), "table claim")
run("quest battle without gate", lambda c: D(c, 69301)["playGates"].__setitem__("items", []), "quest battle record incomplete")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 69546, 1)["interactions"]], "no pinned interaction")
run("pinned flag without pin", lambda c: [i.update(pinned=True) for s in D(c, 69299)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
