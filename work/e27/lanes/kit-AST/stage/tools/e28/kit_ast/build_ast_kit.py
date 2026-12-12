"""E28 lane kit-AST: builds the 占星術師 (AST, ClassJob 33) kit files from local data only.

Inputs (read-only):
  data/jobs/generated/ast/{actions,traits,statuses}.json   the local TC sheet export (tools/job_audit/build_skill_defs.py)
  data/jobs/curated/whm.kit.json                            healer-v1 thresholds (copied, implementation_choice)
Outputs (all NEW files, written under <out>/ with repo-relative paths):
  data/jobs/e28-kits/AST/astrologian.json   catalog part (job, abilities, build) in the data/jobs/*-starter.json format
  data/jobs/e28-kits/AST/ast.json           curated override (curated/<job>.json schema: every generated action has a disposition)
  data/jobs/e28-kits/AST/ast.kit.json       kit (resources = card gauges, traits, level bindings, autoRotation, astRules)
  data/jobs/e28-kits/AST/strategy.json      strategies/<job>.json format (healer-v1 jobs keep the selector list)
  data/jobs/e28-kits/AST/ast.spec.json       spec-rotations/<job>.json format (level brackets: st / aoe / ogcd + opener oracle)
  data/jobs/e28-kits/AST/kit-table.json     per-level kit: every action / trait / gauge the job owns at each level 30-100, with sources
Every action id, name, level, cast, recast, cost, range, charge count and potency is read from the generated sheet export; only the
rotation ORDER is web-informed (labelled; sources in data/jobs/rotations/ast.json S2/S3, The Balance, patch 7.3).
Usage: python -I -B -X utf8 build_ast_kit.py <repo-root> <out-dir>
"""
import json, os, sys

def _find_root(start):
    d = os.path.abspath(start)
    while not os.path.isfile(os.path.join(d, "docs", "MASTER-SPEC-V3.1.md")):
        parent = os.path.dirname(d)
        if parent == d: raise SystemExit("repo root not found; pass <repo-root>")
        d = parent
    return d
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else _find_root(os.path.dirname(__file__))
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else ROOT   # default: write the kit files in place
GEN = os.path.join(ROOT, "data", "jobs", "generated", "ast")
KIT_DIR = "data/jobs/e28-kits/AST"

def jl(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
ACTIONS_DOC = jl(os.path.join(GEN, "actions.json"))
ACT = {a["id"]: a for a in ACTIONS_DOC["actions"]}
TRAITS = {t["id"]: t for t in jl(os.path.join(GEN, "traits.json"))["traits"]}
STATUS = {s["id"]: s for s in jl(os.path.join(GEN, "statuses.json"))["statuses"]}
JOBHDR = ACTIONS_DOC["job"]
assert JOBHDR["abbr"] == "AST" and JOBHDR["id"] == 33 and JOBHDR["startingLevel"] == 30 and JOBHDR["unlockQuestId"] == 67548

def sh(aid): return ACT[aid]["sheet"]
def name(aid): return ACT[aid]["name"]
def lvl(aid): return sh(aid)["unlockLevel"]
def mp(aid):
    c = sh(aid).get("primaryCost") or {}
    return c["value"] * 100 if c.get("type") == 3 else 0          # TC PrimaryCostType 3 = MP, value x100
def brackets(aid): return (ACT[aid].get("parsed") or {}).get("levelBrackets") or []
def val(aid, key, level=None):
    level = lvl(aid) if level is None else level
    best = None
    for b in brackets(aid):
        if b["fromLevel"] <= level:
            v = (b.get("values") or {}).get(key)
            if isinstance(v, dict): v = v.get("value")
            if v is not None: best = v
    return best
def need(aid, key, level=None):
    v = val(aid, key, level)
    assert v is not None, (aid, name(aid), key)
    return v
def table(aid, key):
    out = {}
    for b in brackets(aid):
        v = (b.get("values") or {}).get(key)
        if isinstance(v, dict): v = v.get("value")
        if v is not None and (not out or list(out.values())[-1] != v): out[b["fromLevel"]] = v
    return out
def status_name(sid):
    assert STATUS[sid]["name"], sid
    return STATUS[sid]["name"]

# ---------------------------------------------------------------------------------------------------------------------------
# Ability definitions. Ids are project ids; every number is taken from the sheet record (sh / val / need) unless commented.
# category: active (GCD attack, pool), evolution (trait upgrade of an active, pool), tactical (granted by level via
# requiredRoleAbilityIds: heals, utilities, cards, draws, role actions).
# ---------------------------------------------------------------------------------------------------------------------------
abilities, gaps = [], {}

def base(aid, ident, category, tags, family=None):
    s = sh(aid)
    g = {}
    if s["gcd"]:
        g["castSeconds"] = s["castSeconds"]
    else:
        g["ogcd"] = True
        g["castSeconds"] = s["castSeconds"]
        g["cooldownSeconds"] = s["recastSeconds"]
    if mp(aid): g["manaCost"] = mp(aid)
    if s["rangeMeters"]: g["rangeMeters"] = s["rangeMeters"]
    a = {"id": ident, "name": name(aid), "sourceActionIds": [aid], "sourceUnlockLevel": max(1, lvl(aid)),
         "iconId": s["icon"]["id"], "minPermanentLevel": max(1, lvl(aid)), "category": category, "jobIds": ["AST"],
         "tags": tags, "gameplay": g}
    if family: a["familyId"] = family
    abilities.append(a)
    return a

def status(sid, ident, target, seconds, **props):
    assert seconds, (sid, ident)
    d = {"id": ident, "name": status_name(sid), "sourceStatusId": sid, "target": target, "seconds": seconds}
    d.update(props)
    return d

def cg(aid):   # the TC cooldown group (Action.CooldownGroup) becomes the engine cooldown group key
    return "ast.cg%d" % sh(aid)["cooldownGroup"]

def evolve(a, rank, base_id, replaces):
    a["rank"] = rank; a["requiresAny"] = [base_id]; a["replaces"] = replaces

# --- GCD damage ---
MALEFIC = [(3596, "ast.malefic"), (3598, "ast.malefic_ii"), (7442, "ast.malefic_iii"), (16555, "ast.malefic_iv"), (25871, "ast.fall_malefic")]
for i, (aid, ident) in enumerate(MALEFIC):
    a = base(aid, ident, "active" if i == 0 else "evolution", ["magic", "single"], "astrologian.malefic")
    a["gameplay"].update({"element": "unaspected", "filler": True, "potency": need(aid, "potency")})
    if i: evolve(a, i + 1, "ast.malefic", [m[1] for m in MALEFIC[:i]])
COMBUST = [(3599, "ast.combust"), (3608, "ast.combust_ii"), (16554, "ast.combust_iii")]
for i, (aid, ident) in enumerate(COMBUST):
    a = base(aid, ident, "active" if i == 0 else "evolution", ["magic", "dot"], "astrologian.combust")
    # potency 1: the engine casts a GCD only for an action with potency > 0 (Gameplay.IsAttack); the TC action has no direct hit.
    # Same convention as sch.bio / sch.bio_ii (data/jobs/arcanist-starter.json). The DoT is the TC tick potency for 30 s.
    a["gameplay"].update({"element": "unaspected", "potency": 1, "dotPotency": need(aid, "dotPotency"),
                          "dotSeconds": need(aid, "duration.無屬性持續傷害")})
    if i: evolve(a, i + 1, "ast.combust", [c[1] for c in COMBUST[:i]])
GRAVITY = [(3615, "ast.gravity"), (25872, "ast.gravity_ii")]
for i, (aid, ident) in enumerate(GRAVITY):
    a = base(aid, ident, "active" if i == 0 else "evolution", ["magic", "area"], "astrologian.gravity")
    a["gameplay"].update({"element": "unaspected", "potency": need(aid, "potency"), "radiusMeters": sh(aid)["effectRangeMeters"]})
    if i: evolve(a, 2, "ast.gravity", ["ast.gravity"])
a = base(25874, "ast.macrocosmos", "active", ["magic", "area"], "astrologian.macrocosmos")
a["gameplay"].update({"element": "unaspected", "potency": need(25874, "potency"), "areaCenteredOnCaster": True,
                      "radiusMeters": sh(25874)["effectRangeMeters"], "secondaryTargetMultiplier": 0.6,
                      "cooldownSeconds": sh(25874)["recastSeconds"], "cooldownGroup": cg(25874)})
gaps["ast.macrocosmos"] = "大宇宙 status (heal 200 + 50% of damage taken when it expires or on 小宇宙) is not modelled; the damage (250/270, others -40%) and its own 180 s recast are."

# --- oGCD damage ---
a = base(37029, "ast.oracle", "active", ["magic", "area"], "astrologian.oracle")
a["gameplay"].update({"element": "unaspected", "potency": need(37029, "potency"), "radiusMeters": sh(37029)["effectRangeMeters"],
                      "secondaryTargetMultiplier": 0.5, "requiresStatus": status_name(3893), "consumesStatus": status_name(3893),
                      "cooldownGroup": cg(37029)})
a = base(7444, "ast.lord_of_crowns", "tactical", ["magic", "area", "card"], "astrologian.minor_arcana")
a["gameplay"].update({"element": "unaspected", "potency": need(7444, "potency"), "areaCenteredOnCaster": True,
                      "radiusMeters": sh(7444)["effectRangeMeters"], "cooldownGroup": cg(7444), "gaugeCost": {"lord": 1}})

# --- heals (GCD) ---
a = base(3594, "ast.benefic", "tactical", ["heal", "single"], "astrologian.benefic")
a["gameplay"].update({"healPotency": need(3594, "healPotency")})
gaps["ast.benefic"] = "Trait 124 吉星效果提高 (Lv36, 15% 福星效果提高: next 福星 critical) is not modelled: the engine has no critical hits."
a = base(3610, "ast.benefic_ii", "tactical", ["heal", "single"], "astrologian.benefic_ii")
a["gameplay"].update({"healPotency": need(3610, "healPotency")})
a = base(3600, "ast.helios", "tactical", ["heal", "area"], "astrologian.helios")
a["gameplay"].update({"healPotency": need(3600, "healPotency"), "healArea": True, "areaCenteredOnCaster": True, "radiusMeters": sh(3600)["effectRangeMeters"]})
a = base(3595, "ast.aspected_benefic", "tactical", ["heal", "single", "hot"], "astrologian.aspected_benefic")
a["gameplay"].update({"healPotency": need(3595, "healPotency"),
                      "applyStatus": status(835, "ast.aspected_benefic", "ally", need(3595, "duration.令目標HP持續恢復"), hotPotency=need(3595, "hotPotency"))})
gaps["ast.hot_level_85"] = "HoT potencies from Lv85 (trait 499: 吉星相位 250, 陽星相位 150) are in the sheet but the engine cannot bind a level table to a status hotPotency (hotPotency is not a top-level gameplay key); the unlock-level HoT is used at every level."
ASPH = [(3601, "ast.aspected_helios", 836), (37030, "ast.helios_conjunction", 3894)]
for i, (aid, ident, sid) in enumerate(ASPH):
    a = base(aid, ident, "active" if i == 0 else "evolution", ["heal", "area", "hot"], "astrologian.aspected_helios")
    a["gameplay"].update({"healPotency": need(aid, "healPotency"), "healArea": True, "areaCenteredOnCaster": True,
                          "radiusMeters": sh(aid)["effectRangeMeters"],
                          "applyStatus": status(sid, ident, "party", need(aid, "duration.令目標HP持續恢復"),
                                                radiusMeters=sh(aid)["effectRangeMeters"], hotPotency=need(aid, "hotPotency"))})
    if i: evolve(a, 2, "ast.aspected_helios", ["ast.aspected_helios"])
a = base(3603, "ast.ascend", "tactical", ["heal", "raise"])
a["gameplay"].update({"raise": True})

# --- heals / mitigation (oGCD) ---
a = base(3614, "ast.essential_dignity", "tactical", ["heal", "single"], "astrologian.essential_dignity")
a["gameplay"].update({"healPotency": need(3614, "healPotency"), "cooldownGroup": cg(3614), "chargesByPermanentLevel": {"78": 2, "98": 3}})
gaps["ast.essential_dignity"] = "Heal 400-900 rising with the target's missing HP (tooltip) is a flat 400 in the engine (no HP-scaled heal)."
a = base(16556, "ast.celestial_intersection", "tactical", ["heal", "single", "shield"], "astrologian.celestial_intersection")
a["gameplay"].update({"healPotency": need(16556, "healPotency"), "cooldownGroup": cg(16556), "chargesByPermanentLevel": {"88": 2},
                      "applyStatus": status(1889, "ast.celestial_intersection", "ally", need(16556, "duration.能夠抵禦一定傷害的防護罩"),
                                            shieldPotency=2 * need(16556, "healPotency"))})
a = base(16553, "ast.celestial_opposition", "tactical", ["heal", "area", "hot"], "astrologian.celestial_opposition")
a["gameplay"].update({"healPotency": need(16553, "healPotency"), "healArea": True, "areaCenteredOnCaster": True,
                      "radiusMeters": sh(16553)["effectRangeMeters"],
                      "applyStatus": status(1879, "ast.celestial_opposition", "party", need(16553, "duration.令目標HP持續恢復"),
                                            radiusMeters=sh(16553)["effectRangeMeters"], hotPotency=need(16553, "hotPotency"))})
a = base(25873, "ast.exaltation", "tactical", ["heal", "single", "defense"], "astrologian.exaltation")
a["gameplay"].update({"applyStatus": status(2717, "ast.exaltation", "ally", need(25873, "duration.擢升"), damageTakenMultiplier=0.9)})
gaps["ast.exaltation"] = "The heal 500 when 擢升 expires is not modelled (no heal at status expiry); the 10% mitigation for 8 s is."
a = base(3613, "ast.collective_unconscious", "tactical", ["heal", "area", "defense"], "astrologian.collective_unconscious")
a["gameplay"].update({"applyStatus": [status(849, "ast.collective_unconscious", "party", 5, radiusMeters=sh(3613)["effectRangeMeters"], damageTakenMultiplier=0.9),
                                      status(956, "ast.collective_unconscious_hot", "party", 15, radiusMeters=8, hotPotency=need(3613, "healPotency"))]})
gaps["ast.collective_unconscious"] = "Channelled dome (ends on any action, movement or turn; the 5 s 10% mitigation re-applies inside) is not modelled: one application of the 5 s mitigation (30 m = Action.EffectRange) and the 15 s HoT inside the 8 m dome (5 s / 15 s / 8 m from the tooltip text, checked by check_ast_kit.py A7)."
a = base(37031, "ast.sun_sign", "tactical", ["defense", "area"], "astrologian.sun_sign")
a["gameplay"].update({"requiresStatus": status_name(3895), "consumesStatus": status_name(3895),
                      "applyStatus": status(3896, "ast.sun_sign", "party", need(37031, "duration.太陽星座"), radiusMeters=sh(37031)["effectRangeMeters"], damageTakenMultiplier=0.9)})
a = base(16559, "ast.neutral_sect", "tactical", ["heal", "buff"], "astrologian.neutral_sect")
a["gameplay"].update({"applyStatus": status(1892, "ast.neutral_sect", "self", need(16559, "duration.unattached"))})
gaps["ast.neutral_sect"] = "Heal +20% and the 吉星相位 / 陽星合相 barriers are not modelled; the 20 s status and (Lv100) 太陽星座預備 are."
a = base(3612, "ast.synastry", "tactical", ["heal", "buff"], "astrologian.synastry")
a["gameplay"].update({"applyStatus": status(845, "ast.synastry", "self", need(3612, "duration.星位合圖"))})
gaps["ast.synastry"] = "Copying 40% of single-target heals to the linked member is not modelled (no heal mirroring); only the status."
a = base(16557, "ast.horoscope", "tactical", ["heal", "area"], "astrologian.horoscope")
a["gameplay"].update({"applyStatus": status(1890, "ast.horoscope", "self", need(16557, "duration.unattached"))})
gaps["ast.horoscope"] = "天宮圖 / 陽星天宮圖 delayed party heal (200 / 400), its 陽星 upgrade and the second press 16558 are not modelled; only the status."
base(7439, "ast.earthly_star", "tactical", ["heal", "area", "ground"], "astrologian.earthly_star")
gaps["ast.earthly_star"] = "Ground-targeted star (Action 7439) maturing after 10 s (205/540 -> 310/720) and its second press 星體爆轟 8324: the engine has no ground placement or delayed detonation. Granted (owned) but has no behaviour key, so the planner never uses it (Gameplay.Supported false)."

# --- buffs / utilities ---
a = base(3606, "ast.lightspeed", "tactical", ["mobile", "buff"], "astrologian.lightspeed")
a["gameplay"].update({"maxCharges": sh(3606)["maxCharges"], "cooldownGroup": cg(3606), "cooldownByPermanentLevel": {"68": 60},
                      "applyStatus": {"id": "ast.lightspeed", "name": "光速", "sourceStatusId": 841, "target": "self",
                                      "seconds": need(3606, "duration.光速"), "castSecondsReduction": 2.5,
                                      "source": "Status sheet row 841 Column0 光速 (not in data/jobs/generated/ast/statuses.json); -2.5 s from the Action 3606 tooltip"}})
gaps["ast.lightspeed"] = "The cast reduction is applied (AstrologianGauges.cs AstCastReduction) but NaturallyInstant does not know it, so a walking client refuses a 光速 spell (client-walking) like any hard cast."
a = base(16552, "ast.divination", "tactical", ["buff", "burst"], "astrologian.divination")
a["gameplay"].update({"applyStatus": status(1878, "ast.divination", "party", need(16552, "duration.占卜"), radiusMeters=sh(16552)["effectRangeMeters"], damageDealtMultiplier=1.06)})

# --- draws and cards (7.3: one draw pair, six arcana, Minor Arcana from 70) ---
SET_ASTRAL = ["balance", "arrow", "spire", "lord"]
SET_UMBRAL = ["spear", "bole", "ewer", "lady"]
a = base(37017, "ast.astral_draw", "tactical", ["card", "draw"], "astrologian.draw")
a["gameplay"].update({"cooldownGroup": cg(37017), "gaugeGain": {**{k: 1 for k in SET_ASTRAL}, "umbralDraw": 1}})
a = base(37018, "ast.umbral_draw", "tactical", ["card", "draw"], "astrologian.draw")
a["gameplay"].update({"cooldownGroup": cg(37018), "gaugeCost": {"umbralDraw": 1}, "gaugeGain": {k: 1 for k in SET_UMBRAL}})
assert cg(37017) == cg(37018)
CARDS = [(37023, "ast.the_balance", "balance", status(3887, "ast.the_balance", "ally", need(37023, "duration.太陽神之衡"), damageDealtMultiplier=1.03)),
         (37026, "ast.the_spear", "spear", status(3889, "ast.the_spear", "ally", need(37026, "duration.戰爭神之槍"), damageDealtMultiplier=1.06)),
         (37024, "ast.the_arrow", "arrow", status(3888, "ast.the_arrow", "ally", need(37024, "duration.放浪神之箭"), healReceivedMultiplier=1.1)),
         (37027, "ast.the_bole", "bole", status(3890, "ast.the_bole", "ally", need(37027, "duration.世界樹之幹"), damageTakenMultiplier=0.9)),
         (37025, "ast.the_spire", "spire", status(3892, "ast.the_spire", "ally", need(37025, "duration.建築神之塔"), shieldPotency=400)),
         (37028, "ast.the_ewer", "ewer", status(3891, "ast.the_ewer", "ally", need(37028, "duration.hot"), hotPotency=need(37028, "hotPotency")))]
for aid, ident, gauge, st in CARDS:
    a = base(aid, ident, "tactical", ["card", "buff"], "astrologian.play")
    a["gameplay"].update({"cooldownGroup": cg(aid), "gaugeCost": {gauge: 1}, "applyStatus": st})
gaps["ast.the_balance"] = "6% for melee-type jobs / 3% for others (tooltip): the engine has no job-type tag on the card target, so the value is the self-target value (healer = other job, 3%); the AI plays it on itself (SpecTarget = self for non-attacks)."
gaps["ast.the_spear"] = "6% for ranged-type jobs / 3% for others (tooltip): self-target value 6% (a healer counted as ranged: INFERRED, web-informed The Balance S3)."
gaps["ast.the_arrow"] = "HP recovery received +10% (status healReceivedMultiplier) has no engine reader (RestoreHealth ignores it)."
a = base(7445, "ast.lady_of_crowns", "tactical", ["heal", "area", "card"], "astrologian.minor_arcana")
a["gameplay"].update({"healPotency": need(7445, "healPotency"), "healArea": True, "areaCenteredOnCaster": True,
                      "radiusMeters": sh(7445)["effectRangeMeters"], "cooldownGroup": cg(7445), "gaugeCost": {"lady": 1}})

# --- role actions (the same TC rows as the CNJ/SCH role abilities, with AST ids as sch.* does) ---
a = base(16560, "ast.repose", "tactical", ["tactical", "control"], "healer.repose")
a["gameplay"] = {"roleEffect": "sleep", "manualIntervention": True, "rangeMeters": sh(16560)["rangeMeters"], "castSeconds": sh(16560)["castSeconds"],
                 "manaCost": mp(16560), "durationSeconds": need(16560, "duration.unattached")}
a = base(7568, "ast.esuna", "tactical", ["heal", "cleanse"], "healer.esuna")
a["gameplay"] = {"cleanseOrWard": True, "durationSeconds": 0, "rangeMeters": sh(7568)["rangeMeters"], "castSeconds": sh(7568)["castSeconds"], "manaCost": mp(7568)}
a = base(7562, "ast.lucid_dreaming", "tactical", ["mana", "recovery"], "healer.lucid_dreaming")
a["gameplay"] = {"ogcd": True, "roleEffect": "lucid", "manualIntervention": True, "cooldownSeconds": sh(7562)["recastSeconds"], "durationSeconds": need(7562, "duration.醒夢"), "castSeconds": 0.0}
a = base(7561, "ast.swiftcast", "tactical", ["mobile", "instant-cast"], "healer.swiftcast")
a["gameplay"] = {"ogcd": True, "roleEffect": "swiftcast", "manualIntervention": True, "cooldownSeconds": sh(7561)["recastSeconds"],
                 "cooldownByPermanentLevel": {"94": 40}, "durationSeconds": need(7561, "duration.即刻詠唱"), "castSeconds": 0.0}
a = base(7559, "ast.surecast", "tactical", ["survival", "knockback"], "healer.surecast")
a["gameplay"] = {"ogcd": True, "roleEffect": "surecast", "manualIntervention": True, "cooldownSeconds": sh(7559)["recastSeconds"], "durationSeconds": need(7559, "duration.沉穩詠唱"), "castSeconds": 0.0}
a = base(7571, "ast.rescue", "tactical", ["utility"], "healer.rescue")
a["gameplay"] = {"ogcd": True, "roleEffect": "rescue", "manualIntervention": True, "rangeMeters": sh(7571)["rangeMeters"], "cooldownSeconds": sh(7571)["recastSeconds"], "castSeconds": 0.0}

BY_ID = {a["id"]: a for a in abilities}
BY_ACTION = {a["sourceActionIds"][0]: a for a in abilities}
assert len(BY_ID) == len(abilities) and len(BY_ACTION) == len(abilities)
pool_ids = [a["id"] for a in abilities if a["category"] in ("active", "evolution")]
granted_ids = [a["id"] for a in abilities if a["category"] == "tactical"]

# trait-derived numbers checked against the export (Trait.Value is 0.1 s)
assert TRAITS[189]["sheet"]["level"] == 68 and TRAITS[189]["name"] == "光速效果提高"
assert TRAITS[644]["sheet"]["level"] == 94

catalog_part = {
    "schemaVersion": 1,
    "sourceClientVersion": ACTIONS_DOC["sourceClientVersion"],
    "reference": "data/jobs/generated/ast/actions.json (local TC Action export); rotation order web-informed: data/jobs/rotations/ast.json sources S2/S3",
    "scope": "E28 kit-AST: 占星術師 Lv30-100 original kit (automatic combat only). Loaded only after the integrator adds this file to catalog-manifest.json (work/e27/lanes/kit-AST/HOOKS.md).",
    "jobs": [{
        "id": "AST", "name": JOBHDR["name"], "partyRole": "healer", "sourceClassJobId": JOBHDR["id"], "promotionLevel": JOBHDR["startingLevel"],
        "requiredUnlocks": ["jobquest.%d" % JOBHDR["unlockQuestId"]], "manaPerThreeSeconds": 200,
        "requiredRoleAbilityIds": granted_ids, "allowedSkillIds": pool_ids,
    }],
    "abilities": abilities,
    "builds": [{"id": "ast.foundation", "name": JOBHDR["name"], "jobIds": ["AST"], "startingAbilityIds": ["ast.malefic", "ast.benefic"],
                "preferredTags": ["heal", "card"], "preferredFamilyIds": ["astrologian.malefic", "astrologian.benefic"],
                "abilityPriority": ["ast.benefic_ii", "ast.benefic", "ast.combust", "ast.malefic"], "approachDistance": 20,
                "burstPolicy": "contextual", "healBelowHealthFraction": 0.65}],
}

# ---------------------------------------------------------------------------------------------------------------------------
# curated override: one disposition per generated action
# ---------------------------------------------------------------------------------------------------------------------------
disp = []
for aid in sorted(ACT, key=lambda i: (sh(i)["unlockLevel"], i)):
    a = ACT[aid]; f = a["flags"]
    if f.get("limitBreakTier"):
        d = ("not-applicable", "Limit break tier %d; shared party limit-break system, not the job kit." % f["limitBreakTier"])
    elif aid in BY_ACTION:
        ab = BY_ACTION[aid]
        d = ("keep", "Implemented by %s (%s)." % (ab["id"], ab["category"])) if ab["category"] in ("active", "evolution") else \
            ("tactical", "Implemented by %s, granted by level (requiredRoleAbilityIds)%s." % (ab["id"], "; effect partly modelled, see kit-table gaps" if ab["id"] in gaps else ""))
    elif aid in (37019, 37020, 37021, 37022):
        d = ("not-applicable", "Hotbar button that becomes the drawn card (TC tooltip: changes to the matching arcanum after 星極抽卡 or 靈極抽卡); the card actions are the abilities.")
    elif aid == 8324:
        d = ("not-applicable", "Second press of 地星 (星體爆轟); ground star not modelled (kit-table gaps ast.earthly_star).")
    elif aid == 16558:
        d = ("not-applicable", "Second press of 天宮圖; delayed heal not modelled (kit-table gaps ast.horoscope).")
    elif aid == 25875:
        d = ("not-applicable", "小宇宙 ends 大宇宙 early for its stored heal; the 大宇宙 heal store is not modelled (kit-table gaps ast.macrocosmos).")
    else:
        raise SystemExit("no disposition for %d %s" % (aid, a["name"]))
    disp.append({"actionId": aid, "name": a["name"], "disposition": d[0], "reason": d[1],
                 "evidence": "TC Action.ClassJobLevel %d; UnlockLink %s" % (sh(aid)["unlockLevel"], sh(aid)["unlockLink"] or 0)})
curated = {
    "schemaVersion": 1, "job": "AST", "generatedFrom": {"file": "data/jobs/generated/ast/actions.json"}, "curationStatus": "reviewed",
    "notes": "E28 kit-AST engine copy. Skills open by level and job quest (Action.UnlockLink); every action keeps its TC unlock level. The draft pool exists only because the loader requires one (Roguelike cancelled 2026-12-08); it lists the implemented GCD/damage actions.",
    "dispositions": disp,
    "draftPool": {"entries": [{"actionId": BY_ID[i]["sourceActionIds"][0], "reason": "%s %d is implemented by %s." % (BY_ID[i]["name"], BY_ID[i]["sourceActionIds"][0], i),
                               "minPermanentLevel": BY_ID[i]["minPermanentLevel"], "recommendedBuilds": []} for i in pool_ids]},
    "adaptedValues": [], "externalValues": [],
    "strategyBrackets": [{"fromLevel": 1, "toLevel": 29, "status": "pending", "strategyRef": "not a job level (ClassJob 33 starts at 30)"},
                         {"fromLevel": 30, "toLevel": 100, "status": "recorded", "strategyRef": KIT_DIR + "/ast.spec.json"}],
}

# ---------------------------------------------------------------------------------------------------------------------------
# kit: gauges (the drawn cards), traits, level bindings, autoRotation, astRules
# ---------------------------------------------------------------------------------------------------------------------------
def res(ident, aid, unlock, src):
    return {"id": ident, "name": name(aid), "maximum": 1, "unlockLevel": unlock, "kind": "gauge", "source": src}
resources = [
    res("balance", 37023, 30, "TC Action 37017 星極抽卡 draws 太陽神之衡 / 放浪神之箭 / 建築神之塔; played by 37023 (PrimaryCostType 33)"),
    res("arrow", 37024, 30, "TC Action 37017; played by 37024 (cost type 33)"),
    res("spire", 37025, 30, "TC Action 37017; played by 37025 (cost type 33)"),
    res("spear", 37026, 30, "TC Action 37018 靈極抽卡 draws 戰爭神之槍 / 世界樹之幹 / 河流神之瓶; played by 37026 (cost type 33)"),
    res("bole", 37027, 30, "TC Action 37018; played by 37027 (cost type 33)"),
    res("ewer", 37028, 30, "TC Action 37018; played by 37028 (cost type 33)"),
    res("lord", 7444, 70, "TC Action 37017 [70-100] also draws 王冠之領主 (Trait 631 小奧秘卡精通 Lv70); played by 7444 (cost type 33)"),
    res("lady", 7445, 70, "TC Action 37018 [70-100] also draws 王冠之貴婦 (Trait 631 Lv70); played by 7445 (cost type 33)"),
    res("umbralDraw", 37018, 30, "TC Action 37017 becomes 靈極抽卡 after use and 37018 becomes 星極抽卡 (tooltips): 1 = the next draw is 靈極抽卡"),
]
def trait(tid, effects, note):
    t = TRAITS[tid]
    q = t["sheet"].get("quest")
    qid = q.get("id", 0) if isinstance(q, dict) else (q or 0)
    return {"traitId": tid, "name": t["name"], "level": t["sheet"]["level"], "requiredQuestId": qid, "effects": effects, "note": note}
traits = [
    trait(122, [{"tag": "*", "key": "damageMultiplier", "value": 1.1}, {"tag": "*", "key": "healMultiplier", "value": 1.1}], "TC Trait 122: damage and heal x1.1"),
    trait(124, [], "TC Trait 124 (吉星 15% chance of 福星效果提高): not modelled, kit-table gaps ast.benefic"),
    trait(125, [{"tag": "*", "key": "damageMultiplier", "value": 1.3}, {"tag": "*", "key": "healMultiplier", "value": 1.3}], "TC Trait 125: damage and heal x1.3"),
    trait(186, [], "燒灼 -> 熾灼: ast.combust_ii (evolution, replaces)"),
    trait(187, [], "凶星 -> 災星: ast.malefic_ii; Action 3598 is quest-locked (UnlockLink)"),
    trait(188, [], "災星 -> 禍星: ast.malefic_iii"),
    trait(189, [], "光速 recast 90 -> 60 s (Trait.Value -300 x0.1 s): ast.lightspeed cooldownByPermanentLevel 68"),
    trait(631, [], "王冠之領主 / 王冠之貴婦 drawn from Lv70: gauges lord / lady unlockLevel 70"),
    trait(314, [], "熾灼 -> 焚灼: ast.combust_iii"),
    trait(315, [], "禍星 -> 煞星: ast.malefic_iv"),
    trait(316, [], "先天稟賦 2 charges: ast.essential_dignity chargesByPermanentLevel 78"),
    trait(497, [], "煞星 -> 落陷凶星: ast.fall_malefic"),
    trait(498, [], "重力 -> 中重力: ast.gravity_ii"),
    trait(499, [], "Heal potencies from Lv85: level bindings of the direct heals (HoT part: kit-table gaps ast.hot_level_85)"),
    trait(500, [], "天星交錯 2 charges: ast.celestial_intersection chargesByPermanentLevel 88"),
    trait(632, [], "占卜 grants 神諭預備 from Lv92: astRules ast.divination statusFromLevel"),
    trait(644, [], "即刻詠唱 recast 60 -> 40 s (role trait, Value -200): ast.swiftcast cooldownByPermanentLevel 94"),
    trait(673, [], "Potencies from Lv94 (焚灼, 落陷凶星, 中重力, 大宇宙): level bindings"),
    trait(633, [], "陽星相位 -> 陽星合相: ast.helios_conjunction"),
    trait(634, [], "先天稟賦 3 charges: ast.essential_dignity chargesByPermanentLevel 98"),
    trait(635, [], "中間學派 grants 太陽星座預備 at Lv100: astRules ast.neutral_sect statusFromLevel"),
]
assert sorted(t["traitId"] for t in traits) == sorted(TRAITS), "every AST trait row listed"
merged = {}
for ab in abilities:
    aid = ab["sourceActionIds"][0]
    for key in ("potency", "dotPotency", "healPotency"):
        if key not in ab["gameplay"] or (key == "potency" and ab["gameplay"]["potency"] <= 1): continue
        if table(aid, key): merged.setdefault((ab["id"], aid), {})[key] = key
bindings = [{"abilityId": k[0], "actionId": k[1], "keys": v} for k, v in merged.items()]
whm_kit = jl(os.path.join(ROOT, "data/jobs/curated/whm.kit.json"))
auto = {"model": "healer-v1",
        "design": "docs/auto-rotation-design.md 3.9.3; engine: src/Reimagined.Combat/RoleRotation.cs (support) + SpecRotation.cs (damage, cards)",
        "note": "Healer support (forecast heals, raise, Esuna, oGCD heals, party mitigation, Lucid) is the generic healer-v1 tier; damage, draws, cards, 占卜, 神諭, 光速 and 王冠 come from the spec rotation. Thresholds copied from the WHM kit (implementation_choice, not AST-specific).",
        "thresholds": {k: v for k, v in whm_kit["autoRotation"]["thresholds"].items() if k not in ("thinAirMinCost",)}}
if "areaBreakpoints" in whm_kit["autoRotation"]: auto["areaBreakpoints"] = whm_kit["autoRotation"]["areaBreakpoints"]
e28rules = {
    "ast.astral_draw": {"restoreManaPercent": 20, "requiresGaugeZero": ["umbralDraw"], "gaugeClear": SET_UMBRAL,
                        "source": "TC 37017 tooltip: additional effect restores 20% of maximum MP; becomes 靈極抽卡 after use. Clearing the other set's cards follows the 出卡 slots holding one card each: INFERRED"},
    "ast.umbral_draw": {"restoreManaPercent": 20, "gaugeClear": SET_ASTRAL,
                        "source": "TC 37018 tooltip: restores 20% of maximum MP; becomes 星極抽卡 after use"},
    "ast.divination": {"statusFromLevel": [{"fromLevel": 92, "id": "ast.oracle_ready", "name": status_name(3893), "sourceStatusId": 3893, "seconds": need(16552, "duration.神諭預備", 92)}],
                       "source": "TC 16552 [92-100] additional effect 神諭預備 30 s, Trait 632"},
    "ast.neutral_sect": {"statusFromLevel": [{"fromLevel": 100, "id": "ast.sun_sign_ready", "name": status_name(3895), "sourceStatusId": 3895, "seconds": need(16559, "duration.太陽星座預備", 100)}],
                         "source": "TC 16559 [100] additional effect 太陽星座預備 30 s, Trait 635"},
}
kit = {"schemaVersion": 1, "job": "AST", "autoRotation": auto, "projectAbilities": [], "levelBindings": bindings,
       "resources": resources, "traits": traits, "astRules": e28rules}

# ---------------------------------------------------------------------------------------------------------------------------
# strategy (required by the loader; healer-v1 plans in RoleRotation.cs, the selector list is the legacy fallback)
# ---------------------------------------------------------------------------------------------------------------------------
strategy = {"schemaVersion": 1, "job": "AST",
            "note": "Required file (JobData E-strategy-missing). AST plays autoRotation healer-v1 (RoleRotation.cs) + the spec rotation; these steps are the legacy planner order.",
            "brackets": [{"fromLevel": 30, "toLevel": 100, "status": "pending-reference", "source": KIT_DIR + "/ast.spec.json",
                          "steps": [{"selector": "heal-forecast"}, {"selector": "cleanse"}, {"selector": "acquire-target"},
                                    {"selector": "area-sweep"}, {"selector": "priority"}]}]}

# ---------------------------------------------------------------------------------------------------------------------------
# spec rotation (web-informed ORDER; every ability and value from the sheet)
# ---------------------------------------------------------------------------------------------------------------------------
QL = {ab["id"]: (sh(ab["sourceActionIds"][0])["unlockLink"] or 0) for ab in abilities}
def E(ability, when=(), basis="web-informed"):
    return {"do": ability, "when": list(when), "basis": basis, "action": BY_ID[ability]["sourceActionIds"][0], "questLock": QL[ability]}
DOT = "status.target:ast.combust|ast.combust_ii|ast.combust_iii remaining<=3"
def st_list():
    return [E("ast.combust_iii", [DOT]), E("ast.combust_ii", [DOT]), E("ast.combust", [DOT]),
            E("ast.fall_malefic"), E("ast.malefic_iv"), E("ast.malefic_iii"), E("ast.malefic_ii"), E("ast.malefic")]
def aoe_list():
    return [E("ast.macrocosmos"), E("ast.gravity_ii"), E("ast.gravity")] + st_list()
def burst(ability, lo):   # damage cards / Lord inside 占卜 or when 占卜 is far away; below 50 (no 占卜) whenever held
    if lo < 50: return [E(ability)]
    return [E(ability, ["status.self:占卜 present"]), E(ability, ["cooldown.remaining:ast.divination>=15"])]
def ogcd_list(lo):
    # 占卜 after the third GCD of the opener (S3 7.3 opener text), then on cooldown
    out = [E("ast.divination", ["in_combat", "time.since.combat.start>=5"]), E("ast.oracle"),
           E("ast.lightspeed", ["charges:ast.lightspeed>=2"]), E("ast.lightspeed", ["status.self:占卜 present", "status.self:光速 absent"]),
           E("ast.astral_draw", ["in_combat"]), E("ast.umbral_draw", ["in_combat"])]
    out += burst("ast.the_balance", lo) + burst("ast.the_spear", lo) + burst("ast.lord_of_crowns", lo)
    for card in ("ast.the_spire", "ast.the_bole", "ast.the_ewer", "ast.the_arrow", "ast.lady_of_crowns"):
        out += [E(card, ["party.lowest.hp.pct<80"]), E(card, ["cooldown.remaining:ast.astral_draw<=3"])]
    # healing phase tools the generic healer-v1 tier does not pick (self status / prepared status): web-informed (S3)
    out += [E("ast.neutral_sect", ["in_combat", "party.avg.hp.pct<80"]), E("ast.sun_sign", ["in_combat"])]
    return out
OPENERS = {   # oracle only (intended first actions; the engine plays the priority lists)
    30: ["燒灼", "星極抽卡", "太陽神之衡", "凶星", "光速", "凶星", "凶星"],
    50: ["熾灼", "占卜", "星極抽卡", "太陽神之衡", "災星", "災星", "災星"],
    60: ["熾灼", "占卜", "星極抽卡", "太陽神之衡", "災星", "光速", "禍星"],
    70: ["熾灼", "占卜", "星極抽卡", "太陽神之衡", "禍星", "王冠之領主", "禍星"],
    80: ["焚灼", "占卜", "星極抽卡", "太陽神之衡", "煞星", "王冠之領主", "煞星"],
    90: ["焚灼", "占卜", "星極抽卡", "太陽神之衡", "落陷凶星", "王冠之領主", "落陷凶星"],
    100: ["落陷凶星", "焚灼", "光速", "落陷凶星", "占卜", "星極抽卡", "太陽神之衡", "王冠之領主", "神諭", "落陷凶星"],
}
KIT_CHANGE = {
    30: "Job start (ClassJob 33 start level 30): 凶星, 燒灼, 光速 (2 charges), 星極/靈極抽卡 + six arcana; heals 吉星/福星/陽星/先天稟賦; 吉星相位 34; 陽星相位 40 (quest); 重力 45 (quest); 熾灼 46.",
    50: "占卜 (party +6% 20 s), 星位合圖 (quest); 災星 54 (quest); 命運之輪 58 (quest).",
    60: "天星衝日 (quest); 地星 62 (not modelled); 禍星 64; 光速 recast 60 s at 68.",
    70: "王冠之領主 / 王冠之貴婦 drawn (Trait 631); 焚灼 + 煞星 72; 天星交錯 74; 天宮圖 76; 先天稟賦 2 charges 78.",
    80: "中間學派; 落陷凶星 + 中重力 82; heal potencies 85; 擢升 86; 天星交錯 2 charges 88.",
    90: "大宇宙 / 小宇宙; 神諭 92 (占卜 grants 神諭預備); potencies 94; 陽星合相 96; 先天稟賦 3 charges 98.",
    100: "太陽星座 (中間學派 grants 太陽星座預備).",
}
RANGES = [(30, 49), (50, 59), (60, 69), (70, 79), (80, 89), (90, 99), (100, 100)]
spec_brackets = []
for lo, hi in RANGES:
    spec_brackets.append({"fromLevel": lo, "toLevel": hi,
        "source": "data/jobs/rotations/ast.json (S2/S3 The Balance 7.3 leveling/basic guides, web-informed order) + work/lane-rotations/derive/derived-rotations.json AST (local simulation)",
        "fidelity": "web-informed priority; values from the local TC sheet export",
        "fidelityGaps": [g for g in ("ast.earthly_star", "ast.macrocosmos", "ast.the_balance", "ast.the_spear", "ast.lightspeed") if BY_ID[g]["minPermanentLevel"] <= hi],
        "kitChange": KIT_CHANGE[lo],
        "aoeMinTargets": 2,
        "aoeMinTargetsBasis": "INFERRED from local potencies: 重力 120 x2 = 240 > 凶星 150 / 災星 160 / 禍星 190 / 煞星 230; 中重力 130 x2 = 260 > 落陷凶星 250 (140 x2 = 280 > 270 from 94). Below 45 (no 重力) the AoE list falls through to the single-target entries.",
        "st": st_list(), "solo": None, "ogcd": ogcd_list(lo), "soloOgcd": None, "aoe": aoe_list(),
        "oracle": {"opener": OPENERS[lo], "basis": "web-informed (S3 opener for 100; lower brackets: S2 leveling guide order as recorded in data/jobs/rotations/ast.json)"}})
spec = {"schemaVersion": 1, "job": "AST", "rule": "e22-spec-rotation-v1",
        "note": "Hand-built by work/e27/lanes/kit-AST/build_ast_kit.py (not tools/job_audit/spec_rotations.py). Entries for actions not yet owned are skipped by the engine, so one bracket covers a level range.",
        "brackets": spec_brackets}

# ---------------------------------------------------------------------------------------------------------------------------
# kit table: actions (with level tables) + the owned set, traits and gauges at each level
# ---------------------------------------------------------------------------------------------------------------------------
def owned_at(level):
    out = [ab for ab in abilities if ab["minPermanentLevel"] <= level]
    gone = set()
    for ab in out:
        if ab["category"] == "evolution": gone |= set(ab["replaces"])
    return [ab for ab in out if ab["id"] not in gone]
act_rows = {}
for ab in sorted(abilities, key=lambda a: (a["minPermanentLevel"], a["sourceActionIds"][0])):
    aid = ab["sourceActionIds"][0]; s = sh(aid)
    e = {"ability": ab["id"], "name": ab["name"], "category": ab["category"], "unlockLevel": s["unlockLevel"], "quest": s["unlockLink"] or 0,
         "questName": (s.get("unlockQuest") or {}).get("name", "") if s["unlockLink"] else "",
         "gcd": s["gcd"], "castSeconds": s["castSeconds"], "recastSeconds": s["recastSeconds"], "cooldownGroup": s["cooldownGroup"],
         "maxCharges": s["maxCharges"], "mp": mp(aid), "rangeMeters": s["rangeMeters"], "effectRangeMeters": s["effectRangeMeters"]}
    for key in ("potency", "dotPotency", "healPotency", "hotPotency", "charges"):
        t = table(aid, key)
        if t: e[key + "ByLevel"] = {str(k): v for k, v in t.items()}
    rb = ab["gameplay"].get("cooldownByPermanentLevel")
    if rb: e["recastByLevel"] = {"1": s["recastSeconds"], **{k: float(v) for k, v in rb.items()}}
    if ab["id"] in gaps: e["gap"] = gaps[ab["id"]]
    act_rows[str(aid)] = e
levels = []
for L in range(30, 101):
    levels.append({"level": L, "owned": [ab["id"] for ab in owned_at(L)],
                   "traits": [t["traitId"] for t in traits if t["level"] <= L],
                   "gauges": [r["id"] for r in resources if r["unlockLevel"] <= L]})
kit_table = {"schemaVersion": 1, "job": "AST", "classJobId": 33, "name": JOBHDR["name"], "startLevel": JOBHDR["startingLevel"],
             "unlockQuest": JOBHDR["unlockQuestId"],
             "sources": {"actions": "data/jobs/generated/ast/actions.json (local TC Action export, client %s)" % ACTIONS_DOC["sourceClientVersion"],
                         "traits": "data/jobs/generated/ast/traits.json", "statuses": "data/jobs/generated/ast/statuses.json",
                         "rotationOrder": "web-informed: https://www.thebalanceffxiv.com/jobs/healers/astrologian/leveling-guide/ and https://www.thebalanceffxiv.com/jobs/healers/astrologian/basic-guide/ (patch 7.3), recorded in data/jobs/rotations/ast.json S2/S3"},
             "note": "levels[].owned assumes every job quest done (the host's QuestLockInterim also treats an unplayable gate quest as done). The job does not exist below 30. Not listed (not-applicable): 37019-37022 card buttons, 8324, 16558, 25875 second presses, limit breaks.",
             "gaps": gaps, "actions": act_rows,
             "traits": [{"traitId": t["traitId"], "name": t["name"], "level": t["level"], "note": t["note"]} for t in traits],
             "gauges": resources, "levels": levels}

files = {
    KIT_DIR + "/astrologian.json": catalog_part, KIT_DIR + "/ast.json": curated, KIT_DIR + "/ast.kit.json": kit,
    KIT_DIR + "/strategy.json": strategy, KIT_DIR + "/ast.spec.json": spec, KIT_DIR + "/kit-table.json": kit_table,
}
for rel, doc in files.items():
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    assert "null" not in text.replace('"solo": null', "").replace('"soloOgcd": null', ""), rel + " has a null value"
    with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(text)
print("abilities %d (pool %d, granted %d), dispositions %d, bindings %d, gauges %d, traits %d, spec brackets %d, gaps %d" % (
    len(abilities), len(pool_ids), len(granted_ids), len(disp), len(bindings), len(resources), len(traits), len(spec_brackets), len(gaps)))
