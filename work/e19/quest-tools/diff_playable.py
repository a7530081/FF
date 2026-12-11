# E19: compare a rebuilt playable.json / playable-blocked.json (argv[1] dir) with data/original-client/quests. Prints added/removed quests and
# per-quest field differences of the quests present in both. Read-only.
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.stdout.reconfigure(encoding="utf-8")
new_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "out"
old = json.load(open(ROOT / "data/original-client/quests/playable.json", encoding="utf8"))
new = json.load(open(new_dir / "playable.json", encoding="utf8"))
o = {q["questId"]: q for q in old["quests"]}; n = {q["questId"]: q for q in new["quests"]}
print("old", len(o), "new", len(n), "added", sorted(set(n) - set(o)), "removed", sorted(set(o) - set(n)))
for qid in sorted(set(o) & set(n)):
    keys = sorted(set(o[qid]) | set(n[qid]))
    d = [k for k in keys if o[qid].get(k) != n[qid].get(k)]
    if d:
        print(qid, "differs in", {k: (o[qid].get(k), n[qid].get(k)) for k in d})
for k in sorted(set(old) | set(new)):
    if k != "quests" and old.get(k) != new.get(k):
        print("top-level", k, "old:", json.dumps(old.get(k), ensure_ascii=False)[:300], "| new:", json.dumps(new.get(k), ensure_ascii=False)[:300])
ob = json.load(open(ROOT / "data/original-client/quests/playable-blocked.json", encoding="utf8"))
nb = json.load(open(new_dir / "playable-blocked.json", encoding="utf8"))
obi = {b["questId"]: b for b in ob["blocked"]}; nbi = {b["questId"]: b for b in nb["blocked"]}
print("blocked old", len(obi), "new", len(nbi), "left blocked", sorted(set(obi) - set(nbi)), "newly blocked", sorted(set(nbi) - set(obi)))
print("blocked entries changed:", [q for q in set(obi) & set(nbi) if obi[q] != nbi[q]])
