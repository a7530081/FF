"""Plain-assert tests for check.py (E28 lane xdef-dt-1). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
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
run("wrong quest name", lambda c: D(c, 70396).__setitem__("name", "前往未知的冒險X"), "name")
run("wrong level", lambda c: D(c, 70437).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 70414)["requirements"].__setitem__("previous", [70406]), "previous")
run("wrong issuer name", lambda c: D(c, 70401)["issuer"].__setitem__("name", "阿莉塞"), "name")
run("wrong target name", lambda c: step(c, 70401, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 70401)["issuer"].__setitem__("levelRow", 7789184), "Level row")
run("npc table claim flipped", lambda c: D(c, 70401)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(70420), "missing")
run("scene map dropped", lambda c: c["maps"].pop(70420), "scene maps missing")
run("another expansion swapped into the slice", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 67181), "slice ids")
run("scene not in script", lambda c: step(c, 70401, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 70401, 255)["interactions"][0]["scenes"].append(step(c, 70401, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 70414)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("kill group name invented", lambda c: step(c, 70405, 2)["kills"][0].__setitem__("names", [dict(name="小海牛", bnpcNameId=13304)]), "kill")
run("closed capability hidden", lambda c: D(c, 70404).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 70396)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 70401)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 70396)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 70437)["definition"].__setitem__("complete", False), "complete/openCount")
run("step sequence dropped", lambda c: D(c, 70401)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][70401]["interactions"].pop(), "differ")
run("pinned flag without pin", lambda c: [i.update(pinned=True) for s in D(c, 70414)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("emote row wrong", lambda c: step(c, 70412, 4)["emotes"][0].__setitem__("emoteRows", [31]), "emote")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 70401, 1)["interactions"]], "no pinned interaction")
run("area-target NPC moved", lambda c: step(c, 70414, 3)["targetEnpc"][0].__setitem__("levelRow", 7928416), "Level row")
run("area-target table claim flipped", lambda c: step(c, 70414, 3)["targetEnpc"][0]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("kill listener row of another step", lambda c: step(c, 70405, 3)["kills"][0]["listenerRows"].append(1), "not of this base/step")
run("eobj name wrong", lambda c: step(c, 70402, 1)["targetEobj"][0].__setitem__("name", "寶箱"), "EObj")
run("eobj claim flipped", lambda c: step(c, 70402, 1)["targetEobj"][0]["npcTable"][0].__setitem__("status", "not-in-table"), "table claim")
run("todo-trigger item dropped", lambda c: D(c, 70421)["definition"]["open"].clear(), "open")
run("quest battle row-missing item dropped", lambda c: D(c, 70419)["definition"]["open"].clear(), "quest battle")
run("join recorded wrong", lambda c: c["register"]["slice"]["joins"].__setitem__("70414", [70406]), "join")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
