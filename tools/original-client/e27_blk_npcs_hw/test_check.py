"""Mutation tests for check.py: the checker must accept the generated 428/433 tables and reject each deliberate corruption.
Usage: test_check.py <stage dir>   (read-only)"""
import sys, json, copy
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check

stage = Path(sys.argv[1])
ctx = check.Ctx()
k418 = set(json.loads((check.ROOT / "data/original-client/npcs/418.json").read_text("utf-8"))["npcs"][0])
base = {t: json.loads((stage / ("data/original-client/npcs/%d.json" % t)).read_text("utf-8")) for t in (428, 433, 456)}
fails = 0


def expect(label, doc, T, want_substr):
    global fails
    P = check.check_npc_doc(doc, T, ctx, k418)
    ok = bool(P) if want_substr else not P
    if want_substr:
        ok = any(want_substr in p for p in P)
    print(("ok  " if ok else "FAIL"), label, "->", P[:2])
    fails += 0 if ok else 1


expect("428 clean", base[428], 428, None)
expect("433 clean", base[433], 433, None)
expect("456 level-only clean", base[456], 456, None)
d = copy.deepcopy(base[433]); d["npcs"][0]["name"] = d["npcs"][0]["name"] + "x"; expect("renamed NPC", d, 433, "is not ENpcResident")
d = copy.deepcopy(base[433]); d["npcs"][0]["spawn"]["policy"] = "always"; expect("unknown policy", d, 433, "policy")
d = copy.deepcopy(base[433]); del d["territory"]; expect("missing territory key", d, 433, "missing top-level key")
d = copy.deepcopy(base[433]); d["territory"] = 428; expect("wrong territory id", d, 433, "territory field")
d = copy.deepcopy(base[433]); n = next(x for x in d["npcs"] if x["layerClass"] != "level-only"); n["position"][0] += 5; expect("shifted position", d, 433, "differs")
d = copy.deepcopy(base[433]); d["npcs"].remove(next(x for x in d["npcs"] if x["layerClass"] != "level-only")); expect("dropped NPC breaks the count identity", d, 433, "kept")
d = copy.deepcopy(base[433]); n = next(x for x in d["npcs"] if x["spawn"]["policy"] == "quest-gated"); n["spawn"]["questIds"] = []; expect("gated without quest ids", d, 433, "questIds")
d = copy.deepcopy(base[428]); del d["npcs"][0]["spawn"]; expect("missing spawn", d, 428, "missing key spawn")
print("failures:", fails)
sys.exit(1 if fails else 0)
