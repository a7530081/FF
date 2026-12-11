"""Replay derived-rotations.json lists through the current engine (window 1.15) and compare with stored pps."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sim as S, derive as D
S.PARTY_WINDOW["mult"] = 1.15
R = json.load(open(os.path.join(HERE, "derived-rotations.json"), encoding="utf-8"))
out = []
for job, J in R["jobs"].items():
    bs = J["brackets"]
    for b in (bs[len(bs) // 2], bs[-1]):
        if job == "BLM" and b["level_min"] < 58:
            continue
        G = [{"action_id": e["action_id"], "cond": [c for c in (e.get("condition") or "").split(" && ") if c and c != "true"]} for e in b["st_priority"]]
        O = [{"action_id": e["action_id"], "cond": [c for c in (e.get("condition") or "").split(" && ") if c and c != "true"]} for e in b["ogcd_priority"]]
        r = D.evaluate(job, b["level_min"], G, O, "party")
        st = b["metrics"]["party_pps_1t_engine_value"]
        out.append((job, b["level_min"], st, round(r["pps"], 2), round(100 * (r["pps"] - st) / st, 2) if st else None))
        print(*out[-1], flush=True)
json.dump(out, open(os.path.join(HERE, "jobs-logs", "replay-check.json"), "w"), ensure_ascii=False)
