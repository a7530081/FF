"""Convert data/jobs/rotations/<job>.json brackets into engine strategy rules and report coverage.

For every rotation rule: map TC action ids to the catalog abilities that implement them for the job, translate the condition
strings to the engine condition vocabulary (src/Reimagined.Runs/Strategy.cs) and keep the rule only when at least one action
is implemented and every condition is supported. Writes
  work/engine_jobs/rotation-strategies/<job>.json   rotation-derived strategy (not loaded by the engine)
  evidence/jobs/rotation-strategy-coverage.json      per job/bracket: kept rules, dropped rules and why
Run: py tools/job_audit/rotation_to_strategy.py
"""
import json, os, re, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
JOBS = os.path.join(ROOT, "data", "jobs")
MANIFEST = json.load(open(os.path.join(JOBS, "catalog-manifest.json"), encoding="utf-8"))["files"]
abilities, jobs = {}, {}
for f in MANIFEST:
    d = json.load(open(os.path.join(JOBS, f), encoding="utf-8"))
    for a in d.get("abilities", []): abilities[a["id"]] = a
    for j in d.get("jobs", []): jobs[j["id"]] = j

FLAGS = {"target.boss", "moving", "in_combat", "target.exists", "burst.window", "tank.has_enmity", "combo.window",
         "incoming.tankbuster", "party.cotank.present", "party.healer.dead", "weave.window", "gcd.ready", "tank.role",
         "target.not_targeting_self", "target.casting", "incoming.raidwide", "enemy.casting.interruptible", "incoming.knockback",
         "enemy.on_other_than_self", "combat.in_melee_range", "not_in_combat", "party.debuff.cleansable", "combat.imminent",
         "enemy.in_melee_of_me"}
NUMS = {"level", "mp", "mp.pct", "self.hp.pct", "target.hp.pct", "party.lowest.hp.pct", "party.dead", "party.below.hp.pct",
        "target.ttk", "gcd.remaining", "combo.remaining", "time.since.combat.start", "party.member.hp.pct", "party.avg.hp.pct", "tank.hp.pct"}

def usable(job, a):
    j = jobs[job]
    return (not a.get("jobIds") or job in a["jobIds"] or (j.get("baseJobId") in a.get("jobIds", []))) and \
        (a["id"] in j.get("allowedSkillIds", []) or a["id"] in j.get("coreAbilityIds", []) or a["id"] in j.get("requiredRoleAbilityIds", []))

def ability_for(job, action_id):
    for a in abilities.values():
        if action_id in a.get("sourceActionIds", []) and usable(job, a): return a["id"]
    return None

def convert_condition(job, text):
    t = text.strip()
    neg = ""
    if t.startswith("not "): neg, t = "not ", t[4:].strip()
    def ids(m):
        aid = ability_for(job, int(m.group(2)))
        if aid is None: raise ValueError("unimplemented action %s" % m.group(2))
        return m.group(1) + aid
    t = re.sub(r"^(combo\.last:|cooldown\.ready:|can_use:)(\d+)$", ids, t)
    t = re.sub(r"^(charges:|cooldown\.remaining:)(\d+)(?=\s*[<>=!])", ids, t)
    if re.match(r"^ally\.has_debuff:\S+$", t): return neg + t
    if t in FLAGS: return neg + t
    if re.match(r"^(combo\.last|cooldown\.ready|can_use):[a-z]", t): return neg + t
    if re.match(r"^status\.(self|target):\S+(\s+(present|absent))?$", t): return neg + t
    if re.match(r"^status\.(self|target):\S+\s+remaining\s*(<=|<|>=|>)\s*[0-9.]+s?$", t): return neg + t
    m = re.match(r"^([a-z_.]+(\([0-9.]+\))?)\s*(>=|<=|==|!=|>|<)\s*-?[0-9.]+s?$", t)
    if m and (m.group(1) in NUMS or m.group(1).startswith("enemies.near.")): return neg + t
    if re.match(r"^(gauge|charges|cooldown\.remaining):[^\s<>=!]+\s*(>=|<=|==|!=|>|<)\s*-?[0-9.]+s?$", t): return neg + t
    raise ValueError("unsupported condition %r" % text)

SECTIONS = ["opener", "burst", "defensiveUtility", "upkeep", "resource", "movement", "aoe", "singleTarget"]
DUTIES = ["provokeShirk", "enmity", "pull", "mitigation", "partyMitigation", "healing", "mp"]

def convert(path):
    rot = json.load(open(path, encoding="utf-8"))
    job = rot["job"]
    if job not in jobs: return None, None
    out = {"schemaVersion": 1, "job": job, "note": "Derived from %s; not loaded by the engine." % os.path.relpath(path, ROOT).replace("\\", "/"), "brackets": []}
    report = {"job": job, "brackets": []}
    for b in rot["brackets"]:
        steps = [{"selector": "heal-forecast"}, {"selector": "cleanse"}, {"selector": "acquire-target"}]
        kept, dropped = [], []
        rules = []
        for sec in SECTIONS:
            v = b.get(sec)
            if isinstance(v, list): rules += [(sec, r) for r in v if isinstance(r, dict)]
        for k, v in (b.get("roleDuties") or {}).items():
            if isinstance(v, list): rules += [("duty." + k, r) for r in v if isinstance(r, dict)]
        for sec, r in rules:
            actions, missing = [], []
            for x in r.get("do") or []:
                aid = ability_for(job, x["actionId"]) if isinstance(x, dict) else None
                (actions if aid else missing).append(aid or (x.get("actionId") if isinstance(x, dict) else x))
            try:
                conds = [convert_condition(job, c) for c in r.get("cond") or []]
            except ValueError as e:
                dropped.append({"rule": r.get("id"), "section": sec, "why": str(e)}); continue
            if not actions:
                dropped.append({"rule": r.get("id"), "section": sec, "why": "no implemented action %s" % missing}); continue
            ogcd = all(abilities[a].get("gameplay", {}).get("ogcd") or abilities[a].get("category") == "tactical" for a in actions)
            step = {"id": r.get("id"), "when": conds, "do": actions, "weave": bool(ogcd), "note": sec}
            if sec == "duty.healing": step["target"] = "ally-lowest"
            rules_out = step
            kept.append({"rule": r.get("id"), "section": sec, "do": actions, "partial": missing})
            steps.append(rules_out)
        steps.append({"selector": "priority"})
        out["brackets"].append({"fromLevel": b["levelMin"], "toLevel": b["levelMax"], "status": "recorded",
                                "source": "data/jobs/rotations/%s.json#%s" % (job.lower(), b["id"]), "steps": steps})
        report["brackets"].append({"id": b["id"], "levels": [b["levelMin"], b["levelMax"]], "kept": kept, "dropped": dropped})
    return out, report

reports = []
os.makedirs(os.path.join(ROOT, "work", "engine_jobs", "rotation-strategies"), exist_ok=True)
for path in sorted(glob.glob(os.path.join(JOBS, "rotations", "*.json"))):
    out, rep = convert(path)
    if out is None:
        reports.append({"job": os.path.basename(path)[:-5].upper(), "status": "job not in catalog"}); continue
    json.dump(out, open(os.path.join(ROOT, "work", "engine_jobs", "rotation-strategies", out["job"].lower() + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    reports.append(rep)
    k = sum(len(b["kept"]) for b in rep["brackets"]); d = sum(len(b["dropped"]) for b in rep["brackets"])
    print(out["job"], "kept", k, "dropped", d)
os.makedirs(os.path.join(ROOT, "evidence", "jobs"), exist_ok=True)
json.dump({"schemaVersion": 1, "generatedBy": "tools/job_audit/rotation_to_strategy.py", "jobs": reports},
          open(os.path.join(ROOT, "evidence", "jobs", "rotation-strategy-coverage.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
