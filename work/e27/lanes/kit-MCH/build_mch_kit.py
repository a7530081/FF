"""kit-MCH builder (lane work/e27/lanes/kit-MCH). Reads ONLY local sheet exports (data/jobs/generated/mch/*.json, themselves built from the TC
Action/Trait/Status sheets) and writes the MCH kit into <stage>/ with the repo-relative layout.
Usage: build_mch_kit.py <repo-root> <stage-dir>
Every id, potency, recast, charge, cost, unlock level and quest comes from those sheet exports; rotation ORDER is web-informed (labelled)."""
import json, sys
from pathlib import Path

root = Path(sys.argv[1]); stage = Path(sys.argv[2])
gen = json.loads((root / "data/jobs/generated/mch/actions.json").read_text("utf-8"))
tr = json.loads((root / "data/jobs/generated/mch/traits.json").read_text("utf-8"))
st = json.loads((root / "data/jobs/generated/mch/statuses.json").read_text("utf-8"))
A = {a["id"]: a for a in gen["actions"]}


def sheet(i): return A[i]["sheet"]
def brackets(i): return A[i]["parsed"]["levelBrackets"]


def val_at(i, key, level):
    out = None
    for b in brackets(i):
        if b["fromLevel"] <= level <= b["toLevel"] and key in b["values"]: out = b["values"][key]["value"]
    return out


def first_val(i, key):
    for b in brackets(i):
        if key in b["values"]: return b["values"][key]["value"]


def unlock(i): return max(1, sheet(i)["unlockLevel"])
def quest(i): return sheet(i)["unlockLink"] or 0


W = {"element": "physical", "weaponskill": True, "castSeconds": 0}
SINGLE = ["physical", "ranged", "mch-single"]
ab = []


def add(i, slug, cat, tags, gp, replaces=None, family=None, extra=None):
    a = {"id": "mch." + slug, "name": A[i]["name"], "sourceActionIds": [i], "sourceUnlockLevel": sheet(i)["unlockLevel"],
         "iconId": sheet(i)["icon"]["id"], "minPermanentLevel": unlock(i), "category": cat, "jobIds": ["MCH"],
         "familyId": family or "mch." + slug, "tags": tags, "gameplay": gp}
    if replaces: a["replaces"] = replaces
    if extra: a.update(extra)
    ab.append(a)


def combo_gp(i, after, gains):
    return dict(W, rangeMeters=25, potency=first_val(i, "potency"), comboPotency=first_val(i, "comboPotency"), comboAfter=after, comboGaugeGain=gains)


# Gauge ids: heat, battery.  Gains are the tooltip lines 獲得N點槍管熱度 / 獲得N點電能 (see resources below).
add(2866, "split_shot", "active", SINGLE + ["combo"], dict(W, rangeMeters=25, potency=140, gaugeGain={"heat": 5}))
add(2868, "slug_shot", "active", SINGLE + ["combo"], combo_gp(2868, ["mch.split_shot", "mch.heated_split_shot"], {"heat": 5}))
add(2873, "clean_shot", "active", SINGLE + ["combo"], combo_gp(2873, ["mch.slug_shot", "mch.heated_slug_shot"], {"heat": 5, "battery": 10}))
add(7411, "heated_split_shot", "evolution", SINGLE + ["combo"], dict(W, rangeMeters=25, potency=180, gaugeGain={"heat": 5}),
    replaces=["mch.split_shot"], family="mch.split_shot")
add(7412, "heated_slug_shot", "evolution", SINGLE + ["combo"], combo_gp(7412, ["mch.split_shot", "mch.heated_split_shot"], {"heat": 5}),
    replaces=["mch.slug_shot"], family="mch.slug_shot")
add(7413, "heated_clean_shot", "evolution", SINGLE + ["combo"], combo_gp(7413, ["mch.slug_shot", "mch.heated_slug_shot"], {"heat": 5, "battery": 10}),
    replaces=["mch.clean_shot"], family="mch.clean_shot")
# own-recast weaponskills: a cooldownGroup text makes Casting.cs SpendCharge them
add(2872, "hot_shot", "active", SINGLE + ["cooldown-gcd"], dict(W, rangeMeters=25, potency=240, cooldownSeconds=40, cooldownGroup="mch.hot_shot",
    preservesCombo=True, gaugeGain={"battery": 20}))
add(16500, "air_anchor", "evolution", SINGLE + ["cooldown-gcd"], dict(W, rangeMeters=25, potency=620, cooldownSeconds=40, cooldownGroup="mch.hot_shot",
    preservesCombo=True, gaugeGain={"battery": 20}), replaces=["mch.hot_shot"], family="mch.hot_shot")
add(16498, "drill", "active", SINGLE + ["cooldown-gcd"], dict(W, rangeMeters=25, potency=620, cooldownSeconds=20, cooldownGroup="mch.drill",
    preservesCombo=True, chargesByPermanentLevel={"94": 2}))
add(16499, "bioblaster", "active", ["physical", "ranged", "area", "dot", "cooldown-gcd"], dict(W, areaCenteredOnCaster=True, radiusMeters=12, rangeMeters=12, potency=50,
    cooldownSeconds=20, cooldownGroup="mch.drill", preservesCombo=True, chargesByPermanentLevel={"94": 2},
    applyStatus={"id": "bioblaster", "name": "毒化衝擊", "sourceStatusId": 1866, "target": "target", "seconds": 15, "dotPotency": 50}))
add(25788, "chain_saw", "active", ["physical", "ranged", "area", "cooldown-gcd"], dict(W, radiusMeters=5, rangeMeters=25, potency=620, secondaryTargetMultiplier=0.75,
    cooldownSeconds=60, cooldownGroup="mch.chain_saw", preservesCombo=True, gaugeGain={"battery": 20},
    procStatus={"id": "excavator_ready", "name": "掘地飛輪預備", "sourceStatusId": 3865, "fromLevel": 96, "chance": 1, "seconds": 30}))
add(36981, "excavator", "active", ["physical", "ranged", "area"], dict(W, radiusMeters=5, rangeMeters=25, potency=620, secondaryTargetMultiplier=0.75,
    preservesCombo=True, requiresStatus="掘地飛輪預備", consumesStatus="excavator_ready", gaugeGain={"battery": 20}), family="mch.chain_saw")
add(36982, "full_metal_field", "active", ["physical", "ranged", "area", "burst"], dict(W, radiusMeters=5, rangeMeters=25, potency=900, secondaryTargetMultiplier=0.75,
    preservesCombo=True, requiresStatus="全金屬爆發預備", consumesStatus="full_metal_ready"))
add(2870, "spread_shot", "active", ["physical", "ranged", "area"], dict(W, areaCenteredOnCaster=True, radiusMeters=12, rangeMeters=12, potency=110, gaugeGain={"heat": 5}))
add(25786, "scattergun", "evolution", ["physical", "ranged", "area"], dict(W, areaCenteredOnCaster=True, radiusMeters=12, rangeMeters=12, potency=150, gaugeGain={"heat": 10}),
    replaces=["mch.spread_shot"], family="mch.spread_shot")
# overheated family: one stack each, shortens the Gauss/Ricochet recast, 1.5 s GCD while 過熱 (web-informed)
OH = dict(W, preservesCombo=True, requiresStatus="過熱", consumesStatusStack="過熱", overheatedGcdSeconds=1.5,
          cooldownReduction={"mch.gauss_round": 15, "mch.ricochet": 15})
add(7410, "heat_blast", "active", SINGLE + ["overheated"], dict(OH, rangeMeters=25, potency=200))
add(36978, "blazing_shot", "evolution", SINGLE + ["overheated"], dict(OH, rangeMeters=25, potency=220), replaces=["mch.heat_blast"], family="mch.heat_blast")
add(16497, "auto_crossbow", "active", ["physical", "ranged", "area", "overheated"], dict(OH, areaCenteredOnCaster=True, radiusMeters=12, rangeMeters=12, potency=140))
# oGCD
add(17209, "hypercharge", "active", ["burst", "gauge"], dict(ogcd=True, castSeconds=0, cooldownSeconds=10, gaugeCost={"heat": 50}, freeWithStatus="超荷預備",
    applyStatus={"id": "overheated", "name": "過熱", "sourceStatusId": 2688, "target": "self", "seconds": 10, "stacks": 5, "potencyBonus": 20, "potencyBonusTag": "mch-single"}))
add(7414, "barrel_stabilizer", "active", ["burst", "gauge"], dict(ogcd=True, castSeconds=0, cooldownSeconds=120, requiresCombat=True,
    applyStatus={"id": "hypercharged", "name": "超荷預備", "sourceStatusId": 3864, "target": "self", "seconds": 30},
    levelStatus={"id": "full_metal_ready", "name": "全金屬爆發預備", "sourceStatusId": 3866, "fromLevel": 100, "seconds": 30}))
add(2876, "reassemble", "active", ["buff"], dict(ogcd=True, castSeconds=0, cooldownSeconds=55, cooldownGroup="mch.reassemble", chargesByPermanentLevel={"84": 2},
    applyStatus={"id": "reassemble", "name": "整備", "target": "self", "seconds": 5, "stacks": 1, "consumedBy": "weaponskill"}))
add(2874, "gauss_round", "active", ["physical", "ranged", "ogcd"], dict(element="physical", ogcd=True, castSeconds=0, rangeMeters=25, potency=130, cooldownSeconds=30,
    cooldownGroup="mch.gauss_round", maxCharges=2, chargesByPermanentLevel={"74": 3}, preservesCombo=True))
add(36979, "double_check", "evolution", ["physical", "ranged", "ogcd", "area"], dict(element="physical", ogcd=True, castSeconds=0, rangeMeters=25, radiusMeters=5, potency=180,
    secondaryTargetMultiplier=0.7, cooldownSeconds=30, cooldownGroup="mch.gauss_round", maxCharges=3, preservesCombo=True),
    replaces=["mch.gauss_round"], family="mch.gauss_round")
add(2890, "ricochet", "active", ["physical", "ranged", "ogcd", "area"], dict(element="physical", ogcd=True, castSeconds=0, rangeMeters=25, radiusMeters=5, potency=130,
    secondaryTargetMultiplier=0.7, cooldownSeconds=30, cooldownGroup="mch.ricochet", maxCharges=2, chargesByPermanentLevel={"74": 3}, preservesCombo=True))
add(36980, "checkmate", "evolution", ["physical", "ranged", "ogcd", "area"], dict(element="physical", ogcd=True, castSeconds=0, rangeMeters=25, radiusMeters=5, potency=180,
    secondaryTargetMultiplier=0.7, cooldownSeconds=30, cooldownGroup="mch.ricochet", maxCharges=3, preservesCombo=True),
    replaces=["mch.ricochet"], family="mch.ricochet")
add(2878, "wildfire", "active", ["burst"], dict(ogcd=True, castSeconds=0, rangeMeters=25, cooldownSeconds=120, wildfirePotencyPerHit=100, wildfireMaxHits=6,
    startsWildfire=True, applyStatus={"id": "wildfire", "name": "野火", "sourceStatusId": 1323, "target": "self", "seconds": 10}))
add(16766, "detonator", "active", ["burst"], dict(ogcd=True, castSeconds=0, rangeMeters=25, cooldownSeconds=1, requiresStatus="野火", detonates="wildfire"))
add(2864, "rook_autoturret", "active", ["summon", "pet", "gauge"], dict(ogcd=True, castSeconds=0, cooldownSeconds=6, cooldownGroup="mch.queen", gaugeCost={"battery": 50},
    summonFromGauge={"gauge": "battery", "minimum": 50, "maximum": 100, "status": "rook", "strikeAbility": "mch.rook_overdrive"},
    applyStatus={"id": "rook", "name": "車型浮游砲塔", "target": "self", "seconds": 9}))
add(7415, "rook_overdrive", "active", ["summon", "pet", "physical", "ranged"], dict(element="physical", ogcd=True, castSeconds=0, rangeMeters=25, potency=160, cooldownSeconds=15,
    cooldownGroup="mch.queen", requiresStatus="車型浮游砲塔", endsSummon="rook", petPotencyScalesWithGauge=True, preservesCombo=True))
add(16501, "automaton_queen", "evolution", ["summon", "pet", "gauge"], dict(ogcd=True, castSeconds=0, cooldownSeconds=6, cooldownGroup="mch.queen", gaugeCost={"battery": 50},
    summonFromGauge={"gauge": "battery", "minimum": 50, "maximum": 100, "status": "queen", "strikeAbility": "mch.queen_overdrive"},
    applyStatus={"id": "queen", "name": "后型自走人偶", "target": "self", "seconds": 12}), replaces=["mch.rook_autoturret"], family="mch.rook_autoturret")
add(16502, "queen_overdrive", "evolution", ["summon", "pet", "physical", "ranged"], dict(element="physical", ogcd=True, castSeconds=0, rangeMeters=30, potency=340, cooldownSeconds=15,
    cooldownGroup="mch.queen", requiresStatus="后型自走人偶", endsSummon="queen", petPotencyScalesWithGauge=True, preservesCombo=True),
    replaces=["mch.rook_overdrive"], family="mch.rook_overdrive")
add(7418, "flamethrower", "active", ["physical", "ranged", "area", "channel"], dict(element="physical", ogcd=True, castSeconds=0, areaCenteredOnCaster=True, radiusMeters=12, rangeMeters=12,
    cooldownSeconds=60, cooldownGroup="mch.flamethrower", preservesCombo=True,
    applyStatus={"id": "flamethrower", "name": "火焰噴射器", "target": "target", "seconds": 10, "dotPotency": 360}))
add(16889, "tactician", "active", ["support", "mitigation"], dict(ogcd=True, castSeconds=0, cooldownSeconds=120, mitigationTier=2,
    applyStatus={"id": "tactician", "name": "策動", "sourceStatusId": 1951, "target": "party", "radiusMeters": 30, "seconds": 15, "damageTakenMultiplier": 0.9}))
add(2887, "dismantle", "active", ["support", "control"], dict(ogcd=True, castSeconds=0, rangeMeters=25, cooldownSeconds=120,
    applyStatus={"id": "dismantle", "name": "武裝解除", "target": "target", "seconds": 10}))
# role actions of the ranged physical role (own copies: the shared ranged.* abilities list ARC/BRD only)
add(7541, "second_wind", "tactical", ["survival", "heal"], dict(ogcd=True, healPotency=500, cooldownSeconds=120, castSeconds=0), family="ranged.second_wind")
add(7551, "head_graze", "tactical", ["control"], dict(ogcd=True, interrupt=True, cooldownSeconds=30, rangeMeters=25), family="ranged.head_graze")
add(7553, "foot_graze", "tactical", ["control"], dict(ogcd=True, cooldownSeconds=30, rangeMeters=25,
    applyStatus={"id": "foot_graze", "name": "傷足", "target": "target", "seconds": 10}), family="ranged.foot_graze")
add(7554, "leg_graze", "tactical", ["control"], dict(ogcd=True, cooldownSeconds=30, rangeMeters=25,
    applyStatus={"id": "leg_graze", "name": "傷腿", "target": "target", "seconds": 10}), family="ranged.leg_graze")
add(7557, "peloton", "tactical", ["utility"], dict(ogcd=True, cooldownSeconds=5, castSeconds=0,
    applyStatus={"id": "peloton", "name": "速行", "sourceStatusId": 1199, "target": "party", "radiusMeters": 30, "seconds": 30}), family="ranged.peloton")
add(7548, "arms_length", "tactical", ["survival", "knockback"], dict(ogcd=True, roleEffect="surecast", durationSeconds=6, cooldownSeconds=120), family="ranged.arms_length")

ROLE = ["mch.second_wind", "mch.head_graze", "mch.foot_graze", "mch.leg_graze", "mch.peloton", "mch.arms_length"]
POOL = [a["id"] for a in ab if a["category"] in ("active", "evolution")]

job = {"id": "MCH", "name": "機工士", "partyRole": "damage", "sourceClassJobId": 31, "progressionTrackId": "MCH", "promotionLevel": 30,
       "requiredUnlocks": ["jobquest.%d" % gen["job"]["unlockQuestId"]],
       "requiredRoleAbilityIds": ROLE, "allowedSkillIds": POOL + ROLE}
build = {"id": "mch.foundation", "name": "機工士・槍管熱度", "jobIds": ["MCH"], "startingAbilityIds": ["mch.split_shot"],
         "preferredTags": ["ranged", "combo"], "preferredFamilyIds": ["mch.split_shot", "mch.hot_shot"],
         "abilityPriority": ["mch.heated_clean_shot", "mch.heated_slug_shot", "mch.heated_split_shot", "mch.clean_shot", "mch.slug_shot", "mch.split_shot"],
         "approachDistance": 20, "burstPolicy": "contextual"}
catalog = {"schemaVersion": 1, "sourceClientVersion": gen["sourceClientVersion"],
           "scope": "TC ClassJob 31 (MCH). Everything from the TC Action/Trait/Status sheets via data/jobs/generated/mch. Job start level 30 (ClassJob StartingLevel); the engine models no start level (see STATUS.md).",
           "jobs": [job], "abilities": ab, "builds": [build]}

# ---------------------------------------------------------------- level bindings (potency tables)
binds = []
for a in ab:
    i = a["sourceActionIds"][0]
    keys = {}
    if "potency" in a["gameplay"] and first_val(i, "potency") is not None and a["category"] != "tactical" and i not in (16502, 7415):
        keys["potency"] = "potency"
    if "comboPotency" in a["gameplay"]: keys["comboPotency"] = "comboPotency"
    if i == 2878: keys["wildfirePotencyPerHit"] = "conditionalPotency.每命中1次戰技的"
    if keys: binds.append({"abilityId": a["id"], "actionId": i, "keys": keys})
for b in binds:  # the flat catalog value must equal the table at the grant level
    a = next(x for x in ab if x["id"] == b["abilityId"])
    for k, gk in b["keys"].items():
        want = val_at(b["actionId"], gk, a["minPermanentLevel"])
        assert want == a["gameplay"][k], (a["id"], k, want, a["gameplay"][k])
for a in ab:  # sheet cross-check of the copied numbers
    i = a["sourceActionIds"][0]; g = a["gameplay"]; s = sheet(i)
    if "cooldownSeconds" in g: assert abs(g["cooldownSeconds"] - s["recastSeconds"]) < 1e-6, (a["id"], g["cooldownSeconds"], s["recastSeconds"])
    assert g.get("castSeconds", 0) == s["castSeconds"], a["id"]
    if "maxCharges" in g or "chargesByPermanentLevel" in g:
        want = val_at(i, "charges", a["minPermanentLevel"]) or 1
        assert g.get("maxCharges", 1) == want, (a["id"], g.get("maxCharges"), want)
        for lv, n in g.get("chargesByPermanentLevel", {}).items(): assert val_at(i, "charges", int(lv)) == n, (a["id"], lv, n)

kit_traits = [
    {"traitId": 117, "name": "技能傷害提高", "level": 20, "effects": [{"tag": "*", "key": "damageMultiplier", "value": 1.1}],
     "note": "TC Trait 117: skill damage 1.1x (auto-attacks excluded; the engine applies it to every ability: auto-attack separation OPEN)."},
    {"traitId": 119, "name": "技能傷害提高II", "level": 40, "effects": [{"tag": "*", "key": "damageMultiplier", "value": 1.2}],
     "note": "TC Trait 119: skill damage 1.2x (TraitMultiplier takes the highest level reached, it does not stack with 117)."},
    {"traitId": 452, "name": "策動效果提高", "level": 88, "effects": [{"abilityId": "mch.tactician", "key": "cooldownSeconds", "value": 90}],
     "note": "TC Trait 452: 策動 recast 90 s."},
]
resources = [
    {"id": "heat", "name": "槍管熱度", "maximum": 100, "unlockLevel": 30, "kind": "gauge",
     "source": "TC Action 17209 超荷 發動條件：槍管熱度50點 (cost type 61 value 50); 2866 分裂彈 [30-100] 獲得5點槍管熱度; 2868/2873/7411-7413 combo +5; 2870 +5; 25786 +10. Maximum 100 is NOT in the local text (web-informed: job guide gauge 0-100; OPEN)."},
    {"id": "battery", "name": "電能", "maximum": 100, "unlockLevel": 40, "kind": "gauge",
     "source": "TC Action 2872 熱彈 [40-100] 獲得20點電能; 2873/7413 combo +10; 16500 +20; 25788/36981 +20; 2864/16501 cost type 62 value 50 (發動條件：電能50點以上). Maximum 100 web-informed (OPEN in the sheets)."},
]
kit = {"schemaVersion": 1, "job": "MCH", "projectAbilities": [], "levelBindings": binds, "resources": resources, "traits": kit_traits,
       "autoRotation": {"model": "outline-v1",
                        "quality": "kit-MCH lane: the live rotation is data/jobs/spec-rotations/mch.json (E22 spec rotation, SpecRotations rule); outline-v1 is only the fallback loop.",
                        "design": "work/e27/lanes/kit-MCH/STATUS.md",
                        "thresholds": {"dotRefreshSeconds": {"value": 3, "source": "implementation_choice (as the ARC outline block)"},
                                       "dotTtkMinSeconds": {"value": 10, "source": "implementation_choice (as the MNK outline block)"},
                                       "maxDotTargets": {"value": 2, "source": "implementation_choice"},
                                       "burstTtkMinSeconds": {"value": 15, "source": "implementation_choice"},
                                       "selfHealBelowFraction": {"value": 0.5, "source": "implementation_choice"}},
                        "areaBreakpoints": [{"fromLevel": 1, "targets": 3, "source": "web-informed (The Balance MCH basic guide: AoE filler Scattergun on 3+)"}]}}

# ---------------------------------------------------------------- curated: a disposition for every generated action
disp = []
implemented = {a["sourceActionIds"][0]: a for a in ab}
for x in gen["actions"]:
    i = x["id"]
    if x["flags"]["limitBreakTier"]:
        disp.append({"actionId": i, "name": x["name"], "disposition": "not-applicable",
                     "reason": "Limit break tier %d; belongs to the shared party limit-break system." % x["flags"]["limitBreakTier"],
                     "evidence": "TC Action.ClassJobLevel 0; generated %s" % ",".join(x["membership"])})
    elif i == 7416:
        disp.append({"actionId": i, "name": x["name"], "disposition": "not-applicable",
                     "reason": "Automatic strike of the turret (system action, cannot be bound to a hotbar); the engine fires it from mch.rook_overdrive or expiry.",
                     "evidence": "TC Action 7416 text: 該技能無法設置到快速鍵"})
    elif i in implemented:
        a = implemented[i]
        kind = "tactical" if a["category"] == "tactical" else "keep"
        disp.append({"actionId": i, "name": x["name"], "disposition": kind,
                     "reason": "Implemented as %s from the TC row (%s)." % (a["id"], "role action" if kind == "tactical" else "kit-MCH lane"),
                     "evidence": "TC Action.ClassJobLevel %d; generated %s" % (sheet(i)["unlockLevel"], ",".join(x["membership"]))})
    else:
        raise SystemExit("unmapped action %s %s" % (i, x["name"]))
COND = {x["id"] for x in gen["actions"] if x["flags"]["conditionalOnly"]}   # replaced-by-status rows (起爆, 掘地飛輪): never pool entries
pool = [{"actionId": a["sourceActionIds"][0], "reason": "%s %d is implemented by %s." % (a["name"], a["sourceActionIds"][0], a["id"]),
         "minPermanentLevel": a["minPermanentLevel"], "recommendedBuilds": []} for a in ab if a["category"] in ("active", "evolution") and a["sourceActionIds"][0] not in COND]
kit["projectAbilities"] = [{"abilityId": a["id"], "pool": False, "reason": "TC Action %d is conditional-only (it appears while a status is active); owned by the original kit, never offered." % a["sourceActionIds"][0]}
                           for a in ab if a["sourceActionIds"][0] in COND]
curated = {"schemaVersion": 1, "job": "MCH", "generatedFrom": {"file": "data/jobs/generated/mch/actions.json"}, "curationStatus": "reviewed",
           "notes": "kit-MCH lane: every generated MCH action has a disposition. The draft pool is cancelled (owner 2026-12-08); the entries only satisfy the loader.",
           "dispositions": disp, "draftPool": {"entries": pool}, "adaptedValues": [], "externalValues": [],
           "strategyBrackets": [{"fromLevel": 1, "toLevel": 29, "status": "pending", "strategyRef": "pending-reference"},
                                {"fromLevel": 30, "toLevel": 100, "status": "recorded", "strategyRef": "data/jobs/spec-rotations/mch.json"}]}
strategy = {"schemaVersion": 1, "job": "MCH", "note": "Generic selector order; the live loop is data/jobs/spec-rotations/mch.json (kit-MCH lane).",
            "brackets": [{"fromLevel": 30, "toLevel": 100, "status": "pending-reference", "source": "kit-MCH lane",
                          "steps": [{"selector": s} for s in ["heal-forecast", "cleanse", "acquire-target", "haste-on-boss", "mitigation-on-telegraph",
                                                              "barrier-when-low", "combo-heal", "area-sweep", "priority"]]}]}


# ---------------------------------------------------------------- spec rotation (level brackets)
def get(aid): return next(x for x in ab if x["id"] == aid)


def owned(aid, lvl):
    if get(aid)["minPermanentLevel"] > lvl: return False
    return not any(aid in e.get("replaces", []) and e["minPermanentLevel"] <= lvl for e in ab)


def maxcharges(aid, lvl):
    g = get(aid)["gameplay"]; m = g.get("maxCharges", 1)
    for k, v in g.get("chargesByPermanentLevel", {}).items():
        if lvl >= int(k): m = v
    return m


def E(do, when=(), basis="web-informed"):
    i = get(do)["sourceActionIds"][0]
    return {"do": do, "when": list(when), "basis": basis, "action": i, "questLock": quest(i)}


def gcd_list(l, aoe):
    out = []
    oh = ["status.self:過熱 present"]
    if aoe and owned("mch.auto_crossbow", l): out.append(E("mch.auto_crossbow", oh + ["enemies.near.target(12)>=6"]))
    for h in ("mch.blazing_shot", "mch.heat_blast"):
        if owned(h, l): out.append(E(h, oh))
    if owned("mch.full_metal_field", l): out.append(E("mch.full_metal_field", ["status.self:全金屬爆發預備 present"]))
    if owned("mch.excavator", l): out.append(E("mch.excavator", ["status.self:掘地飛輪預備 present"]))
    if owned("mch.chain_saw", l): out.append(E("mch.chain_saw", ["status.self:掘地飛輪預備 absent"] if owned("mch.excavator", l) else []))
    if aoe and owned("mch.bioblaster", l): out.append(E("mch.bioblaster", ["enemies.near.self(12)>=3"]))
    for h in ("mch.air_anchor", "mch.hot_shot"):
        if owned(h, l): out.append(E(h))
    if owned("mch.drill", l): out.append(E("mch.drill"))
    if aoe:
        for f in ("mch.scattergun", "mch.spread_shot"):
            if owned(f, l): out.append(E(f))
    cs = "mch.heated_clean_shot" if owned("mch.heated_clean_shot", l) else "mch.clean_shot"
    ss = "mch.heated_slug_shot" if owned("mch.heated_slug_shot", l) else "mch.slug_shot"
    sp = "mch.heated_split_shot" if owned("mch.heated_split_shot", l) else "mch.split_shot"
    out.append(E(cs, ["combo.last:" + ss], "sheet-combo"))
    out.append(E(ss, ["combo.last:" + sp], "sheet-combo"))
    out.append(E(sp, [], "sheet-combo"))
    return out


def ogcd_list(l):
    out = []
    if owned("mch.detonator", l): out.append(E("mch.detonator", ["status.self:野火 remaining<=1.5"]))
    if owned("mch.wildfire", l): out.append(E("mch.wildfire", ["status.self:過熱 present", "status.self:野火 absent"]))
    if owned("mch.hypercharge", l):
        guards = ["cooldown.remaining:%s>=8" % x for x in ("mch.air_anchor", "mch.hot_shot", "mch.drill", "mch.chain_saw") if owned(x, l)]
        base = ["status.self:過熱 absent"] + guards
        if owned("mch.barrel_stabilizer", l): out.append(E("mch.hypercharge", base + ["status.self:超荷預備 present"]))
        out.append(E("mch.hypercharge", base + ["gauge:heat>=50"]))
    if owned("mch.barrel_stabilizer", l): out.append(E("mch.barrel_stabilizer", ["in_combat", "status.self:超荷預備 absent"]))
    for q in ("mch.automaton_queen", "mch.rook_autoturret"):
        if owned(q, l): out.append(E(q, ["gauge:battery>=80", "in_combat"]))
    if owned("mch.reassemble", l):
        for t in ("mch.excavator", "mch.chain_saw", "mch.air_anchor", "mch.hot_shot", "mch.drill"):
            if not owned(t, l): continue
            when = ["status.self:整備 absent"]
            when += ["status.self:掘地飛輪預備 present"] if t == "mch.excavator" else ["cooldown.ready:" + t]
            out.append(E("mch.reassemble", when))
    heat = owned("mch.heat_blast", l) or owned("mch.blazing_shot", l)
    for g in ("mch.double_check", "mch.gauss_round", "mch.checkmate", "mch.ricochet"):
        if not owned(g, l): continue
        if heat: out.append(E(g, ["status.self:過熱 present", "charges:%s>=1" % g]))
        out.append(E(g, ["charges:%s>=%d" % (g, maxcharges(g, l))]))
    return out


BREAK = [30, 35, 40, 45, 50, 52, 54, 56, 58, 60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 80, 82, 84, 86, 88, 90, 92, 94, 96, 98, 100]
brs = []
for k, lo in enumerate(BREAK):
    hi = (BREAK[k + 1] - 1) if k + 1 < len(BREAK) else 100
    brs.append({"fromLevel": lo, "toLevel": hi, "source": "kit-MCH lane (sheet-owned actions at Lv%d; order web-informed: The Balance MCH basic guide)" % lo,
                "fidelity": "engineering model; no crit/direct hit, no pet melee, cone/line shapes approximated by circles",
                "fidelityGaps": [], "aoeMinTargets": 3, "st": gcd_list(lo, False), "solo": None, "ogcd": ogcd_list(lo), "soloOgcd": None,
                "aoe": gcd_list(lo, True)})
merged = []
for b in brs:
    if merged and all(merged[-1][k] == b[k] for k in ("st", "ogcd", "aoe")): merged[-1]["toLevel"] = b["toLevel"]
    else: merged.append(b)
spec = {"schemaVersion": 1, "job": "MCH", "rule": "e22-spec-rotation-v1",
        "note": "kit-MCH lane. Built by work/e27/lanes/kit-MCH/build_mch_kit.py from the TC sheet exports; do not edit by hand. Order is web-informed (The Balance MCH basic guide, fetched 2026-12-12); every number is from the local sheets.",
        "brackets": merged}

# ---------------------------------------------------------------- inventory: everything the job owns, per level
inv_actions = []
for x in gen["actions"]:
    s = x["sheet"]; i = x["id"]
    inv_actions.append({"id": i, "name": x["name"], "unlockLevel": s["unlockLevel"], "unlockQuest": quest(i) or None, "gcd": s["gcd"], "castSeconds": s["castSeconds"],
                        "recastSeconds": s["recastSeconds"], "maxCharges": s["maxCharges"], "cooldownGroup": s["cooldownGroup"],
                        "cost": {"type": (s["primaryCost"] or {}).get("type"), "value": (s["primaryCost"] or {}).get("value")},
                        "rangeMeters": s["rangeMeters"], "effectRangeMeters": s["effectRangeMeters"], "castType": s["castType"],
                        "preservesCombo": s["preservesCombo"], "comboPredecessor": (s["comboPredecessor"] or {}).get("id"),
                        "roleAction": x["flags"]["roleAction"], "limitBreakTier": x["flags"]["limitBreakTier"],
                        "levelText": [{"from": b["fromLevel"], "to": b["toLevel"], "text": b["text"]} for b in x["parsed"]["levelBrackets"]],
                        "replacements": [{"base": r["base"]["id"], "replacement": r["replacement"]["id"], "viaTrait": (r.get("trait") or {}).get("id"),
                                          "kind": r["typeMeaning"]} for r in x["replacements"]["replaceAction"]],
                        "catalogAbility": implemented[i]["id"] if i in implemented else None})
inv_traits = [{"id": t["id"], "name": t["name"], "level": t["sheet"]["level"], "quest": (t["sheet"].get("quest") or {}).get("id"), "text": t["description"]} for t in tr["traits"]]
inv_status = [{"id": s["id"], "name": s["name"], "maxStacks": s["sheet"]["maxStacks"], "category": s["sheet"]["statusCategory"],
               "text": s["sheet"]["description"] if s["id"] != 2688 else "(SeString with embedded expression; plain part: 高熱衝擊波 / 部分戰技威力提高)"}
              for s in st["statuses"] if s["id"] in (1323, 1866, 1951, 1984, 1199, 1985, 2688, 3149, 3154, 3864, 3865, 3866, 1197)]
levels = {}
for L in range(1, 101):
    levels[str(L)] = {"actions": [x["id"] for x in gen["actions"] if not x["flags"]["limitBreakTier"] and 0 < max(x["sheet"]["unlockLevel"], 1) <= L],
                      "traits": [t["id"] for t in tr["traits"] if t["sheet"]["level"] <= L]}
inventory = {"schemaVersion": 1, "job": "MCH", "classJobId": 31, "sourceClientVersion": gen["sourceClientVersion"], "startingLevel": 30,
             "startingLevelBasis": "ClassJob row 31 startingLevel=30 (data/jobs/generated/index.json); unlock quest %d" % gen["job"]["unlockQuestId"],
             "unlockQuestId": gen["job"]["unlockQuestId"], "soulCrystalItemId": gen["job"]["soulCrystalItemId"],
             "gauges": resources, "actions": inv_actions, "traits": inv_traits, "statuses": inv_status, "ownedByLevel": levels,
             "provenance": "data/jobs/generated/mch/{actions,traits,statuses}.json (TC sheets). Rows with unlockQuest are gated by that Quest id (Action.UnlockLink)."}


def put(rel, obj):
    p = stage / rel; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


base = "data/jobs/e28-kits/MCH/"
put(base + "mch-catalog.json", catalog); put(base + "mch.curated.json", curated); put(base + "mch.kit.json", kit)
put(base + "mch.strategy.json", strategy); put(base + "mch.spec-rotation.json", spec); put(base + "kit-inventory.json", inventory)
print("abilities", len(ab), "pool", len(pool), "brackets", len(merged), [(b["fromLevel"], b["toLevel"]) for b in merged])
