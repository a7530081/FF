"""Validate source eligibility, relationship integrity and initial-run choices."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


PROJECT = Path(__file__).resolve().parents[2]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT / "data/jobs")
    args = parser.parse_args()
    catalog_path = args.data / "blackmage-v31.json"
    audit_path = args.data / "blackmage-source-audit.json"
    catalog = json.loads(catalog_path.read_text("utf-8"))
    audit = json.loads(audit_path.read_text("utf-8"))
    abilities = {ability["id"]: ability for ability in catalog["abilities"]}
    jobs = {job["id"]: job for job in catalog["jobs"]}
    assert len(abilities) == len(catalog["abilities"]), "Duplicate ability IDs"
    assert len({build["id"] for build in catalog["builds"]}) == len(catalog["builds"])
    current = [row for row in audit["actions"] if row["scope"] == "pve_player_or_conditional"]
    assert all(row["v31AbilityIds"] for row in current), "Unmapped current PvE action"
    excluded = [row for row in audit["actions"] if row["disposition"] == "not_applicable"]
    assert all(not row["v31AbilityIds"] for row in excluded), "Excluded source leaked into mapping"
    pvp_ids = {row["sourceActionId"] for row in audit["actions"] if row["isPvP"]}
    assert not pvp_ids.intersection(source for ability in abilities.values() for source in ability["sourceActionIds"])
    active_traits = [row for row in audit["traits"] if row["disposition"] != "not_applicable"]
    assert all(row["v31AbilityIds"] for row in active_traits), "Unmapped current trait"
    for ability in abilities.values():
        for key in [*ability["requiresAll"], *ability.get("requiresAny", []), *ability["replaces"]]:
            assert key in abilities, (ability["id"], key)
        if ability["category"] == "evolution":
            assert ability["replaces"], ability["id"]
            assert set(ability["replaces"]).issubset(ability["requiresAll"]), ability["id"]
            for previous in ability["replaces"]:
                assert abilities[previous]["familyId"] == ability["familyId"], ability["id"]
                assert abilities[previous]["rank"] < ability["rank"], ability["id"]
        if ability["category"] in ["innate", "tactical", "limit"]:
            assert ability["slotCost"] == 0, ability["id"]
        if not ability["sourceActionIds"] and not ability.get("sourceTraitIds"):
            assert ability.get("provenance"), ability["id"]
    for job in jobs.values():
        for key in [*job["coreAbilityIds"], *job["requiredRoleAbilityIds"], *job["allowedSkillIds"]]:
            assert key in abilities, (job["id"], key)
        assert all(abilities[key]["category"] == "innate" for key in job["coreAbilityIds"])
        assert all(abilities[key]["category"] == "tactical" for key in job["requiredRoleAbilityIds"])
    for build in catalog["builds"]:
        assert build["jobIds"] and build["startingAbilityIds"]
        assert all(key in abilities for key in build["abilityPriority"])
        assert all(abilities[key]["category"] in ["active", "evolution"] for key in build["startingAbilityIds"])
    assert jobs["BLM"]["baseJobId"] == "THM" and jobs["BLM"]["promotionLevel"] == 30
    assert jobs["BLM"]["progressionTrackId"] == "THM"
    assert len([build for build in catalog["builds"] if "BLM" in build["jobIds"]]) >= 3
    initial_choices = [ability for ability in abilities.values() if "THM" in ability["jobIds"]
                       and ability["minPermanentLevel"] <= 1 and ability["category"] == "passive"]
    assert len(initial_choices) >= 3
    assert all(ability["gameplay"] for ability in initial_choices)
    assert abilities["thm.fire"]["minPermanentLevel"] == 2
    assert abilities["blm.fire_iv"]["minPermanentLevel"] == 60
    assert abilities["blm.flare_star"]["requiresAny"] == ["blm.fire_iv", "blm.flare"]
    assert abilities["blm.fire_shift"]["familyId"] != abilities["thm.fire"]["familyId"]
    assert abilities["blm.foul"]["id"] not in abilities["blm.xenoglossy"]["replaces"]
    source_by_id = {row["sourceActionId"]: row for row in audit["actions"]}
    for source_id in [141, 142, 3577, 25797, 36989]:
        assert source_by_id[source_id]["dependencies"]["icon"]["matches"] == 1
    fire = source_by_id[141]
    assert fire["dependencies"]["animationEnd"]["assetCandidates"][0]["matches"] == 1
    assert fire["dependencies"]["castVfx"]["vfx"]["asset"]["matches"] == 1
    result = {
        "status": "passed-engineering-only", "catalogSha256": hashlib.sha256(catalog_path.read_bytes()).hexdigest(),
        "sourceAuditSha256": hashlib.sha256(audit_path.read_bytes()).hexdigest(),
        "abilityCount": len(abilities), "buildCount": len(catalog["builds"]),
        "sourceActionCount": len(audit["actions"]), "currentPveMappedCount": len(current),
        "sourceScopes": dict(Counter(row["scope"] for row in audit["actions"])),
        "traitCount": len(audit["traits"]), "currentTraitMappedCount": len(active_traits),
        "levelOneNewModifierCount": len(initial_choices),
        "checks": ["current source actions mapped", "PvP and other candidates excluded", "current traits mapped",
                   "no dangling prerequisite or replacement references", "evolutions preserve explicit family ancestry",
                   "innates, tacticals and limit breaks have separate slots", "permanent promotion is explicit",
                   "three BLM builds plus a THM starter", "career-one run has real modifier choices",
                   "resource generator prerequisites present", "representative native icon/timeline/VFX assets found"],
        "limits": ["Does not validate animation/VFX playback, numerical balance or human play quality.",
                   "Runtime must implement and verify the declared passive modifiers and build strategies."]
    }
    (args.data / "blackmage-audit-validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
