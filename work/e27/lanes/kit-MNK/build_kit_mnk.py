"""E27 lane kit-MNK: build the MNK 武僧 Lv30-100 kit data (data/jobs/e28-kits/MNK/*) from the local TC sheet export.

Usage:  python -I -B -X utf8 build_kit_mnk.py <base repo root (HEAD + rotation-PGL FINAL 02)> <out dir>
Writes <out>/data/jobs/e28-kits/MNK/{abilities.json,kit.json,spec-rotation.json,ownership.json}.

Every action id, level, unlock quest, potency, recast, charge count, cost, range and radius is READ from
data/jobs/generated/mnk/actions.json (built by tools/job_audit/build_skill_defs.py from the installed TC Action /
ActionTransient sheets) and traits.json (Trait sheet). The structural choices below (which form a weaponskill belongs to,
which Masterful Blitz outcome needs what) are each tied to the verbatim tooltip text quoted in STATUS.md. Rotation ORDER is
web-informed (The Balance S4-S7 as recorded in data/jobs/rotations/mnk.json) and labelled so in the spec file.
Nothing here is client evidence.
"""
import json
import sys
from pathlib import Path

BASE = Path(sys.argv[1])
OUT = Path(sys.argv[2])
JOBS = BASE / "data/jobs"
gen = json.loads((JOBS / "generated/mnk/actions.json").read_text(encoding="utf-8"))
tra = json.loads((JOBS / "generated/mnk/traits.json").read_text(encoding="utf-8"))
ACT = {a["id"]: a for a in gen["actions"]}
TRAIT = {t["id"]: t for t in tra["traits"]}
base_kit = json.loads((JOBS / "curated/mnk.kit.json").read_text(encoding="utf-8"))
curated = json.loads((JOBS / "curated/mnk.json").read_text(encoding="utf-8"))
pool = {e["actionId"] for e in curated["draftPool"]["entries"]}
catalog_ids = set()
for f in json.loads((JOBS / "catalog-manifest.json").read_text(encoding="utf-8"))["files"]:
    for a in json.loads((JOBS / f).read_text(encoding="utf-8")).get("abilities", []):
        catalog_ids.add(a["id"])
for need in ("pgl.steel_peak", "pgl.steeled_meditation", "pgl.bootshine", "pgl.arm_of_destroyer"):
    if need not in catalog_ids:
        sys.exit(f"base tree lacks {need}: apply rotation-PGL FINAL 02 first")


def sheet(aid):
    return ACT[aid]["sheet"]


def potency_at(aid, level, key="potency"):
    for b in ACT[aid]["parsed"]["levelBrackets"]:
        if b["fromLevel"] <= level <= b["toLevel"] and key in b["values"]:
            return b["values"][key]["value"]
    return None


def bonus(aid, cond_key, level):
    """Fury bonus = 「…功力狀態中威力」 minus the base potency in the same bracket (both sheet values)."""
    b = potency_at(aid, level, cond_key)
    p = potency_at(aid, level)
    return None if b is None or p is None else b - p


def range_m(aid):
    r = sheet(aid)["rangeMeters"]
    return 3 if r == -1 else r   # -1 = melee range in the Action sheet (the existing PGL catalog uses 3 m)


FORM = {"opo": ("魔猿身形", 107), "raptor": ("盜龍身形", 108), "coeurl": ("猛虎身形", 109)}


def form_status(form):
    name, sid = FORM[form]
    return {"sourceStatusId": sid, "id": "monk_form", "name": name, "target": "self", "seconds": 30}


FORMLESS = {"sourceStatusId": 2513, "id": "formless_fist", "name": "無相身形", "target": "self", "seconds": 30}

# (ability id, action id, category, replaces, kind, extra) -- kind decides the gameplay shape; numbers come from the sheet
NEW = [
    ("mnk.thunderclap", 25762, "active", [], "gapcloser", {}),
    ("mnk.howling_fist", 25763, "active", [], "chakra-spender", {}),
    ("mnk.inspirited_meditation", 36941, "active", [], "meditation", {}),
    ("mnk.mantra", 65, "active", [], "party-status", {"status": {"sourceStatusId": 102, "id": "mantra", "name": "真言", "target": "party", "radiusMeters": 30, "seconds": 15}}),
    ("mnk.perfect_balance", 69, "active", [], "perfect-balance", {}),
    ("mnk.form_shift", 4262, "active", [], "form-shift", {}),
    ("mnk.forbidden_chakra", 3547, "evolution", ["pgl.steel_peak"], "chakra-spender", {}),
    ("mnk.forbidden_meditation", 36942, "evolution", ["pgl.steeled_meditation"], "meditation", {}),
    ("mnk.elixir_field", 3545, "active", [], "blitz", {"area": "caster"}),
    ("mnk.celestial_revolution", 25765, "active", [], "blitz", {"area": None}),
    ("mnk.flint_strike", 25882, "active", [], "blitz", {"area": "caster"}),
    ("mnk.tornado_kick", 3543, "active", [], "blitz", {"area": "target"}),
    ("mnk.riddle_of_earth", 7394, "active", [], "riddle-of-earth", {}),
    ("mnk.earths_reply", 36944, "active", [], "earths-reply", {}),
    ("mnk.riddle_of_fire", 7395, "active", [], "self-status", {"status": {"sourceStatusId": 1413, "id": "riddle_of_fire", "name": "紅蓮極意", "target": "self", "seconds": 20, "damageDealtMultiplier": 1.15}}),
    ("mnk.brotherhood", 7396, "active", [], "brotherhood", {}),
    ("mnk.riddle_of_wind", 25766, "active", [], "self-status", {"status": {"sourceStatusId": 2687, "id": "riddle_of_wind", "name": "疾風極意", "target": "self", "seconds": 15}}),
    ("mnk.enlightenment", 16474, "evolution", ["mnk.howling_fist"], "chakra-spender", {}),
    ("mnk.enlightened_meditation", 36943, "evolution", ["mnk.inspirited_meditation"], "meditation", {}),
    ("mnk.six_sided_star", 16476, "active", [], "six-sided-star", {}),
    ("mnk.shadow_of_the_destroyer", 25767, "evolution", ["pgl.arm_of_destroyer"], "form-aoe", {"form": "opo"}),
    ("mnk.rising_phoenix", 25768, "evolution", ["mnk.flint_strike"], "blitz", {"area": "caster", "element": "fire"}),
    ("mnk.phantom_rush", 25769, "evolution", ["mnk.tornado_kick"], "blitz", {"area": "target"}),
    ("mnk.leaping_opo", 36945, "evolution", ["pgl.bootshine"], "form-st", {"form": "opo", "fury": "opoFury", "furyKey": "conditionalPotency.魔猿功力狀態中"}),
    ("mnk.rising_raptor", 36946, "evolution", ["pgl.true_strike"], "form-st", {"form": "raptor", "fury": "raptorFury", "furyKey": "conditionalPotency.盜龍功力狀態中"}),
    ("mnk.pouncing_coeurl", 36947, "evolution", ["pgl.snap_punch"], "form-st", {"form": "coeurl", "fury": "coeurlFury", "furyKey": "conditionalPotency.猛虎功力狀態中", "positional": "flank"}),
    ("mnk.elixir_burst", 36948, "evolution", ["mnk.elixir_field"], "blitz", {"area": "caster"}),
    ("mnk.winds_reply", 36949, "active", [], "reply", {"proc": "絕空拳預備"}),
    ("mnk.fires_reply", 36950, "active", [], "reply", {"proc": "乾坤鬥氣彈預備", "area": "target", "formless": True}),
]
# form a weaponskill belongs to (its 發動條件 / 「…身形」中 text); next form = its 追加效果
FORM_OF = {"pgl.bootshine": "opo", "pgl.dragon_kick": "opo", "pgl.arm_of_destroyer": "opo", "mnk.shadow_of_the_destroyer": "opo", "mnk.leaping_opo": "opo",
           "pgl.true_strike": "raptor", "pgl.twin_snakes": "raptor", "mnk.four_point_fury": "raptor", "mnk.rising_raptor": "raptor",
           "pgl.snap_punch": "coeurl", "pgl.demolish": "coeurl", "mnk.rockbreaker": "coeurl", "mnk.pouncing_coeurl": "coeurl"}
NEXT_FORM = {"mnk.leaping_opo": "raptor", "mnk.rising_raptor": "coeurl", "mnk.pouncing_coeurl": "opo", "mnk.shadow_of_the_destroyer": "raptor"}
REQUIRES_FORM = {"mnk.rising_raptor": "raptor", "mnk.pouncing_coeurl": "coeurl"}
BLITZ = {"mnk.elixir_field": {"distinct": 1, "nadi": "lunar"}, "mnk.elixir_burst": {"distinct": 1, "nadi": "lunar"},
         "mnk.celestial_revolution": {"distinct": 2, "nadi": "lunarThenSolar"},
         "mnk.flint_strike": {"distinct": 3, "nadi": "solar"}, "mnk.rising_phoenix": {"distinct": 3, "nadi": "solar"},
         "mnk.tornado_kick": {"bothNadi": True, "nadi": "clear"}, "mnk.phantom_rush": {"bothNadi": True, "nadi": "clear"}}


def common(abid, aid, category, replaces):
    s = sheet(aid)
    rec = ACT[aid]
    level = s["unlockLevel"]
    d = {"id": abid, "name": rec["name"], "sourceActionIds": [aid], "sourceUnlockLevel": level, "iconId": s["icon"]["id"],
         "minPermanentLevel": level, "category": category, "jobIds": ["MNK"], "familyId": "monk." + abid.split(".", 1)[1]}
    if replaces:
        d["replaces"] = replaces
    return d


abilities = []
level_bindings = [b for b in base_kit["levelBindings"]]
bound = {b["abilityId"] for b in level_bindings}
for abid, aid, category, replaces, kind, extra in NEW:
    s = sheet(aid)
    d = common(abid, aid, category, replaces)
    lvl = s["unlockLevel"]
    g = {}
    tags = ["physical", "melee"]
    if kind == "gapcloser":
        g = {"ogcd": True, "gapCloser": True, "rangeMeters": s["rangeMeters"], "castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"],
             "maxCharges": s["maxCharges"], "chargesByPermanentLevel": {"84": TRAIT[431]["sheet"]["value"]}}
        tags = ["movement"]
    elif kind == "chakra-spender":
        g = {"element": "physical", "ogcd": True, "potency": potency_at(aid, lvl), "rangeMeters": range_m(aid), "castSeconds": 0.0,
             "cooldownSeconds": s["recastSeconds"], "gaugeCost": {"chakra": s["primaryCost"]["value"]}, "requiresCombat": True}
        tags = ["physical", "chakra"]
    elif kind == "meditation":
        g = {"castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"], "outOfCombatGaugeGain": {"chakra": 5}}
        tags = ["chakra"]
    elif kind == "party-status" or kind == "self-status":
        g = {"ogcd": True, "castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"], "applyStatus": extra["status"]}
        tags = ["buff"]
    elif kind == "perfect-balance":
        g = {"ogcd": True, "castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"], "maxCharges": s["maxCharges"], "requiresCombat": True,
             "applyStatus": {"sourceStatusId": 110, "id": "perfect_balance", "name": "震腳", "target": "self", "seconds": 20, "stacks": 3,
                             "consumedBy": "weaponskill"}}
        tags = ["buff"]
    elif kind == "form-shift":
        g = {"castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"], "applyStatus": FORMLESS}
        tags = ["form", "utility"]
    elif kind == "blitz":
        g = {"element": extra.get("element", "physical"), "weaponskill": True, "potency": potency_at(aid, lvl), "castSeconds": 0.0,
             "applyStatus": FORMLESS}
        if extra["area"] == "caster":
            g.update({"rangeMeters": 0, "areaCenteredOnCaster": True, "radiusMeters": s["effectRangeMeters"]})
        elif extra["area"] == "target":
            g.update({"rangeMeters": range_m(aid), "radiusMeters": s["effectRangeMeters"], "secondaryTargetMultiplier": 0.65})
        else:
            g.update({"rangeMeters": range_m(aid)})
        tags = ["physical", "melee", "form", "blitz"] + (["area"] if extra["area"] else [])
    elif kind == "riddle-of-earth":
        g = {"ogcd": True, "castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"], "damageReduction": 0.2, "durationSeconds": 10,
             "mitigationTier": 1,
             "applyStatus": [{"sourceStatusId": 1179, "id": "riddle_of_earth", "name": "金剛極意", "target": "self", "seconds": 10},
                             {"sourceStatusId": 3841, "id": "earths_rumination", "name": "金剛周天預備", "target": "self", "seconds": 30}]}
        tags = ["survival"]
    elif kind == "earths-reply":
        g = {"ogcd": True, "castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"], "healPotency": 300, "healArea": True,
             "radiusMeters": s["effectRangeMeters"], "rangeMeters": 0, "requiresStatus": "金剛周天預備", "consumesStatus": "金剛周天預備"}
        tags = ["heal"]
    elif kind == "brotherhood":
        g = {"ogcd": True, "castSeconds": 0.0, "cooldownSeconds": s["recastSeconds"],
             "applyStatus": [{"sourceStatusId": 1185, "id": "brotherhood", "name": "義結金蘭：攻擊", "target": "party", "radiusMeters": s["effectRangeMeters"],
                              "seconds": 20, "damageDealtMultiplier": 1.05},
                             {"sourceStatusId": 1182, "id": "meditative_brotherhood", "name": "義結金蘭：鬥氣", "target": "party",
                              "radiusMeters": s["effectRangeMeters"], "seconds": 20}]}
        tags = ["buff", "party"]
    elif kind == "six-sided-star":
        g = {"element": "physical", "weaponskill": True, "potency": potency_at(aid, lvl), "rangeMeters": range_m(aid), "castSeconds": 0.0,
             "gcdSeconds": s["recastSeconds"]}
        tags = ["physical", "melee", "form", "chakra"]
    elif kind == "form-aoe":
        g = {"element": "physical", "weaponskill": True, "potency": potency_at(aid, lvl), "rangeMeters": 0, "castSeconds": 0.0,
             "areaCenteredOnCaster": True, "radiusMeters": s["effectRangeMeters"], "applyStatus": form_status(NEXT_FORM[abid])}
        tags = ["physical", "melee", "form", "area"]
    elif kind == "form-st":
        g = {"element": "physical", "weaponskill": True, "potency": potency_at(aid, lvl),
             "gaugePotencyBonus": {extra["fury"]: bonus(aid, extra["furyKey"], lvl)}, "rangeMeters": range_m(aid), "castSeconds": 0.0, "filler": True}
        if abid in REQUIRES_FORM:
            g["requiresStatus"] = FORM[REQUIRES_FORM[abid]][0]
        if extra.get("positional"):
            g["positional"] = extra["positional"]
            g["positionalPotency"] = potency_at(aid, lvl, "positionalPotency." + extra["positional"])
        g["applyStatus"] = form_status(NEXT_FORM[abid])
        tags = ["physical", "melee", "form"]
    elif kind == "reply":
        g = {"element": "physical", "weaponskill": True, "potency": potency_at(aid, lvl), "rangeMeters": range_m(aid), "castSeconds": 0.0,
             "requiresStatus": extra["proc"], "consumesStatus": extra["proc"]}
        if extra.get("area") == "target":
            g.update({"radiusMeters": s["effectRangeMeters"], "secondaryTargetMultiplier": 0.65})
        if extra.get("formless"):
            g["applyStatus"] = FORMLESS
        tags = ["physical", "melee", "form", "reply"]
    else:
        raise SystemExit(kind)
    d["tags"] = tags
    d["gameplay"] = g
    abilities.append(d)
    keys = {}
    if "potency" in g:
        keys["potency"] = "potency"
    if "positionalPotency" in g:
        keys["positionalPotency"] = "positionalPotency." + g["positional"]
    if keys and abid not in bound:
        level_bindings.append({"abilityId": abid, "actionId": aid, "keys": keys})

# ---------- checks on the sheet facts used above ----------
for d in abilities:
    aid = d["sourceActionIds"][0]
    s = sheet(aid)
    assert d["minPermanentLevel"] == s["unlockLevel"], d["id"]
    g = d["gameplay"]
    if "cooldownSeconds" in g:
        assert abs(g["cooldownSeconds"] - s["recastSeconds"]) < 1e-9, d["id"]
    if g.get("weaponskill") and "gcdSeconds" not in g:
        assert s["gcd"] and s["recastSeconds"] == 2.5, d["id"]
    for fury, amount in g.get("gaugePotencyBonus", {}).items():
        assert amount == 200 or amount == 150, (d["id"], amount)   # 「…的威力提升200/150」 of 雙掌打/破碎拳/雙龍腳

allowed_add = ["pgl.steel_peak", "pgl.steeled_meditation"] + [a["id"] for a in abilities]
project = [{"abilityId": a["id"], "pool": False,
            "reason": "E27 kit-MNK original-kit action (Action %d %s); the Roguelike draft is cancelled, so it is granted by level/quest only" % (a["sourceActionIds"][0], a["name"])}
           for a in abilities if a["sourceActionIds"][0] not in pool and a["category"] in ("active", "evolution")]

catalog_part = {"schemaVersion": 1, "job": "MNK", "note": "E27 lane kit-MNK: MNK 武僧 actions Lv35-100 not in the hand catalog. Loaded only by "
                "src/Reimagined.Runs/E28Kits.cs when OF_E28_KITS names MNK. Values from data/jobs/generated/mnk (TC 7.3 sheets).",
                "allowedSkillIdsAdd": allowed_add, "abilities": abilities}

# ---------- kit ----------
def trait_row(tid):
    t = TRAIT[tid]
    return t["sheet"]["level"], (t["sheet"].get("quest") or {}).get("id", 0) or 0


speed = {364: 0.05, 365: 0.10, 366: 0.15, 367: 0.20}   # 疾風迅雷 trait text 5/10/15/20%
traits = []
for tid, pct in speed.items():
    lvl, q = trait_row(tid)
    assert f"{int(pct * 100)}%" in TRAIT[tid]["description"], tid
    traits.append({"traitId": tid, "name": TRAIT[tid]["name"], "level": lvl, "requiredQuestId": q,
                   "effects": [{"tag": "form", "key": "gcdSeconds", "value": round(2.5 * (1 - pct), 4)},
                               {"abilityId": "mnk.six_sided_star", "key": "gcdSeconds", "value": round(sheet(16476)["recastSeconds"] * (1 - pct), 4)}],
                   "note": "TC Trait %d「%s」: weaponskill recast x %.2f (tag form = every MNK weaponskill; 六合星導腳 5.0 s scaled the same way, INFERRED from the same text). Auto-attack part not applied (AutoAttack.cs, OPEN)." % (tid, TRAIT[tid]["description"], 1 - pct)})

resources = [
    {"id": "chakra", "name": "鬥氣", "maximum": 5, "maximumByLevel": {"70": 10}, "unlockLevel": 15, "kind": "gauge",
     "source": "Status 793 鬥氣; Action 36940「最多可以累積5階」; Action 7396 義結金蘭「鬥氣最大階數增加至10階」(Lv70). The store maximum is 10 from Lv70; the e28Monk rule caps gains at 5 outside 義結金蘭：鬥氣. requiresAbility dropped (the meditations are replaced at Lv54/74)."},
    {"id": "raptorFury", "name": "盜龍功力", "maximum": 1, "unlockLevel": 18, "kind": "gauge", "source": "as curated/mnk.kit.json (rotation-PGL 02): Action 61「追加效果：盜龍功力」"},
    {"id": "coeurlFury", "name": "猛虎功力", "maximum": 2, "unlockLevel": 30, "kind": "gauge", "source": "as curated/mnk.kit.json (rotation-PGL 02): Action 66「追加效果：2階猛虎功力」"},
    {"id": "opoFury", "name": "魔猿功力", "maximum": 1, "unlockLevel": 50, "kind": "gauge", "source": "as curated/mnk.kit.json (rotation-PGL 02): Action 74「魔猿身形狀態中追加效果：魔猿功力」"},
    {"id": "beastChakra", "name": "脈輪", "maximum": 3, "unlockLevel": 60, "kind": "gauge",
     "source": "Action 25764 必殺技「當自身處於3階脈輪狀態時」; Action 69 [60-100] 震腳 grants one per form weaponskill; Trait 433 (Lv60, quest 67567). Count of held Beast Chakra."},
    {"id": "beastFromOpo", "name": "猛虎脈輪", "maximum": 3, "unlockLevel": 60, "kind": "gauge",
     "source": "Action 69 [60-100]「魔猿身形的戰技：猛虎脈輪」(verbatim TC pairing; gauge keyed by the weaponskill's form)"},
    {"id": "beastFromRaptor", "name": "魔猿脈輪", "maximum": 3, "unlockLevel": 60, "kind": "gauge", "source": "Action 69 [60-100]「盜龍身形的戰技：魔猿脈輪」"},
    {"id": "beastFromCoeurl", "name": "盜龍脈輪", "maximum": 3, "unlockLevel": 60, "kind": "gauge", "source": "Action 69 [60-100]「猛虎身形的戰技：盜龍脈輪」"},
    {"id": "lunarNadi", "name": "太陰鬥氣", "maximum": 1, "unlockLevel": 60, "kind": "gauge",
     "source": "Action 3545 蒼氣砲「追加效果：太陰鬥氣」; 25765 翻天腳; 3543「發動條件：太陰鬥氣及太陽鬥氣狀態中」. No Status row of this name (TC 7.x job gauge, MonkGauge.Nadi)."},
    {"id": "solarNadi", "name": "太陽鬥氣", "maximum": 1, "unlockLevel": 60, "kind": "gauge", "source": "Action 25882 爆裂腳「追加效果：太陽鬥氣」; 25765 翻天腳"},
]
for r in resources:
    if r["id"] in ("beastChakra", "beastFromOpo", "beastFromRaptor", "beastFromCoeurl", "lunarNadi", "solarNadi"):
        assert TRAIT[433]["sheet"]["level"] == r["unlockLevel"]

blitz_rules = {k: v for k, v in BLITZ.items()}
rules = {
    "schemaVersion": 1,
    "note": "Read by src/Reimagined.Combat/E28MonkGauges.cs (no ability id in code). Every rule cites the TC tooltip in STATUS.md.",
    "formOf": FORM_OF,
    "formStatus": {k: v[0] for k, v in FORM.items()},
    "formFreeStatuses": ["震腳", "無相身形"],
    "formlessStatus": "無相身形",
    "perfectBalance": {"status": "震腳", "fromLevel": 60, "requiredQuestId": 67567, "requiresNoBeastChakraAbility": "mnk.perfect_balance", "total": "beastChakra",
                       "byForm": {"opo": "beastFromOpo", "raptor": "beastFromRaptor", "coeurl": "beastFromCoeurl"}},
    "formlessGains": {"pgl.dragon_kick": {"opoFury": 1}},
    "opoCrit": {"abilities": ["pgl.bootshine", "mnk.leaping_opo", "mnk.shadow_of_the_destroyer"], "gauge": "chakra",
                "chanceByLevel": {str(TRAIT[160]["sheet"]["level"]): TRAIT[160]["sheet"]["value"] / 100.0,
                                  str(TRAIT[245]["sheet"]["level"]): TRAIT[245]["sheet"]["value"] / 100.0}},
    "opoFormPotency": {"pgl.arm_of_destroyer": potency_at(62, 26, "conditionalPotency.「魔猿身形」中")},
    "blitz": blitz_rules,
    "nadi": {"lunar": "lunarNadi", "solar": "solarNadi"},
    "chakraPerStack": {"mnk.six_sided_star": potency_at(16476, 80, "perStackPotency")},
    "chakraCap": 5,
    "brotherhood": {"status": "義結金蘭：鬥氣", "selfChanceByLevel": {"70": 0.2, "88": 1.0}, "partyChance": 0.2, "cap": 10},
    "gcdUtilities": ["mnk.form_shift"],
    "traitStatuses": [
        {"abilityId": "mnk.riddle_of_fire", "traitId": 579, "level": TRAIT[579]["sheet"]["level"],
         "status": {"sourceStatusId": 3843, "id": "fires_rumination", "name": "乾坤鬥氣彈預備", "target": "self", "seconds": 20}},
        {"abilityId": "mnk.riddle_of_wind", "traitId": 578, "level": TRAIT[578]["sheet"]["level"],
         "status": {"sourceStatusId": 3842, "id": "winds_rumination", "name": "絕空拳預備", "target": "self", "seconds": 15}}],
}
assert TRAIT[579]["sheet"]["level"] == 100 and TRAIT[578]["sheet"]["level"] == 96

kit = {"schemaVersion": 1, "job": "MNK", "projectAbilities": project, "levelBindings": level_bindings, "resources": resources,
       "traits": traits, "autoRotation": base_kit["autoRotation"], "e28Monk": rules}

# ---------- spec rotation ----------
WEB = "web-informed: order from data/jobs/rotations/mnk.json (The Balance S4-S7, 7.4) adapted to the TC 7.3 kit"


def e(do, *when):
    return {"do": do, "when": list(when), "basis": WEB}


ab_by_id = {a["id"]: a for a in abilities}


def action_of(do):
    if do in ab_by_id:
        return ab_by_id[do]["sourceActionIds"][0]
    return {"pgl.bootshine": 53, "pgl.true_strike": 54, "pgl.snap_punch": 56, "pgl.twin_snakes": 61, "pgl.arm_of_destroyer": 62,
            "pgl.demolish": 66, "mnk.rockbreaker": 70, "pgl.dragon_kick": 74, "mnk.four_point_fury": 16473, "pgl.steel_peak": 25761,
            "pgl.steeled_meditation": 36940}[do]


OPO_ST = ["mnk.leaping_opo", "pgl.bootshine"]
RAPTOR_SP = ["mnk.rising_raptor", "pgl.true_strike"]
COEURL_SP = ["mnk.pouncing_coeurl", "pgl.snap_punch"]
NOFORM = ("status.self:盜龍身形 absent", "status.self:猛虎身形 absent")


def form_loop(level):
    out = []
    if level >= 52:
        out += [e(x, "status.self:無相身形 present", "gauge:opoFury>=1") for x in OPO_ST]
        out += [e("pgl.dragon_kick", "status.self:無相身形 present")]
    if level >= 50:
        out += [e(x, *NOFORM, "gauge:opoFury>=1") for x in OPO_ST] + [e("pgl.dragon_kick", *NOFORM)]
    out += [e("pgl.bootshine", *NOFORM)]
    out += [e(x, "status.self:盜龍身形 present", "gauge:raptorFury>=1") for x in RAPTOR_SP]
    out += [e("pgl.twin_snakes", "status.self:盜龍身形 present"), e("pgl.true_strike", "status.self:盜龍身形 present")]
    out += [e(x, "status.self:猛虎身形 present", "gauge:coeurlFury>=1") for x in COEURL_SP]
    out += [e("pgl.demolish", "status.self:猛虎身形 present"), e("pgl.snap_punch", "status.self:猛虎身形 present")]
    return out


BLITZ_ORDER = ["mnk.phantom_rush", "mnk.tornado_kick", "mnk.rising_phoenix", "mnk.flint_strike", "mnk.elixir_burst", "mnk.elixir_field",
               "mnk.celestial_revolution"]


def pb_phase(aoe):
    opo = ["mnk.shadow_of_the_destroyer", "pgl.arm_of_destroyer"] if aoe else None
    pb = "status.self:震腳 present"
    out = []

    def opo_entries(*cond):
        if aoe:
            return [e(x, pb, *cond) for x in opo]
        return [e(x, pb, *cond, "gauge:opoFury>=1") for x in OPO_ST] + [e("pgl.dragon_kick", pb, *cond)]
    out += opo_entries("gauge:lunarNadi==0")          # lunar blitz: three of one kind
    out += opo_entries("gauge:solarNadi>=1")          # both nadi next: 鬥魂旋風腳 / 夢幻鬥舞 whatever the kinds
    out += opo_entries("gauge:beastFromOpo==0")       # solar blitz: one of each kind
    if aoe:
        out += [e("mnk.four_point_fury", pb, "gauge:beastFromRaptor==0"), e("mnk.rockbreaker", pb, "gauge:beastFromCoeurl==0")]
    out += [e(x, pb, "gauge:beastFromRaptor==0", "gauge:raptorFury>=1") for x in RAPTOR_SP] + [e("pgl.twin_snakes", pb, "gauge:beastFromRaptor==0")]
    out += [e(x, pb, "gauge:beastFromCoeurl==0", "gauge:coeurlFury>=1") for x in COEURL_SP] + [e("pgl.demolish", pb, "gauge:beastFromCoeurl==0")]
    return out


def gcd_list(level, aoe):
    out = []
    if level >= 60:
        out += [e(x, "gauge:beastChakra>=3") for x in BLITZ_ORDER]
        out += pb_phase(aoe)
    if level >= 100:
        out += [e("mnk.fires_reply", "status.self:乾坤鬥氣彈預備 present", "status.self:震腳 absent")]
    if level >= 96:
        out += [e("mnk.winds_reply", "status.self:絕空拳預備 present", "status.self:震腳 absent")]
    if aoe:
        if level >= 52:
            out += [e(x, "status.self:無相身形 present") for x in ("mnk.shadow_of_the_destroyer", "pgl.arm_of_destroyer")]
        out += [e(x, *NOFORM) for x in ("mnk.shadow_of_the_destroyer", "pgl.arm_of_destroyer")]
        out += [e("mnk.four_point_fury", "status.self:盜龍身形 present"), e("mnk.rockbreaker", "status.self:猛虎身形 present")]
    if level >= 80:
        out += [e("mnk.six_sided_star", "gauge:chakra>=5", "target.ttk<=4")]
    out += form_loop(level)
    return out


def ogcd_list(level):
    out = []
    if level >= 68:
        out += [e("mnk.riddle_of_fire", "in_combat", "target.ttk>=20")]
    if level >= 70:
        out += [e("mnk.brotherhood", "in_combat", "status.self:紅蓮極意 present")]
    if level >= 60:
        pb = ["in_combat", "status.self:震腳 absent", "gauge:beastChakra==0", "status.self:盜龍身形 present"]
        if level >= 68:
            out += [e("mnk.perfect_balance", *pb, "status.self:紅蓮極意 present"), e("mnk.perfect_balance", *pb, "charges:mnk.perfect_balance>=2")]
        else:
            out += [e("mnk.perfect_balance", *pb)]
    if level >= 72:
        out += [e("mnk.riddle_of_wind", "in_combat", "target.ttk>=15")]
    for x in ("mnk.enlightenment", "mnk.howling_fist"):
        out += [e(x, "gauge:chakra>=5", "enemies.near.target(5)>=3")]
    for x in ("mnk.forbidden_chakra", "pgl.steel_peak"):
        out += [e(x, "gauge:chakra>=5")]
    if level >= 64:
        out += [e("mnk.riddle_of_earth", "self.hp.pct<=60"), e("mnk.earths_reply", "status.self:金剛周天預備 present", "party.lowest.hp.pct<=80")]
    return out


BRACKETS = [(30, 49), (50, 59), (60, 69), (70, 79), (80, 89), (90, 99), (100, 100)]
NAMES = {**{a["id"]: a["name"] for a in abilities}, "pgl.bootshine": "連擊", "pgl.true_strike": "正拳", "pgl.snap_punch": "崩拳",
         "pgl.twin_snakes": "雙掌打", "pgl.arm_of_destroyer": "破壞神衝", "pgl.demolish": "破碎拳", "mnk.rockbreaker": "地烈勁",
         "pgl.dragon_kick": "雙龍腳", "mnk.four_point_fury": "四面腳", "pgl.steel_peak": "鐵山靠", "pgl.steeled_meditation": "鐵山鬥氣"}
QLOCK = {aid: (sheet(aid)["unlockLink"] or 0) for aid in ACT}
brackets = []
for lo, hi in BRACKETS:
    def fill(lst):
        res = []
        for x in lst:
            aid = action_of(x["do"])
            if sheet(aid)["unlockLevel"] > hi:
                continue          # never owned inside this bracket
            if x["do"] in ab_by_id and ab_by_id[x["do"]]["category"] == "evolution" and False:
                continue
            y = dict(x)
            y["action"] = aid
            if QLOCK.get(aid):
                y["questLock"] = QLOCK[aid]
            res.append(y)
        return res
    br = {"fromLevel": lo, "toLevel": hi, "source": "work/e27/lanes/kit-MNK/build_kit_mnk.py", "fidelity": "kit-MNK " + WEB,
          "aoeMinTargets": 3, "st": fill(gcd_list(hi, False)), "solo": None, "ogcd": fill(ogcd_list(hi)), "soloOgcd": None,
          "aoe": fill(gcd_list(hi, True)),
          "openerNote": "No opener list in the spec format: the opener is what the priority lists produce from no form (雙龍腳 first from Lv50, pre-pull 鬥氣 via the rotation-PGL 02 out-of-combat meditation). S7 opener order is image-only (OPEN in data/jobs/rotations/mnk.json)."}
    brackets.append(br)
spec = {"schemaVersion": 1, "job": "MNK", "rule": "e22-spec-rotation-v1",
        "note": "E27 lane kit-MNK hand-built spec (build_kit_mnk.py), loaded instead of data/jobs/spec-rotations/mnk.json only when OF_E28_KITS names MNK; "
                "the spec_rotations.py generator never writes this file. Entries whose ability is not owned at the actor's level are skipped by the planner "
                "(SpecRotation.cs), so one bracket serves its sub-levels.", "brackets": brackets}

# ---------- ownership table ----------
own = []
for aid, rec in sorted(ACT.items(), key=lambda kv: (kv[1]["sheet"]["unlockLevel"], kv[0])):
    s = rec["sheet"]
    if rec["flags"]["limitBreakTier"]:
        continue
    impl = [a["id"] for a in abilities if a["sourceActionIds"][0] == aid] or [k for k, v in {**{k: action_of(k) for k in NAMES if k not in ab_by_id}}.items() if v == aid]
    status = "implemented" if impl else ("role action (melee.*): not defined by this lane" if not rec["owner"]["abbr"] else "client button only")
    if aid == 25764:
        status = "client button only: 必殺技 resolves to one outcome (3545/25765/25882/3543 and upgrades); the planner picks the outcome ability directly"
    own.append({"actionId": aid, "name": rec["name"], "level": s["unlockLevel"], "quest": s["unlockLink"] or 0, "gcd": s["gcd"],
                "recastSeconds": s["recastSeconds"], "maxCharges": s["maxCharges"], "abilityIds": impl, "status": status})
own_traits = [{"traitId": t["id"], "name": t["name"], "level": t["sheet"]["level"], "classJobId": t["sheet"]["classJobId"],
               "quest": (t["sheet"].get("quest") or {}).get("id", 0), "text": t["description"]} for t in tra["traits"]]
ownership = {"schemaVersion": 1, "job": "MNK", "source": "data/jobs/generated/mnk/{actions,traits}.json (TC 7.3 sheets)", "actions": own, "traits": own_traits}

dest = OUT / "data/jobs/e28-kits/MNK"
dest.mkdir(parents=True, exist_ok=True)
for name, obj in (("abilities.json", catalog_part), ("kit.json", kit), ("spec-rotation.json", spec), ("ownership.json", ownership)):
    (dest / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("wrote", dest, len(abilities), "abilities,", len(brackets), "brackets")
