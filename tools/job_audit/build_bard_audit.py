"""Reconcile the installed TC PvE bow kit with the TC job guide and V3.1 designs."""
import argparse
import json
from pathlib import Path

from local_excel import read_sheet

PROJECT = Path(__file__).resolve().parents[2]
OFFICIAL = "https://www.ffxiv.com.tw/web/intro/guide/battle/bard/"

# Links point to source Action rows. Related skills may be alternate spenders,
# feeders or buffs; only an explicit upgrade replaces the original permanently.
GROUPS = {
    "active": {
        97: ("single-filler", [], "Single-target opener. Trait 17 enables Hawk's Eye at level 2."),
        100: ("poison-dot", [], "Track remaining poison separately per target and caster."),
        106: ("cone-filler", [], "Directional pack attack. Trait 283 adds Hawk's Eye at level 25."),
        110: ("charged-arrow", [117], "Single-target charge spender sharing recast with Rain of Death."),
        113: ("wind-dot", [], "Wind damage has an independent timer and stacks with poison."),
        117: ("area-charge", [110, 36975], "Area alternative consuming the same charge pool."),
        3558: ("song-trigger", [114, 116, 3559], "After trait 169, trigger the active song effect on hit."),
        3560: ("dot-refresh", [100, 113, 7406, 7407], "Refresh the user's existing bites on this target."),
        3562: ("single-burst", [], "Direct single-target burst on its own cooldown."),
    },
    "conditional": {
        98: ("single-proc", [97, 107], "Spend Hawk's Eye or Barrage on one target."),
        36974: ("area-proc", [106, 107], "Alternate area spender for Hawk's Eye or Barrage."),
        7404: ("pitch", [3559], "Spend one to three stacks during Wanderer's Minuet."),
        16496: ("soul-voice", [114, 116, 3559], "Consume the whole Soul Voice gauge from 20 points."),
        25784: ("soul-followup", [16496], "Temporary follow-up after Apex Arrow spends at least 80."),
        36976: ("barrage-followup", [107], "Available in the Resonant Arrow Ready window."),
        36977: ("finale-followup", [25785], "Damage depends on the previous Finale's coda count."),
    },
    "evolution": {
        7406: ("poison-dot", [100], "Upgrade Venomous Bite while retaining its timer family."),
        7407: ("wind-dot", [113], "Upgrade Windbite while retaining its timer family."),
        7409: ("single-proc", [98], "Upgrade Straight Shot and preserve its proc requirement."),
        16494: ("area-proc", [36974], "Upgrade the area proc without replacing the single-target spender."),
        16495: ("single-filler", [97], "Upgrade Heavy Shot and its proc generation."),
        25783: ("cone-filler", [106], "Upgrade Quick Nock while preserving its cone."),
        36975: ("charged-arrow", [110], "Upgrade Bloodletter, retaining shared charges with Rain of Death."),
    },
    "job-core": {
        114: ("song-ballad", [110, 117, 36975], "Song procs accelerate the shared arrow recast."),
        116: ("song-paeon", [], "Song procs increase haste up to four stacks."),
        3559: ("song-minuet", [7404], "Song procs accumulate spendable Pitch Perfect stacks."),
    },
    "burst": {
        101: ("self-burst", [], "Self damage window."),
        107: ("barrage", [98, 7409, 36974, 16494], "Grants an alternate proc condition and modifies its spender."),
        118: ("party-burst", [], "Party direct-hit window."),
        25785: ("coda", [114, 116, 3559], "Requires a coda and scales with distinct songs represented."),
    },
    "tactical": {
        112: ("retreat", [], "Manual backward movement gated by bind and target."),
        3561: ("cleanse", [], "Cleanse a removable debuff or prevent the next one."),
        7405: ("mitigation", [], "Party mitigation window."),
        7408: ("healing-received", [], "Increase healing received in the party."),
        7541: ("self-heal", [], "Restore own HP."),
        7548: ("knockback", [], "Avoid eligible displacement during its protection window."),
        7551: ("interrupt", [], "Requires an interruptible cast."),
        7553: ("bind", [], "Bind a susceptible target."),
        7554: ("heavy", [], "Slow a susceptible target."),
        7557: ("travel", [], "Movement boost outside combat."),
    },
}


def build(root):
    schemas = Path(__file__).parent / "schemas"
    sheets = {name: read_sheet(root, name, schemas) for name in
              ("Action", "Trait", "ClassJobCategory", "ActionTimeline", "TraitTransient")}
    actions = sheets["Action"].rows
    categories = sheets["ClassJobCategory"].rows
    jobs = read_sheet(root, "ClassJob", row_ids={5, 23})
    limits = {jobs.rows[23][f"Column{i}"] for i in (28, 29, 30)}
    plans = {i: (kind, *data) for kind, group in GROUPS.items() for i, data in group.items()}
    for i in limits:
        plans[i] = ("limit", "party-limit", [], "Shared party meter, outside ordinary run offers.")

    def relevant(row):
        category = categories[row["ClassJobCategory"]]
        return row["ClassJob"] in (5, 23) or (category["BRD"] and
               (row.get("IsRoleAction") or row["ClassJobCategory"] in (24, 50)))

    expected = {i for i, r in actions.items() if relevant(r) and not r["IsPvP"]} | limits
    if expected != set(plans):
        raise ValueError(f"Unreconciled ARC/BRD rows: {sorted(expected ^ set(plans))}")
    descriptions = read_sheet(root, "ActionTransient", row_ids=expected)
    names = {actions[i]["Name"] for i in expected}
    records, exclusions = [], []
    for i, r in actions.items():
        if i not in expected:
            if relevant(r) or r["Name"] in names:
                exclusions.append({"id": i, "name": r["Name"], "reason": "PvP" if r["IsPvP"]
                                   else "same-name row without player kit eligibility"})
            continue
        kind, family, related, handling = plans[i]
        if not set(related) <= expected:
            raise ValueError(f"Unknown relation in Action {i}")
        icon = r["Icon"]
        def timeline(key):
            return {"id": r[key], "key": sheets["ActionTimeline"].rows.get(r[key], {}).get("Key", "")}
        localized = descriptions.rows.get(i, {})
        description = localized.get("Column0", "")
        # Conditional tooltips include nested SeString expressions. Keep their
        # original bytes rather than publishing damaged text as a readable rule.
        tooltip = ({"sourceDescriptionSeStringHex": localized["Column0RawHex"]}
                   if "\ufffd" in description or any(ord(c)<32 and c not in "\r\n\t" for c in description)
                   else {"sourceDescription": description})
        records.append({"id": i, "name": r["Name"], "level": r["ClassJobLevel"],
                        "classJob": r["ClassJob"], "category": r["ClassJobCategory"],
                        "disposition": kind, "family": family, "relatedActions": related,
                        "design": handling, **tooltip,
                        "unlockLink": r["UnlockLink"], "nativeRange": r["Range"], "effectRange": r["EffectRange"],
                        "castType": r["CastType"], "cast100ms": r["Cast100ms"], "recast100ms": r["Recast100ms"],
                        "icon": f"ui/icon/{icon//1000*1000:06}/{icon:06}.tex",
                        "animationEnd": timeline("AnimationEnd"), "hitTimeline": timeline("ActionTimelineHit"),
                        "castTimelineRow": r["AnimationStart"], "castVfxRow": r["VFX"]})
    traits = [{"id": i, "name": r["Name"], "level": r["Level"],
               "description": sheets["TraitTransient"].rows.get(i, {}).get("Description", ""),
               "disposition": "permanent-trait"} for i, r in sheets["Trait"].rows.items()
              if r["ClassJob"] in (5, 23) or i == 642]
    return {"reference": OFFICIAL, "referenceDate": "2026-09-29", "client": "2026.11.05.0000.0000",
            "scope": "PvE design mappings. Playback and playable availability are verified separately.",
            "actions": records, "traits": traits, "excludedCandidates": exclusions,
            "sources": {sheet.name: sheet.sources for sheet in [*sheets.values(), jobs, descriptions]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--tables", type=Path, default=Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
    parser.add_argument("--output", type=Path, default=PROJECT / "data/jobs/bard-source-audit.json")
    args = parser.parse_args()
    args.output.write_text(json.dumps(build(args.tables), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
