"""Plain-assert tests for check.py (E28 lane xdef-sb-3). Run: python -I -B -X utf8 <lane dir>/test_check.py [repo root] [--npcs <root>]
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
run("wrong quest name", lambda c: D(c, 68053).__setitem__("name", "紅色的祈願X"), "name")
run("wrong level", lambda c: D(c, 68498).__setitem__("level", 69), "level")
run("wrong previous", lambda c: D(c, 68054)["requirements"].__setitem__("previous", [68052]), "previous")
run("wrong issuer name", lambda c: D(c, 68054)["issuer"].__setitem__("name", "莉瑟"), "name")
run("wrong target name", lambda c: step(c, 68054, 1)["targetEnpc"][0].__setitem__("name", "飛燕"), "ENpcResident")
run("level row moved", lambda c: D(c, 68054)["issuer"].__setitem__("levelRow", 6843948), "Level row")
run("npc table claim flipped", lambda c: D(c, 68053)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(68070), "missing")
run("scene map dropped", lambda c: c["maps"].pop(68070), "scene maps missing")
run("slice order changed", lambda c: c["register"]["slice"]["ids"].reverse(), "slice ids")
run("Heavensward 67150 swapped into the slice", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 67150), "slice ids")
run("68498 dropped from the slice", lambda c: c["register"]["slice"]["ids"].pop(), "slice ids")
run("scene not in script", lambda c: step(c, 68054, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 68054, 255)["interactions"][0]["scenes"].append(step(c, 68054, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 68058)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp" and not i.get("isAcceptPin")], "pinned flag")
run("kill name wrong", lambda c: step(c, 68056, 6)["kills"][0]["names"][0].__setitem__("name", "帝國兵"), "BNpcName")
run("kill name id not in text", lambda c: step(c, 68056, 6)["kills"][0]["names"][0].__setitem__("bnpcNameId", 5838), "macro")
run("closed capability hidden", lambda c: D(c, 68056).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 68054)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 68054)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 68052)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 68052)["definition"].__setitem__("complete", True), "complete/openCount")
run("served capability set drift", lambda c: c["frontCaps"].add("emote"), "capability sets differ")
run("register total wrong", lambda c: c["register"]["totals"].__setitem__("openItems", 0), "openItems")
run("step sequence dropped", lambda c: D(c, 68054)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][68054]["interactions"].pop(), "differ")
run("kill row from another step", lambda c: step(c, 68065, 1)["kills"][0]["placement"]["levelRows"][0].update(levelRow=7021912, listenerRow=10), "not")
run("kill listener row of another step", lambda c: step(c, 68065, 1)["kills"][0]["listenerRows"].append(1), "not of this base/step")
run("eobj name wrong", lambda c: step(c, 68056, 2)["targetEobj"][0].__setitem__("name", "指定地點X"), "EObj")
run("eobj claim flipped", lambda c: step(c, 68068, 3)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok"), "table claim")
run("eobj area claim flipped", lambda c: step(c, 68483, 1)["targetEobj"][0]["npcTable"][0].__setitem__("status", "base-present-other-instance"), "table claim")
run("emote row wrong", lambda c: step(c, 68052, 3)["emotes"][0].__setitem__("emoteRows", [31]), "emote")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 68054, 1)["interactions"]], "no pinned interaction")
run("duty open item dropped", lambda c: D(c, 68068)["definition"]["open"].__init__([o for o in D(c, 68068)["definition"]["open"] if o["kind"] != "duty-boss-open"]), "duty-boss-open")
run("duty ref state forged", lambda c: D(c, 68060)["instances"]["instanceContent"][0]["dutyRef"].__setitem__("state", "held"), "dutyRef state")
run("68498 receiver wrong id", lambda c: D(c, 68498)["receiver"].__setitem__("enpcBaseId", 2009051), "issuer/receiver")
run("AkuTrack reference binding with another NameId", lambda c: step(c, 68065, 1)["kills"][0]["names"][0].__setitem__("bnpcNameId", 2236), "AkuTrack")
run("reference binding without evidence", lambda c: step(c, 68065, 1)["kills"][0].__setitem__("nameEvidence", None), "reference binding")
run("unbound kill without open item", lambda c: D(c, 68076)["definition"]["open"].clear(), "unbound without an open item")
run("quest battle territory dropped", lambda c: D(c, 68086)["instances"]["questBattles"][0].__setitem__("territoryIds", []), "quest battle record incomplete")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
