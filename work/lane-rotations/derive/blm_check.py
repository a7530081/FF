"""BLM INF sensitivity: Umbral Ice MP restore on an ice hit uses the stack count AFTER (default) or
BEFORE the hit's own stack change.  Runs the derived BLM st policy under both and reports pps and the
first fire/ice cycle.  Out: blm-inf-check.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sim import Sim, Policy
from blm import BLM

d = json.load(open(os.path.join(HERE, "derive-out", "BLM.json"), encoding="utf-8"))
res = []
for b in d["brackets"]:
    L = b["level_min"]
    G = [{"action_id": e["action_id"], "cond": [] if e["condition"] == "true" else e["condition"].split(" && ")} for e in b["st_priority"]]
    O = [{"action_id": e["action_id"], "cond": [] if e["condition"] == "true" else e["condition"].split(" && ")} for e in b["ogcd_priority"]]
    row = {"level": L}
    for flag in (True, False):
        BLM.UI_RESTORE_AFTER_STACK = flag
        s = Sim("BLM", L, mode="party", n=1, horizon=180.0, module=BLM)
        st = s.run(Policy(G, O))
        row["after" if flag else "before"] = {"pps": round(st.dmg / 180, 2), "first24": [x[2] for x in st.log[:24]]}
    BLM.UI_RESTORE_AFTER_STACK = True
    row["changes_cycle"] = row["after"]["first24"] != row["before"]["first24"]
    res.append(row)
    print(L, row["after"]["pps"], row["before"]["pps"], row["changes_cycle"])
json.dump(res, open(os.path.join(HERE, "blm-inf-check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
