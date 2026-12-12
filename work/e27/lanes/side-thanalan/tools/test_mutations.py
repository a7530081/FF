"""Mutation tests for check_side_thanalan.py: each mutation of a copy of the staged tree must make the checker fail.
Usage: python -I -B -X utf8 test_mutations.py <stage> <tmpdir>"""
import json, shutil, subprocess, sys
from pathlib import Path
stage, tmp = Path(sys.argv[1]), Path(sys.argv[2])
REL = "data/original-client/quests/e27-side-thanalan"
PY = sys.executable
def run(root):
    r = subprocess.run([PY, "-I", "-B", "-X", "utf8", str(root / REL / "check_side_thanalan.py"), "--root", "D:/Download/remake"], capture_output=True, text=True, encoding="utf8")
    return r.returncode, r.stdout
def jl(p): return json.load(open(p, encoding="utf8"))
def jd(o, p): p.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
reg = jl(stage / REL / "register.json")
rid = reg["quests"][0]["questId"]
kill = next(q["questId"] for q in reg["quests"] if "kill" in [s["type"] for s in jl(stage / REL / f"{q['questId']}.json")["definition"]["steps"]])
muts = {
    "baseline": lambda r: None,
    "gil changed": lambda r: (lambda e: (e["rewards"].__setitem__("gil", e["rewards"]["gil"] + 1), jd(e, r / REL / f"{rid}.json")))(jl(r / REL / f"{rid}.json")),
    "expFactor changed": lambda r: (lambda e: (e["rewards"].__setitem__("expFactor", e["rewards"]["expFactor"] + 50), jd(e, r / REL / f"{rid}.json")))(jl(r / REL / f"{rid}.json")),
    "kill name altered": lambda r: (lambda e: ([k.__setitem__("name", k["name"] + "x") for s in e["definition"]["steps"] for k in s["kills"]], jd(e, r / REL / f"{kill}.json")))(jl(r / REL / f"{kill}.json")),
    "open gate in a registered quest": lambda r: (lambda e: (e["definition"]["gates"].append("kill target BNpcBase 1 has no BNpcName"), jd(e, r / REL / f"{rid}.json")))(jl(r / REL / f"{rid}.json")),
    "unserved capability": lambda r: (lambda e: (e["definition"]["capabilities"].append("emote"), jd(e, r / REL / f"{rid}.json")))(jl(r / REL / f"{rid}.json")),
    "scene map removed": lambda r: (r / REL / "scenes" / f"{rid}.json").unlink(),
    "register entry dropped": lambda r: (lambda g: (g["quests"].pop(), g.__setitem__("count", len(g["quests"])), jd(g, r / REL / "register.json")))(jl(r / REL / "register.json")),
    "issuer renamed": lambda r: (lambda e: (e["issuer"].__setitem__("name", "X"), jd(e, r / REL / f"{rid}.json")))(jl(r / REL / f"{rid}.json")),
}
bad = 0
for name, fn in muts.items():
    d = tmp / name.replace(" ", "_")
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(stage / REL, d / REL)
    fn(d)
    rc, out = run(d)
    ok = (rc == 0) if name == "baseline" else (rc != 0)
    bad += not ok
    print(("ok  " if ok else "BAD ") + name, "rc", rc, (out.strip().splitlines() or [""])[-1] if rc else "")
sys.exit(1 if bad else 0)
