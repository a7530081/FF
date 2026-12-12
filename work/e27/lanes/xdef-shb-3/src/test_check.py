"""Plain-assert tests for check.py (E28 lane xdef-shb-3). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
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
run("wrong quest name", lambda c: D(c, 69157).__setitem__("name", "我在這裡沉睡X"), "name")
run("wrong level", lambda c: D(c, 69298).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 69166)["requirements"].__setitem__("previous", [69157]), "previous")
run("wrong issuer name", lambda c: D(c, 69158)["issuer"].__setitem__("name", "阿莉塞"), "name")
run("wrong target name", lambda c: step(c, 69158, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 69158)["issuer"].__setitem__("levelRow", 7935258), "Level row")
run("npc table claim flipped", lambda c: D(c, 69158)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(69166), "missing")
run("scene map dropped", lambda c: c["maps"].pop(69166), "scene maps missing")
run("slice order changed", lambda c: c["register"]["slice"]["ids"].reverse(), "slice ids")
run("67181 swapped into the slice", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 67181), "slice ids")
run("scene not in script", lambda c: step(c, 69158, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 69158, 255)["interactions"][0]["scenes"].append(step(c, 69158, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 69172)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("kill name wrong", lambda c: step(c, 69184, 4)["kills"][0]["names"][0].__setitem__("name", "蟹"), "BNpcName")
run("kill name id not in text", lambda c: step(c, 69184, 4)["kills"][0]["names"][0].__setitem__("bnpcNameId", 10317), "macro")
run("community pair name changed", lambda c: step(c, 69171, 2)["kills"][0]["names"][0].__setitem__("bnpcNameId", 8431), "community pair")
run("closed capability hidden", lambda c: D(c, 69167).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 69158)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 69218)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 69172)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 69172)["definition"].__setitem__("complete", True), "complete/openCount")
run("step sequence dropped", lambda c: D(c, 69158)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][69158]["interactions"].pop(), "differ")
run("kill row of another base", lambda c: step(c, 69166, 3)["kills"][0]["placement"]["levelRows"][0].update(levelRow=7943594), "type 9 row with this base")
run("kill listener row of another step", lambda c: step(c, 69166, 3)["kills"][0]["listenerRows"].append(0), "not of this base/step")
run("pinned flag without pin", lambda c: [i.update(pinned=True) for s in D(c, 69172)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("eobj name wrong", lambda c: step(c, 69183, 2)["targetEobj"][0].__setitem__("name", "指定地點"), "EObj")
run("eobj area claim flipped to exact", lambda c: step(c, 69169, 3)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok"), "table claim")
run("eobj exact claim flipped to area", lambda c: step(c, 69188, 2)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok-area-contained"), "table claim")
run("eobj without Level row loses its open item", lambda c: D(c, 69185)["definition"].__setitem__("open", [o for o in D(c, 69185)["definition"]["open"] if o["kind"] != "eobj-not-placed"]), "not placed without")
run("emote row wrong", lambda c: step(c, 69186, 3)["emotes"][0].__setitem__("emoteRows", [31]), "emote")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 69158, 1)["interactions"]], "no pinned interaction")
run("quest battle without sheet row claims a row", lambda c: D(c, 69218)["instances"]["questBattles"][0].__setitem__("sheetRow", True), "no territory")
run("area step gate dropped", lambda c: D(c, 69181)["playGates"].__setitem__("items", [g for g in D(c, 69181)["playGates"]["items"] if g["kind"] != "area-step-trigger"]), "area-step-trigger")
run("unmapped step kind", lambda c: step(c, 69190, 7)["kinds"].append("other:special"), "unmapped step kind")
run("duty-result without a duty", lambda c: D(c, 69210)["instances"].__setitem__("instanceContent", []), "duty-result step")
run("area-contained claim on another layer", lambda c: step(c, 69169, 3)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok-area-contained") if False else D(c, 69169).__setitem__("nativeId", "LucKme105_03634"), "table claim")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
