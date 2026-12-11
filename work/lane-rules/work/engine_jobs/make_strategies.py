"""Write data/jobs/strategies/<job>.json for jobs whose kit grew beyond the legacy planner.

Each job keeps the legacy selector order (behaviour of the pre-data planner for the abilities it already had) and adds rules
for the newly implemented abilities. Brackets: 'legacy' up to the last level whose kit the legacy planner fully covered,
'pending-reference' above (rules derived from TC tooltips, not from a recorded rotation; see docs/jobs.md).
Run: py work/engine_jobs/make_strategies.py [JOB ...]
"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "data", "jobs", "strategies")
HEAD = ["heal-forecast", "cleanse", "acquire-target", "song", "charged-arrow", "haste-on-boss", "mitigation-on-telegraph", "barrier-when-low", "combo-heal"]

def sel(*names): return [{"selector": n} for n in names]
def rule(id, do, when=(), weave=False, target="enemy", note=None):
    r = {"id": id, "when": list(when), "do": list(do)}
    if weave: r["weave"] = True
    if target != "enemy": r["target"] = target
    if note: r["note"] = note
    return r

TANK_WEAVES = [
    rule("tank.provoke-loose", ["tank.provoke"], ["in_combat", "enemy.on_other_than_self", "target.not_targeting_self"], True, note="TC 挑釁: take top enmity of a target that is not on the tank."),
    rule("tank.interrupt", ["tank.interject", "tank.low_blow"], ["enemy.casting.interruptible"], True, note="插言/下踢 stop a non-boss cast."),
    rule("tank.mitigate-buster", ["mrd.vengeance", "tank.rampart"], ["incoming.tankbuster"], True),
    rule("tank.mitigate-low", ["mrd.vengeance", "tank.rampart"], ["in_combat", "self.hp.pct < 50"], True),
    rule("tank.knockback", ["tank.arms_length"], ["incoming.knockback"], True),
]
STORM = [
    rule("storm.eye-upkeep", ["mrd.storm_eye"], ["combo.last:mrd.maim", "status.self:storms_eye remaining<=10s"], note="暴風碎 keeps 戰場風暴 (+10%) up."),
    rule("storm.path", ["war.storm_path"], ["combo.last:mrd.maim"]),
]

def mrd():
    low = TANK_WEAVES + [rule("burst.berserk", ["mrd.berserk"], ["in_combat", "burst.window", "combat.in_melee_range"], True)]
    high = TANK_WEAVES + [rule("burst.berserk", ["mrd.berserk"], ["in_combat", "burst.window", "combat.in_melee_range"], True)]
    return {"schemaVersion": 1, "job": "MRD", "note": "Legacy selector order plus rules for the Lv1-50 kit added by the data-driven engine.",
            "brackets": [
                {"fromLevel": 1, "toLevel": 49, "status": "legacy", "source": "pre-refactor selector order + tank kit rules (TC tooltips)",
                 "steps": sel(*HEAD) + low + [rule("storm.path", ["war.storm_path"], ["combo.last:mrd.maim"])] + sel("area-sweep", "priority")},
                {"fromLevel": 50, "toLevel": 100, "status": "pending-reference", "source": "TC Action 45 暴風碎 tooltip; no recorded MRD rotation above Lv30",
                 "steps": sel(*HEAD) + high + STORM + sel("area-sweep", "priority")}]}

def war():
    weaves = TANK_WEAVES + [
        rule("burst.berserk", ["mrd.berserk"], ["in_combat", "burst.window", "combat.in_melee_range"], True),
        rule("gauge.infuriate", ["war.infuriate"], ["in_combat", "gauge:beastGauge <= 50"], True, note="戰嚎 +50 獸魂 without overcapping."),
    ]
    gcd = [
        rule("gauge.cyclone", ["war.steel_cyclone"], ["gauge:beastGauge >= 50", "enemies.near.self(5) >= 3"]),
        rule("gauge.inner-beast", ["war.inner_beast"], ["gauge:beastGauge >= 50"]),
        rule("aoe.tempest", ["war.mythril_tempest"], ["combo.last:mrd.overpower", "enemies.near.self(5) >= 3"]),
    ] + STORM
    return {"schemaVersion": 1, "job": "WAR", "note": "Legacy selector order plus rules for the Lv30-50 WAR kit (獸魂 gauge).",
            "brackets": [
                {"fromLevel": 30, "toLevel": 34, "status": "legacy", "source": "pre-refactor selector order + tank kit rules (TC tooltips)",
                 "steps": sel(*HEAD) + weaves + [rule("storm.path", ["war.storm_path"], ["combo.last:mrd.maim"])] + sel("area-sweep", "priority")},
                {"fromLevel": 35, "toLevel": 100, "status": "pending-reference", "source": "TC tooltips of 原初之魂/秘銀暴風/鋼鐵旋風/戰嚎/暴風碎; recorded WAR rotation differs (docs/jobs.md)",
                 "steps": sel(*HEAD) + weaves + gcd + sel("area-sweep", "priority")}]}

HEAL_RULES = [
    rule("heal.raise-swift", ["healer.swiftcast"], ["party.dead >= 1", "mp >= 2400"], True, note="即刻詠唱 before 復活."),
    rule("heal.raise", ["cnj.raise"], ["party.dead >= 1", "mp >= 2400"], target="ally-dead"),
    rule("heal.benediction", ["whm.benediction"], ["in_combat", "party.lowest.hp.pct < 25"], True, target="ally-lowest"),
    rule("heal.party-hot", ["cnj.medica_ii"], ["party.below.hp.pct >= 3", "status.ally:medica_ii absent"], target="self"),
    rule("heal.party", ["whm.afflatus_rapture", "whm.cure3", "cnj.medica"], ["party.below.hp.pct >= 3", "party.avg.hp.pct < 75"], target="ally-lowest"),
    rule("heal.lily-cap", ["whm.afflatus_solace"], ["gauge:lily >= 3", "party.lowest.hp.pct < 95"], target="ally-lowest", note="Spend a lily before the 20 s generation overcaps."),
    rule("heal.regen", ["whm.regen"], ["in_combat", "tank.hp.pct < 90", "status.ally:regen absent"], target="ally-lowest"),
]
WHM_ONLY = lambda r: any(a.startswith("whm.") for a in r["do"])
def healer(job, first, legacy_to):
    keep = lambda rules: [dict(r, do=[a for a in r["do"] if job == "WHM" or not a.startswith("whm.")]) for r in rules
                          if job == "WHM" or any(not a.startswith("whm.") for a in r["do"])]
    gcd = keep([rule("dps.misery", ["whm.afflatus_misery"], ["gauge:bloodLily >= 3"])])
    steps = sel("heal-forecast") + keep(HEAL_RULES) + sel(*HEAD[1:]) + gcd + sel("area-sweep", "priority")
    return {"schemaVersion": 1, "job": job, "note": "Legacy selector order (forecast healing first) plus rules for the healer kit added by the data-driven engine.",
            "brackets": [
                {"fromLevel": first, "toLevel": legacy_to, "status": "legacy", "source": "pre-refactor selector order + healer kit rules (TC tooltips)", "steps": steps},
                {"fromLevel": legacy_to + 1, "toLevel": 100, "status": "pending-reference",
                 "source": "TC tooltips of the Lv%d-76 kit; recorded rotation differs (docs/jobs.md)" % (legacy_to + 1), "steps": steps}]}

def ranged(job, first, legacy_to):
    weaves = [
        rule("role.second-wind", ["ranged.second_wind"], ["in_combat", "self.hp.pct < 50"], True, target="self"),
        rule("role.interrupt", ["ranged.head_graze"], ["enemy.casting.interruptible"], True),
        rule("burst.battle-voice", ["brd.battle_voice"], ["in_combat", "burst.window"], True),
        rule("burst.barrage", ["arc.barrage"], ["in_combat", "burst.window"], True, note="紛亂箭 grants 鷹眼; the next 直線射擊 hits three times."),
        rule("ogcd.pitch-perfect", ["brd.pitch_perfect"], ["gauge:repertoire >= 3"], True),
        rule("ogcd.damage", ["brd.empyreal_arrow", "brd.sidewinder"], ["in_combat", "target.exists"], True),
    ]
    gcd = [
        rule("aoe.wide-volley", ["arc.wide_volley"], ["enemies.near.target(5) >= 3"]),
        rule("dot.windbite", ["arc.windbite"], ["status.target:windbite remaining<=3s", "target.ttk > 20", "enemies.near.target(5) < 3"]),
    ]
    if job == "ARC":
        weaves = [w for w in weaves if not any(a.startswith("brd.") for a in w["do"])]
    steps = sel(*HEAD) + weaves + gcd + sel("area-sweep", "priority")
    return {"schemaVersion": 1, "job": job, "note": "Legacy selector order plus rules for the ranged kit added by the data-driven engine.",
            "brackets": [
                {"fromLevel": first, "toLevel": legacy_to, "status": "legacy", "source": "pre-refactor selector order + ranged kit rules (TC tooltips)", "steps": steps},
                {"fromLevel": legacy_to + 1, "toLevel": 100, "status": "pending-reference",
                 "source": "TC tooltips; recorded rotation differs (docs/jobs.md)", "steps": steps}]}

def sword(job, first, legacy_to):
    weaves = [
        rule("tank.provoke-loose", ["gla.provoke"], ["in_combat", "enemy.on_other_than_self", "target.not_targeting_self"], True),
        rule("tank.interrupt", ["gla.interject", "gla.low_blow"], ["enemy.casting.interruptible"], True),
        rule("tank.invulnerable", ["pld.hallowed_ground"], ["in_combat", "self.hp.pct < 15"], True, note="神聖領域 as the last resort."),
        rule("tank.mitigate-buster", ["gla.sentinel", "gla.rampart", "pld.sheltron"], ["incoming.tankbuster"], True),
        rule("tank.mitigate-low", ["gla.sentinel", "gla.rampart"], ["in_combat", "self.hp.pct < 50"], True),
        rule("gauge.sheltron", ["pld.sheltron"], ["in_combat", "gauge:oath >= 100"], True, note="Spend 忠義 before it overcaps."),
        rule("tank.knockback", ["gla.arms_length"], ["incoming.knockback"], True),
        rule("burst.fight-or-flight", ["gla.fight_or_flight"], ["in_combat", "burst.window", "combat.in_melee_range"], True),
        rule("ogcd.damage", ["pld.spirits_within", "gla.circle_of_scorn"], ["in_combat", "combat.in_melee_range"], True),
    ]
    gcd = [rule("aoe.prominence", ["pld.prominence"], ["combo.last:gla.total_eclipse", "enemies.near.self(5) >= 3"])]
    keep = lambda rules: [dict(r, do=[a for a in r["do"] if job == "PLD" or not a.startswith("pld.")]) for r in rules
                          if job == "PLD" or any(not a.startswith("pld.") for a in r["do"])]
    steps = sel(*HEAD) + keep(weaves) + keep(gcd) + sel("area-sweep", "priority")
    return {"schemaVersion": 1, "job": job, "note": "New job: generic selector order plus tank rules from TC tooltips (no pre-data planner existed for GLA/PLD).",
            "brackets": [{"fromLevel": first, "toLevel": 100, "status": "pending-reference", "source": "TC tooltips of the GLA/PLD Lv1-50 kit; recorded rotation differs (docs/jobs.md)", "steps": steps}]}

JOBS = {"GLA": lambda: sword("GLA", 1, 0), "PLD": lambda: sword("PLD", 30, 0), "ARC": lambda: ranged("ARC", 1, 30), "BRD": lambda: ranged("BRD", 30, 39), "MRD": mrd, "WAR": war, "CNJ": lambda: healer("CNJ", 1, 29), "WHM": lambda: healer("WHM", 30, 34)}
for j in (sys.argv[1:] or JOBS):
    data = JOBS[j]()
    json.dump(data, open(os.path.join(OUT, j.lower() + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", j)
