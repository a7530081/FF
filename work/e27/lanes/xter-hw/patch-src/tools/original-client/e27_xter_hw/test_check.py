"""E27 xter-hw: negative tests of check.py. Usage: python -I -B -X utf8 test_check.py [repo root [data folder]]  (the data folder is copied to a temp dir and mutated there)."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
BASE = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "data/original-client/e27-xter-hw"   # 2nd arg: pre-merge folder
CHECK = Path(__file__).resolve().parent / "check.py"
fail = 0


def run(base):
    p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(CHECK), str(ROOT), str(base)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout


def mutate(name, fn, expect):
    global fail
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "e27-xter-hw"
        shutil.copytree(BASE, dst)
        fn(dst)
        code, out = run(dst)
        ok = code == 1 and expect in out
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            fail += 1
            print(out[:500])


def edit(rel, f):
    def go(dst):
        p = dst / rel
        d = json.loads(p.read_text("utf-8"))
        f(d)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8", newline="\n")
    return go


code, out = run(BASE)
print(("ok   " if code == 0 else "FAIL ") + "unmutated copy passes: " + out.strip().splitlines()[0])
fail += code != 0
mutate("spawn name not verbatim", edit("spawns/397.json", lambda d: d["ambient"][0]["bnpcName"]["tcName"].__setitem__("value", "x" + d["ambient"][0]["bnpcName"]["tcName"]["value"])), "not verbatim")
mutate("duplicate instance id", edit("spawns/398.json", lambda d: d["ambient"][0]["points"][0].__setitem__("instanceId", d["ambient"][1]["points"][0]["instanceId"])), "instance id")
mutate("level above the 3.x cap", edit("spawns/400.json", lambda d: d["ambient"][0]["points"][0].__setitem__("level", 100)), "level 100")
mutate("position outside the bounds", edit("spawns/401.json", lambda d: d["ambient"][0]["points"][0].__setitem__("position", [1e6, 0, 0])), "outside the collision bounds")
mutate("unknown tier label", edit("spawns/402.json", lambda d: d["ambient"][0]["bnpcBase"].__setitem__("tier", "official")), "tier official")
mutate("weather rate changed", edit("territories.json", lambda d: d["territories"][0]["weather"]["entries"][0].__setitem__("rate", 99)), "weather")
mutate("exit destination changed", edit("territories.json", lambda d: next(e for e in d["territories"] if e["exits"]["items"])["exits"]["items"][0].__setitem__("destTerritory", 1)), "destination")
mutate("aetheryte row removed", edit("aethernet.json", lambda d: d["aetherytes"].pop()), "aethernet.json rows differ")
mutate("flight claimed allowed", edit("travel-territories.json", lambda d: d["territories"][0].__setitem__("flyingAllowed", True)), "flyingAllowed")
mutate("zone line destination changed", edit("zone-lines.json", lambda d: d["zoneLines"][0].__setitem__("destInstanceId", 1)), "zone-lines.json differs")
mutate("synthetic id outside int32", edit("spawns/399.json", lambda d: d["ambient"][0]["points"][0].__setitem__("instanceId", 90000000001)), "int32-safe")
mutate("single-observation group in ambient", edit("spawns/398.json", lambda d: d["ambient"][0]["observedInMappy"].__setitem__("rows", 1)), "observations")
mutate("territory dropped from entries", edit("territories.json", lambda d: d["territories"].pop()), "ids")
print("failures:", fail)
sys.exit(1 if fail else 0)
