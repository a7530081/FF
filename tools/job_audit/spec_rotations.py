"""E22 translation layer: rotation spec files -> engine spec rotations (data/jobs/spec-rotations/<job>.json).

Input precedence (owner 2026-12-08: rotations are judged from the skills' own content):
  1. work/lane-rotations/derive/derived-rotations.json  (text-derived, simulated; st / solo / ogcd / aoe lists per level bracket)
  2. guide specs work/lane-rotations/{physical-dps,tanks-healers,casters}/rotations.json are NOT used for the damage lists when the
     derived bracket exists; they stay the reference for role duties (implemented by the role planner, RoleRotation.cs) and are
     compared in work/lane-rotations/derive/guide-differences.json.

Translation (three condition vocabularies -> src/Reimagined.Runs/Strategy.cs vocabulary):
  * '&&' / ' AND ' split; 'not ' prefix kept; 'true' -> no condition.
  * action ids (combo.last / cooldown.ready / charges / afford) -> catalog ability ids usable by the engine job.
  * status.self / status.target names are TC status names. They must be a status name the catalog applies (ActiveStatus matches names);
    a DoT status name (skills.json statusesGranted of a DoT action) maps to the applying ability id (enemy Dots are keyed by ability).
  * gauges: THM/BLM AF/UI/UH/POLY/PARADOX/AS -> engine gauges; TH -> status.self:thunderhead flag atom 'proc:thunderhead';
    FS -> 'proc:firestarter'; TC gauge names -> kit resource ids by name.
  * combo.step.hitN on action X -> combo.last:<X's Action.ActionCombo predecessor> (E23).
  * anything else (POLYGAP, SW, unknown names) drops the entry; every drop is reported (no silent false).
Class engine jobs (THM, CNJ, ...) continue past Lv29 in the original game, so their file also carries the job's brackets (BLM, WHM, ...)
from Lv30; entries whose ability the class does not own are skipped at run time.
Run: py -B tools/job_audit/spec_rotations.py   (writes data/jobs/spec-rotations/*.json and evidence/jobs/spec-rotation-coverage.json)
"""
import json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
JOBS = os.path.join(ROOT, "data", "jobs")
DERIVED = os.path.join(ROOT, "work", "lane-rotations", "derive", "derived-rotations.json")
SKILLS = os.path.join(ROOT, "work", "lane-rotations", "derive", "skills.json")
OUT = os.path.join(JOBS, "spec-rotations")

MANIFEST = json.load(open(os.path.join(JOBS, "catalog-manifest.json"), encoding="utf-8"))["files"]
abilities, jobs = {}, {}
for f in MANIFEST:
    d = json.load(open(os.path.join(JOBS, f), encoding="utf-8"))
    for a in d.get("abilities", []): abilities[a["id"]] = a
    for j in d.get("jobs", []): jobs[j["id"]] = j
# E22 original-quest-lock-v1: Action.UnlockLink (Quest row) per TC action from the generated sheet records (BLU, a limited job, excluded).
# An entry whose action is quest-locked carries "questLock"; the engine skips it (not owned) until the quest is complete and the next entry
# of the list is the fallback. The loader checks questLock == the ability's RequiredQuestId.
quest_lock = {}
combo_pred = {}   # E23: Action.ActionCombo (sheet comboPredecessor) per action
for _d in sorted(os.listdir(os.path.join(JOBS, "generated"))):
    _p = os.path.join(JOBS, "generated", _d, "actions.json")
    if not os.path.isfile(_p): continue
    for _x in json.load(open(_p, encoding="utf-8"))["actions"]:
        if (_x["sheet"].get("comboPredecessor") or {}).get("id"): combo_pred.setdefault(_x["id"], _x["sheet"]["comboPredecessor"]["id"])
        if not _x["flags"].get("limitedJob") and _x["sheet"].get("unlockLink"):
            quest_lock.setdefault(_x["id"], (_x["sheet"]["unlockLink"], (_x["sheet"].get("unlockQuest") or {}).get("name") or ""))
resources = {}
for job in jobs:
    p = os.path.join(JOBS, "curated", job.lower() + ".kit.json")
    if os.path.exists(p):
        for r in json.load(open(p, encoding="utf-8")).get("resources", []): resources.setdefault(job, {})[r.get("name")] = r["id"]

# every status name the catalog can apply or require (ActiveStatus / EnemyStatus match by id or name)
status_names = set()
def walk(o):
    if isinstance(o, dict):
        if isinstance(o.get("name"), str) and "id" in o and ("seconds" in o or "target" in o or "stacks" in o): status_names.add(o["name"])
        for k, v in o.items():
            if k in ("requiresStatus", "requiresAnyStatus") and isinstance(v, str) and v: status_names.add(v)
            walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
for a in abilities.values(): walk(a.get("gameplay", {}))

skills = json.load(open(SKILLS, encoding="utf-8"))["jobs"]
dot_status = {}   # (job, TC status name) -> action id that applies it as a DoT
for job, j in skills.items():
    for a in j["actions"]:
        for b in a.get("brackets", []):
            if b.get("dot"):
                for g in a.get("statusesGranted") or []: dot_status.setdefault((job, g["name"]), set()).add(a["id"])

ASPECT = {"AF": "gauge:astralFire", "UI": "gauge:umbralIce", "UH": "gauge:umbralHearts", "POLY": "gauge:polyglot",
          "PARADOX": "gauge:paradox", "AS": "gauge:astralSoul"}
PROC = {"TH": "proc:thunderhead", "FS": "proc:firestarter"}
CLASS_OF = {j["id"]: j.get("baseJobId") for j in jobs.values()}
JOB_OF = {v: k for k, v in sorted(CLASS_OF.items()) if v}
JOB_OF["ACN"] = "SMN"   # the arcanist's own (damage) line continues as Summoner; SCH below Lv30 uses the ACN brackets
STATUS_PROC = {"猛者": "proc:hawkseye", "鷹眼": "proc:hawkseye"}   # TC 鷹眼 (status 3861, Hawk's Eye; derive v2) / 猛者 (v1 name): the engine HawksEye state, not a KitStatus

def usable(job, a):
    j = jobs[job]
    ids = a.get("jobIds") or []
    # same rule as JobDefinition.CanUseClassSkill (src/Reimagined.Runs/Catalog.cs)
    return not ids or job in ids or (j.get("baseJobId") in ids and a["id"] in j.get("allowedSkillIds", []))

def ability_for(job, action_id):
    hits = [a["id"] for a in abilities.values() if action_id in a.get("sourceActionIds", []) and usable(job, a)]
    return sorted(hits)[0] if hits else None

class Drop(Exception): pass

# derive v2 (2.0.0): PGL/MNK forms as gauge:FORM (0 none, 1 opo-opo, 2 raptor, 3 coeurl; jobs/monk module). The engine keeps the forms as
# the TC statuses the form actions apply (data/jobs/pugilist-starter.json applyStatus).
FORM_STATUS = {1: "魔猿身形", 2: "盜龍身形", 3: "猛虎身形"}
def form_atoms(op, v):
    v = int(float(v))
    if op == "==" and v in (2, 3): return ["status.self:%s present" % FORM_STATUS[v]]
    if (op == "<=" and v == 1) or (op == "<" and v == 2) or (op == "==" and v == 1):
        return ["status.self:盜龍身形 absent", "status.self:猛虎身形 absent"]
    if op == "==" and v == 0: return ["status.self:%s absent" % x for x in FORM_STATUS.values()]
    raise Drop("gauge FORM%s%s has no single-status form" % (op, v))

def holds(op, lhs, rhs):
    return {">=": lhs >= rhs, "<=": lhs <= rhs, "==": lhs == rhs, "!=": lhs != rhs, ">": lhs > rhs, "<": lhs < rhs}[op]

assumed_zero = []   # (job, gauge) pairs whose atoms were evaluated with the unmodelled gauge at 0

def atom(job, src_job, t):
    t = t.strip()
    neg = ""
    if t.startswith("not "): neg, t = "not ", t[4:].strip()
    if t == "true": return None
    m = re.match(r"^(combo\.last|cooldown\.ready|afford):(\d+)$", t)
    if m:
        a = ability_for(job, int(m.group(2)))
        if not a: raise Drop("action %s not in catalog for %s" % (m.group(2), job))
        return neg + "%s:%s" % (m.group(1), a)
    m = re.match(r"^charges:(\d+)\s*(>=|<=|==|>|<)\s*([0-9.]+)$", t)
    if m:
        a = ability_for(job, int(m.group(1)))
        if not a: raise Drop("action %s not in catalog" % m.group(1))
        return neg + "charges:%s%s%s" % (a, m.group(2), m.group(3))
    m = re.match(r"^gauge:([^\s<>=!]+)\s*(>=|<=|==|!=|>|<)\s*(-?[0-9.]+)$", t)
    if m:
        name, op, n = m.groups()
        if name in ASPECT: return neg + "%s%s%s" % (ASPECT[name], op, n)
        if name in PROC:
            v = float(n)
            if (op == ">=" and v == 1) or (op == ">" and v == 0) or (op == "==" and v == 1): absent = False
            elif (op == "<" and v == 1) or (op == "==" and v == 0) or (op == "<=" and v == 0): absent = True
            else: raise Drop("proc gauge %s" % t)
            return ("not " if (absent != bool(neg)) else "") + PROC[name]
        if name == "FORM" and not neg: return form_atoms(op, n)
        rid = resources.get(job, {}).get(name) or resources.get(CLASS_OF.get(job) or "", {}).get(name)
        if not rid:
            # derive v2 module gauges the engine does not model (ACN attunement, PGL Perfect Balance, ROG Kazematoi ...): the engine's value is
            # always 0, so an atom true at 0 is dropped (always holds) and an entry needing a non-zero value is dropped (never fires)
            if holds(op, 0.0, float(n)) != bool(neg):
                assumed_zero.append((job, name)); return None
            raise Drop("gauge %s has no engine resource for %s (needs %s%s; engine value 0)" % (name, job, op, n))
        return neg + "gauge:%s%s%s" % (rid, op, n)
    m = re.match(r"^status\.(self|target):(\S+)\s+(present|absent)$", t)
    m2 = re.match(r"^status\.(self|target):(\S+)\s+remaining\s*(<=|<|>=|>)\s*([0-9.]+)s?$", t)
    if m or m2:
        side, name = (m or m2).group(1), (m or m2).group(2)
        arg = None
        rid = resources.get(job, {}).get(name) or resources.get(CLASS_OF.get(job) or "", {}).get(name)
        if side == "self" and m and (rid or name in STATUS_PROC):   # a status that the engine keeps as a gauge or a proc flag
            absent = (m.group(3) == "absent") != bool(neg)
            return ("gauge:%s%s" % (rid, "==0" if absent else ">=1")) if rid else (("not " if absent else "") + STATUS_PROC[name])
        if side == "target" and (src_job, name) in dot_status:
            appliers = sorted({x for x in (ability_for(job, i) for i in dot_status[(src_job, name)]) if x})
            if not appliers: raise Drop("DoT %s applier not in catalog" % name)
            arg = "|".join(appliers + ([name] if name in status_names else []))
        elif name in status_names: arg = name
        elif side == "target" and (named := sorted(a["id"] for a in abilities.values() if a.get("name") == name and usable(job, a)
                                                   and ((a.get("gameplay") or {}).get("dotPotency") or 0) > 0)):
            arg = "|".join(named)        # derive v2 names a DoT after its action (毒咬箭): the engine keys DoTs by the applying ability
        else:
            # a status the catalog never applies is always absent in the engine (derive v2 module statuses such as 盜龍功力, 乙太蓄能)
            absent_holds = (m.group(3) == "absent") if m else (m2.group(3) in ("<=", "<"))
            if absent_holds != bool(neg):
                assumed_zero.append((job, "status:" + name)); return None
            raise Drop("status name %s not applied by the catalog (always absent in the engine)" % name)
        if m: return neg + "status.%s:%s %s" % (side, arg, m.group(3))
        op, n = m2.group(3), m2.group(4)
        if op == "<=" and float(n) == 0:   # remaining<=0 == absent
            return ("not " if neg else "") + "status.%s:%s absent" % (side, arg)
        return neg + "status.%s:%s remaining%s%s" % (side, arg, op, n)
    m = re.match(r"^(mp|target\.ttk|level|self\.hp\.pct|target\.hp\.pct)\s*(>=|<=|==|!=|>|<)\s*(-?[0-9.]+)s?$", t)
    if m: return neg + "%s%s%s" % m.groups()
    m = re.match(r"^enemies\.near\.(target|self)\(([0-9.]+)\)\s*(>=|<=|==|>|<)\s*([0-9]+)$", t)
    if m: return neg + "enemies.near.%s(%s)%s%s" % m.groups()
    if t in ("in_combat", "target.boss", "moving"): return neg + t
    raise Drop("unsupported atom %r" % t)

def entries(job, src_job, lst, report, where):
    out = []
    for e in lst or []:
        a = ability_for(job, e["action_id"])
        if not a:
            report.append({"where": where, "action": e["action_id"], "why": "action not in catalog for " + job}); continue
        try:
            conds = []
            # E23: derive v2 combo.step.hitN on action X means X continues its combo: the last weaponskill was X's sheet combo predecessor
            # (Action.ActionCombo). Before E23 these entries were dropped (LNC Lv20 then only had True Thrust).
            cond = re.sub(r"combo\.step\.hit\d+", lambda _m: ("combo.last:%d" % combo_pred[e["action_id"]]) if e["action_id"] in combo_pred else _m.group(0), e["condition"])
            for x in (atom(job, src_job, s) for s in re.split(r"\s*&&\s*|\s+AND\s+", cond)):
                if isinstance(x, list): conds += [atom(job, src_job, y) for y in x]
                elif x: conds.append(x)
        except Drop as d:
            report.append({"where": where, "action": e["action_id"], "condition": e["condition"], "why": str(d)}); continue
        entry = {"do": a, "when": conds, "basis": e.get("basis"), "action": e["action_id"]}
        src_ids = abilities[a].get("sourceActionIds") or []
        if src_ids and src_ids[0] in quest_lock: entry["questLock"] = quest_lock[src_ids[0]][0]
        out.append(entry)
    return out

def main():
    derived = json.load(open(DERIVED, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    cover = {"schemaVersion": 1, "generatedBy": "tools/job_audit/spec_rotations.py", "source": "work/lane-rotations/derive/derived-rotations.json", "jobs": {}}
    for job in sorted(jobs):
        sources = [job]
        if JOB_OF.get(job): sources.append(JOB_OF[job])      # class continues with its job's brackets from Lv30
        if CLASS_OF.get(job): sources.insert(0, CLASS_OF[job])  # job below its promotion level (AI party member built at a low level)
        brackets, dropped, kept = [], [], 0
        taken = set()
        for src in sources:
            if src not in derived["jobs"]: continue
            for b in derived["jobs"][src]["brackets"]:
                lo, hi = b["level_min"], b["level_max"]
                if any(lo <= t <= hi for t in taken): continue
                rep = []
                br = {"fromLevel": lo, "toLevel": hi, "source": "derived-rotations.json#" + b["id"], "fidelity": b.get("fidelity"),
                      "fidelityGaps": b.get("fidelity_gaps") or [], "aoeMinTargets": b.get("aoe_min_targets"),
                      "st": entries(job, src, b.get("st_priority"), rep, b["id"] + ".st"),
                      "solo": entries(job, src, b.get("solo_st_priority"), rep, b["id"] + ".solo") if b.get("solo_st_priority") else None,
                      "ogcd": entries(job, src, b.get("ogcd_priority"), rep, b["id"] + ".ogcd"),
                      "soloOgcd": entries(job, src, b.get("solo_ogcd_priority"), rep, b["id"] + ".soloOgcd") if b.get("solo_ogcd_priority") is not None else None,
                      "aoe": entries(job, src, b.get("aoe_priority"), rep, b["id"] + ".aoe"),
                      "oracle": {"opener": b.get("opener"), "firstMobCasts": ((b.get("metrics") or {}).get("solo") or {}).get("first_mob_casts"),
                                 "perMobSeconds": ((b.get("metrics") or {}).get("solo") or {}).get("per_mob_seconds")}}
                kept += sum(len(br[k] or []) for k in ("st", "solo", "ogcd", "soloOgcd", "aoe"))
                dropped += rep
                brackets.append(br)
            taken |= {l for br in brackets for l in range(br["fromLevel"], br["toLevel"] + 1)}
        if not brackets: continue
        brackets.sort(key=lambda b: b["fromLevel"])
        out = {"schemaVersion": 1, "job": job, "rule": "e22-spec-rotation-v1",
               "note": "Generated by tools/job_audit/spec_rotations.py from %s; do not edit by hand." % " + ".join(sources),
               "brackets": brackets}
        json.dump(out, open(os.path.join(OUT, job.lower() + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        cover["jobs"][job] = {"sources": sources, "brackets": len(brackets), "entriesKept": kept, "entriesDropped": len(dropped), "dropped": dropped,
                              "assumedZeroGauges": sorted({g for jj, g in assumed_zero if jj == job}),
                              "questLockedEntries": sorted({(e["do"], e["questLock"], br["fromLevel"]) for br in brackets for k in ("st", "solo", "ogcd", "soloOgcd", "aoe")
                                                            for e in (br[k] or []) if e.get("questLock")}, key=lambda t: (t[2], t[0]))}
        print(job, "brackets", len(brackets), "kept", kept, "dropped", len(dropped))
    os.makedirs(os.path.join(ROOT, "evidence", "jobs"), exist_ok=True)
    json.dump(cover, open(os.path.join(ROOT, "evidence", "jobs", "spec-rotation-coverage.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # E22 original-quest-lock-v1 list (coordinator 2026-12-08): every quest-taught action per job, Lv1-100, from the generated TC sheet records
    by_src = {}
    for a in abilities.values():
        if a.get("sourceActionIds"): by_src.setdefault(a["sourceActionIds"][0], []).append(a["id"])
    in_spec = {}
    for job, v in cover["jobs"].items():
        for d, q, l in v.get("questLockedEntries", []): in_spec.setdefault(d, set()).add(job)
    ql = {"schemaVersion": 1, "rule": "original-quest-lock-v1", "generatedBy": "tools/job_audit/spec_rotations.py",
          "source": "data/jobs/generated/<job>/actions.json sheet.unlockLink (installed TC Action.UnlockLink -> Quest); cross-check "
                    "work/lane-jobquests/out/unlock-rules.json questGrantedActions (Action.UnlockLink + Quest.ActionReward)",
          "pending": {"BLU": "limited job: not implemented, kept out of job selection and companions until work/lane-blu/blu-spec.md lands"},
          "jobs": {}}
    for d in sorted(os.listdir(os.path.join(JOBS, "generated"))):
        p = os.path.join(JOBS, "generated", d, "actions.json")
        if not os.path.isfile(p) or d == "blu": continue
        rows = []
        for x in json.load(open(p, encoding="utf-8"))["actions"]:
            if not x["sheet"].get("unlockLink"): continue
            abil = by_src.get(x["id"], [])
            rows.append({"level": x["sheet"]["unlockLevel"], "action": x["id"], "name": x["name"], "owner": (x.get("owner") or {}).get("abbr"),
                         "quest": x["sheet"]["unlockLink"], "questName": (x["sheet"].get("unlockQuest") or {}).get("name"),
                         "catalogAbilities": abil, "inSpecFor": sorted(set().union(*[in_spec.get(i, set()) for i in abil])) if abil else []})
        ql["jobs"][d.upper()] = sorted(rows, key=lambda r: (r["level"], r["action"]))
    json.dump(ql, open(os.path.join(ROOT, "evidence", "jobs", "quest-locked-actions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
