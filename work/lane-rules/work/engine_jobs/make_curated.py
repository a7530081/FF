"""Build data/jobs/curated/<job>.json (override schema, reviewed) and <job>.kit.json from the catalogs and generated TC records.

Dispositions follow explicit rules recorded in each reason; pool entries are exactly the catalog pool abilities that the engine
implements. Run: py work/engine_jobs/make_curated.py [JOB ...]. Existing kit files keep their resources/traits/bindings sections
when present (hand-curated), so the script only refreshes the override file and missing kit sections.
"""
import json, os, sys, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
JOBS = os.path.join(ROOT, "data", "jobs")
MANIFEST = json.load(open(os.path.join(JOBS, "catalog-manifest.json"), encoding="utf-8"))["files"]

abilities, jobs = {}, {}
for f in MANIFEST:
    d = json.load(open(os.path.join(JOBS, f), encoding="utf-8"))
    for a in d.get("abilities", []): abilities[a["id"]] = a
    for j in d.get("jobs", []): jobs[j["id"]] = j

# Jobs that must keep an "autoRotation" block, and its model. The list lives in data/jobs/curated/auto-rotation-models.json so the
# JobSim "starters"/"validate" checks read the same reference; a regeneration that would drop a listed block is refused.
_models = os.path.join(JOBS, "curated", "auto-rotation-models.json")
EXPECTED_MODELS = json.load(open(_models, encoding="utf-8"))["models"] if os.path.exists(_models) else {}
POOL_CATS = {"active", "passive", "evolution", "relic", "enhancement"}
BIND_KEYS = ["potency", "comboPotency", "dotPotency", "healPotency"]

# Values the project keeps on purpose, each with its reason (never unlock levels: skills open by level).
ADAPTED = {
    "THM": [(25880, "cooldownSeconds", 10, 30, "TC Sleep is a 2.5 s GCD spell; the V3.1 tactical kit uses an instant 30 s recast so the AI does not chain-sleep (docs/auto-combat-v31.md)."),
            (25880, "castSeconds", 10, None, "Sleep is resolved instantly as a tactical control in V3.1; the TC 2.5 s cast is not modelled.")],
    "BLM": [(25880, "cooldownSeconds", 10, 30, "TC Sleep is a 2.5 s GCD spell; the V3.1 tactical kit uses an instant 30 s recast so the AI does not chain-sleep (docs/auto-combat-v31.md)."),
            (25880, "castSeconds", 10, None, "Sleep is resolved instantly as a tactical control in V3.1; the TC 2.5 s cast is not modelled.")],
    "CNJ": [(16560, "cooldownSeconds", 8, 30, "TC 沉靜 is a 2.5 s GCD spell; like the caster Sleep it is an instant 30 s tactical control in V3.1 so the AI does not chain-sleep."),
            (16560, "castSeconds", 8, None, "Repose is resolved instantly as a tactical control in V3.1; the TC 2.5 s cast is not modelled.")],
    "WHM": [(16560, "cooldownSeconds", 8, 30, "TC 沉靜 is a 2.5 s GCD spell; like the caster Sleep it is an instant 30 s tactical control in V3.1 so the AI does not chain-sleep."),
            (16560, "castSeconds", 8, None, "Repose is resolved instantly as a tactical control in V3.1; the TC 2.5 s cast is not modelled.")],
    "ARC": [(100, "dotPotency", 6, 15, "The TC tooltip of 毒咬箭 omits the poison potency; 15 per tick comes from the official job guide (data/jobs/archer-starter.json reference).")],
    "BRD": [(100, "dotPotency", 6, 15, "The TC tooltip of 毒咬箭 omits the poison potency; 15 per tick comes from the official job guide (data/jobs/archer-starter.json reference).")],
}

# Kit sections owned by this script (overwrite the kit file's values). Gauge names are verbatim TC JobGauge/Addon text.
KIT_EXTRA = {
    "MRD": {"animationLockSeconds": 0.6},
    "WHM": {"resources": [
        {"id": "lily", "name": "治療百合", "maximum": 3, "unlockLevel": 52, "kind": "gauge", "generationSeconds": 20, "generationInCombatOnly": True,
         "source": "TC Action 16531 安慰之心 '發動條件：治療百合' (Lv52); generation of one lily per 20 s in combat from the official WHM job guide (docs/research-sources.md)."},
        {"id": "bloodLily", "name": "血百合", "maximum": 3, "unlockLevel": 74, "kind": "gauge",
         "source": "TC Action 16531/16534 '追加效果：血百合開放'; Action 16535 苦難之心 '發動條件：血百合完全開放' (Lv74)."}]},
    "BRD": {"resources": [{"id": "repertoire", "name": "詩心", "maximum": 3, "unlockLevel": 52, "kind": "gauge",
                           "source": "TC Action 3559 放浪神的小步舞曲 'maxStacks.詩心=3'; Action 7404 完美音調 consumes 詩心 (Lv52). Lost when the song ends."}]},
    "ACN": {"resources": [{"id": "aetherflow", "name": "乙太超流", "maximum": 3, "unlockLevel": 10, "kind": "gauge",
                           "source": "TC Action 16508 吸取能量 '追加效果：2階乙太超流' (Lv10); Action 181 潰爛爆發 '發動條件：乙太超流'. Maximum 3 is TC Action 166 '最大階數：3階' (SCH row); the ACN row states none (implementation_choice)."}]},
    "SMN": {"resources": [{"id": "aetherflow", "name": "乙太超流", "maximum": 3, "unlockLevel": 10, "kind": "gauge",
                           "source": "TC Action 16508 吸取能量 '追加效果：2階乙太超流' (Lv10); Action 3578 痛苦火光 '發動條件：乙太超流'. Maximum 3 is TC Action 166 '最大階數：3階' (SCH row); the ACN row states none (implementation_choice)."}]},
    "SCH": {"resources": [{"id": "aetherflow", "name": "乙太超流", "maximum": 3, "unlockLevel": 45, "kind": "gauge",
                           "source": "TC Action 166 乙太超流 '追加效果：最大階數的乙太超流 最大階數：3階' (Lv45); Action 189 生命活性法 '發動條件：乙太超流'."}]},
    "GLA": {"animationLockSeconds": 0.6},
    "PLD": {"animationLockSeconds": 0.6,
            "resources": [{"id": "oath", "name": "忠義", "maximum": 100, "unlockLevel": 35, "kind": "gauge", "generationSeconds": 3, "generationAmount": 5,
                           "source": "TC Action 3542 盾陣 '發動條件：忠義50點' (Lv35). TC gains 5 忠義 per auto-attack; the engine has no auto-attack, so 5 per 3 s in combat is a stand-in (adaptation, docs/jobs.md)."}]},
    "WAR": {"animationLockSeconds": 0.6,
            "resources": [{"id": "beastGauge", "name": "獸魂", "maximum": 100, "unlockLevel": 35, "kind": "gauge",
                           "source": "TC Action 49 原初之魂 tooltip '發動條件：獸魂50點' (Lv35); Action 45 暴風碎 '獲得10點獸魂'; Action 52 戰嚎 '獲得50點獸魂'."}]},
}
BRD_STANDINS = [
    (118, "damageDealtMultiplier", 1.05, "TC 戰鬥之聲 raises party direct-hit rate by 20%; the engine has no direct-hit roll, so a 5% party damage stand-in is used (project balance value)."),
    (116, "songDamageMultiplier", 1.01, "TC 軍神的讚美歌 raises direct-hit rate by 3%; 1% party damage stand-in (no direct-hit roll). Army's Muse haste is not modelled."),
    (3559, "songDamageMultiplier", 1.01, "TC 放浪神的小步舞曲 raises critical-hit rate by 2%; 1% party damage stand-in (no critical roll)."),
    (7404, "potency", 360, "TC 完美音調 potency 100/220/360 by 詩心 stacks; the engine fires it only at 3 stacks (360); partial stacks lost at song end are recorded as waste."),
]
ARC_ADAPT = [(106, "areaCenteredOnCaster", 1, "TC 連珠箭 is a 12 m frontal cone; the engine has no player cone attack yet, so it hits a 12 m circle around the archer (adaptation, docs/jobs.md).")]
LINE_ADAPT = lambda aid, name, metres: [(aid, "areaCenteredOnCaster", 1, "TC %s is a %d m straight-line attack; the engine has no line shape yet, so it hits a %d m circle around the caster (adaptation, same precedent as ARC 連珠箭, docs/jobs.md)." % (name, metres, metres))]
EXTERNAL = {
    "DRG": LINE_ADAPT(86, "死天槍", 10),
    "ARC": ARC_ADAPT, "BRD": BRD_STANDINS + ARC_ADAPT,
    "MRD": [(38, "damageDealtMultiplier", 1.5, "TC 狂暴 makes the next 3 weaponskills critical direct hits; the engine has no crit/direct-hit roll, so a 1.5x damage stand-in for 3 weaponskills is used (project balance value).")],
    "WAR": [(38, "damageDealtMultiplier", 1.5, "TC 狂暴 makes the next 3 weaponskills critical direct hits; the engine has no crit/direct-hit roll, so a 1.5x damage stand-in for 3 weaponskills is used (project balance value).")],
}

# Jobs whose kit traits are derived from the generated TC Trait records (THM/BLM keep their hand-curated V3.1 kit).
TRAIT_JOBS = {"CNJ", "WHM", "ARC", "BRD", "MRD", "WAR", "GLA", "PLD", "PGL", "MNK", "LNC", "DRG", "ROG", "NIN", "ACN", "SMN", "SCH"}
import re as _re
def derive_traits(abbr):
    out = []
    for t in json.load(open(os.path.join(JOBS, "generated", abbr.lower(), "traits.json"), encoding="utf-8"))["traits"]:
        lvl, text, effects = t["sheet"]["level"], t["description"], []
        m = _re.search(r"造成的傷害提高至基本(?:值|傷害)的([0-9.]+)倍", text)
        if m: effects.append({"tag": "*", "key": "damageMultiplier", "value": float(m.group(1))})
        m = _re.search(r"恢復量也提高至基本值的([0-9.]+)倍", text)
        if m: effects.append({"tag": "*", "key": "healMultiplier", "value": float(m.group(1))})
        if effects and 0 < lvl <= 100:
            out.append({"traitId": t["id"], "name": t["name"], "level": lvl, "effects": effects,
                        "note": "Derived from the TC Trait description by work/engine_jobs/make_curated.py."})
    return out

def kind_for(job, rec, impl):
    fl = rec["flags"]
    if fl.get("limitBreakTier"):
        return "not-applicable", "Limit break tier %s; belongs to the shared party limit-break system, not the job draft." % fl["limitBreakTier"]
    if impl:
        a = abilities[impl[0]]
        cat = a.get("category")
        if cat in POOL_CATS and impl[0] in job.get("allowedSkillIds", []):
            return "keep", "Implemented as %s and offered by the draft at its sheet unlock level." % impl[0]
        if cat == "innate": return "innate", "Implemented as %s; granted at its sheet unlock level without a draft pick." % impl[0]
        if cat == "tactical": return "tactical", "Implemented as %s; a granted tactical/role tool used by the kit and the AI, not a draft card." % impl[0]
        if cat == "limit": return "not-applicable", "Implemented as %s in the party limit-break system." % impl[0]
        return "innate", "Implemented as %s outside the draft." % impl[0]
    if fl.get("conditionalOnly"):
        return "not-applicable", "Conditional follow-up that only exists after its trigger; not offered on its own and not implemented yet."
    if fl.get("roleAction"):
        return "tactical", "Role action; kept as a tactical tool for a later engine slice, never a draft card."
    return "keep", "Kept for the job kit; not implemented in the engine yet so it is not in the draft pool."

def build(abbr):
    job = jobs[abbr]
    gen = json.load(open(os.path.join(JOBS, "generated", abbr.lower(), "actions.json"), encoding="utf-8"))["actions"]
    recs = {r["id"]: r for r in gen}
    usable = lambda a: (not a.get("jobIds") or abbr in a["jobIds"] or (job.get("baseJobId") in a.get("jobIds", []) and a["id"] in job.get("allowedSkillIds", []))) \
        and (a["id"] in job.get("allowedSkillIds", []) or a["id"] in job.get("coreAbilityIds", []) or a["id"] in job.get("requiredRoleAbilityIds", []))
    impl_by_action = {}
    for a in abilities.values():
        if not usable(a): continue
        for s in a.get("sourceActionIds", []):
            if s in recs: impl_by_action.setdefault(s, []).append(a["id"])
    dispositions, pool = [], []
    for r in gen:
        impl = impl_by_action.get(r["id"], [])
        k, reason = kind_for(job, r, impl)
        dispositions.append({"actionId": r["id"], "name": r["name"], "disposition": k, "reason": reason,
                             "evidence": "TC Action.ClassJobLevel %s; generated %s" % (r["sheet"]["unlockLevel"], "/".join(r.get("membership", [])))})
        if k == "keep" and impl:
            a = abilities[impl[0]]
            pool.append({"actionId": r["id"], "reason": "%s %s is implemented by %s." % (r["name"], r["id"], impl[0]),
                         "minPermanentLevel": max(1, r["sheet"]["unlockLevel"] or 1),
                         "recommendedBuilds": []})
    rot = os.path.join(JOBS, "rotations", abbr.lower() + ".json")
    first = min([r["sheet"]["unlockLevel"] for r in gen if (r["sheet"]["unlockLevel"] or 0) > 0] or [1])
    brackets = []
    if os.path.exists(rot):
        for b in json.load(open(rot, encoding="utf-8"))["brackets"]:
            brackets.append({"fromLevel": b["levelMin"], "toLevel": b["levelMax"], "status": "recorded",
                             "strategyRef": "data/jobs/rotations/%s.json#%s" % (abbr.lower(), b["id"])})
    # Fill the uncovered ranges so the brackets are contiguous from the first sheet level to 100.
    filled, expect = [], first
    for b in sorted(brackets, key=lambda b: b["fromLevel"]):
        if b["toLevel"] < expect: continue
        if b["fromLevel"] > expect:
            filled.append({"fromLevel": expect, "toLevel": b["fromLevel"] - 1, "status": "pending", "strategyRef": "pending-reference"})
        b = dict(b, fromLevel=max(b["fromLevel"], expect)); filled.append(b); expect = b["toLevel"] + 1
    if expect <= 100:
        filled.append({"fromLevel": expect, "toLevel": 100, "status": "pending", "strategyRef": "pending-reference"})
    adapted = [{"actionId": aid, "gameplayKey": key, "fromLevel": lvl, **({"value": val} if val is not None else {}),
                "adaptationReason": why} for aid, key, lvl, val, why in ADAPTED.get(abbr, []) if aid in recs]
    curated = {"schemaVersion": 1, "job": abbr,
               "generatedFrom": {"file": "data/jobs/generated/%s/actions.json" % abbr.lower()},
               "curationStatus": "reviewed",
               "notes": "Reviewed engine copy. Skills open by level: every action keeps its TC unlock level. Pool = the catalog pool abilities the engine implements; other kept actions wait for implementation (see docs/jobs.md).",
               "dispositions": dispositions, "draftPool": {"entries": pool}, "adaptedValues": adapted,
               "externalValues": [{"subject": "action.%s" % aid, "gameplayKey": key, "value": val, "source": why, "status": "adopted"} for aid, key, val, why in EXTERNAL.get(abbr, []) if aid in recs],
               "strategyBrackets": filled}
    out = os.path.join(JOBS, "curated", abbr.lower() + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    kitp = os.path.join(JOBS, "curated", abbr.lower() + ".kit.json")
    kit = json.load(open(kitp, encoding="utf-8")) if os.path.exists(kitp) else {"schemaVersion": 1, "job": abbr}
    pooled = {i for e in pool for i in impl_by_action.get(e["actionId"], [])}
    kit.setdefault("projectAbilities", [
        {"abilityId": i, "pool": True, "reason": "Project-original draft ability with no TC action row; balance value local to V3.1."}
        for i in job.get("allowedSkillIds", []) if abilities[i].get("category") in POOL_CATS and i not in pooled
        and not any(s in recs for s in abilities[i].get("sourceActionIds", []))])
    if "levelBindings" not in kit or abbr in TRAIT_JOBS:
        binds = []
        for aid, ids in sorted(impl_by_action.items()):
            for i in ids:
                a = abilities[i]
                if len(a.get("sourceActionIds", [])) != 1: continue
                vals = {}
                for b in recs[aid]["parsed"]["levelBrackets"]: vals.update(b.get("values") or {})
                keys = {k: k for k in BIND_KEYS if k in (a.get("gameplay") or {}) and k in vals}
                # TC positional potency is parsed as positionalPotency.<rear|flank>; the catalog keeps one flat positionalPotency.
                pos = [k for k in vals if k.startswith("positionalPotency.")]
                if "positionalPotency" in (a.get("gameplay") or {}) and pos: keys["positionalPotency"] = pos[0]
                if keys: binds.append({"abilityId": i, "actionId": aid, "keys": keys})
        kit["levelBindings"] = binds
    kit.setdefault("resources", []); kit.setdefault("traits", [])
    kit.update(KIT_EXTRA.get(abbr, {}))
    if abbr in TRAIT_JOBS: kit["traits"] = derive_traits(abbr)
    expected = EXPECTED_MODELS.get(abbr)
    if expected is not None and (kit.get("autoRotation") or {}).get("model") != expected:
        sys.exit("REFUSED %s: the kit would be written without its autoRotation block (expected model %s, found %s); nothing written for this job."
                 % (abbr, expected, (kit.get("autoRotation") or {}).get("model")))
    json.dump(curated, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(kit, open(kitp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(abbr, "actions", len(gen), "pool", len(pool), "project", len(kit["projectAbilities"]), "bindings", len(kit["levelBindings"]),
          "brackets", [(b["fromLevel"], b["toLevel"], b["status"][0]) for b in filled])

for abbr in (sys.argv[1:] or sorted(jobs)):
    build(abbr)
