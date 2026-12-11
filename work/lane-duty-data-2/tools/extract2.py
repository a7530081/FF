"""Second extract: live ACT log rows (v5-runtime/live_logs/normalized) of the zone sessions found by extract.py. Adds to build/extract.json key live_*"""
import json, gzip, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path("D:/Download/remake")
B = ROOT / "work/lane-duty-data-2/build/extract.json"
x = json.load(open(B, encoding="utf8"))
sids = {s["zone_session_id"] for s in x["live_zone_sessions"]}
P = ROOT / "work/world-evidence-pack/v5-runtime/live_logs/normalized/"
for fn in ("npc_observation_incarnations", "npc_actor_action_summary", "npc_repeated_action_intervals", "npc_add_remove_observations", "npc_related_deaths"):
    out = []
    with gzip.open(P / (fn + ".jsonl.gz"), "rt", encoding="utf8") as f:
        for l in f:
            if any(s in l for s in sids):
                out.append(json.loads(l))
    x["live_" + fn] = out
    print(fn, len(out))
json.dump(x, open(B, "w", encoding="utf8"), ensure_ascii=False)
