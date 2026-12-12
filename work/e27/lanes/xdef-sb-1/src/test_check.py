"""Plain-assert tests for check.py: the clean tree passes, every planted mistake is caught.
Usage: python -I -B -X utf8 test_check.py [--root REPO] [--npc-root TREE]  (the npc-claim mutation needs TREE = tree with the blk-npcs-sb tables)"""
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
mutate("wrong level", lambda d: edit(d, "67983.json", lambda o: o.update(level=o["level"] + 1)))
mutate("wrong name", lambda d: edit(d, "67984.json", lambda o: o.update(name="x")))
mutate("wrong previous", lambda d: edit(d, "67985.json", lambda o: o["requirements"].update(previous=[1])))
mutate("steps without 255", lambda d: edit(d, "67986.json", lambda o: o["steps"].pop()))
mutate("closed caps stale", lambda d: edit(d, "67999.json", lambda o: o.update(closedCapabilities=[])))
mutate("register order", lambda d: edit(d, "register.json", lambda o: o["slice"]["ids"].reverse()))
mutate("registered true", lambda d: edit(d, "register.json", lambda o: o.update(registered=True)))
mutate("open count lie", lambda d: edit(d, "67982.json", lambda o: o["definition"].update(openCount=0, complete=True)))
mutate("pinned lie", lambda d: edit(d, "67982.json", lambda o: o["steps"][1]["interactions"][0].update(pinned=True)))
mutate("bound kill without name", lambda d: edit(d, "68490.json", lambda o: [k.update(names=[]) for s in o["steps"] for k in s["kills"]]))
mutate("gate for served territory", lambda d: edit(d, "68004.json", lambda o: o["definition"]["gates"].append(dict(kind="zone-not-served", datum="x", territoryId=128))))
mutate("missing scene map", lambda d: (d / "scenes" / "67990.json").unlink())
if HAVE_NPC:
  mutate("npc claim absent", lambda d: edit(d, "67984.json", lambda o: [n.update(enpcBaseId=999) for s in o["steps"] for n in s["targetEnpc"] if n["npcTable"]["status"] == "ok"]))
mutate("unknown step without open item", lambda d: edit(d, "67982.json", lambda o: o["definition"].update(open=[x for x in o["definition"]["open"] if x["kind"] != "step-completion-open"], openCount=len([x for x in o["definition"]["open"] if x["kind"] != "step-completion-open"]))))
mutate("kill without placement item", lambda d: edit(d, "68490.json", lambda o: o["definition"].update(open=[x for x in o["definition"]["open"] if x["kind"] != "kill-placement-open"], openCount=len([x for x in o["definition"]["open"] if x["kind"] != "kill-placement-open"]), complete=False)))
if HAVE_NPC:
    mutate("npc instance mismatch", lambda d: edit(d, "67984.json", lambda o: [n["npcTable"].update(instanceId=1) for s in o["steps"] for n in s["targetEnpc"] if n["npcTable"]["status"] == "ok"]))
print("test_check: all passed")
