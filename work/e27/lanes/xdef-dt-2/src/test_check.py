"""Plain-assert tests for check.py (E28 lane xdef-dt-2). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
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


def order_dp(ctx, q):
    return [i for s in D(ctx, q)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"]


run("wrong quest name", lambda c: D(c, 70438).__setitem__("name", "預感X"), "name")
run("wrong level", lambda c: D(c, 70479).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 70460)["requirements"].__setitem__("previous", [70450]), "previous")
run("wrong issuer name", lambda c: D(c, 70439)["issuer"].__setitem__("name", "阿莉塞"), "name")
run("wrong target name", lambda c: step(c, 70439, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 70439)["issuer"].__setitem__("levelRow", 7789184), "Level row")
run("npc table claim flipped", lambda c: D(c, 70439)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("target level row moved", lambda c: step(c, 70439, 1)["targetEnpc"][0].__setitem__("levelRow", 7928416), "Level row")
run("target table claim flipped", lambda c: step(c, 70439, 1)["targetEnpc"][0]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(70460), "missing")
run("scene map dropped", lambda c: c["maps"].pop(70460), "scene maps missing")
run("slice ids shortened", lambda c: c["register"]["slice"]["ids"].pop(), "slice ids differ")
run("scene not in script", lambda c: step(c, 70439, 0)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 70438, 255)["interactions"][0]["scenes"].append(step(c, 70438, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for i in order_dp(c, 70439)], "pinned flag")
run("kill name wrong", lambda c: step(c, 70475, 5)["kills"][0]["names"][0].__setitem__("name", "蜻蜓"), "BNpcName")
run("kill name id not in text", lambda c: step(c, 70475, 5)["kills"][0]["names"][0].__setitem__("bnpcNameId", 8578), "macro")
run("kill listener row of another step", lambda c: step(c, 70475, 5)["kills"][0]["listenerRows"].append(1), "not of this base/step")
run("kill row from another step", lambda c: step(c, 70475, 5)["kills"][0]["placement"]["levelRows"][0].update(levelRow=7948094, listenerRow=6), "not a listener row of this step")
run("unbound kill without open item", lambda c: D(c, 70449)["definition"]["open"].clear(), "unbound without an open item")
run("closed capability hidden", lambda c: D(c, 70439).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 70438)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 70439)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 70438)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 70439)["definition"].__setitem__("complete", True), "complete/openCount")
run("step sequence dropped", lambda c: D(c, 70439)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][70439]["interactions"].pop(), "differ")
run("pinned flag without pin", lambda c: [i.update(pinned=True) for i in order_dp(c, 70439)], "pinned flag")
run("emote row wrong", lambda c: step(c, 70452, 2)["emotes"][0].__setitem__("emoteRows", [31]), "emote")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 70444, 1)["interactions"]], "no pinned interaction")
run("isAcceptPin on an order-dp interaction that was not paired", lambda c: [i.update(pinned=True, isAcceptPin={"x": 1}) for i in order_dp(c, 70439)], "isAcceptPin not reproduced")
run("eobj name wrong", lambda c: step(c, 70439, 5)["targetEobj"][0].__setitem__("name", "寶箱"), "EObj")
run("eobj claim flipped", lambda c: step(c, 70439, 5)["targetEobj"][0]["npcTable"][0].__setitem__("status", "not-in-table"), "table claim")
run("eobj by-base claimed exact", lambda c: step(c, 70443, 4)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok"), "table claim")
run("eobj not placed without open item", lambda c: step(c, 70462, 2)["targetEobj"][0]["npcTable"][0].__setitem__("status", "not-in-table"), "not placed without an open item")
run("reach-target capability hidden", lambda c: D(c, 70470)["capabilities"].remove("eobj-interact"), "reach-target")
run("todo-trigger item dropped", lambda c: D(c, 70472)["definition"]["open"].__setitem__(slice(None), [o for o in D(c, 70472)["definition"]["open"] if o["kind"] != "todo-trigger-open"]), "todo-trigger-open")
run("quest battle gate dropped", lambda c: D(c, 70438)["playGates"]["items"].__setitem__(slice(None), [g for g in D(c, 70438)["playGates"]["items"] if g["kind"] != "quest-battle-data"]), "no data file and no quest-battle-data gate")
run("quest battle capability hidden", lambda c: D(c, 70438)["capabilities"].remove("quest-battle"), "quest battle without capability")
run("register total wrong", lambda c: c["register"]["totals"].__setitem__("openItems", 0), "openItems total")
run("quest battle content finder territory wrong", lambda c: D(c, 70438)["instances"]["questBattles"][0]["contentFinder"].__setitem__("territoryId", 1212), "not reproduced")
run("quest battle content finder id wrong", lambda c: D(c, 70444)["instances"]["questBattles"][0]["contentFinder"].__setitem__("cfcId", 983), "not reproduced")
run("eobj copied position changed", lambda c: step(c, 70443, 4)["targetEobj"][0]["npcTable"][0].__setitem__("position", [0, 0, 0]), "copied instance")
run("eobj row territory changed", lambda c: step(c, 70462, 2)["targetEobj"][0]["npcTable"][0].__setitem__("rowTerritory", 1191), "copied instance")
run("eobj searched list wrong", lambda c: step(c, 70462, 2)["targetEobj"][0]["npcTable"][0].__setitem__("searched", [1190, 99999]), "searched territories")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
