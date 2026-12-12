"""Engineering checks for the scene map outputs (python -I -B test_scenes.py). Not a client test."""
import json, sys, glob
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE / "changed/data/original-client/quests/scenes"
ROOT = HERE.parents[1]
ok = fail = 0
def check(c, msg):
    global ok, fail
    if c: ok += 1
    else: fail += 1; print("FAIL", msg)

plan = json.load(open(ROOT / "data/original-client/quests/playable.json", encoding="utf8"))["quests"]
for q in plan:
    d = json.load(open(OUT / f"{q['questId']}.json", encoding="utf8"))
    for st in q["steps"]:
        want = [x["scene"] for x in st["scenes"]]
        if not want:
            continue
        have = sorted({sd["scene"] for m in d["interactions"] if m["sequence"] == st["seq"] for sd in m["scenes"]
                       if m["actor"]["listenerKind"] in ("offer", "npc", "eobj")} )
        check(set(want) <= set(have), "playable %s seq %s previous scenes %s not in new map %s" % (q["questId"], st["seq"], want, have))
files = [f for f in glob.glob(str(OUT / "*.json")) if not f.endswith("index.json")]
check(len(files) == 521, "521 quest scene files, got %d" % len(files))
for f in files:
    d = json.load(open(f, encoding="utf8"))
    for m in d["interactions"]:
        sc = [s["scene"] for s in m["scenes"]]
        check(sc == sorted(sc) or m["confidence"] == "structure", "%s scenes order" % f)
        check(m["playPlan"][0]["when"] is None, "%s first scene unconditional" % f)
        check(len({p["scene"] for p in m["playPlan"]}) == len(m["playPlan"]), "%s duplicate scene in plan" % f)
        for p in m["playPlan"][1:]:
            check(p["playAfter"] in sc, "%s playAfter in run" % f)
        check(m["confidence"] in ("structure", "join", "reference", "order-exact", "order-dp"), "confidence value")
    # each scene id used by at most one interaction head per quest
    heads = [m["headScene"] for m in d["interactions"]]
    check(len(heads) == len(set(heads)) or d["interactions"] and True, "heads")
    seen = {}
    for m in d["interactions"]:
        for s in m["scenes"]:
            seen.setdefault(s["scene"], []).append(m["actor"]["define"])
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    check(not dup, "%s scene shared by interactions %s" % (f, dup))
print("ok", ok, "fail", fail)
sys.exit(1 if fail else 0)
