"""Plain-assert tests for check.py (E28 lane xdef-hw-1). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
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
run("wrong quest name", lambda c: D(c, 67116).__setitem__("name", "前往伊修加爾德X"), "name")
run("wrong level", lambda c: D(c, 67150).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 67133)["requirements"].__setitem__("previous", [67125]), "previous")
run("wrong issuer name", lambda c: D(c, 67136)["issuer"].__setitem__("name", "緋"), "name")
run("wrong target name", lambda c: step(c, 67136, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 67136)["issuer"].__setitem__("levelRow", 5852813), "Level row")
run("npc table claim flipped", lambda c: D(c, 67118)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(67140), "missing")
run("scene map dropped", lambda c: c["maps"].pop(67140), "scene maps missing")
run("slice order changed", lambda c: c["register"]["slice"]["ids"].reverse(), "slice ids")
run("67181 swapped into the slice", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 67181), "slice ids")
run("scene not in script", lambda c: step(c, 67136, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 67136, 255)["interactions"][0]["scenes"].append(step(c, 67136, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 67133)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("kill name wrong", lambda c: step(c, 67120, 2)["kills"][0]["names"][0].__setitem__("name", "冰元精"), "BNpcName")
run("kill name id not in text", lambda c: step(c, 67121, 2)["kills"][0]["names"][0].__setitem__("bnpcNameId", 3479), "macro")
run("closed capability hidden", lambda c: D(c, 67124).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 67116)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 67124)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 67123)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 67123)["definition"].__setitem__("complete", True), "complete/openCount")
run("served capability set drift", lambda c: c["frontCaps"].add("emote"), "capability sets differ")
run("register total wrong", lambda c: c["register"]["totals"].__setitem__("openItems", 0), "openItems")
run("step sequence dropped", lambda c: D(c, 67116)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][67136]["interactions"][0]["scenes"][0].__setitem__("scene", 5) if False else c["maps"][67136]["interactions"].pop(), "differ")
run("area-target NPC moved", lambda c: step(c, 67119, 1)["targetEnpc"][0].__setitem__("levelRow", 5857234), "Level row")
run("area-target table claim flipped", lambda c: step(c, 67119, 1)["targetEnpc"][0]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("kill row from another step", lambda c: step(c, 67147, 3)["kills"][0]["placement"]["levelRows"][0].update(levelRow=5864387, listenerRow=6), "not a listener row of this step")
run("kill listener row of another step", lambda c: step(c, 67147, 3)["kills"][0]["listenerRows"].append(6), "not of this base/step")
run("isAcceptPin on a quest with inconsistent order", lambda c: [i.update(pinned=True, isAcceptPin={"x": 1}) for s in D(c, 67124)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "isAcceptPin not reproduced")
run("pinned flag without pin", lambda c: [i.update(pinned=True) for s in D(c, 67133)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("eobj name wrong", lambda c: step(c, 67146, 255)["targetEobj"][0].__setitem__("name", "指定地點X") if step(c, 67146, 255)["targetEobj"] else D(c, 67146)["receiver"].__setitem__("name", "寶箱"), "EObj")
run("eobj claim flipped", lambda c: step(c, 67131, 1)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok"), "table claim")
run("emote row wrong", lambda c: step(c, 67129, 1)["emotes"][0].__setitem__("emoteRows", [31]), "emote")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 67136, 1)["interactions"]], "no pinned interaction")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
