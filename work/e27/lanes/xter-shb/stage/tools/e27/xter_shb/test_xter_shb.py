"""Mutation tests for check_xter_shb.py and an idempotency test for merge_travel_xter_shb.py (scratch copies only).
Run: python -I -B -X utf8 tools/e27/xter_shb/test_xter_shb.py [--root REPO] [--data DIR]"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=None)
ap.add_argument("--data", default=None)
a = ap.parse_args()
HERE = Path(__file__).resolve().parent
ROOT = Path(a.root).resolve() if a.root else HERE.parents[2]
DATA = Path(a.data).resolve() if a.data else ROOT
CHECK = HERE / "check_xter_shb.py"
fails = []


def run(data, *extra):
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(CHECK), "--root", str(ROOT), "--data", str(data), *extra], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def expect(label, code, out, want_fail_text=None):
    ok = (code == 1 and (want_fail_text is None or want_fail_text in out)) if want_fail_text is not None else code == 0
    print("PASS" if ok else "FAIL", label)
    if not ok: fails.append(label); print(out[-800:])


def copy():
    tmp = Path(tempfile.mkdtemp(prefix="xter_shb_test_"))
    for rel in ("data/original-client/spawns", "data/original-client/travel", "data/territories"):
        src = DATA / rel
        dst = tmp / rel
        dst.mkdir(parents=True, exist_ok=True)
        for p in src.glob("*"):
            if p.is_file() and ("xter-shb" in p.name or (rel.endswith("spawns") and p.stem in {"813", "814", "815", "816", "817", "818"}) or p.name.endswith("-shb.json")):
                shutil.copy(p, dst / p.name)
    for cand in (DATA / "data/original-client/travel", ROOT / "data/original-client/travel", ROOT / "work/e27/lanes/blk-npcs-shb/stage/data/original-client/travel"):
        if (cand / "zone-lines-shb.json").exists():
            for n in ("zone-lines-shb.json", "aetherytes-shb.json"): shutil.copy(cand / n, tmp / "data/original-client/travel" / n)
            break
    return tmp


def mutate(tmp, rel, fn):
    p = tmp / rel
    d = json.loads(p.read_text("utf-8")); fn(d); p.write_text(json.dumps(d, ensure_ascii=False), "utf-8")


base = copy()
code, out = run(base, "--travel", str(base / "data/original-client/travel"))
expect("unmodified data passes", code, out)

t = copy(); mutate(t, "data/original-client/spawns/813.json", lambda d: d["ambient"][0]["points"][0].__setitem__("level", 100))
code, out = run(t, "--travel", str(t / "data/original-client/travel")); expect("level outside the field band is rejected", code, out, "outside the field band")
t = copy(); mutate(t, "data/original-client/spawns/813.json", lambda d: d["ambient"][0]["bnpcName"]["tcName"].__setitem__("value", "不存在"))
code, out = run(t, "--travel", str(t / "data/original-client/travel")); expect("a BNpcName text that differs from the sheet is rejected", code, out, "differs from the TC sheets")
t = copy(); mutate(t, "data/original-client/spawns/814.json", lambda d: d["ambient"][0]["points"][1].__setitem__("instanceId", d["ambient"][0]["points"][0]["instanceId"]))
code, out = run(t, "--travel", str(t / "data/original-client/travel")); expect("a duplicate instance id is rejected", code, out, "duplicate instanceId")
t = copy(); mutate(t, "data/original-client/spawns/815.json", lambda d: d["ambient"][0]["points"][0]["position"].__setitem__(0, 1.0))
code, out = run(t, "--travel", str(t / "data/original-client/travel")); expect("a position that differs from its Mappy sighting is rejected", code, out, "differs from its Mappy sighting")
t = copy(); mutate(t, "data/territories/served-index-xter-shb.json", lambda d: d["territories"]["n4f1"].__setitem__("served", "field"))
code, out = run(t, "--travel", str(t / "data/original-client/travel")); expect("a served claim without a baked pack is rejected", code, out, "claims served")
t = copy(); mutate(t, "data/original-client/travel/territories-xter-shb.json", lambda d: d["territories"][0].__setitem__("mountSpeed", 99))
code, out = run(t, "--travel", str(t / "data/original-client/travel")); expect("a territory row that differs from TerritoryType is rejected", code, out, "differs from the TerritoryType row")

# merge: idempotent on a scratch copy of the main travel files
tmp = Path(tempfile.mkdtemp(prefix="xter_shb_merge_"))
for n in ("zone-lines.json", "aetherytes.json", "territories.json"): shutil.copy(ROOT / "data/original-client/travel" / n, tmp / n)
shutil.copy(DATA / "data/original-client/travel/territories-xter-shb.json", tmp)
merge = HERE / "merge_travel_xter_shb.py"
for _ in range(2):
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(merge), "--root", str(ROOT), "--dir", str(tmp)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode: print(r.stdout, r.stderr)
after = json.loads((tmp / "territories.json").read_text("utf-8"))
n_main = len(json.loads((ROOT / "data/original-client/travel/territories.json").read_text("utf-8"))["territories"])
n_ours = len(json.loads((tmp / "territories-xter-shb.json").read_text("utf-8"))["territories"])
ok = len(after["territories"]) == n_main + n_ours - len({t["territory"] for t in after["territories"][:n_main]} & set()) and after["counts"]["territories"] == len(after["territories"])
fee = json.loads((tmp / "aetherytes.json").read_text("utf-8"))["teleportCost"]["inputsPerTerritory"]
ok = ok and "813" in fee and "820" in fee
print("PASS" if ok else "FAIL", "merge is idempotent and adds the fee inputs")
if not ok: fails.append("merge")
print("tests: %d failed" % len(fails))
sys.exit(1 if fails else 0)
