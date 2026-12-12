"""blk-npcs-shb: copy the scratch outputs into stage/ (repo-relative layout) and write npc-src/ + overlap-hw/ next to it.
Rules (recorded in STATUS.md): patch = canonical whole-bg files (all but the four HW territories 399/402/419/463, which belong to blk-npcs-hw's slice and go to overlap-hw/)
+ sibling files that carry at least one NPC or EObj; siblings without any are OPEN (no Level type-8 row for that territory) and are not shipped.
Usage: assemble_stage.py <scratch_root>"""
import sys, json, shutil
from pathlib import Path
SCR = Path(sys.argv[1]); LANE = Path(__file__).resolve().parents[1]
HW = {399, 402, 419, 463}
plan = json.load(open(SCR / "plan.json", encoding="utf8"))
stage = LANE / "stage"; shutil.rmtree(stage, ignore_errors=True)
npcdir = stage / "data/original-client/npcs"; npcdir.mkdir(parents=True)
trav = stage / "data/original-client/travel"; trav.mkdir(parents=True)
ov = LANE / "overlap-hw"; shutil.rmtree(ov, ignore_errors=True); ov.mkdir()
srcdir = LANE / "npc-src"; shutil.rmtree(srcdir, ignore_errors=True); srcdir.mkdir()
def put(p, dst):
    raw = Path(p).read_bytes()
    assert b"\r" not in raw
    if not raw.endswith(b"\n"): raw += b"\n"
    Path(dst).write_bytes(raw)
shipped, open_, hw = {}, {}, {}
for f in sorted((SCR / "out-canonical").glob("*.json")):
    t = int(f.stem); d = json.load(open(f, encoding="utf8"))
    if t in HW: put(f, ov / f.name); hw[t] = d["counts"]["npcs"]; continue
    put(f, npcdir / f.name); shipped[t] = dict(kind="canonical", npcs=d["counts"]["npcs"], eobjs=d["counts"]["eobjs"], aetherytes=d["counts"]["aetherytes"], bg=d["bg"])
for f in sorted((SCR / "out/npcs").glob("*.json")):
    t = int(f.stem); d = json.load(open(f, encoding="utf8")); c = d["counts"]
    if c["npcs"] + c["eobjs"] > 0:
        put(f, npcdir / f.name); shipped[t] = dict(kind="sibling-" + d.get("mode", "?"), npcs=c["npcs"], eobjs=c["eobjs"], aetherytes=c["aetherytes"], bg=d["bg"])
    else:
        open_[t] = dict(bg=d["bg"], mode=d.get("mode"), reason="no Level type 8 or 45 row for this TerritoryType and no layout actor attributable to it")
for n in ("zone-lines-shb.json", "aetherytes-shb.json"):
    put(SCR / "out-travel" / n, trav / n)
for bg in sorted({v["bg"] for v in shipped.values()} | {v["bg"] for v in open_.values()}):
    if bg in ("a2f2", "d2e3", "d2f2", "r2t2"): continue
    put(SCR / "npc-src" / (bg + ".json"), srcdir / (bg + ".json"))
json.dump(dict(shipped=shipped, open=open_, overlapHw=hw), open(LANE / "assembly.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(len(shipped), "shipped;", len(open_), "open;", len(hw), "overlap-hw")
