"""Plain-assert tests for check.py: the clean tree passes, every planted mistake is caught.
Usage: python -I -B -X utf8 test_check.py [--root REPO] [--npc-root TREE]  (the npc-claim mutation needs TREE = tree with the blk-npcs-ew tables)"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[1:]
ROOT = Path(ARGS[ARGS.index("--root") + 1]).resolve() if "--root" in ARGS else HERE.parents[3]
CHECK = HERE / "check.py"
NPC = ["--npc-root", ARGS[ARGS.index("--npc-root") + 1]] if "--npc-root" in ARGS else []

HAVE_NPC = bool(NPC) or (ROOT / "data/original-client/npcs/635.json").exists()


def run(d):
    p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(CHECK), "--root", str(ROOT), "--dir", str(d)] + NPC, capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout


def mutate(name, fn):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "q"
        shutil.copytree(HERE, d, ignore=shutil.ignore_patterns("__pycache__"))
        fn(d)
        rc, out = run(d)
        assert rc == 1, f"mutation {name} not caught:\n{out}"
        print("caught", name)


def edit(d, rel, f):
    p = d / rel
    o = json.loads(p.read_text(encoding="utf-8"))
    f(o)
    p.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")


rc, out = run(HERE)
assert rc == 0, out
print("clean ok:", out.strip().splitlines()[0])
REG = json.loads((HERE / "register.json").read_text(encoding="utf-8"))
IDS = REG["slice"]["ids"]
DOCS = {q: json.loads((HERE / f"{q}.json").read_text(encoding="utf-8")) for q in IDS}


def find(pred, what):
    for q in IDS:
        if pred(DOCS[q]):
            return f"{q}.json"
    raise AssertionError("no quest of the slice for mutation: " + what)


def first(i):
    return f"{IDS[i]}.json"


def has_ok_npc(o):
    return any(n["npcTable"]["status"] == "ok" for s in o["steps"] for n in s["targetEnpc"])


def open_kind(o, k):
    return any(x["kind"] == k for x in o["definition"]["open"])


def drop(o, kind):
    keep = [x for x in o["definition"]["open"] if x["kind"] != kind]
    o["definition"].update(open=keep, openCount=len(keep), complete=not keep)


mutate("wrong level", lambda d: edit(d, first(0), lambda o: o.update(level=o["level"] + 1)))
mutate("wrong name", lambda d: edit(d, first(1), lambda o: o.update(name="x")))
mutate("wrong previous", lambda d: edit(d, first(2), lambda o: o["requirements"].update(previous=[1])))
mutate("steps without 255", lambda d: edit(d, first(3), lambda o: o["steps"].pop()))
mutate("closed caps stale", lambda d: edit(d, find(lambda o: o["closedCapabilities"], "closed caps"), lambda o: o.update(closedCapabilities=[])))
mutate("register order", lambda d: edit(d, "register.json", lambda o: o["slice"]["ids"].reverse()))
mutate("registered true", lambda d: edit(d, "register.json", lambda o: o.update(registered=True)))
mutate("open count lie", lambda d: edit(d, find(lambda o: o["definition"]["openCount"], "open count"), lambda o: o["definition"].update(openCount=0, complete=True)))
mutate("pinned lie", lambda d: edit(d, find(lambda o: any(not i.get("pinned") for s in o["steps"] for i in s["interactions"]), "unpinned interaction"),
                                    lambda o: [i.update(pinned=True) for s in o["steps"] for i in s["interactions"]]))
mutate("gate for served territory", lambda d: edit(d, first(4), lambda o: o["definition"]["gates"].append(dict(kind="zone-not-served", datum="x", territoryId=128))))
mutate("missing scene map", lambda d: (d / "scenes" / f"{IDS[5]}.json").unlink())
if HAVE_NPC:
    mutate("npc claim absent", lambda d: edit(d, find(has_ok_npc, "ok npc"), lambda o: [n.update(enpcBaseId=999) for s in o["steps"] for n in s["targetEnpc"] if n["npcTable"]["status"] == "ok"]))
    mutate("npc instance mismatch", lambda d: edit(d, find(has_ok_npc, "ok npc"), lambda o: [n["npcTable"].update(instanceId=1) for s in o["steps"] for n in s["targetEnpc"] if n["npcTable"]["status"] == "ok"]))
mutate("unknown step without open item", lambda d: edit(d, find(lambda o: open_kind(o, "step-completion-open"), "step-completion-open"), lambda o: drop(o, "step-completion-open")))
mutate("unbound kill without open item", lambda d: edit(d, find(lambda o: open_kind(o, "kill-name-open"), "kill-name-open"), lambda o: drop(o, "kill-name-open")))
mutate("quest battle without open item", lambda d: edit(d, find(lambda o: open_kind(o, "quest-battle-data"), "quest-battle-data"), lambda o: drop(o, "quest-battle-data")))
# slice 4 has no bound kill and no kill-placement-open row, so the two mutations of the slice-2 test are not applicable here
print("test_check: all passed")
