"""kit-PCT builder (lane work/e27/lanes/kit-PCT). Reads ONLY local sheet exports (data/jobs/generated/pct/*.json, built from the TC
Action/Trait/Status sheets) and writes the 繪靈法師 kit into <stage>/ with the repo-relative layout.
Usage: build_pct_kit.py <repo-root> <stage-dir>
Every id, potency, cast, recast, charge, unlock level and status id comes from those exports (asserted below); MP costs are the raw
Action.PrimaryCostValue x 100 (INFERRED rule, see STATUS.md); rotation ORDER is web-informed (labelled)."""
import json, sys
from pathlib import Path

root = Path(sys.argv[1]); stage = Path(sys.argv[2])
gen = json.loads((root / "data/jobs/generated/pct/actions.json").read_text("utf-8"))
tr = json.loads((root / "data/jobs/generated/pct/traits.json").read_text("utf-8"))
st = json.loads((root / "data/jobs/generated/pct/statuses.json").read_text("utf-8"))
A = {a["id"]: a for a in gen["actions"]}
S = {s["id"]: s for s in st["statuses"]}
assert gen["job"]["abbr"] == "PCT" and gen["job"]["id"] == 42 and gen["job"]["startingLevel"] == 80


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


def txt_seconds(i, level, prefix):
    """A duration stated only in the tooltip text of the bracket at <level> (e.g. 「追加效果：5階繪靈幻景 持續時間：30秒」)."""
    import re
    text = next(b["text"] for b in brackets(i) if b["fromLevel"] <= level <= b["toLevel"]).replace("\n", " ")
    m = re.search(re.escape(prefix) + r"(\d+)秒", text)
    assert m, (i, level, prefix)
    return int(m.group(1))


def unlock(i): return max(1, sheet(i)["unlockLevel"])
def quest(i): return sheet(i)["unlockLink"] or 0


def mp(i):
    """Raw Action.PrimaryCostType 96/92 with value 3/4 -> 300/400 MP (INFERRED: same x100 rule as cost type 3; STATUS.md)."""
    c = sheet(i)["primaryCost"]
    assert c and c["type"] in (96, 92) and c["value"] in (3, 4), (i, c)
    return c["value"] * 100


def status(sid, key, name=None, **kw):
    """A status definition with the verbatim TC Status name (asserted)."""
    if name is not None: assert S[sid]["name"] == name, (sid, S[sid]["name"], name)
    d = {"id": key, "name": S[sid]["name"], "sourceStatusId": sid}
    d.update(kw)
    return d


HUE1, HUE2 = S[3675]["name"], S[3676]["name"]          # 乙太色調 / 乙太色調II
SUB, SUBREADY, MONO = S[3674]["name"], S[3690]["name"], S[3691]["name"]   # 減色混合 / 減色混合預備 / 色調反轉
HAMMER, HYPER, STARRY = S[3680]["name"], S[3688]["name"], S[3685]["name"]  # 重錘連擊 / 繪靈幻景 / 星空構想
BRIGHT, PRISM_READY = S[3679]["name"], S[3681]["name"]  # 彩虹點滴效果提高 / 天星棱光預備
COAT = S[3686]["name"]
assert (HUE1, HUE2, SUB, SUBREADY, MONO, HAMMER, HYPER, STARRY, BRIGHT, PRISM_READY, COAT) == (
    "乙太色調", "乙太色調II", "減色混合", "減色混合預備", "色調反轉", "重錘連擊", "繪靈幻景", "星空構想", "彩虹點滴效果提高", "天星棱光預備", "坦培拉塗層")
# No timer in the local text for 減色混合 / 色調反轉 (their action text names no 持續時間): modelled as lasting until spent (INFERRED, 3600 s).
UNTIL_SPENT = 3600

SP = {"element": "unaspected", "weaponskill": False}   # never fire/ice/thunder: those strings run the BLM element engine (STATUS.md gap 1)
ab = []


def add(i, slug, tags, gp, family=None, cat="active", extra=None):
    s = sheet(i)
    g = dict(SP); g.update(gp)
    g.setdefault("castSeconds", s["castSeconds"])
    if s["gcd"] and abs(s["recastSeconds"] - 2.5) > 1e-6: g["gcdSeconds"] = s["recastSeconds"]   # 3.3 / 4.0 / 6.0 GCDs (sheet recast, CooldownGroup 58)
    if not s["gcd"]: g["ogcd"] = True
    a = {"id": "pct." + slug, "name": A[i]["name"], "sourceActionIds": [i], "sourceUnlockLevel": s["unlockLevel"],
         "iconId": s["icon"]["id"], "minPermanentLevel": unlock(i), "category": cat, "jobIds": ["PCT"],
         "familyId": family or "pct." + slug, "tags": tags, "gameplay": g}
    if extra: a.update(extra)
    ab.append(a)


def pot(i): return first_val(i, "potency")


ST = ["magic", "pct-palette"]
AOE5 = dict(radiusMeters=5)   # 對目標及其周圍的敵人 (Action.EffectRange 5)
# ---------------------------------------------------------------- 調色魔法 (palette spells): hue chain on statuses 乙太色調 / 乙太色調II
FORB_BASE = [{"status": HUE1, "fromLevel": 5}, {"status": HUE2, "fromLevel": 15}, {"status": SUB, "fromLevel": 60}]  # the button becomes Aero/Water/Blizzard
HUE_I = status(3675, "aetherhue", HUE1, target="self", seconds=val_at(34650, "duration.乙太色調", 1))
HUE_II = status(3676, "aetherhue_ii", HUE2, target="self", seconds=val_at(34651, "duration.乙太色調II", 5))
for i, slug, aoe in ((34650, "fire_in_red", False), (34656, "fire_ii_in_red", True)):
    add(i, slug, (["area"] if aoe else []) + ST, dict(AOE5 if aoe else {}, rangeMeters=25, potency=pot(i), manaCost=mp(i), pctHyperphantasia=True,
        pctForbidsStatus=FORB_BASE if not aoe else [{"status": HUE1, "fromLevel": 35}, {"status": HUE2, "fromLevel": 45}, {"status": SUB, "fromLevel": 60}],
        pctClearsStatuses=[HUE2], applyStatus=HUE_I))
for i, slug, aoe in ((34651, "aero_in_green", False), (34657, "aero_ii_in_green", True)):
    add(i, slug, (["area"] if aoe else []) + ST, dict(AOE5 if aoe else {}, rangeMeters=25, potency=pot(i), manaCost=mp(i), pctHyperphantasia=True,
        requiresStatus=HUE1, consumesStatus=HUE1, pctForbidsStatus=[{"status": SUB, "fromLevel": 60}], applyStatus=HUE_II))
for i, slug, aoe in ((34652, "water_in_blue", False), (34658, "water_ii_in_blue", True)):
    add(i, slug, (["area"] if aoe else []) + ST, dict(AOE5 if aoe else {}, rangeMeters=25, potency=pot(i), manaCost=mp(i), pctHyperphantasia=True,
        requiresStatus=HUE2, consumesStatus=HUE2, pctForbidsStatus=[{"status": SUB, "fromLevel": 60}],
        gaugeGain={"palette": 25, "paint": 1}))
# subtractive spells: one 減色混合 stack each (Status 3674 MaxStacks 3, Action 34683 為自身附加3階減色混合狀態)
for i, slug, aoe in ((34653, "blizzard_in_cyan", False), (34659, "blizzard_ii_in_cyan", True)):
    add(i, slug, (["area"] if aoe else []) + ST + ["subtractive"], dict(AOE5 if aoe else {}, rangeMeters=25, potency=pot(i), manaCost=mp(i), pctHyperphantasia=True,
        requiresStatus=SUB, pctSpendsStack=SUB, pctForbidsStatus=[{"status": HUE1, "fromLevel": 60}, {"status": HUE2, "fromLevel": 60}],
        applyStatus=HUE_I))
for i, slug, aoe in ((34654, "stone_in_yellow", False), (34660, "stone_ii_in_yellow", True)):
    add(i, slug, (["area"] if aoe else []) + ST + ["subtractive"], dict(AOE5 if aoe else {}, rangeMeters=25, potency=pot(i), manaCost=mp(i), pctHyperphantasia=True,
        requiresStatus=HUE1, consumesStatus=HUE1, pctRequiresStatuses=[SUB], pctSpendsStack=SUB, applyStatus=HUE_II))
for i, slug, aoe in ((34655, "thunder_in_magenta", False), (34661, "thunder_ii_in_magenta", True)):
    add(i, slug, (["area"] if aoe else []) + ST + ["subtractive"], dict(AOE5 if aoe else {}, rangeMeters=25, potency=pot(i), manaCost=mp(i), pctHyperphantasia=True,
        requiresStatus=HUE2, consumesStatus=HUE2, pctRequiresStatuses=[SUB], pctSpendsStack=SUB, gaugeGain={"paint": 1}))
# paint spenders (白色顏料 gauge; 色調反轉 turns one into black): Action.SecondaryCostType 46/32 with value 3691 (absent / present)
add(34662, "holy_in_white", ["area", "magic", "paint"], dict(radiusMeters=5, rangeMeters=25, potency=pot(34662), secondaryTargetMultiplier=0.35, manaCost=mp(34662),
    pctHyperphantasia=True, requiresGauge={"paint": 1}, gaugeCost={"paint": 1}, pctForbidsStatus=[{"status": MONO, "fromLevel": 90}]))
add(34663, "comet_in_black", ["area", "magic", "paint"], dict(radiusMeters=5, rangeMeters=25, potency=pot(34663), secondaryTargetMultiplier=0.35, manaCost=mp(34663),
    pctHyperphantasia=True, requiresGauge={"paint": 1}, gaugeCost={"paint": 1}, requiresStatus=MONO, consumesStatus=MONO))
add(34688, "rainbow_drip", ["area", "magic", "line"], dict(radiusMeters=5, rangeMeters=25, potency=pot(34688), secondaryTargetMultiplier=0.15,
    gaugeGain={"paint": 1}, pctInstantWithStatus=BRIGHT, consumesStatus=BRIGHT))
add(34681, "star_prism", ["area", "magic", "burst"], dict(radiusMeters=5, rangeMeters=25, potency=pot(34681), secondaryTargetMultiplier=0.3,
    pctHyperphantasia=True, requiresStatus=PRISM_READY, consumesStatus=PRISM_READY,
    pctPartyHeal={"potency": first_val(34681, "healPotency"), "radiusMeters": 30}))
# ---------------------------------------------------------------- motifs (彩繪, GCD 3.0 s cast / 4.0 s recast, instant out of combat) and canvases
# Canvas gauges (ordinal model of Action.PrimaryCostType 94 bit values 1/2/4/8 creature, 16 weapon, 32 landscape on the muses):
#   creatureCanvas 1 pom 2 wing 3 claw 4 maw; creatureNext 0..3 = which creature the 動物彩繪 button paints next; weaponCanvas/landscapeCanvas 0/1.
MOTIF = dict(pctCastUtility=True, areaCenteredOnCaster=True, pctInstantOutOfCombat=True)
for n, (i, slug) in enumerate(((34664, "pom_motif"), (34665, "wing_motif"), (34666, "claw_motif"), (34667, "maw_motif"))):
    add(i, slug, ["motif", "creature"], dict(MOTIF, pctRequiresGauge={"creatureCanvas": 0, "creatureNext": n}, pctSetsGauge={"creatureCanvas": {"1": n + 1}}))
add(34668, "hammer_motif", ["motif", "weapon"], dict(MOTIF, pctRequiresGauge={"weaponCanvas": 0}, pctForbidsStatus=[{"status": HAMMER, "fromLevel": 1}],
    pctSetsGauge={"weaponCanvas": {"1": 1}}))
add(34669, "starry_sky_motif", ["motif", "landscape"], dict(MOTIF, pctRequiresGauge={"landscapeCanvas": 0}, pctForbidsStatus=[{"status": STARRY, "fromLevel": 1}],
    pctSetsGauge={"landscapeCanvas": {"1": 1}}))
# ---------------------------------------------------------------- muses (oGCD)
LIVING = dict(rangeMeters=25, radiusMeters=5, secondaryTargetMultiplier=0.3, cooldownSeconds=sheet(34670)["recastSeconds"], cooldownGroup="pct.living_muse",
              maxCharges=2, chargesByPermanentLevel={"96": 3})
add(34670, "pom_muse", ["muse", "magic", "area"], dict(LIVING, potency=pot(34670), pctRequiresGauge={"creatureCanvas": 1},
    pctSetsGauge={"creatureCanvas": {"1": 0}, "creatureNext": {"1": 1}}))
add(34671, "winged_muse", ["muse", "magic", "area"], dict(LIVING, potency=pot(34671), pctRequiresGauge={"creatureCanvas": 2},
    pctSetsGauge={"creatureCanvas": {"1": 0}, "creatureNext": {"1": 0, "96": 2}, "portrait": {"1": 1}}))
add(34672, "clawed_muse", ["muse", "magic", "area"], dict(LIVING, potency=pot(34672), maxCharges=3, chargesByPermanentLevel={}, pctRequiresGauge={"creatureCanvas": 3},
    pctSetsGauge={"creatureCanvas": {"1": 0}, "creatureNext": {"1": 3}}))
add(34673, "fanged_muse", ["muse", "magic", "area"], dict(LIVING, potency=pot(34673), maxCharges=3, chargesByPermanentLevel={}, pctRequiresGauge={"creatureCanvas": 4},
    pctSetsGauge={"creatureCanvas": {"1": 0}, "creatureNext": {"1": 0}, "portrait": {"1": 2}}))
for a in ab:
    if a["gameplay"].get("chargesByPermanentLevel") == {}: del a["gameplay"]["chargesByPermanentLevel"]
add(34676, "mog_of_the_ages", ["muse", "magic", "area", "line"], dict(rangeMeters=25, radiusMeters=5, secondaryTargetMultiplier=0.3, potency=pot(34676),
    cooldownSeconds=sheet(34676)["recastSeconds"], cooldownGroup="pct.portrait", pctRequiresGauge={"portrait": 1}, pctSetsGauge={"portrait": {"1": 0}}))
add(34677, "retribution_of_the_madeen", ["muse", "magic", "area", "line"], dict(rangeMeters=25, radiusMeters=5, secondaryTargetMultiplier=0.3, potency=pot(34677),
    cooldownSeconds=sheet(34677)["recastSeconds"], cooldownGroup="pct.portrait", pctRequiresGauge={"portrait": 2}, pctSetsGauge={"portrait": {"1": 0}}))
add(34674, "striking_muse", ["muse", "buff"], dict(cooldownSeconds=sheet(34674)["recastSeconds"], cooldownGroup="pct.striking_muse", maxCharges=1,
    chargesByPermanentLevel={"86": 2}, requiresCombat=True, pctRequiresGauge={"weaponCanvas": 1}, pctSetsGauge={"weaponCanvas": {"1": 0}},
    applyStatus=status(3680, "hammer_time", HAMMER, target="self", seconds=val_at(34674, "duration.重錘連擊", 50), stacks=S[3680]["sheet"]["maxStacks"])))
# 星空構想: party +5% (Action 34675 text), self 減色混合預備 30 s (Lv70), 5 階繪靈幻景 30 s (Lv82, Trait 546), 天星棱光預備 20 s (Lv100, Trait 544);
# 繪靈幻景 spent to 0 grants 彩虹點滴效果提高 30 s from Lv92 (Trait 543). The 藝術空間 is a ground zone in TC: modelled as the caster's own 星空構想 status.
add(34675, "starry_muse", ["muse", "buff", "party"], dict(cooldownSeconds=sheet(34675)["recastSeconds"], cooldownGroup="pct.starry_muse", requiresCombat=True,
    pctRequiresGauge={"landscapeCanvas": 1}, pctSetsGauge={"landscapeCanvas": {"1": 0}},
    applyStatus=status(3685, "starry_muse", STARRY, target="party", radiusMeters=30, seconds=val_at(34675, "duration.unattached", 70), damageDealtMultiplier=1.05),
    pctLevelStatuses=[
        status(3690, "subtractive_spectrum", SUBREADY, fromLevel=70, seconds=txt_seconds(34675, 70, "追加效果：減色混合預備 持續時間：")),
        status(3688, "hyperphantasia", HYPER, fromLevel=82, seconds=txt_seconds(34675, 82, "追加效果：5階繪靈幻景 持續時間："), stacks=S[3688]["sheet"]["maxStacks"],
               castAndRecastMultiplier=0.75, effectRequiresStatus=STARRY,
               onDepletedStatus=status(3679, "rainbow_bright", BRIGHT, fromLevel=92, seconds=val_at(34675, "duration.彩虹點滴效果提高", 92))),
        status(3681, "starstruck", PRISM_READY, fromLevel=100, seconds=val_at(34675, "duration.天星棱光預備", 100))]))
# ---------------------------------------------------------------- hammer combo (GCD, instant): 3 stacks of 重錘連擊; from Lv86 (Trait 540) Stamp -> Brush -> Polishing
HAM = dict(rangeMeters=25, radiusMeters=5, secondaryTargetMultiplier=0.3, requiresStatus=HAMMER, pctSpendsStack=HAMMER)
add(34678, "hammer_stamp", ["magic", "area", "hammer"], dict(HAM, potency=pot(34678), pctRequiresStacks={"status": HAMMER, "stacks": 3, "fromLevel": 86}))
add(34679, "hammer_brush", ["magic", "area", "hammer"], dict(HAM, potency=pot(34679), pctRequiresStacks={"status": HAMMER, "stacks": 2, "fromLevel": 86}))
add(34680, "polishing_hammer", ["magic", "area", "hammer"], dict(HAM, potency=pot(34680), pctRequiresStacks={"status": HAMMER, "stacks": 1, "fromLevel": 86}))
# ---------------------------------------------------------------- palette / utility oGCDs
add(34683, "subtractive_palette", ["gauge", "palette"], dict(cooldownSeconds=sheet(34683)["recastSeconds"], cooldownGroup="pct.subtractive_palette",
    pctPaletteCost={"gauge": "palette", "amount": sheet(34683)["primaryCost"]["value"], "freeWithStatus": SUBREADY},
    pctForbidsStatus=[{"status": SUB, "fromLevel": 1}],
    applyStatus=status(3674, "subtractive_palette", SUB, target="self", seconds=UNTIL_SPENT, stacks=S[3674]["sheet"]["maxStacks"]),
    pctLevelStatuses=[status(3691, "monochrome_tones", MONO, fromLevel=90, seconds=UNTIL_SPENT, requiresGauge={"paint": 1})]))
add(34684, "smudge", ["movement"], dict(cooldownSeconds=sheet(34684)["recastSeconds"], cooldownGroup="pct.smudge", pctDashMeters=15,
    pctLevelStatuses=[status(3684, "smudge", S[3684]["name"], fromLevel=84, seconds=val_at(34684, "duration.提高自身的移動速度", 84))]))
add(34685, "tempera_coat", ["mitigation", "barrier"], dict(cooldownSeconds=sheet(34685)["recastSeconds"], cooldownGroup="pct.tempera_coat", mitigationTier=1,
    applyStatus=status(3686, "tempera_coat", COAT, target="self", seconds=val_at(34685, "duration.坦培拉塗層", 10), shieldFraction=0.2)))
add(34686, "tempera_grassa", ["mitigation", "barrier", "party"], dict(cooldownSeconds=sheet(34686)["recastSeconds"], cooldownGroup="pct.tempera_grassa",
    mitigationTier=1, requiresStatus=COAT, consumesStatus=COAT,
    applyStatus=status(3687, "tempera_grassa", S[3687]["name"], target="party", radiusMeters=30, seconds=val_at(34686, "duration.油性坦培拉塗層", 88), shieldFraction=0.1)))
# role actions of the magic ranged role (own copies: the shared caster.* abilities list THM/BLM only); values as data/jobs/blackmage-v31.json
ROLE_DEF = [(7560, "addle", ["tactical", "mitigation"], dict(roleEffect="addle", manualIntervention=True, cooldownSeconds=90, durationSeconds=10, durationByPermanentLevel={"98": 15})),
            (25880, "sleep", ["tactical", "control"], dict(roleEffect="sleep", manualIntervention=True, rangeMeters=30, castSeconds=2.5, manaCost=800, durationSeconds=30)),
            (7562, "lucid_dreaming", ["mana", "recovery"], dict(roleEffect="lucid", manualIntervention=True, cooldownSeconds=60, durationSeconds=21)),
            (7561, "swiftcast", ["mobile", "instant-cast"], dict(roleEffect="swiftcast", manualIntervention=True, cooldownSeconds=60, durationSeconds=10, cooldownByPermanentLevel={"94": 40})),
            (7559, "surecast", ["survival", "knockback"], dict(roleEffect="surecast", manualIntervention=True, cooldownSeconds=120, durationSeconds=6))]
for i, slug, tags, g in ROLE_DEF:
    s = sheet(i)
    gp = dict(g); gp.setdefault("castSeconds", s["castSeconds"])
    if not s["gcd"]: gp["ogcd"] = True
    ab.append({"id": "pct." + slug, "name": A[i]["name"], "sourceActionIds": [i], "sourceUnlockLevel": s["unlockLevel"], "iconId": s["icon"]["id"],
               "minPermanentLevel": unlock(i), "category": "tactical", "jobIds": ["PCT"], "familyId": "caster." + slug, "tags": tags, "gameplay": gp})
ROLE = ["pct." + r[1] for r in ROLE_DEF]
POOL = [a["id"] for a in ab if a["category"] == "active"]

# ---------------------------------------------------------------- sheet cross-checks of every copied number
for a in ab:
    i = a["sourceActionIds"][0]; g = a["gameplay"]; s = sheet(i)
    assert a["name"] == A[i]["name"]
    assert abs(g.get("castSeconds", 0) - s["castSeconds"]) < 1e-6, (a["id"], g.get("castSeconds"), s["castSeconds"])
    if "cooldownSeconds" in g and "cooldownByPermanentLevel" not in g: assert abs(g["cooldownSeconds"] - s["recastSeconds"]) < 1e-6, (a["id"], g["cooldownSeconds"], s["recastSeconds"])
    if s["gcd"]: assert abs(g.get("gcdSeconds", 2.5) - s["recastSeconds"]) < 1e-6, a["id"]
    assert g.get("ogcd", False) == (not s["gcd"]), a["id"]
    if "maxCharges" in g:
        assert g["maxCharges"] == (val_at(i, "charges", a["minPermanentLevel"]) or max(1, s["maxCharges"])), (a["id"], g["maxCharges"])
        for lv, n in g.get("chargesByPermanentLevel", {}).items(): assert val_at(i, "charges", int(lv)) == n, (a["id"], lv, n)
    if "potency" in g: assert g["potency"] == val_at(i, "potency", a["minPermanentLevel"]), (a["id"], g["potency"])
# 94 canvas bit values on the muses (MEASURED raw cost values) agree with the ordinal model
for i, bit in ((34670, 1), (34671, 2), (34672, 4), (34673, 8), (34674, 16), (34675, 32)): assert sheet(i)["primaryCost"]["type"] == 94 and sheet(i)["primaryCost"]["value"] == bit, i
assert sheet(34676)["primaryCost"] == {**sheet(34676)["primaryCost"], "type": 95, "value": 0} and sheet(34677)["primaryCost"]["value"] == 1   # portrait index

binds = []
for a in ab:
    i = a["sourceActionIds"][0]
    if "potency" in a["gameplay"] and first_val(i, "potency") is not None: binds.append({"abilityId": a["id"], "actionId": i, "keys": {"potency": "potency"}})

traits = [
    {"traitId": 670, "name": "技能效果提高", "level": 20, "effects": [{"tag": "*", "key": "damageMultiplier", "value": 1.1}, {"tag": "*", "key": "healMultiplier", "value": 1.1}],
     "note": "TC Trait 670 (Lv20): skill damage and healing 1.1x (auto-attacks excluded in TC; the engine applies it to every ability: auto-attack separation OPEN)."},
    {"traitId": 671, "name": "技能效果提高II", "level": 40, "effects": [{"tag": "*", "key": "damageMultiplier", "value": 1.3}, {"tag": "*", "key": "healMultiplier", "value": 1.3}],
     "note": "TC Trait 671 (Lv40): 1.3x (TraitMultiplier takes the highest level reached, it does not stack with 670)."},
]
for t in traits: assert next(x for x in tr["traits"] if x["id"] == t["traitId"])["name"] == t["name"]
resources = [
    {"id": "palette", "name": "調色值", "maximum": 100, "unlockLevel": 60, "kind": "gauge",
     "source": "TC Trait 537 調色值 (Lv60): 可獲得調色值量值 on 水花之藍/中水花之藍; Action 34652 [60-100] 獲得25點調色值; 34683 減色混合 cost type 91 value 50 (調色值50點). Maximum 100 is NOT in the local text (OPEN; web-informed: The Balance basic guide)."},
    {"id": "paint", "name": "白色顏料", "maximum": 5, "unlockLevel": 80, "kind": "gauge",
     "source": "TC Trait 538 (Lv80) 對自身附加白色顏料狀態 on 水花之藍/雷電之品紅/中水花之藍/中雷電之品紅; Action 34652 [80-100] 最大階數：5階; 34688 彩虹點滴 白色顏料. One paint per 神聖之白/隕星之黑 is INFERRED (cost 92 value is MP)."},
    {"id": "creatureCanvas", "name": "動物畫布", "maximum": 4, "maximumByLevel": {"30": 2, "96": 4}, "unlockLevel": 30, "kind": "canvas",
     "source": "Action 34689 動物彩繪 text (絨球彩繪、翅膀彩繪 [30-95]; +獸爪彩繪、尖牙彩繪 [96-100]); muse cost type 94 bit 1/2/4/8 (MEASURED raw values); ordinal 1..4 is the model."},
    {"id": "creatureNext", "name": "動物彩繪", "maximum": 3, "maximumByLevel": {"30": 1, "96": 3}, "unlockLevel": 30, "kind": "canvas-cycle",
     "source": "Action 34689 text 發動後會按照以下順序變為絨球彩繪、翅膀彩繪(、獸爪彩繪、尖牙彩繪): which creature the button paints next (model of ActionIndirection; INFERRED)."},
    {"id": "portrait", "name": "標識", "maximum": 2, "maximumByLevel": {"30": 1, "96": 2}, "unlockLevel": 30, "kind": "portrait",
     "source": "Action 34671 集齊絨球和翅膀標識後，獲得莫古利標識; 34673 [96] 獲得馬蒂恩標識; 34676/34677 cost type 95 value 0/1; 1 = 莫古利標識 (Status 4103 name), 2 = 馬蒂恩標識 (4104)."},
    {"id": "weaponCanvas", "name": "武器畫布", "maximum": 1, "unlockLevel": 50, "kind": "canvas", "source": "Action 34668 重錘彩繪 武器畫布上沒有彩繪; 34674 cost type 94 value 16."},
    {"id": "landscapeCanvas", "name": "風景畫布", "maximum": 1, "unlockLevel": 70, "kind": "canvas", "source": "Action 34669 星空彩繪 風景畫布上沒有彩繪; 34675 cost type 94 value 32."},
]
kit = {"schemaVersion": 1, "job": "PCT", "projectAbilities": [], "levelBindings": binds, "resources": resources, "traits": traits,
       "autoRotation": {"model": "outline-v1",
                        "quality": "kit-PCT lane: the live rotation is data/jobs/spec-rotations/pct.json (E22 spec rotation, SpecRotations rule); outline-v1 is only the fallback loop.",
                        "design": "work/e27/lanes/kit-PCT/STATUS.md",
                        "thresholds": {"dotRefreshSeconds": {"value": 3, "source": "implementation_choice (as the MCH outline block)"},
                                       "dotTtkMinSeconds": {"value": 10, "source": "implementation_choice"},
                                       "maxDotTargets": {"value": 2, "source": "implementation_choice"},
                                       "burstTtkMinSeconds": {"value": 15, "source": "implementation_choice"},
                                       "selfHealBelowFraction": {"value": 0.5, "source": "implementation_choice"}},
                        "areaBreakpoints": [{"fromLevel": 1, "targets": 3, "source": "sheet potency arithmetic: 中火焰之紅 3 x 180 = 540 > 火焰之紅 490 at Lv94-100 (and 3 x 120 > 250 at Lv25)"}]}}

# ---------------------------------------------------------------- curated: a disposition for every generated action
PLACEHOLDER = {34689: "pct.pom_motif|wing|claw|maw", 35347: "pct.pom_muse|winged|clawed|fanged", 34690: "pct.hammer_motif",
               35348: "pct.striking_muse", 34691: "pct.starry_sky_motif", 35349: "pct.starry_muse"}
implemented = {a["sourceActionIds"][0]: a for a in ab}
disp = []
for x in gen["actions"]:
    i = x["id"]
    if x["flags"]["limitBreakTier"]:
        disp.append({"actionId": i, "name": x["name"], "disposition": "not-applicable",
                     "reason": "Limit break tier %d; belongs to the shared party limit-break system." % x["flags"]["limitBreakTier"],
                     "evidence": "TC Action.ClassJobLevel 0; generated %s" % ",".join(x["membership"])})
    elif i in PLACEHOLDER:
        disp.append({"actionId": i, "name": x["name"], "disposition": "not-applicable",
                     "reason": "Hotbar container: the slot shows one of the specific rows (%s), which are the catalog abilities; it has no effect of its own." % PLACEHOLDER[i],
                     "evidence": "TC Action %d text: %s" % (i, brackets(i)[0]["text"].split("\n")[1] if "\n" in brackets(i)[0]["text"] else brackets(i)[0]["text"])})
    elif i in implemented:
        a = implemented[i]; kind = "tactical" if a["category"] == "tactical" else "keep"
        disp.append({"actionId": i, "name": x["name"], "disposition": kind,
                     "reason": "Implemented as %s from the TC row (%s)." % (a["id"], "role action" if kind == "tactical" else "kit-PCT lane"),
                     "evidence": "TC Action.ClassJobLevel %d; generated %s" % (sheet(i)["unlockLevel"], ",".join(x["membership"]))})
    else:
        raise SystemExit("unmapped action %s %s" % (i, x["name"]))
COND = {x["id"] for x in gen["actions"] if x["flags"]["conditionalOnly"]}
pool = [{"actionId": a["sourceActionIds"][0], "reason": "%s %d is implemented by %s." % (a["name"], a["sourceActionIds"][0], a["id"]),
         "minPermanentLevel": a["minPermanentLevel"], "recommendedBuilds": []} for a in ab if a["category"] == "active" and a["sourceActionIds"][0] not in COND]
kit["projectAbilities"] = [{"abilityId": a["id"], "pool": False, "reason": "TC Action %d is conditional-only (the hotbar shows it while its condition holds); owned by the original kit, never offered." % a["sourceActionIds"][0]}
                           for a in ab if a["sourceActionIds"][0] in COND]
curated = {"schemaVersion": 1, "job": "PCT", "generatedFrom": {"file": "data/jobs/generated/pct/actions.json"}, "curationStatus": "reviewed",
           "notes": "kit-PCT lane: every generated PCT action has a disposition. The draft pool is cancelled (owner 2026-12-08); the entries only satisfy the loader.",
           "dispositions": disp, "draftPool": {"entries": pool}, "adaptedValues": [], "externalValues": [],
           "strategyBrackets": [{"fromLevel": 1, "toLevel": 79, "status": "recorded", "strategyRef": "data/jobs/spec-rotations/pct.json (level sync only: ClassJob 42 starts at Lv80)"},
                                {"fromLevel": 80, "toLevel": 100, "status": "recorded", "strategyRef": "data/jobs/spec-rotations/pct.json"}]}
strategy = {"schemaVersion": 1, "job": "PCT", "note": "Generic selector order; the live loop is data/jobs/spec-rotations/pct.json (kit-PCT lane).",
            "brackets": [{"fromLevel": 80, "toLevel": 100, "status": "pending-reference", "source": "kit-PCT lane",
                          "steps": [{"selector": s} for s in ["heal-forecast", "cleanse", "acquire-target", "haste-on-boss", "mitigation-on-telegraph",
                                                              "barrier-when-low", "combo-heal", "area-sweep", "priority"]]}]}
job = {"id": "PCT", "name": gen["job"]["name"], "partyRole": "damage", "sourceClassJobId": 42, "progressionTrackId": "PCT",
       "promotionLevel": gen["job"]["startingLevel"], "requiredUnlocks": ["jobquest.%d" % gen["job"]["unlockQuestId"]],
       "requiredRoleAbilityIds": ROLE, "allowedSkillIds": POOL + ROLE}
build = {"id": "pct.foundation", "name": "繪靈法師・調色", "jobIds": ["PCT"], "startingAbilityIds": ["pct.fire_in_red"],
         "preferredTags": ["magic", "pct-palette"], "preferredFamilyIds": ["pct.fire_in_red"],
         "abilityPriority": ["pct.water_in_blue", "pct.aero_in_green", "pct.fire_in_red"], "approachDistance": 20, "burstPolicy": "contextual"}
catalog = {"schemaVersion": 1, "sourceClientVersion": gen["sourceClientVersion"],
           "scope": "TC ClassJob 42 (PCT). Everything from the TC Action/Trait/Status sheets via data/jobs/generated/pct. Job start level 80 (ClassJob StartingLevel); the engine track starts at Lv1 (see STATUS.md).",
           "jobs": [job], "abilities": ab, "builds": [build]}


# ---------------------------------------------------------------- spec rotation (level brackets)
def get(aid): return next(x for x in ab if x["id"] == aid)
def owned(aid, lvl): return get(aid)["minPermanentLevel"] <= lvl


def E(do, when=(), basis="web-informed"):
    i = get(do)["sourceActionIds"][0]
    return {"do": do, "when": list(when), "basis": basis, "action": i, "questLock": quest(i)}


CREATURE = ["pct.pom_motif", "pct.wing_motif", "pct.claw_motif", "pct.maw_motif"]
CREATURE_MUSE = {"pct.pom_motif": "pct.pom_muse", "pct.wing_motif": "pct.winged_muse", "pct.claw_motif": "pct.clawed_muse", "pct.maw_motif": "pct.fanged_muse"}


def motifs(l):
    """Motifs: before the pull (instant out of combat) and in combat when the muse is (nearly) back, never inside 星空構想."""
    out = []
    pre, mid = ["not_in_combat"], ["in_combat"] + (["status.self:星空構想 absent"] if owned("pct.starry_muse", l) else [])
    if owned("pct.starry_sky_motif", l):
        out.append(E("pct.starry_sky_motif", pre + ["gauge:landscapeCanvas==0"]))
        out.append(E("pct.starry_sky_motif", mid + ["gauge:landscapeCanvas==0", "cooldown.remaining:pct.starry_muse<=12"]))
    if owned("pct.hammer_motif", l):
        out.append(E("pct.hammer_motif", pre + ["gauge:weaponCanvas==0"]))
        out.append(E("pct.hammer_motif", mid + ["gauge:weaponCanvas==0", "status.self:重錘連擊 absent", "charges:pct.striking_muse>=1"]))
    for m in CREATURE:
        if not owned(m, l): continue
        out.append(E(m, pre + ["gauge:creatureCanvas==0"]))
        out.append(E(m, mid + ["gauge:creatureCanvas==0", "charges:%s>=1" % CREATURE_MUSE[m]]))
    return out


def gcd_list(l, aoe):
    out = []
    if owned("pct.star_prism", l): out.append(E("pct.star_prism", ["status.self:天星棱光預備 present"]))
    if owned("pct.rainbow_drip", l): out.append(E("pct.rainbow_drip", ["status.self:彩虹點滴效果提高 present"]))
    if owned("pct.comet_in_black", l): out.append(E("pct.comet_in_black", ["status.self:色調反轉 present"]))
    for h in ("pct.polishing_hammer", "pct.hammer_brush", "pct.hammer_stamp"):
        if owned(h, l): out.append(E(h, ["status.self:重錘連擊 present"]))
    sub = ["pct.thunder_ii_in_magenta", "pct.stone_ii_in_yellow", "pct.blizzard_ii_in_cyan"] if aoe else ["pct.thunder_in_magenta", "pct.stone_in_yellow", "pct.blizzard_in_cyan"]
    for s in sub:
        if owned(s, l): out.append(E(s, ["status.self:減色混合 present"], "sheet-chain"))
    out += motifs(l)
    if owned("pct.holy_in_white", l):
        out.append(E("pct.holy_in_white", ["gauge:paint>=1", "enemies.near.target(5)>=3"] if aoe else ["gauge:paint>=5"]))
        out.append(E("pct.holy_in_white", ["gauge:paint>=1", "moving"]))
    rgb = ["pct.water_ii_in_blue", "pct.aero_ii_in_green", "pct.fire_ii_in_red"] if aoe else ["pct.water_in_blue", "pct.aero_in_green", "pct.fire_in_red"]
    for s in rgb:
        if owned(s, l): out.append(E(s, [], "sheet-chain"))
    if aoe:   # below Lv25 there is no area spell: the single-target chain
        for s in ["pct.water_in_blue", "pct.aero_in_green", "pct.fire_in_red"]:
            if owned(s, l) and not owned(s.replace("_in_", "_ii_in_"), l): out.append(E(s, [], "sheet-chain"))
    if owned("pct.holy_in_white", l): out.append(E("pct.holy_in_white", ["gauge:paint>=1"]))
    return out


def ogcd_list(l):
    out = []
    if owned("pct.starry_muse", l): out.append(E("pct.starry_muse", ["in_combat", "gauge:landscapeCanvas==1"]))
    if owned("pct.striking_muse", l): out.append(E("pct.striking_muse", ["in_combat", "gauge:weaponCanvas==1", "status.self:重錘連擊 absent"]))
    for m in ("pct.retribution_of_the_madeen", "pct.mog_of_the_ages"):
        if owned(m, l): out.append(E(m, ["in_combat"]))
    for m in ("pct.fanged_muse", "pct.clawed_muse", "pct.winged_muse", "pct.pom_muse"):
        if owned(m, l): out.append(E(m, ["in_combat"]))
    if owned("pct.subtractive_palette", l):
        out.append(E("pct.subtractive_palette", ["status.self:減色混合 absent", "status.self:減色混合預備 present"]))
        out.append(E("pct.subtractive_palette", ["status.self:減色混合 absent", "gauge:palette>=50"]))
    if owned("pct.lucid_dreaming", l): out.append(E("pct.lucid_dreaming", ["in_combat", "mp.pct<=70"], "implementation_choice"))
    if owned("pct.tempera_coat", l): out.append(E("pct.tempera_coat", ["in_combat", "self.hp.pct<=50"], "implementation_choice"))
    return out


levels_of_change = sorted({a["minPermanentLevel"] for a in ab} | {1})
brs = []
for k, lo in enumerate(levels_of_change):
    hi = (levels_of_change[k + 1] - 1) if k + 1 < len(levels_of_change) else 100
    brs.append({"fromLevel": lo, "toLevel": hi,
                "source": "kit-PCT lane (sheet-owned actions at Lv%d%s; order web-informed: The Balance PCT basic guide)" % (lo, ", level sync only below Lv80" if lo < 80 else ""),
                "fidelity": "engineering model; no crit/direct hit, line AoE approximated by a 5 m circle, 藝術空間 approximated by the caster's 星空構想 status",
                "fidelityGaps": [], "aoeMinTargets": 3, "st": gcd_list(lo, False), "solo": None, "ogcd": ogcd_list(lo), "soloOgcd": None, "aoe": gcd_list(lo, True)})
merged = []
for b in brs:
    if merged and all(merged[-1][k] == b[k] for k in ("st", "ogcd", "aoe")): merged[-1]["toLevel"] = b["toLevel"]
    else: merged.append(b)
spec = {"schemaVersion": 1, "job": "PCT", "rule": "e22-spec-rotation-v1",
        "note": "kit-PCT lane. Built by work/e27/lanes/kit-PCT/build_pct_kit.py from the TC sheet exports; do not edit by hand. Order is web-informed (The Balance PCT basic guide, fetched 2026-12-13); every number is from the local sheets.",
        "brackets": merged}

# ---------------------------------------------------------------- inventory: everything the job owns, per level
inv_actions = []
for x in gen["actions"]:
    s = x["sheet"]; i = x["id"]
    inv_actions.append({"id": i, "name": x["name"], "unlockLevel": s["unlockLevel"], "unlockQuest": quest(i) or None, "gcd": s["gcd"], "castSeconds": s["castSeconds"],
                        "recastSeconds": s["recastSeconds"], "maxCharges": s["maxCharges"], "cooldownGroup": s["cooldownGroup"],
                        "cost": {"type": (s["primaryCost"] or {}).get("type"), "value": (s["primaryCost"] or {}).get("value")},
                        "rangeMeters": s["rangeMeters"], "effectRangeMeters": s["effectRangeMeters"], "castType": s["castType"], "aspect": s["aspect"],
                        "conditionalOnly": x["flags"]["conditionalOnly"], "roleAction": x["flags"]["roleAction"], "limitBreakTier": x["flags"]["limitBreakTier"],
                        "levelText": [{"from": b["fromLevel"], "to": b["toLevel"], "text": b["text"]} for b in x["parsed"]["levelBrackets"]],
                        "replacements": [{"base": r["base"]["id"], "replacement": r["replacement"]["id"], "viaTrait": (r.get("trait") or {}).get("id"),
                                          "kind": r["typeMeaning"]} for r in x["replacements"]["replaceAction"]],
                        "catalogAbility": implemented[i]["id"] if i in implemented else None,
                        "placeholder": i in PLACEHOLDER})
inv_traits = [{"id": t["id"], "name": t["name"], "level": t["sheet"]["level"], "quest": (t["sheet"].get("quest") or {}).get("id"), "text": t["description"]} for t in tr["traits"]]
inv_status = [{"id": s["id"], "name": s["name"], "maxStacks": s["sheet"]["maxStacks"], "category": s["sheet"]["statusCategory"], "text": s["sheet"]["description"]}
              for s in st["statuses"] if s["id"] in (3674, 3675, 3676, 3679, 3680, 3681, 3683, 3684, 3685, 3686, 3687, 3688, 3690, 3691, 4103, 4104, 167, 1204, 1988)]
levels = {}
for L in range(1, 101):
    levels[str(L)] = {"actions": [x["id"] for x in gen["actions"] if not x["flags"]["limitBreakTier"] and 0 < max(x["sheet"]["unlockLevel"], 1) <= L],
                      "traits": [t["id"] for t in tr["traits"] if t["sheet"]["level"] <= L]}
inventory = {"schemaVersion": 1, "job": "PCT", "classJobId": 42, "sourceClientVersion": gen["sourceClientVersion"], "startingLevel": 80,
             "startingLevelBasis": "ClassJob row 42 startingLevel=80 (data/jobs/generated/index.json); unlock quest %d" % gen["job"]["unlockQuestId"],
             "unlockQuestId": gen["job"]["unlockQuestId"], "soulCrystalItemId": gen["job"]["soulCrystalItemId"],
             "questGatedActions": [x["id"] for x in gen["actions"] if quest(x["id"])],
             "rawSheetCostColumns": {
                 "note": "Action rows read with tools/job_audit/local_excel.py (Action.exh + schema tools/job_audit/schemas/Action.yml). Meanings INFERRED.",
                 "34650": {"PrimaryCostType": 96, "PrimaryCostValue": 3}, "34653": {"PrimaryCostType": 96, "PrimaryCostValue": 4},
                 "34662": {"PrimaryCostType": 92, "PrimaryCostValue": 3, "SecondaryCostType": 46, "SecondaryCostValue": 3691},
                 "34663": {"PrimaryCostType": 92, "PrimaryCostValue": 4, "SecondaryCostType": 32, "SecondaryCostValue": 3691},
                 "34670": {"PrimaryCostType": 94, "PrimaryCostValue": 1, "AdditionalCooldownGroup": 71},
                 "34674": {"PrimaryCostType": 94, "PrimaryCostValue": 16, "SecondaryCostType": 42, "AdditionalCooldownGroup": 72},
                 "34675": {"PrimaryCostType": 94, "PrimaryCostValue": 32, "SecondaryCostType": 42},
                 "34676": {"PrimaryCostType": 95, "PrimaryCostValue": 0}, "34678": {"SecondaryCostType": 139},
                 "34681": {"SecondaryCostType": 32, "SecondaryCostValue": 3681},
                 "34683": {"PrimaryCostType": 91, "PrimaryCostValue": 50, "SecondaryCostType": 46, "SecondaryCostValue": 3674}},
             "gauges": resources, "actions": inv_actions, "traits": inv_traits, "statuses": inv_status, "ownedByLevel": levels,
             "provenance": "data/jobs/generated/pct/{actions,traits,statuses}.json (TC sheets). No PCT row has an Action.UnlockLink: every action is learnt by level."}


def put(rel, obj):
    p = stage / rel; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


base = "data/jobs/e28-kits/PCT/"
put(base + "pct-catalog.json", catalog); put(base + "pct.curated.json", curated); put(base + "pct.kit.json", kit)
put(base + "pct.strategy.json", strategy); put(base + "pct.spec-rotation.json", spec); put(base + "kit-inventory.json", inventory)
print("abilities", len(ab), "pool", len(pool), "project", len(kit["projectAbilities"]), "brackets", len(merged), [(b["fromLevel"], b["toLevel"]) for b in merged])
