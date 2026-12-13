"""Tests for the doh-CRP lane: one positive run on the real data and negative mutations on copies in a temp dir (nothing is written to the repo).
usage: py -I -B -X utf8 tools/e27-doh-CRP/test_doh_crp.py [--root REPO] [--data DIR]"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_doh_crp as C  # noqa: E402
import crp_lib as L  # noqa: E402

root = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else HERE.parents[1]
data = Path(sys.argv[sys.argv.index("--data") + 1]) if "--data" in sys.argv else root / "data/original-client/quests/e27-doh-CRP"
files = C.load_dir(data)
R = L.derive(root, data / L.SCENE_SNAPSHOT)
results = []


def case(name, expect_fail, mutate):
    f = copy.deepcopy(files)
    mutate(f)
    fails = C.check(root, f, data, R)
    ok = bool(fails) == expect_fail
    results.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  fails=%s" % fails[:3]))


case("positive: shipped data passes", False, lambda f: None)
case("negative: registering 65674 is refused", True, lambda f: f["register.json"].__setitem__("register", [65674]))
case("negative: renamed item is refused", True, lambda f: f["65675.json"]["itemRequirements"][0].__setitem__("name", "楓木圓盾"))
case("negative: dropped blocker is refused", True, lambda f: f["65675.json"]["blockers"].pop(0))
case("negative: registrable true is refused", True, lambda f: f["65674.json"].__setitem__("registrable", True))
case("negative: unlabeled blocker is refused", True, lambda f: f["65675.json"]["blockers"][0].pop("label"))
case("negative: drifted served set is refused", True, lambda f: f["register.json"]["front"]["served"].append("crafting"))
case("negative: quantity changed is refused", True, lambda f: f["65676.json"]["itemRequirements"][0].__setitem__("quantity", 3))
case("negative: extra file is refused", True, lambda f: f.__setitem__("stray.json", {}))
# stats that must hold on the re-derived data
for name, cond in [("13 definitions", len(R["defs"]) == 13), ("65676 needs 12 x 梣木木材 (NQ or HQ)", [(x["itemId"], x["quantity"], x["hqRequired"]) for x in R["defs"][65676]["itemRequirements"]] == [(5364, 12, False)]),
                   ("front supports quest battle declarations but not crafting", "quest-battle" in R["served"] and not (R["served"] & {"eobj-interact", "crafting"})),
                   ("CRP is not in ClassJobIds", "CRP" not in R["facts"]["classJobIds"])]:
    results.append(bool(cond))
    print(("ok   " if cond else "FAIL ") + name)
print("%d/%d passed" % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
