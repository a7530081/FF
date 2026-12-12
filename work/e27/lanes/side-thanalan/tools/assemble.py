"""Lane side-thanalan: assemble the patch tree from the scratch pipeline outputs. Reads the main tree read-only; writes only under --stage.
Usage: python -I -B -X utf8 assemble.py --scratch <dir with records-side.json, bp/out, ls/changed> --stage <dir>
See STATUS.md for how the scratch pipeline is produced (tools/pipeline.md)."""
import argparse, collections, glob, json, math, re, shutil, sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
ap = argparse.ArgumentParser(); ap.add_argument("--scratch", required=True); ap.add_argument("--stage", required=True)
a = ap.parse_args()
SC = Path(a.scratch); STAGE = Path(a.stage)
DEST = STAGE / "data/original-client/quests/e27-side-thanalan"
LANE = "side-thanalan"
def jl(p): return json.load(open(p, encoding="utf8"))
def jd(o, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")

# ---------------------------------------------------------------- inputs
ids = jl(SC / "ids.json")
records = jl(SC / "records-side.json")
qjson = {i: jl(ROOT / f"data/story/quests/quests/{i}.json") for i in ids}
bp = SC / "bp/out"
defs = {d["questId"]: d for d in jl(bp / "definitions.json")["quests"]}
playable = {q["questId"]: q for q in jl(bp / "playable.json")["quests"]}
blocked = {b["questId"]: b for b in jl(bp / "playable-blocked.json")["blocked"]}
rules_ready = {q["questId"]: q for q in jl(bp / "playable-rules-ready.json")["quests"]}
scene_dir = SC / "ls/changed/data/original-client/quests/scenes"
e25d = {q["questId"] for q in jl(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"]}
listed = {q["questId"] for q in jl(ROOT / "data/original-client/quests/playable.json")["quests"]}
exp = jl(ROOT / "data/original-client/quests/quest-exp.json")
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf8")
SERVED = sorted(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))

# other lanes that define the same quest id (register.json "questId" / patch file paths); this lane's own folder is excluded
lanes_hits = collections.defaultdict(set)
for f in glob.glob(str(ROOT / "work/e27/lanes/*/register.json")) + glob.glob(str(ROOT / "work/e27/lanes/*/*/data/original-client/quests/*/register.json")) \
        + glob.glob(str(ROOT / "work/e27/lanes/*/stage*/data/original-client/quests/*/register.json")):
    lane = f.replace("\\", "/").split("/lanes/")[1].split("/")[0]
    if lane == LANE: continue
    for m in set(re.findall(r'"questId":\s*(\d+)', Path(f).read_text(encoding="utf8", errors="replace"))):
        if int(m) in qjson: lanes_hits[int(m)].add(lane)
for f in glob.glob(str(ROOT / "work/e27/lanes/*/*.patch")):
    lane = f.replace("\\", "/").split("/lanes/")[1].split("/")[0]
    if lane == LANE: continue
    t = Path(f).read_text(encoding="utf8", errors="replace")
    for m in set(re.findall(r"^\+\+\+ b/\S*?/(\d{5})\.json$", t, re.M)):
        if int(m) in qjson: lanes_hits[int(m)].add(lane + " (patch)")

GROUP = {"薩納蘭支線任務": "side", "非著名調查員支線任務": "investigator", "軍隊任務": "grand-company", "蜥蜴人族任務": "beast-tribe",
         "各族盟友任務": "beast-tribe", "武器強化支線任務": "relic-weapon", "其他任務": "other", "支線劇情任務": "other"}
OWNER = {"beast-tribe": "c5-sys-beast-tribes", "relic-weapon": None}
UNLOCK_PREFIX = ("UNLOCK_", "GL_ASSIGNMENT", "LEVE", "REWARD_MOUNT", "INSTANCEDUNGEON")

# ---------------------------------------------------------------- hubs (greedy 100 m clusters per issuer territory, by quest id)
hubs = []     # {id, territoryId, territoryName, centroid, issuers{name:count}, quests[]}
def hub_of(qid):
    iss = records[str(qid)]["issuer"]
    t, pos = iss["territoryId"], iss["position"]
    for h in hubs:
        if h["territoryId"] == t and math.hypot(h["_c"][0] - pos[0], h["_c"][2] - pos[2]) <= 100:
            h["quests"].append(qid); h["issuers"][iss["name"]] += 1; h["_xs"].append(pos)
            n = len(h["_xs"]); h["_c"] = [sum(p[k] for p in h["_xs"]) / n for k in range(3)]
            return h
    h = {"territoryId": t, "territoryName": iss["territoryName"], "_c": list(pos), "_xs": [pos], "issuers": collections.Counter({iss["name"]: 1}), "quests": [qid]}
    hubs.append(h); return h
hub_for = {}
for q in sorted(qjson):
    hub_for[q] = hub_of(q)
for t in sorted({h["territoryId"] for h in hubs}):
    for k, h in enumerate([x for x in hubs if x["territoryId"] == t], 1):
        h["id"] = f"{t}-{k}"
for h in hubs:
    h["centroid"] = [round(v, 1) for v in h["_c"]]
    h["label"] = f"{h['territoryName']} #{h['id'].split('-')[1]} (issuers: {', '.join(n for n, _ in h['issuers'].most_common(4))})"
    h["issuers"] = dict(h["issuers"].most_common())

def orig_exp(level, f):
    i = min(max(level, 1), len(exp["scaledQuestXp"])) - 1
    return f * exp["scaledQuestXp"][i] * exp["questExpModifier"][i] // 100

# ---------------------------------------------------------------- blockers
def blockers_for(qid):
    out = []
    r = records[str(qid)]
    if not r["completeness"].get("stepsTyped"):
        out.append({"kind": "steps-not-typed", "text": "records: stepsTyped is false (a step has no rule type)"})
        return out
    gates = (blocked.get(qid) or {}).get("reasons", [])
    for g in gates:
        k = ("kill-name-unbound" if "has no BNpcName" in g else "kill-spawn-dataset" if "spawn dataset" in g else "kill-counter" if "counter" in g else
             "scene-map-missing" if "no scene mapping" in g or "no scene map" in g else "scene-map-order-dp" if "order alone" in g else
             "npc-placement" if ("not placed" in g or "placement" in g or "not in the placement" in g) else "grand-company" if "grand company" in g else
             "event-enemies-open" if "event enem" in g or "K2" in g else "other")
        b = {"kind": k, "text": g}
        m = re.search(r"BNpcBase (\d+)", g)
        if k == "kill-name-unbound" and m:
            cands = [c for e in qjson[qid].get("enemies", []) if e.get("bnpcBaseId") == int(m.group(1)) for c in e.get("bnpcNameCandidates", [])]
            b["bnpcBaseId"] = int(m.group(1))
            b["nameCandidates(not bound)"] = [{"bnpcNameId": c["bnpcNameId"], "name": c["name"], "territoryId": c["territoryId"], "category": c["category"]} for c in cands]
            b["shortestMeasurement"] = "live: kill the enemy that advances this ToDo once and read its BNpcName from the actor spawn, or bind by quest-script ConditionType 1 (INFERRED) after a client check"
        out.append(b)
    if qid in rules_ready:
        miss = rules_ready[qid]["frontMissing"]
        out.append({"kind": "capability-not-served", "text": "all data gates pass; front does not serve: " + ", ".join(miss), "capabilities": miss})
    return out

# ---------------------------------------------------------------- prerequisites
def prev_state(pid, registered):
    if pid in listed: return "listed-in-playable.json"
    if pid in registered: return "registered-by-this-lane"
    if pid in e25d: return "defined-e25d-not-listed"
    return "not-defined-anywhere-local"
def reachable(qid, registered, memo):
    if qid in memo: return memo[qid]
    memo[qid] = False
    q = qjson[qid]; prevs = [p["id"] for p in q["requirements"]["previousQuests"]]
    def ok(p): return p in listed or (p in registered and reachable(p, registered, memo))
    res = (not prevs) or (any(ok(p) for p in prevs) if q["requirements"]["previousQuestJoinMeaning"] == "any" else all(ok(p) for p in prevs))
    memo[qid] = res; return res

# ---------------------------------------------------------------- classify
status = {}
reg_ids = set()
for qid in ids:
    r = records[str(qid)]; q = qjson[qid]; cat = q["journal"]["category"]; grp = GROUP.get(cat, "other")
    if qid in e25d:
        status[qid] = ("SKIPPED-OVERLAP", "already defined in definitions-e25d.json (main tree); this lane writes no definition"); continue
    if qid not in playable:
        status[qid] = ("BLOCKED", None); continue
    ups = [u["instruction"] for u in r["unlockParams"]]
    unl = [u for u in ups if u.startswith(UNLOCK_PREFIX)]
    sysr = r["rewards"].get("systemRewards") or []
    if grp == "beast-tribe":
        status[qid] = ("HELD-OWNER", "beast-tribe daily quest: the system lane c5-sys-beast-tribes owns its rules"); continue
    if grp == "relic-weapon":
        status[qid] = ("HELD-OWNER", "relic-weapon quest: the relic/zodiac system is not served"); continue
    od = [(x["seq"], m["actorName"], m["headScene"]) for x in playable[qid]["steps"] for m in x["interactions"] if m["confidence"] == "order-dp"]
    if od:
        status[qid] = ("HELD-ORDER", "an interaction is mapped by order alone (order-dp), seq/actor/scene %s: measure in the client first" % od); continue
    if unl or sysr:
        status[qid] = ("HELD-UNLOCK", "completion unlocks a system the front does not serve: " + ", ".join(unl + [s["name"] for s in sysr])); continue
    status[qid] = ("REGISTERED", None); reg_ids.add(qid)

memo = {}
for qid in sorted(reg_ids): reachable(qid, reg_ids, memo)

# ---------------------------------------------------------------- write per-quest files
SIDE = {"UNLOCK_": "unlock", "HOW_TO": "tutorial-popup", "SCREENIMAGE": "tutorial-popup", "HOWTO": "tutorial-popup"}
entries = []
for qid in ids:
    st, why = status[qid]
    r = records[str(qid)]; q = qjson[qid]; cat = q["journal"]["category"]; grp = GROUP.get(cat, "other"); h = hub_for[qid]
    rew = r["rewards"]
    reward = {"gil": rew["gil"], "expFactor": rew["expFactor"], "originalExp": orig_exp(r["level"], rew["expFactor"]),
              "originalExpBasis": "INFERRED: floor(ExpFactor * ScaledQuestXP(Lq) * QuestExpModifier(Lq) / 100) with data/original-client/quest-exp.json (TC ParamGrow columns; formula shape community datamining)",
              "items": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rew["items"]],
              "optionalItems(choose one)": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rew["optionalItems"]],
              "systemRewards": rew.get("systemRewards") or [], "emote": rew.get("emote"), "action": rew.get("action"),
              "evidence": "MEASURED: Quest sheet GilReward / ExpFactor / ItemReward / ItemCountReward / OptionalItemReward (re-read by the checker)"}
    prereq = [{"questId": p["id"], "name": p["name"], "state": prev_state(p["id"], reg_ids)} for p in q["requirements"]["previousQuests"]]
    d = defs.get(qid)
    scene_file = scene_dir / f"{qid}.json"
    if d is not None and "definitionError" not in d:
        d = json.loads(json.dumps(d)); d["sceneMapFile"] = f"e27-side-thanalan/scenes/{qid}.json"
    blk = blockers_for(qid) if st == "BLOCKED" else ([{"kind": "capability-not-served", "text": f"held: {why}"}] if st.startswith("HELD") else [])
    if st == "BLOCKED" and qid in rules_ready: pass
    conf = sorted({m["confidence"] for s in (d or {}).get("steps", []) for m in s.get("interactions", [])})
    ups = [u["instruction"] for u in r["unlockParams"]]
    ent = {
        "schema": "e27-side-thanalan-quest/1", "questId": qid, "name": r["name"], "nativeId": r["nativeId"], "level": r["level"],
        "journalCategory": cat, "genre": r["genre"], "group": grp, "hub": h["id"], "hubLabel": h["label"],
        "status": st, "statusNote": why,
        "issuer": {"kind": r["issuer"].get("kind"), "id": r["issuer"]["id"], "name": r["issuer"]["name"], "territoryId": r["issuer"]["territoryId"], "position": r["issuer"]["position"]},
        "receiver": {"kind": r["receiver"].get("kind"), "id": r["receiver"].get("id"), "name": r["receiver"].get("name"), "territoryId": r["receiver"].get("territoryId"), "position": r["receiver"].get("position")},
        "rewards": reward, "prerequisites": prereq,
        "prerequisiteJoin": q["requirements"]["previousQuestJoinMeaning"],
        "reachableFromListedQuests": (memo.get(qid) if qid in reg_ids else None),
        "classJobCategory": q["requirements"]["classJobCategory"], "grandCompany": q["requirements"].get("grandCompany"),
        "sideEffects": {"unlockParams": [u for u in ups if u.startswith(UNLOCK_PREFIX)], "tutorialPopups": [u for u in ups if not u.startswith(UNLOCK_PREFIX)]},
        "otherLanes": sorted(lanes_hits.get(qid, [])),
        "sceneConfidence": conf, "blockers": blk,
        "definition": d,
        "evidence": {"quest/actors/rewards": "MEASURED (Quest, ENpcResident, Level sheets via data/story/quests/quests/%d.json)" % qid,
                     "scene map": "INFERRED (work/lane-scenes scene_mapper over the decoded client scripts; client never plays it)",
                     "kill names": "INFERRED (quest listener ConditionType 1 read as BNpcName id; repo policy), not bound by placement evidence",
                     "client behaviour": "OPEN (nothing was run)"}}
    if st == "SKIPPED-OVERLAP":
        ent["definition"] = None
    else:
        jd(ent, DEST / f"{qid}.json")
        if scene_file.exists(): jd(jl(scene_file), DEST / "scenes" / f"{qid}.json")
    entries.append(ent)

# ---------------------------------------------------------------- register / inventory
def brief(e): return {k: e[k] for k in ("questId", "name", "level", "group", "hub", "status")}
reg_entries = []
for e in entries:
    if e["status"] != "REGISTERED": continue
    d = e["definition"]
    reg_entries.append({"questId": e["questId"], "name": e["name"], "level": e["level"], "group": e["group"], "hub": e["hub"], "file": f"{e['questId']}.json",
                        "capabilities": d["capabilities"], "tier": d["tier"], "sceneConfidence": e["sceneConfidence"],
                        "reachableFromListedQuests": e["reachableFromListedQuests"],
                        "prerequisites": e["prerequisites"], "otherLanes": e["otherLanes"],
                        "reward": {"gil": e["rewards"]["gil"], "expFactor": e["rewards"]["expFactor"], "originalExp": e["rewards"]["originalExp"],
                                   "items": e["rewards"]["items"], "optionalItems": e["rewards"]["optionalItems(choose one)"]},
                        "closed": False})
register = {"schema": "e27-lane-register/1", "lane": LANE,
            "note": "Inert until merged. Nothing here was played in the client or run in the server. Registered = every data gate of the repo's quest builder passes, every capability is served by the front (ClientQuests.FrontServedCapabilities), and the quest is not already defined in definitions-e25d.json. A quest whose reachableFromListedQuests is false cannot be offered in normal play until its prerequisite is listed. Integrator: merge quests[].file -> .definition into the definition list and the scene map scenes/<id>.json into the scene directory, then add to the playable list in order.",
            "servedCapabilities": SERVED, "count": len(reg_entries),
            "reachable": sum(1 for x in reg_entries if x["reachableFromListedQuests"]), "quests": reg_entries}
jd(register, DEST / "register.json")
held = [{**brief(e), "reason": e["statusNote"], "file": f"{e['questId']}.json", "capabilities": e["definition"]["capabilities"]} for e in entries if e["status"].startswith("HELD")]
blk_list = [{**brief(e), "file": f"{e['questId']}.json", "blockers": e["blockers"]} for e in entries if e["status"] == "BLOCKED"]
skipped = [{**brief(e), "reason": e["statusNote"]} for e in entries if e["status"] == "SKIPPED-OVERLAP"]
jd({"schema": "e27-side-thanalan-blockers/1", "lane": LANE, "held": held, "blocked": blk_list, "skippedOverlap": skipped}, DEST / "blockers.json")
inv = {"schema": "e27-side-thanalan-inventory/1", "lane": LANE,
       "selection": {"source": "data/story/quests/quests/*.json (Quest/ENpcResident/Level sheet extract)",
                     "rule": "expansion 0 (ARR), classJobLevel[0] <= 50, not inMsq, category not in {主線, 無效分類, 季節活動, any *職業任務, any *特職*, 第七星曆編年史：巴哈姆特}, and (issuer territory in {130,131,140,141,145,146,147} or category == 薩納蘭支線任務)",
                     "territoryNames": {"130": "烏爾達哈現世回廊", "131": "烏爾達哈來生回廊", "140": "西薩納蘭", "141": "中薩納蘭", "145": "東薩納蘭", "146": "南薩納蘭", "147": "北薩納蘭"},
                     "count": len(ids)},
       "hubs": [{k: h[k] for k in ("id", "territoryId", "territoryName", "label", "centroid", "issuers")} | {"quests": h["quests"]} for h in sorted(hubs, key=lambda x: (x["territoryId"], x["id"]))],
       "counts": {"byStatus": dict(collections.Counter(e["status"] for e in entries)), "byGroup": dict(collections.Counter(e["group"] for e in entries))},
       "quests": [brief(e) | {"issuer": e["issuer"]["name"], "gil": e["rewards"]["gil"], "expFactor": e["rewards"]["expFactor"], "originalExp": e["rewards"]["originalExp"],
                              "capabilities": (e["definition"] or {}).get("capabilities"), "otherLanes": e["otherLanes"]} for e in entries]}
jd(inv, DEST / "inventory.json")
print(json.dumps(inv["counts"], ensure_ascii=False), "registered", len(reg_entries), "reachable", register["reachable"], "hubs", len(hubs))
