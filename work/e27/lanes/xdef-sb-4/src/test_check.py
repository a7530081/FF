"""Tests for check.py of e28-xdef-sb-4: the clean tree has 0 problems and each mutation below is detected.
Usage: python -I -B -X utf8 test_check.py [repo root]   (plain asserts; copies the definition folder to a temp dir, never writes into the repo)
Environment: E28_NPC_OVERLAY = a tree holding data/original-client/npcs (the blk-npcs-sb patch applied in scratch) when that patch is not merged yet."""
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


def first(qid, pred):
    """first (step, row) of the clean file of qid whose row satisfies pred; used to pick a mutation target without hard-coded indexes"""
    return None


probs, notes = check.run(ROOT, SRC)
assert probs == [], probs
print("ok   baseline 0 problems;", notes[-1])

Q = {i: J(os.path.join(SRC, "%d.json" % i)) for i in (68499, 68500, 68502, 68508, 68610, 68716, 68720)}


def npc_ok_step(qid):
    return next(n for n, s in enumerate(Q[qid]["steps"]) if any(r["npcTable"]["status"] == "ok" and r["role"] != "area-target" for r in s["targetEnpc"]))


def row_ok(o, n):
    return next(r for r in o["steps"][n]["targetEnpc"] if r["npcTable"]["status"] == "ok" and r["role"] != "area-target")


def unpinned_step(qid):
    return next(n for n, s in enumerate(Q[qid]["steps"]) if any(not i["pinned"] for i in s["interactions"]))


def unpinned(o, n):
    return next(i for i in o["steps"][n]["interactions"] if not i["pinned"])


def with_todos_step(qid):
    return next(n for n, s in enumerate(Q[qid]["steps"]) if s["todos"])


n_npc = npc_ok_step(68499)
n_up = unpinned_step(68499)
n_td = with_todos_step(68499)
n_area = next(n for n, s in enumerate(Q[68502]["steps"]) if any(r["role"] == "area-target" and r["npcTable"]["status"] == "ok" for r in s["targetEnpc"])) if any(
    r["role"] == "area-target" and r["npcTable"]["status"] == "ok" for s in Q[68502]["steps"] for r in s["targetEnpc"]) else None

expect("name", edit(68499, lambda o: o.__setitem__("name", "x")), "name/nativeId/level")
expect("level", edit(68499, lambda o: o.__setitem__("level", 59)), "name/nativeId/level")
expect("previous", edit(68500, lambda o: o["requirements"].__setitem__("previous", [68498])), "previous")
expect("chain-slice-start", edit(68498, lambda o: o["chain"].__setitem__("position", 124)), "chain position")
expect("missing-step", edit(68499, lambda o: o["steps"].pop(1)), "step sequences")
expect("todo-text", edit(68499, lambda o: o["steps"][n_td]["todos"][0].__setitem__("text", "zz")), "text/qty differ")
expect("journal-text", edit(68499, lambda o: o["steps"][0].__setitem__("journalText", "zz")), "journalText differs")
expect("journal-rows", edit(68499, lambda o: o["journal"]["rows"].clear()), "journal rows differ")
expect("issuer-name", edit(68499, lambda o: o["issuer"].__setitem__("name", "x")), "issuer differs")
expect("npc-claim", edit(68499, lambda o: row_ok(o, n_npc)["npcTable"].__setitem__("territory", 128)), "claimed ok but absent")
expect("npc-status", edit(68499, lambda o: row_ok(o, n_npc)["npcTable"].__setitem__("status", "fine")), "npcTable status")
def eobj_row(o):
    return next(e for st in o["steps"] for e in st["targetEobj"])


expect("eobj-claim", edit(68498, lambda o: eobj_row(o)["npcTable"][0].__setitem__("territory", 128)), "claimed ok but absent")
expect("eobj-status", edit(68498, lambda o: eobj_row(o)["npcTable"][0].__setitem__("status", "fine")), "EObj")
expect("eobj-open-missing", edit(68500, lambda o: eobj_row(o)["npcTable"][0].__setitem__("status", "not-in-table")), "has no eobj-not-placed item")
expect("receiver-open-missing", edit(68498, lambda o: o["receiver"]["npcTable"].__setitem__("status", "not-in-table")), "has no npc-not-placed item")
expect("pinned-flag", edit(68499, lambda o: unpinned(o, n_up).__setitem__("pinned", True)), "pinned flag")
expect("scene-number", edit(68499, lambda o: unpinned(o, n_up).__setitem__("scenes", [999])), "not in the decoded script")
expect("confidence", edit(68499, lambda o: unpinned(o, n_up).__setitem__("confidence", "guess")), "confidence")
expect("open-dropped-for-unpinned", edit(68499, lambda o: (o["definition"]["open"].clear(), o["definition"].update(openCount=0, complete=True))), "has no scene-pin-open item")
expect("cap-token", edit(68500, lambda o: o["capabilities"].append("warp")), "unknown capability token")
expect("closed-caps", edit(68500, lambda o: o.__setitem__("closedCapabilities", [])), "closedCapabilities")
expect("cap-basis", edit(68500, lambda o: o["capabilityBasis"].pop("cutscene")), "capabilityBasis keys")
expect("cap-drop-duty", edit(68500, lambda o: (o["capabilities"].remove("instance-duty"), o["capabilityBasis"].pop("instance-duty"), o["closedCapabilities"].remove("instance-duty"))),
       "instance content without instance-duty")
expect("duty-ids", edit(68500, lambda o: o["instances"]["instanceContent"].clear()), "instance cfc ids differ")
expect("qb-ids", edit(68508, lambda o: o["instances"]["questBattles"].clear()), "quest battle ids differ")
expect("qb-territory", edit(68508, lambda o: o["instances"]["questBattles"][0].__setitem__("territoryIds", [])), "without territory")
expect("open-count", edit(68499, lambda o: o["definition"].__setitem__("openCount", 0)), "definition.open count")
expect("open-kind", edit(68499, lambda o: o["definition"]["open"][0].__setitem__("kind", "whatever")), "unknown open kind")
expect("gate-dropped", edit(68499, lambda o: (o["definition"]["gates"].pop(), o["definition"].__setitem__("gateCount", len(o["definition"]["gates"])))), "zone gates")
expect("claims-registered", edit(68499, lambda o: o["e28"].__setitem__("registered", True)), "must not claim registration")
expect("scene-none-count", edit(68716, lambda o: o["sceneDispatch"]["noScene"].pop()), "scene-none items")
expect("unused-count", edit(68499, lambda o: o["sceneDispatch"]["unusedScenes"].append(dict(scene=77, role="talk"))), "scene-unused items")
expect("hook-violation-count", edit(68720, lambda o: o["sceneDispatch"]["crossCheck"]["violations"].clear()), "hook order violations")
if n_area is not None:
    expect("area-target-label", edit(68502, lambda o: next(r for r in o["steps"][n_area]["targetEnpc"] if r["role"] == "area-target" and r["npcTable"]["status"] == "ok")["npcTable"].__setitem__("match", "exact")),
           "not labelled INFERRED")
expect("abs-path", edit(68499, lambda o: o.__setitem__("note", "C" + ":/Users/someone/x")), "absolute local path")


def drop_scene_map(t):
    os.remove(os.path.join(t, "scenes", "68499.json"))


expect("scene-map-missing", drop_scene_map, "scenes/ must hold")


def drop_def(t):
    os.remove(os.path.join(t, "68499.json"))


expect("definition-missing", drop_def, "definition files")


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
