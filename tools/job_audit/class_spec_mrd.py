"""MRD 斧術士 / WAR 戰士 class spec rotation, Lv1-50 (E27 lane rotation-MRD).

Reads the generated spec rotations (data/jobs/spec-rotations/{mrd,war}.json, tools/job_audit/spec_rotations.py output, never edited)
and writes data/jobs/spec-rotations-class/{mrd,war}.json: the same file with the Lv1-50 brackets corrected from the TC 7.3 Action
tooltips (data/jobs/generated/war/actions.json parsed.levelBrackets). Brackets above Lv50 are copied unchanged (oracle dropped:
SpecBracket does not read it). Inert until JobData.LoadManifest prefers spec-rotations-class/<job>.json (one-line hook, see the lane
STATUS.md). Re-run after spec_rotations.py regenerates the source files.

Potencies per GCD (MEASURED, TC Action rows via data/jobs/generated/war/actions.json):
  31 重劈 150 | 37 凶殘裂 100, combo after 31: 250 | 42 暴風斬 100, combo after 37: 380 (Lv26) | 45 暴風碎 100, combo after 37: 380 +
  戰場風暴 (dmg +10 %, 30 s, extend +30 s, cap 60 s) (Lv50) | 41 超壓斧 110 to every enemy around self (5 m, Lv10) |
  16462 秘銀暴風 100, combo after 41: 140, combo grants 戰場風暴 (Lv40-73, quest 66587) | 49 原初之魂 330, 50 獸魂 (Lv35, quest 66586) |
  51 鋼鐵旋風 160 around self, 50 獸魂 (Lv45, quest 66589). Beast gauge gains before Lv74: 凶殘裂 +10 and 暴風斬 +20 from Lv35
  (trait 249 獸魂, WAR only), 暴風碎 +10 (Lv50); 超壓斧 / 秘銀暴風 grant none below Lv74 (tooltips).

Breakpoints (INFERRED: arithmetic on the potencies above, one GCD = 2.5 s for every listed weaponskill, recast100ms 25):
  Lv10-25  single-target combo average (150+250)/2 = 200 per GCD; 超壓斧 at n targets = 110 n -> n >= 2 (220 > 200).
           Inside the AoE list 凶殘裂 after 重劈 (250) still beats 超壓斧 at n = 2 (220), not at n >= 3 (330).
  Lv26-39  combo average (150+250+380)/3 = 260 -> n >= 3 (330 > 260). 暴風斬 after 凶殘裂 (380) beats 超壓斧 until n >= 4 (440).
  Lv40-49  (WAR, quest 66587) 超壓斧 -> 秘銀暴風 average (110+140)/2 n = 125 n, x1.1 with 戰場風暴 kept up by 秘銀暴風 = 137.5 n;
           the single-target chain has no 戰場風暴 source before Lv50 -> n >= 2 (275 > 260), only when 秘銀暴風 is owned
           (can_use); without the quest a pair keeps the single-target chain. 鋼鐵旋風 160 n vs 原初之魂 330: n >= 3.
  Lv50     single-target chain keeps 戰場風暴 (暴風碎): 260 x1.1 = 286 > AoE 275 at n = 2 -> n >= 3.
  MRD (class) at Lv40-50 has no 秘銀暴風 (WAR only, ClassJobCategory 22): stays n >= 3.
  Every AoE list ends in an entry that always fires, so the legacy planner fallback (SpecRotation.cs) is never reached from it.
Solo Lv4-5: the generated solo list held 重劈 only; 凶殘裂 after 重劈 (250) strictly beats 重劈 (150), so the solo list is dropped
  (the party single-target list is used).
"""
import copy
import json
import sys
from pathlib import Path

TOP = 50


def entry(do, when, action, quest=0):
    e = {"do": do, "when": list(when), "basis": "class-spec-mrd", "action": action}
    if quest:
        e["questLock"] = quest
    return e


HS = entry("mrd.heavy_swing", [], 31)
MAIM = entry("mrd.maim", ["combo.last:mrd.heavy_swing"], 37)
MAIM_PAIR = entry("mrd.maim", ["combo.last:mrd.heavy_swing", "enemies.near.target(5)<3"], 37)
SP = entry("war.storm_path", ["combo.last:mrd.maim"], 42)
SE = entry("mrd.storm_eye", ["combo.last:mrd.maim", "status.self:戰場風暴 remaining<=15", "level>=50"], 45)
OP = entry("mrd.overpower", [], 41)
OP3 = entry("mrd.overpower", ["enemies.near.target(5)>=3"], 41)
OP4 = entry("mrd.overpower", ["enemies.near.target(5)>=4"], 41)
# n = 2 only pays with the 秘銀暴風 follow-up (quest 66587): without it the pair keeps the single-target chain.
OP_MT = entry("mrd.overpower", ["can_use:war.mythril_tempest"], 41)
MT = entry("war.mythril_tempest", ["combo.last:mrd.overpower"], 16462, 66587)
SC = entry("war.steel_cyclone", ["gauge:beastGauge>=50", "enemies.near.target(5)>=3"], 51, 66589)
IB_CAP = entry("war.inner_beast", ["gauge:beastGauge>=81", "combo.last:mrd.maim"], 49, 66586)


def aoe_list(job, lo):
    """AoE priority (list used when enemies within 5 m of the target >= aoeMinTargets). Returns (aoeMinTargets, list)."""
    war = job == "WAR"
    if lo < 10:
        return None, None  # keep generated (no AoE action before 超壓斧 Lv10)
    if lo < 26:
        return 2, [OP3, MAIM, OP]
    if lo < 40 or not war:
        gauge = [IB_CAP] if war and lo >= 35 else []
        se = [SE] if lo >= 50 else []
        return 3, [OP4] + gauge + se + [SP, OP]
    if lo < 50:
        sc = [SC] if lo >= 45 else []
        return 2, sc + [MT, OP4, IB_CAP, SP, MAIM_PAIR, OP3, OP_MT, MAIM, HS]
    return 3, [SC, MT, OP4, SE, IB_CAP, SP, OP]


def rewrite(generated_path, job):
    data = json.loads(Path(generated_path).read_text(encoding="utf-8"))
    out = copy.deepcopy(data)
    out["rule"] = "e27-class-spec-mrd-v1"
    out["note"] = ("tools/job_audit/class_spec_mrd.py: Lv1-50 brackets corrected from TC 7.3 Action tooltips (potency breakpoints, "
                   "see the script header); above Lv50 copied from data/jobs/spec-rotations/" + job.lower() + ".json. Do not edit by hand.")
    changes = []
    for b in out["brackets"]:
        b.pop("oracle", None)
        lo = b["fromLevel"]
        if lo > TOP:
            continue
        if lo == 4 and b.get("solo"):
            b["solo"] = None
            changes.append(f"{lo}-{b['toLevel']} solo: dropped (重劈-only list; 凶殘裂 combo 250 > 重劈 150)")
        n, lst = aoe_list(job, lo)
        if lst is not None:
            if b.get("aoeMinTargets") != n:
                changes.append(f"{lo}-{b['toLevel']} aoeMinTargets {b.get('aoeMinTargets')} -> {n}")
            before = [e["do"] + "?" + "&".join(e["when"]) for e in b["aoe"]]
            b["aoeMinTargets"] = n
            b["aoe"] = copy.deepcopy(lst)
            after = [e["do"] + "?" + "&".join(e["when"]) for e in b["aoe"]]
            if before != after:
                changes.append(f"{lo}-{b['toLevel']} aoe: " + " , ".join(after))
        b["source"] = (b.get("source") or "") + " + tools/job_audit/class_spec_mrd.py (TC 7.3 Action tooltip potencies)"
    return out, changes


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "data/jobs/spec-rotations-class"
    dest.mkdir(parents=True, exist_ok=True)
    for job in ("MRD", "WAR"):
        out, changes = rewrite(root / "data/jobs/spec-rotations" / (job.lower() + ".json"), job)
        text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
        (dest / (job.lower() + ".json")).write_bytes(text.encode("utf-8"))
        print(job, len(changes), "bracket changes")
        for c in changes:
            print("  ", c)


if __name__ == "__main__":
    main()
