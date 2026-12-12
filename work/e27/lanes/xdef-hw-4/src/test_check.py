"""Tests for check.py of e28-xdef-hw-4: the clean tree has 0 problems and each mutation below is detected.
Usage: python -I -B -X utf8 test_check.py [repo root]   (plain asserts; copies the definition folder to a temp dir, never writes into the repo)"""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
SRC = HERE if os.path.isfile(os.path.join(HERE, "register.json")) else os.path.join(ROOT, *check.REL.split("/"))
FAILS = []


def clean_copy():
    d = tempfile.mkdtemp(prefix="e28t_")
    t = os.path.join(d, "q")
    shutil.copytree(SRC, t)
    return d, t


def J(p):
    return json.load(open(p, encoding="utf-8"))


def W(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def expect(name, mutate, needle):
    d, t = clean_copy()
    try:
        mutate(t)
        probs, _ = check.run(ROOT, t)
        hit = [p for p in probs if needle in p]
        if not hit:
            FAILS.append("%s: not detected (needle %r, problems %s)" % (name, needle, probs[:3]))
        else:
            print("ok  ", name)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def edit(qid, fn):
    def m(t):
        p = os.path.join(t, "%d.json" % qid)
        o = J(p)
        fn(o)
        W(p, o)
    return m


probs, notes = check.run(ROOT, SRC)
assert probs == [], probs
print("ok   baseline 0 problems;", notes[-1])

expect("name", edit(67772, lambda o: o.__setitem__("name", "x")), "name/nativeId/level")
expect("level", edit(67772, lambda o: o.__setitem__("level", 59)), "name/nativeId/level")
expect("previous", edit(67777, lambda o: o["requirements"].__setitem__("previous", [67770])), "previous")
expect("missing-step", edit(67774, lambda o: o["steps"].pop(1)), "step sequences")
expect("todo-text", edit(67771, lambda o: o["steps"][1]["todos"][0].__setitem__("text", "zz")), "text/qty differ")
expect("npc-claim", edit(67770, lambda o: o["steps"][1]["targetEnpc"][0]["npcTable"].__setitem__("territory", 418)), "claimed ok but absent")
expect("npc-status", edit(67770, lambda o: o["steps"][1]["targetEnpc"][0]["npcTable"].__setitem__("status", "fine")), "npcTable status")
expect("kill-name", edit(67771, lambda o: o["steps"][1]["kills"][0]["names"][0].__setitem__("name", "不存在的怪")), "not found in the quest's own todo macros")
expect("kill-unbound", edit(67771, lambda o: o["steps"][1]["kills"][0].__setitem__("nameStatus", "unresolved")), "kill-name-open")
expect("pinned-flag", edit(67770, lambda o: o["steps"][0]["interactions"][3].__setitem__("pinned", True)), "pinned flag")
expect("scene-number", edit(67770, lambda o: o["steps"][0]["interactions"][1].__setitem__("scenes", [999])), "not in the decoded script")
expect("confidence", edit(67770, lambda o: o["steps"][0]["interactions"][1].__setitem__("confidence", "guess")), "confidence")
expect("cap-token", edit(67780, lambda o: o["capabilities"].append("warp")), "unknown capability token")
expect("closed-caps", edit(67780, lambda o: o.__setitem__("closedCapabilities", [])), "closedCapabilities")
expect("cap-drop-duty", edit(67780, lambda o: (o["capabilities"].remove("instance-duty"), o["capabilityBasis"].pop("instance-duty"), o["closedCapabilities"].remove("instance-duty"))), "instance content without instance-duty")
expect("qb-ids", edit(67775, lambda o: o["instances"]["questBattles"].clear()), "quest battle ids differ")
expect("open-count", edit(67772, lambda o: o["definition"].__setitem__("openCount", 0)), "definition.open count")
expect("open-kind", edit(67772, lambda o: o["definition"]["open"][0].__setitem__("kind", "whatever")), "unknown open kind")
expect("claims-registered", edit(67772, lambda o: o["e28"].__setitem__("registered", True)), "must not claim registration")
expect("scene-none-count", edit(67770, lambda o: o["sceneDispatch"]["noScene"].pop()), "scene-none items")
expect("unused-count", edit(67772, lambda o: o["sceneDispatch"]["unusedScenes"].append(dict(scene=77, role="talk"))), "scene-unused items")
expect("hook-violation-count", edit(67776, lambda o: o["sceneDispatch"]["crossCheck"]["violations"].clear()), "hook order violations")
expect("area-target-label", edit(67773, lambda o: o["steps"][2]["targetEnpc"][0]["npcTable"].__setitem__("match", "exact")), "not labelled INFERRED")
expect("abs-path", edit(67772, lambda o: o.__setitem__("note", "C" + ":/Users/someone/x")), "absolute local path")


def drop_scene_map(t):
    os.remove(os.path.join(t, "scenes", "67772.json"))


expect("scene-map-missing", drop_scene_map, "scenes/ must hold")


def reg_flip(t):
    p = os.path.join(t, "register.json")
    o = J(p)
    o["live"] = True
    W(p, o)


expect("register-live", reg_flip, "live must be false")


def reg_totals(t):
    p = os.path.join(t, "register.json")
    o = J(p)
    o["totals"]["openItems"] += 1
    W(p, o)


expect("register-totals", reg_totals, "totals")

if FAILS:
    print("\n".join("FAIL " + f for f in FAILS))
    sys.exit(1)
print("all tests passed")
