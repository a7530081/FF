"""Maps the outputs onto the task baselines (quests, not entries). Writes build/baselines.json and prints it."""
import sys, glob, json, collections
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *
K = jl(OUT / "quest-kills.json")["kills"]
byq = collections.defaultdict(list)
for e in K: byq[(e["source"], e.get("questId"))].append(e)
rank = {"sheet": 0, "reference-bound": 1, "candidate-1-rule": 2, "candidate-2-rules": 2, "missing": 3}
def worst(es): return max((e["nameTier"] for e in es), key=lambda t: rank[t])
res = {}
# job: 85 quests flagged kill-no-bnpcname
flag = []
for f in glob.glob(str(ROOT / "work/lane-jobquests/out/jobquests-*.json")):
    d = jl(f)
    for q in d.get("quests", []):
        caps = q.get("capabilities") or q.get("needs") or []
        caps = [c if isinstance(c, str) else c.get("capability") for c in caps]
        if "kill-no-bnpcname" in caps: flag.append(q.get("questId") or q.get("id"))
c = collections.Counter(); nonekills = 0
for q in flag:
    es = byq.get(("job", q))
    if not es: nonekills += 1; continue
    c[worst(es)] += 1
res["job85"] = dict(flagged=len(flag), worstNameTier=dict(c), noKillEntry=nonekills)
# msq 38 kill-count-missing
plan = jl(ROOT / "work/lane-msq/out/msq-2.0-plan.json")
cm = [q["questId"] if "questId" in q else q["id"] for q in plan["quests"] if q["questId"] in set(plan["order"]) if "kill-count-missing" in json.dumps(q.get("blockedBy") or [])]
okc = sum(1 for q in cm if byq.get(("msq", q)) and all(e["count"] for e in byq[("msq", q)]))
res["msq38"] = dict(flagged=len(cm), nowAllCounted=okc, stillMissing=len(cm) - okc)
# placement 49
nm = [q["questId"] if "questId" in q else q["id"] for q in plan["quests"] if q["questId"] in set(plan["order"]) if "npc-placement-missing" in json.dumps(q.get("blockedBy") or [])]
res["msq49"] = dict(flagged=len(nm))
jd(res, BUILD / "baselines.json"); print(json.dumps(res, ensure_ascii=False))
