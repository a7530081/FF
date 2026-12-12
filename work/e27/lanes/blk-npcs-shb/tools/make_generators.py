"""Derive scratch-redirected copies of the two existing generators of data/original-client/npcs/<T>.json:
  work/lane-events/tools/build_enpc_data.py   (canonical whole-bg files: npcs + aetherytes + eobjs, e.g. 156.json)
  work/lane-world-data/tools/build_npcs_world.py (+ common.py, sh.py)  (sibling territories by Level row 'level'/'opening' mode, level-only supplements)
Only paths change (inputs: scratch npc-src/cache/level.json instead of data/territories/npcs, state/ and build/; outputs: scratch).
Usage: python -I -B -X utf8 make_generators.py <scratch_root>"""
import sys
from pathlib import Path
SCR = Path(sys.argv[1]); T = SCR / "tools"; T.mkdir(parents=True, exist_ok=True)
R = Path("D:/Download/remake")
def patch(src, dst, reps):
    s = Path(src).read_text(encoding="utf8")
    for a, b in reps:
        assert s.count(a) >= 1, (src, a)
        s = s.replace(a, b)
    Path(dst).write_text(s, encoding="utf8")
scr = SCR.as_posix()
patch(R / "work/lane-world-data/tools/common.py", T / "common.py", [
    ('LANE = ROOT / "work/lane-world-data"', 'LANE = Path("%s")' % scr), ('BUILD = LANE / "build"', 'BUILD = LANE')])
patch(R / "work/lane-world-data/tools/sh.py", T / "sh.py", [
    ("sys.path.insert(0,'D:/Download/remake/work/lane-world-data/tools/npcs')", "sys.path.insert(0,'D:/Download/remake/work/lane-world-data/tools/npcs')"),
    ("S.EXPANDED=Path('D:/Download/remake/work/lane-world-data/build/schemas_expanded')", "S.EXPANDED=Path('%s/schemas_expanded')" % scr)])
patch(R / "work/lane-world-data/tools/build_npcs_world.py", T / "build_npcs_world.py", [
    ('sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")', 'sys.path.insert(0, "%s/tools")' % scr),
    ('markers = jl(ROOT / ("state/conversion-cache/territories/%s/scene/markers.json" % bg))["markers"]', 'markers = jl(BUILD / ("cache/%s/scene/markers.json" % bg))["markers"]'),
    ('qix = jl(ROOT / "data/original-client/quests/index-by-territory.json")["territories"]', 'qix = jl(ROOT / "data/original-client/quests/index-by-territory.json")["territories"]'),
    ('if __name__ == "__main__":', 'import os, json as _json\nCFG.clear(); CFG.update({int(k): tuple(v) for k, v in _json.loads(os.environ["BLK_CFG"]).items()})\nif __name__ == "__main__":'),
    ('    jd(doc, OUT / "npcs" / ("%d.json" % T))\n    return doc["counts"]', '    jd(doc, OUT / "npcs" / ("%d.json" % T))\n    return doc["counts"]')])
# the world builder writes build/npc-counts.json (BUILD = scratch) and out/npcs-additions (skipped: build_additions only for EXISTING bgs, guarded below)
s = (T / "build_npcs_world.py").read_text(encoding="utf8")
s = s.replace("    if not only:\n        print(\"additions\", build_additions())", "    pass")
(T / "build_npcs_world.py").write_text(s, encoding="utf8")
patch(R / "work/lane-events/tools/build_enpc_data.py", T / "build_enpc_data.py", [
    ('ROOT = Path(__file__).resolve().parents[3]', 'ROOT = Path("D:/Download/remake")\nSCR = Path("%s")\nimport os, json as _j' % scr),
    ('OUT = ROOT / "work/lane-events/changed/data/original-client/npcs"', 'OUT = SCR / "out-canonical"'),
    ('BGS = {"w1t1": 130,', 'BGS = _BGS = {"w1t1": 130,'),
    ('src = ROOT / ("data/territories/npcs/%s.json" % bg)', 'src = SCR / ("npc-src/%s.json" % bg)'),
    ('markers = json.load(open(ROOT / ("state/conversion-cache/territories/%s/scene/markers.json" % bg), encoding="utf8"))["markers"]', 'markers = json.load(open(SCR / ("cache/%s/scene/markers.json" % bg), encoding="utf8"))["markers"]'),
    ('markers="state/conversion-cache/territories/%s/scene/markers.json" % bg', 'markers="(scratch) cache/%s/scene/markers.json (SceneBridge --full-markers of the plan layers)" % bg'),
    ('generatedFrom=dict(npcs=str(src.relative_to(ROOT)).replace("\\\\", "/")', 'generatedFrom=dict(npcs="work/e27/lanes/blk-npcs-shb/npc-src/%s.json (tools/territory/npcs/build_npcs.py output, kept in this lane)" % bg'),
    ('def main():\n', 'def main():\n    BGS.clear(); BGS.update({k: int(v) for k, v in _j.loads(os.environ["BLK_CANON"]).items()})\n')])
print("ok")
s = (T / "build_npcs_world.py").read_text(encoding="utf8")
a = 'generatedFrom=dict(npcs=str(srcpath.relative_to(ROOT)).replace("\\\\", "/")'
assert a in s
s = s.replace(a, 'generatedFrom=dict(npcs="work/e27/lanes/blk-npcs-shb/npc-src/%s.json (tools/territory/npcs/build_npcs.py output, kept in this lane)" % bg')
(T / "build_npcs_world.py").write_text(s, encoding="utf8")
# carry-over of the role fix documented in build_npcs_world.build_additions: quest_ref gives role "issuer+target" when a base both starts and ends
# a quest; the lane-events test (role in (issuer, target, involved)) dropped such NPCs as "quest layer without a quest link".
s = (T / "build_enpc_data.py").read_text(encoding="utf8")
a = 'quest_links = [h for h in hs if h["kind"] == "Quest" and h["role"] in ("issuer", "target", "involved")]'
assert a in s
s = s.replace(a, 'quest_links = [h for h in hs if h["kind"] == "Quest" and any(w in (h["role"] or "") for w in ("issuer", "target", "involved"))]')
(T / "build_enpc_data.py").write_text(s, encoding="utf8")
# Rescue of named actors on layers outside the upstream whitelist (ShB town/camp layers such as DKB_ENPC_001_HANDLER, PUB_BanDwa_001, PUB_BanPix_01 are class "other"):
# build_npcs_world.build already treats every class other than festival/test/opening-only through the quest-link branch (quest-gated when the base has a Quest link,
# else skip); the lane-events builder skipped them. Same rule here, tagged layerClassSource "rescued".
s = (T / "build_enpc_data.py").read_text(encoding="utf8")
a = '            if klass != "generic" and klass != "quest":\n'
assert s.count(a) == 1
b = ('            if klass == "other" and name and quest_links:\n'
     '                klass, klass_src = "quest", "rescued: layer class other (layer name %s is outside the upstream whitelist), kept because the base has a Quest link" % n["layer"]\n') + a
s = s.replace(a, b)
(T / "build_enpc_data.py").write_text(s, encoding="utf8")
