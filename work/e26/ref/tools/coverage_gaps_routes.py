"""Cross-check reference route_steps (Questionable TC-port routes) against project definitions-e25d.json. Read-only."""
import sys, gzip, json, collections, math
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ref = sys.argv[1]
defs = json.load(open("D:/Download/remake/data/original-client/quests/definitions-e25d.json", encoding="utf-8-sig"))["quests"]
pq = {q["questId"]: q for q in defs}
routes = collections.defaultdict(list)
src = collections.Counter()
with gzip.open(ref, "rt", encoding="utf-8") as f:
    for l in f:
        d = json.loads(l)
        if d["quest_id"] in pq: routes[d["quest_id"]].append(d)
        src[(d.get("snapshot"), d["source_url"].split("/blob/")[0][-40:], d["source_url"].split("/blob/")[1][:12])] += 1
print("route sources:", src.most_common(4))
grp = collections.Counter(); cov = collections.Counter()
for q in defs:
    g = "msq" if any(x.startswith("msq") for x in q["groups"]) else "class" if any(x.startswith("class") for x in q["groups"]) else "other"
    grp[g] += 1; cov[g] += q["questId"] in routes
print("project definitions by group:", dict(grp), "with reference route:", dict(cov))
# position agreement
ok = bad = 0; badl = []
for qid, steps in routes.items():
    q = pq[qid]; known = {}
    for who in ("issuer", "receiver"):
        w = q.get(who) or {}
        if w.get("position"): known[w.get("enpcBaseId")] = (w["position"], w.get("territoryId"))
    for s in q["steps"]:
        for t in s.get("targetEnpc") or []:
            if t.get("position"): known.setdefault(t["enpcBaseId"], (t["position"], t.get("territoryId")))
        for t in s.get("targetEobj") or []:
            if t.get("position"): known.setdefault(t["eobjId"], (t["position"], t.get("territoryId")))
    seen = set()
    for r in steps:
        st = r["step"]; did = st.get("DataId"); pos = st.get("Position")
        if did in known and pos and (qid, did) not in seen and st.get("TerritoryId") == known[did][1]:
            seen.add((qid, did)); p = known[did][0]
            dist = math.dist(p, (pos["X"], pos["Y"], pos["Z"]))
            if dist <= 5: ok += 1
            else: bad += 1; badl.append((qid, did, round(dist, 1)))
print("DataId position agreement (<=5 m, same territory):", ok, "of", ok + bad, "mismatch sample", badl[:8])
# interaction types vs project gates
it = collections.Counter(); est = collections.Counter()
gatehelp = collections.defaultdict(list)
for qid, steps in routes.items():
    q = pq[qid]; gates = " | ".join(q.get("gates") or [])
    kinds = collections.Counter(r["step"].get("InteractionType") for r in steps)
    for k, v in kinds.items(): it[k] += v
    spawn = sorted({r["step"].get("EnemySpawnType") for r in steps if r["step"].get("EnemySpawnType")})
    for s in spawn: est[s] += 1
    kills = sorted({k for r in steps for k in (r["step"].get("KillEnemyDataIds") or [])} | {c.get("DataId") for r in steps for c in (r["step"].get("ComplexCombatData") or [])})
    if "K2" in gates: gatehelp["K2"].append((qid, spawn, kills))
    if "has no BNpcName" in gates: gatehelp["noName"].append((qid, spawn, kills))
    if "no placement" in gates: gatehelp["noPlacement"].append((qid, [(r["sequence_value"], r["step"].get("InteractionType"), r["step"].get("DataId"), r["step"].get("TerritoryId")) for r in steps if r["step"].get("InteractionType") in ("AcceptQuest", "CompleteQuest")]))
    if "no scene mapping" in gates or "order-dp" in gates: gatehelp["scene"].append(qid)
    if "UI8 counter" in gates: gatehelp["counter"].append((qid, spawn, kills))
print("InteractionType totals in ARR-project quests:", it.most_common())
print("EnemySpawnType quest counts:", est.most_common())
ng = collections.Counter()
for q in defs:
    g = " | ".join(q.get("gates") or [])
    for k, pat in (("K2", "K2"), ("noName", "has no BNpcName"), ("noPlacement", "no placement"), ("scene", "order-dp"), ("counter", "UI8 counter")):
        if pat in g or (k == "scene" and "no scene mapping" in g): ng[k] += 1
print("project gated quests:", dict(ng), "of which with route:", {k: len(v) for k, v in gatehelp.items()})
for k in ("K2", "noName", "counter", "noPlacement"):
    print("--", k)
    for row in gatehelp[k][:45]: print("  ", row)
# step-type differences: route UseItem/Emote/Say/Action on a seq vs project step type
diff = collections.Counter(); ex = collections.defaultdict(list)
for qid, steps in routes.items():
    ptype = {s["seq"]: s["type"] for s in pq[qid]["steps"]}
    for r in steps:
        k = r["step"].get("InteractionType")
        if k in ("UseItem", "Emote", "Say", "Action", "Combat", "WaitForObjectAtPosition", "Duty", "SinglePlayerDuty"):
            key = (k, ptype.get(r["sequence_value"]))
            diff[key] += 1
            if len(ex[key]) < 4: ex[key].append((qid, r["sequence_value"]))
print("route interaction vs project step type:")
for k, v in diff.most_common(): print("  ", k, v, ex[k])
