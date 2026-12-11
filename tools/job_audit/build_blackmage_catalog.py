"""Build a traceable TC THM/BLM audit and curated V3.1 skill catalog.

Run after acquiring the pinned EXDSchema YAML files under --schemas. The audit
includes excluded player/PvP/legacy/NPC candidates; the ability pool is curated.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import zlib

from local_excel import read_sheet


PROJECT = Path(__file__).resolve().parents[2]
SCHEMA_COMMIT = "83e965d091116f895d5b17573cc5d12909a5f407"
OFFICIAL = "https://na.finalfantasyxiv.com/jobguide/blackmage/"


def create_abilities(actions, traits):
    abilities = []

    def add(identifier, source_ids, category, *, jobs=None, level=None, family=None,
            requires=None, replaces=None, tags=None, name=None, gameplay=None, rank=1):
        source = actions[source_ids[0]] if source_ids else None
        if jobs is None:
            jobs = ["BLM"] if source and source["ClassJob"] == 25 else ["THM", "BLM"]
        if level is None:
            level = source["ClassJobLevel"] if source else 1
        ability = {
            "id": identifier, "name": name or source["Name"], "sourceActionIds": source_ids,
            "category": category, "jobIds": jobs, "minPermanentLevel": level,
            "familyId": family or identifier, "rank": rank, "maxRank": 1,
            "requiresAll": requires or [], "replaces": replaces or [],
            "slotCost": 1 if category in ["active", "passive", "evolution"] else 0,
            "tags": tags or [], "weight": 1, "gameplay": gameplay or {},
        }
        abilities.append(ability)
        return ability

    add("thm.elemental_aspects", [], "innate", name="極性與火冰轉換", tags=["core", "elemental"],
        gameplay={"manaMax": 10000, "astralFireMaxStacks": 3, "umbralIceMaxStacks": 3,
                  "elementalMaximumByLevel": {"1": 1, "20": 2, "35": 3},
                  "astralFireManaMultiplier": 2, "iceManaRecoveryByStacks": [2500, 5000, 10000],
                  "oppositeElementTransitionEnabled": True,
                  "suppressPassiveManaRegenerationInAstralFire": True,
                  "castingMovementMultiplier": 0.45,
                  "movementPolicy": "V3.1 Roguelike adaptation: hardcasts continue while moving at reduced speed; not native retail behavior."})["sourceTraitIds"] = [296, 458, 459]
    add("thm.damage_mastery", [], "innate", name="技能效果提高", level=20, tags=["core", "potency"],
        gameplay={"sourceBonusByPermanentLevel": {"20": 0.1, "40": 0.3}})["sourceTraitIds"] = [29, 31]
    add("thm.firestarter", [], "innate", name="火苗", level=42, tags=["core", "fire", "mobile"],
        gameplay={"triggerActionIds": [141], "sourceTriggerChance": 0.4,
                  "nextFireShiftInstantAndFree": True})["sourceTraitIds"] = [32]
    blizzard = add("thm.blizzard", [142], "active", family="blackmagic.ice.single", tags=["ice", "single", "recovery"],
        gameplay={"element": "ice", "manaCost": 400, "castSeconds": 2, "potency": 180,
                  "potencyPerRank": 18, "grantsUmbralIce": 1, "role": "mana-recovery-filler"})
    blizzard["maxRank"] = 3
    add("thm.fire", [141], "active", family="blackmagic.fire.single", tags=["fire", "single", "spender"],
        gameplay={"element": "fire", "manaCost": 800, "castSeconds": 2, "potency": 180,
                  "grantsAstralFire": 1, "role": "mana-spending-filler"})
    add("thm.thunder", [144], "active", family="blackmagic.thunder.single", tags=["thunder", "single", "dot", "mobile"],
        gameplay={"element": "thunder", "manaCost": 0, "castSeconds": 0, "potency": 100,
                  "dotPotency": 45, "dotSeconds": 24, "requiresThunderhead": True,
                  "refreshOnlyWhenRemainingBelow": 3})
    add("thm.blizzard_ii", [25793], "active", family="blackmagic.ice.area", tags=["ice", "area", "recovery"],
        gameplay={"element": "ice", "manaCost": 800, "castSeconds": 3, "potency": 80,
                  "radiusMeters": 5, "grantsUmbralIce": 3, "minimumEnemies": 3})
    add("thm.fire_ii", [147], "active", family="blackmagic.fire.area", tags=["fire", "area", "spender"],
        gameplay={"element": "fire", "manaCost": 1500, "castSeconds": 3, "potency": 80,
                  "radiusMeters": 5, "grantsAstralFire": 3, "minimumEnemies": 3})
    add("thm.thunder_ii", [7447], "active", family="blackmagic.thunder.area", tags=["thunder", "area", "dot", "mobile"],
        gameplay={"element": "thunder", "manaCost": 0, "castSeconds": 0, "potency": 60,
                  "dotPotency": 30, "dotSeconds": 18, "radiusMeters": 5,
                  "requiresThunderhead": True, "minimumEnemies": 3})
    add("thm.scathe", [156], "active", tags=["mobile", "single", "unaspected"],
        gameplay={"element": "unaspected", "manaCost": 800, "castSeconds": 0, "potency": 100,
                  "useWhileMoving": True})
    add("thm.transpose", [149], "tactical", tags=["core", "elemental", "transition"],
        gameplay={"swapElement": True, "resultingStacks": 1, "cooldownSeconds": 5})
    add("thm.manaward", [157], "tactical", tags=["survival", "barrier"],
        gameplay={"barrierFraction": 0.3, "durationSeconds": 20, "cooldownSeconds": 120})
    add("thm.aetherial_manipulation", [155], "tactical", tags=["movement", "party"],
        gameplay={"requiresAllyTarget": True, "maximumDistanceMeters": 25, "cooldownSeconds": 10, "manualIntervention": True})
    add("blm.fire_shift", [152], "innate", level=35, tags=["fire", "transition", "core"],
        gameplay={"element": "fire", "grantsAstralFire": 3, "castSeconds": 3.5, "manaCost": 2000,
                  "useWhenEnteringAstralFire": True, "notEquivalentToFillerUpgrade": True})
    add("blm.ice_shift", [154], "innate", tags=["ice", "transition", "core"],
        gameplay={"element": "ice", "grantsUmbralIce": 3, "castSeconds": 3.5, "manaCost": 800,
                  "useWhenEnteringUmbralIce": True, "notEquivalentToFillerUpgrade": True})
    add("blm.umbral_soul", [16506], "innate", tags=["ice", "core", "between-pulls"],
        gameplay={"requiresUmbralIce": True, "grantsUmbralHeart": 1,
                  "useOutsideCombat": True, "notRandomPool": True})
    add("blm.manafont", [158], "tactical", tags=["mana", "burst"],
        gameplay={"restoreManaFraction": 1, "grantsAstralFire": 3, "grantsUmbralHearts": 3,
                  "cooldownSeconds": 100, "cooldownByPermanentLevel": {"30": 120, "84": 100},
                  "requiresAstralFire": True})["sourceTraitIds"] = [463]
    add("blm.freeze", [159], "active", tags=["ice", "area", "control", "hearts"],
        gameplay={"element": "ice", "manaCost": 1000, "castSeconds": 2, "potency": 120,
                  "requiresUmbralIce": True, "grantsUmbralHearts": 3, "radiusMeters": 5,
                  "distinctFromIceAreaFiller": True})
    add("blm.flare", [162], "active", tags=["fire", "area", "finisher", "burst"],
        gameplay={"element": "fire", "manaCostMode": "all", "minimumMana": 800, "allHeartsManaCostPercent": 66,
                  "castSeconds": 2, "potency": 240, "requiresAstralFire": True,
                  "grantsAstralSoul": 3, "radiusMeters": 5, "secondaryTargetMultiplier": 0.70})
    add("blm.ley_lines", [3573], "active", tags=["stationary", "burst", "cast-speed"],
        gameplay={"durationSeconds": 20, "cooldownSeconds": 120, "castTimeMultiplier": 0.85,
                  "deployOnlyWhenSafe": True, "radiusMeters": 3})
    add("blm.enochian", [], "innate", jobs=["BLM"], name="天語", level=56, tags=["core", "elemental"],
        gameplay={"requiresAnyElementalAspect": True, "notIndependentCooldown": True,
                  "sourceBonusByPermanentLevel": {"56": 0.05, "70": 0.1, "78": 0.15, "86": 0.22, "96": 0.27}})["sourceTraitIds"] = [460, 174, 322, 509, 659]
    add("blm.umbral_hearts", [], "innate", jobs=["BLM"], name="靈極心", level=58, tags=["core", "ice", "hearts"],
        gameplay={"maximum": 3, "fireCostBonusSuppression": True})["sourceTraitIds"] = [295]
    add("blm.blizzard_iv", [3576], "evolution", family="blackmagic.ice.single", rank=2,
        requires=["thm.blizzard"], replaces=["thm.blizzard"], tags=["ice", "single", "recovery", "hearts"],
        gameplay={"element": "ice", "manaCost": 800, "castSeconds": 2, "potency": 300,
                  "requiresUmbralIce": True, "grantsUmbralHearts": 3})
    add("blm.fire_iv", [3577], "evolution", family="blackmagic.fire.single", rank=2,
        requires=["thm.fire"], replaces=["thm.fire"], tags=["fire", "single", "spender", "astral-soul"],
        gameplay={"element": "fire", "manaCost": 800, "castSeconds": 2, "potency": 300,
                  "requiresAstralFire": True, "grantsAstralSoul": 1})
    add("blm.between_lines", [7419], "tactical", requires=["blm.ley_lines"], tags=["movement", "stationary"],
        gameplay={"requiresOwnedLeyLines": True, "maximumDistanceMeters": 25, "cooldownSeconds": 3, "manualIntervention": True})
    add("blm.triplecast", [7421], "tactical", tags=["mobile", "burst", "instant-cast"],
        gameplay={"instantSpellCharges": 3, "cooldownSeconds": 60})
    add("blm.polyglot", [], "innate", jobs=["BLM"], name="通曉", level=70, tags=["core", "polyglot"],
        gameplay={"generationSeconds": 30, "requiresEnochian": True,
                  "maximumByLevel": {"70": 1, "80": 2, "98": 3}})["sourceTraitIds"] = [174, 297, 615]
    add("blm.foul", [7422], "active", requires=["blm.polyglot"], tags=["area", "polyglot", "burst", "mobile"],
        gameplay={"polyglotCost": 1, "potency": 600, "radiusMeters": 5, "secondaryTargetMultiplier": 0.75,
                  "castSeconds": actions[7422]["Cast100ms"] / 10, "instantAtPermanentLevel": 80,
                  "notAnUpgradeOfXenoglossy": True})["sourceTraitIds"] = [461]
    add("blm.despair", [16505], "active", tags=["fire", "single", "finisher", "burst"],
        gameplay={"element": "fire", "manaCostMode": "all", "minimumMana": 800,
                  "requiresAstralFire": True, "castSeconds": actions[16505]["Cast100ms"] / 10,
                  "instantAtPermanentLevel": 100, "potency": 350})["sourceTraitIds"] = [616]
    add("blm.xenoglossy", [16507], "active", requires=["blm.polyglot"], tags=["single", "polyglot", "burst", "mobile"],
        gameplay={"polyglotCost": 1, "castSeconds": 0, "potency": 890,
                  "notAnUpgradeOfFoul": True})
    add("blm.high_fire_ii", [25794], "evolution", family="blackmagic.fire.area", rank=2,
        requires=["thm.fire_ii"], replaces=["thm.fire_ii"], tags=["fire", "area", "spender"],
        gameplay={"element": "fire", "manaCost": 1500, "castSeconds": 3, "potency": 100,
                  "grantsAstralFire": 3, "radiusMeters": 5})["sourceTraitIds"] = [462]
    add("blm.high_blizzard_ii", [25795], "evolution", family="blackmagic.ice.area", rank=2,
        requires=["thm.blizzard_ii"], replaces=["thm.blizzard_ii"], tags=["ice", "area", "recovery"],
        gameplay={"element": "ice", "manaCost": 800, "castSeconds": 3, "potency": 100,
                  "grantsUmbralIce": 3, "radiusMeters": 5})["sourceTraitIds"] = [462]
    add("blm.amplifier", [25796], "tactical", requires=["blm.polyglot"], tags=["polyglot", "burst"],
        gameplay={"grantsPolyglot": 1, "cooldownSeconds": 120, "requiresAnyElementalAspect": True})
    add("blm.paradox", [25797], "innate", jobs=["BLM"], tags=["core", "transition", "mobile"],
        gameplay={"requiresParadoxMarker": True, "temporaryReplaces": ["thm.fire", "thm.blizzard"],
                  "notIndependentRandomAbility": True, "castSeconds": 0, "potency": 540})["sourceTraitIds"] = [465]
    add("blm.thunder_iii", [153], "evolution", family="blackmagic.thunder.single", rank=2,
        requires=["thm.thunder"], replaces=["thm.thunder"], tags=["thunder", "single", "dot", "mobile"],
        gameplay={"potency": 120, "dotPotency": 50, "dotSeconds": 27, "castSeconds": 0, "requiresThunderhead": True})["sourceTraitIds"] = [171]
    add("blm.thunder_iv", [7420], "evolution", family="blackmagic.thunder.area", rank=2,
        requires=["thm.thunder_ii"], replaces=["thm.thunder_ii"], tags=["thunder", "area", "dot", "mobile"],
        gameplay={"potency": 80, "dotPotency": 35, "dotSeconds": 21, "castSeconds": 0, "radiusMeters": 5, "requiresThunderhead": True})["sourceTraitIds"] = [172]
    add("blm.high_thunder", [36986], "evolution", family="blackmagic.thunder.single", rank=3,
        requires=["blm.thunder_iii"], replaces=["blm.thunder_iii"], tags=["thunder", "single", "dot", "mobile"],
        gameplay={"potency": 150, "dotPotency": 60, "dotSeconds": 30, "castSeconds": 0, "requiresThunderhead": True})["sourceTraitIds"] = [613]
    add("blm.high_thunder_ii", [36987], "evolution", family="blackmagic.thunder.area", rank=3,
        requires=["blm.thunder_iv"], replaces=["blm.thunder_iv"], tags=["thunder", "area", "dot", "mobile"],
        gameplay={"potency": 100, "dotPotency": 40, "dotSeconds": 24, "castSeconds": 0, "radiusMeters": 5, "requiresThunderhead": True})["sourceTraitIds"] = [613]
    add("blm.retrace", [36988], "tactical", requires=["blm.ley_lines"], tags=["movement", "stationary"],
        gameplay={"relocateOwnedLeyLines": True, "cooldownSeconds": 40, "manualIntervention": True})["sourceTraitIds"] = [614]
    add("blm.astral_soul", [], "innate", jobs=["BLM"], name="星極魂", level=100, tags=["core", "astral-soul"],
        gameplay={"maximum": 6, "lostWhenLeavingAstralFire": True})["sourceTraitIds"] = [616]
    add("blm.flare_star", [36989], "active", requires=["blm.astral_soul"], tags=["fire", "area", "astral-soul", "burst"],
        gameplay={"element": "fire", "manaCost": 0, "castSeconds": 2, "requiresAstralFire": True, "astralSoulCost": 6, "potency": 500,
                  "radiusMeters": 5, "secondaryTargetMultiplier": 0.35, "notIndependentCooldown": True})["requiresAny"] = ["blm.fire_iv", "blm.flare"]
    for identifier, action_id, tags, cooldown, duration, traits in [
        ("caster.addle", 7560, ["tactical", "mitigation"], 90, 10, {"durationByPermanentLevel": {"98": 15}}),
        ("caster.sleep", 25880, ["tactical", "control"], 30, 30, {}),
        ("caster.lucid_dreaming", 7562, ["mana", "recovery"], 60, 21, {}),
        ("caster.swiftcast", 7561, ["mobile", "instant-cast"], 60, 10, {"cooldownByPermanentLevel": {"94": 40}}),
        ("caster.surecast", 7559, ["survival", "knockback"], 120, 6, {}),
    ]:
        add(identifier, [action_id], "tactical", jobs=["THM", "BLM"], tags=tags,
            gameplay={"manualIntervention": True, "cooldownSeconds": cooldown, "durationSeconds": duration, **traits})
    add("caster.skyshard", [203], "limit", jobs=["THM", "BLM"], level=1, tags=["limit", "area"],
        gameplay={"partyLimitLevel": 1})
    add("caster.starstorm", [204], "limit", jobs=["THM", "BLM"], level=1, tags=["limit", "area"],
        gameplay={"partyLimitLevel": 2})
    add("blm.meteor", [205], "limit", jobs=["BLM"], level=30, tags=["limit", "area"],
        gameplay={"partyLimitLevel": 3})
    for identifier, name, tags, gameplay in [
        ("thm.quick_incantation", "詠唱練習", ["casting", "mobile"], {"castTimeMultiplier": 0.85}),
        ("thm.frugal_formula", "節魔公式", ["mana", "recovery"], {"manaCostMultiplier": 0.8}),
        ("thm.frost_prism", "冰晶聚焦", ["ice", "single"], {"potencyMultiplier": 1.2, "elementFilter": "ice"}),
    ]:
        item = add(identifier, [], "passive", jobs=["THM", "BLM"], name=name, level=1,
                   tags=tags, gameplay=gameplay)
        item["provenance"] = "V3.1 original level-one run modifier; no original Action or Trait equivalence claimed."
    # These are deliberate new build modifiers. Their provenance is explicit;
    # they are never presented as original FFXIV passive traits.
    for identifier, name, level, tags, gameplay in [
        ("blm.ice_shatter", "冰晶碎裂", 40, ["ice", "control", "area"], {"brittleAfterIceHits": 3, "shatterOnHeavyHit": True}),
        ("blm.storm_conduction", "雷脈傳導", 45, ["thunder", "dot", "area"], {"conductOnDottedTargets": True, "maximumSecondaryTargets": 2}),
        ("blm.astral_focus", "星極專注", 60, ["fire", "stationary", "burst"], {"stationaryFirePotencyMultiplier": 1.15, "movementBreaksFocus": True}),
        ("blm.umbral_shelter", "靈極庇護", 58, ["ice", "hearts", "survival"], {"convertExcessHeartsToBarrier": True}),
        ("blm.mobile_weave", "游移詠法", 66, ["mobile", "polyglot", "thunder"], {"instantSpellsGrantMovementGrace": True}),
        ("blm.heart_economy", "靈極節約", 58, ["hearts", "fire", "mana"], {"chancePreserveHeart": 0.2}),
    ]:
        item = add(identifier, [], "passive", jobs=["BLM"], name=name, level=level,
                   tags=tags, gameplay=gameplay)
        item["provenance"] = "V3.1 original build modifier; no original Action or Trait equivalence claimed."
    return abilities


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tables", type=Path, default=Path(r"D:\Download\FINAL FANTASY XIV TC\素材提取\named_tables\exd"))
    parser.add_argument("--schemas", type=Path, default=Path(__file__).parent / "schemas")
    parser.add_argument("--output", type=Path, default=PROJECT / "data/jobs")
    args = parser.parse_args()
    sheets = {name: read_sheet(args.tables, name, args.schemas) for name in [
        "Action", "Trait", "ActionTimeline", "ActionCastTimeline", "ActionCastVFX", "TraitTransient"]}
    actions, traits = sheets["Action"].rows, sheets["Trait"].rows
    descriptions = read_sheet(args.tables, "ActionTransient").rows
    vfx_rows = read_sheet(args.tables, "VFX").rows
    categories = read_sheet(args.tables, "ClassJobCategory").rows
    assert actions[141]["ClassJob"] == 7 and actions[141]["ClassJobLevel"] == 2
    assert actions[142]["ClassJobLevel"] == 1 and actions[3577]["ClassJobLevel"] == 60
    assert actions[29649]["IsPvP"] and not actions[141]["IsPvP"]
    assert actions[7560]["IsRoleAction"] and actions[141]["CanTargetHostile"]
    abilities = create_abilities(actions, traits)
    mapping = {}
    for ability in abilities:
        for source_id in ability["sourceActionIds"]:
            mapping.setdefault(source_id, []).append(ability)

    current = {source_id for source_id, action in actions.items()
               if action["ClassJob"] in (7, 25) or action["ClassJobCategory"] in (26, 55)
               or (action["IsRoleAction"] and action["ClassJobCategory"] in (116, 120))}
    legacy_ids = {143, 145, 146, 148, 150, 151, 160, 161, 3574, 3575}
    candidate_names = {actions[source_id]["Name"] for source_id in current | legacy_ids | set(mapping)}
    candidates = current | legacy_ids | set(mapping) | {
        source_id for source_id, action in actions.items() if action["Name"] in candidate_names and action["Name"]}
    catalog_db = sqlite3.connect(PROJECT / "state/assets.sqlite")

    def asset_status(path):
        key = f"{zlib.crc32(path.lower().encode()) ^ 0xffffffff:08x}"
        found = catalog_db.execute("SELECT id,suffix FROM assets WHERE path_hash=?", (key,)).fetchall()
        references = []
        if len(found) == 1:
            references = [{"path": row[0], "assetId": row[1]} for row in catalog_db.execute(
                "SELECT target_path,target_asset_id FROM dependencies WHERE source_asset_id=?", (found[0][0],))]
        return {"nativePath": path, "hash": key, "matches": len(found), "assetIds": [row[0] for row in found],
                "status": "unique-hash-match" if len(found) == 1 else "missing-or-ambiguous",
                "observedReferences": references,
                "referenceScope": "Previously scanned prefix strings, not complete semantic payload parsing."}

    def vfx_info(row_id):
        row = vfx_rows.get(row_id)
        key = row.get("Column0", "") if row else ""
        return {"rowId": row_id, "key": key,
                "asset": asset_status("vfx/common/eff/" + key + ".avfx") if key else None,
                "playbackVerified": False}

    def timeline_info(timeline_id):
        timeline = sheets["ActionTimeline"].rows.get(timeline_id)
        if timeline is None:
            return {"rowId": timeline_id, "status": "missing-row"}
        key = timeline["Key"]
        paths = []
        if key:
            paths.append(asset_status("chara/action/" + key + ".tmb"))
        return {"rowId": timeline_id, "key": key, "assetCandidates": paths,
                "playbackVerified": False}

    audited = []
    for source_id in sorted(candidates):
        row = actions[source_id]
        targets = mapping.get(source_id, [])
        if row["IsPvP"]:
            scope = "pvp"
            disposition = "not_applicable"
            reason = "PvP variants use separate resources and balance; excluded from PvE run pools."
        elif source_id in legacy_ids:
            scope = "legacy_or_inactive"
            disposition = "not_applicable"
            reason = "Local row has no active THM/BLM job eligibility; retained as historical asset/data evidence."
        elif targets:
            scope = "pve_player_or_conditional"
            disposition = targets[0]["category"]
            reason = "Curated source-to-V3.1 mapping preserves the recorded tactical/resource role."
        else:
            scope = "shared_name_npc_or_other_candidate"
            disposition = "not_applicable"
            reason = "Shared names alone do not establish player-job eligibility. No random-pool admission."
        icon = row["Icon"]
        cast_timeline = sheets["ActionCastTimeline"].rows.get(row["AnimationStart"])
        cast_vfx = sheets["ActionCastVFX"].rows.get(row["VFX"])
        dependencies = {
            "icon": asset_status(f"ui/icon/{icon // 1000 * 1000:06d}/{icon:06d}.tex") if icon else None,
            "castTimeline": {"rowId": row["AnimationStart"],
                             "data": cast_timeline,
                             "timeline": timeline_info(cast_timeline["Name"]) if cast_timeline else None,
                             "vfx": vfx_info(cast_timeline["VFX"]) if cast_timeline else None},
            "castVfx": {"rowId": row["VFX"], "data": cast_vfx,
                        "vfx": vfx_info(cast_vfx["VFX"]) if cast_vfx else None},
            "animationEnd": timeline_info(row["AnimationEnd"]),
            "animationHit": timeline_info(row["ActionTimelineHit"]),
            "sound": {"status": "timeline-payload-resolution-pending"},
        }
        audited.append({
            "sourceActionId": source_id, "nameTc": row["Name"], "sourceClassJobId": row["ClassJob"],
            "sourceClassJobCategoryId": row["ClassJobCategory"], "sourceUnlockLevel": row["ClassJobLevel"],
            "isRoleAction": row["IsRoleAction"], "isPvP": row["IsPvP"], "isPlayerAction": row["IsPlayerAction"],
            "scope": scope, "disposition": disposition, "reason": reason,
            "v31AbilityIds": [ability["id"] for ability in targets] if not row["IsPvP"] else [],
            "sourceDescription": descriptions.get(source_id, {}).get("Column0", ""),
            "sourceDescriptionRawHex": descriptions.get(source_id, {}).get("Column0RawHex", ""),
            "cost": {"type": row["PrimaryCostType"], "value": row["PrimaryCostValue"],
                     "secondaryType": row["SecondaryCostType"], "secondaryValue": row["SecondaryCostValue"],
                     "units": "native raw parameters, not assumed universal MP units"},
            "targeting": {"effectRange": row["EffectRange"], "range": row["Range"], "castType": row["CastType"]},
            "timing": {"cast100ms": row["Cast100ms"], "recast100ms": row["Recast100ms"]},
            "comboPredecessor": row["ActionCombo"], "unlockLink": row["UnlockLink"],
            "dependencies": dependencies,
        })
    catalog_db.close()
    trait_rows = []
    for source_id, trait in traits.items():
        if trait["ClassJob"] not in (7, 25) and source_id not in (173, 321, 464):
            continue
        active = trait["ClassJob"] in (7, 25)
        mapped = [ability["id"] for ability in abilities if source_id in ability.get("sourceTraitIds", [])]
        mapped_categories = {ability["category"] for ability in abilities if ability["id"] in mapped}
        handling = "evolution_eligibility" if mapped_categories == {"evolution"} else "innate_modifier"
        trait_rows.append({"sourceTraitId": source_id, "nameTc": trait["Name"],
                           "sourceClassJobId": trait["ClassJob"], "sourceUnlockLevel": trait["Level"],
                           "description": sheets["TraitTransient"].rows.get(source_id, {}).get("Description", ""),
                           "disposition": handling if active else "not_applicable",
                           "v31AbilityIds": mapped,
                           "reason": "Permanent trait controls evolution eligibility or modifies a mapped ability; not a separate random active skill." if active
                           else "Legacy row retained with inactive job eligibility; excluded from random pools."})

    innates = [ability["id"] for ability in abilities if ability["category"] == "innate"]
    tacticals = [ability["id"] for ability in abilities if ability["category"] == "tactical"]
    common = [ability["id"] for ability in abilities if "THM" in ability["jobIds"]]
    catalog = {
        "schemaVersion": 1, "designVersion": "3.1", "sourceClientVersion": "2026.11.05.0000.0000",
        "sourceAudit": "blackmage-source-audit.json",
        "balanceStatus": "Provisional design values based on source identity; not final balance or gameplay acceptance.",
        "resourceBaselineReference": {"url": "https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/",
            "pveLastUpdate": "2026/09/29", "localClientVersion": "2026.11.05.0000.0000",
            "verifiedLocalTraitIds": [296, 458, 459, 460, 295, 174, 297, 465, 615, 616, 659],
            "scope": "Resource unlocks/capacities reconciled with local traits. Roguelike acquired loadouts and 45% moving casts remain intentional adaptations."},
        "jobs": [
            {"id": "THM", "name": "咒術士", "sourceClassJobId": 7, "baseJobId": None,
             "startingTownId": "uldah", "starterEquipmentId": "starter.thm.staff",
             "promotionLevel": 1, "progressionTrackId": "THM", "requiredUnlocks": [],
             "coreAbilityIds": [key for key in innates if key in common],
             "requiredRoleAbilityIds": [key for key in tacticals if key in common], "allowedSkillIds": common},
            {"id": "BLM", "name": "黑魔道士", "sourceClassJobId": 25, "baseJobId": "THM",
             "promotionLevel": 30, "progressionTrackId": "THM", "requiredUnlocks": ["jobquest.66609"],
             "coreAbilityIds": innates, "requiredRoleAbilityIds": tacticals,
             "allowedSkillIds": [ability["id"] for ability in abilities]},
        ],
        "abilities": abilities,
        "builds": [
            {"id": "thm.foundation", "name": "咒術基礎", "jobIds": ["THM"],
             "startingAbilityIds": ["thm.blizzard"], "preferredTags": ["fire", "ice", "single"],
             "preferredFamilyIds": ["blackmagic.fire.single", "blackmagic.ice.single"],
             "abilityPriority": ["thm.fire", "thm.quick_incantation", "thm.frost_prism", "thm.frugal_formula", "thm.thunder", "thm.fire_ii", "thm.blizzard_ii"],
             "burstPolicy": "situational", "resourceStrategy": "Learn elemental spending and recovery with guaranteed basic ice access; promotion is permanently unlocked outside the run."},
            {"id": "blm.astral_artillery", "name": "星極砲擊", "jobIds": ["BLM"],
             "startingAbilityIds": ["thm.blizzard"], "preferredTags": ["fire", "stationary", "astral-soul", "burst"],
             "preferredFamilyIds": ["blackmagic.fire.single"],
             "abilityPriority": ["thm.fire", "blm.fire_iv", "blm.ley_lines", "blm.astral_focus", "blm.despair", "blm.flare_star"],
             "burstPolicy": "situational", "resourceStrategy": "Spend in Astral Fire; recover in Umbral Ice; preserve hearts and Astral Soul finisher opportunities.",
             "targetSwitch": {"areaMinimumTargets": 3, "preferBossSingleTarget": True}},
            {"id": "blm.umbral_tempest", "name": "靈極冰嵐", "jobIds": ["BLM"],
             "startingAbilityIds": ["thm.blizzard"], "preferredTags": ["ice", "area", "control", "hearts", "survival"],
             "preferredFamilyIds": ["blackmagic.ice.area", "blackmagic.ice.single"],
             "abilityPriority": ["thm.blizzard_ii", "blm.freeze", "blm.ice_shatter", "blm.umbral_shelter", "blm.high_blizzard_ii", "blm.foul"],
             "burstPolicy": "situational", "resourceStrategy": "Use Umbral Ice to maintain safe pressure and hearts; control groups and convert excess defense into shatter opportunities.",
             "targetSwitch": {"areaMinimumTargets": 2, "preferControlledGroups": True}},
            {"id": "blm.thunder_weaver", "name": "雷脈游移", "jobIds": ["BLM"],
             "startingAbilityIds": ["thm.blizzard"], "preferredTags": ["thunder", "dot", "mobile", "polyglot"],
             "preferredFamilyIds": ["blackmagic.thunder.single", "blackmagic.thunder.area"],
             "abilityPriority": ["thm.thunder", "blm.thunder_iii", "blm.storm_conduction", "blm.mobile_weave", "blm.xenoglossy", "blm.high_thunder"],
             "burstPolicy": "situational", "resourceStrategy": "Generate Thunderhead through real stance transitions, refresh DoTs only when needed, use Polyglot during movement and avoid capping.",
             "targetSwitch": {"areaMinimumTargets": 3, "spreadDotsBeforeRefresh": True}},
        ],
    }
    audit = {
        "schemaVersion": 1, "sourceClientVersion": catalog["sourceClientVersion"],
        "officialReference": {"url": OFFICIAL, "observedPatchLabel": "7.5",
                              "use": "Mechanics and role reference; TC raw IDs/levels remain authoritative."},
        "schemaReference": {"repository": "https://github.com/xivdev/EXDSchema", "commit": SCHEMA_COMMIT,
                            "localAdaptation": sheets["Action"].adaptation},
        "sourceFiles": [source for sheet in sheets.values() for source in sheet.sources],
        "columnMappings": {name: sheet.columns for name, sheet in sheets.items()},
        "actions": audited, "traits": trait_rows,
        "limits": ["Animation/VFX payload playback and sound event bindings remain unverified.",
                   "Shared-name candidates do not prove job ownership and remain excluded.",
                   "Current official international guide does not establish the TC release patch number.",
                   "Display text strips encoded SeString tokens; raw bytes remain recorded."]
    }
    args.output.mkdir(parents=True, exist_ok=True)
    for filename, value in [("blackmage-v31.json", catalog), ("blackmage-source-audit.json", audit)]:
        (args.output / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"abilities": len(abilities), "sourceActionsAudited": len(audited),
                      "traitsAudited": len(trait_rows), "builds": len(catalog["builds"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
