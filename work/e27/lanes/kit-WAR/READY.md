# READY kit-WAR (lane E28)

Verdict: READY AS A SWITCHED, INERT PATCH. Data + rules load and pass the lane's engineering checks (all levels 30..100 with every gate quest, 1 and 3 targets, plus a no-quest control) behind `OF_E28_KIT_WAR=1` with six one-line hooks. Not client-verified, not human-playtested; the original client caps at Lv50 until `blk-level-cap` lands.

Patch: `work/e27/lanes/kit-WAR/kit-WAR.patch` (14 new files, `git apply --check` OK from the repo root at HEAD d416723e; applied alone it builds with 0 warnings and changes nothing: the test project then reports 0 hooks and skips the engine checks).
Switch: environment variable `OF_E28_KIT_WAR=1` (default off) plus the hooks in `HOOKS.md` (3 lines in JobData.cs, 2 in Kit.cs, 1 in Casting.cs, all marked `// E28 kit-WAR hook`).

## What it unblocks
- A complete WAR 戰士 kit from MRD Lv1 to WAR Lv100 from local sheets: 13 new rule abilities (裂石飛環, 地毀人亡, 原初的解放, 混沌旋風, 狂魂, 群山隆起, 蠻荒崩裂, 原初的怒震, 盡毀, 擺脫, 原初的勇猛, 原初的血氣, 戮罪), the Inner Release cost waiver / stack rules / 戰嚎 cooldown cut / level-gated statuses in `WarriorGauges.cs`, and 24 level-bracketed automatic rotation specs (ST + AoE, opener recorded in `openers.json`) preserving the beast-gauge / Inner Release / Surging Tempest identity.
- A reusable pattern for the other tank kits (e28Rules block in kit data + one hook set).
- Starting bracket: MRD Lv1-29 spec and WAR Lv30-49 reuse the rotation-MRD lists (see conflicts).

## Conflicts / ordering with other lanes
- `JobData.cs` hook region: the same three anchors are used by rotation-MRD / rotation-GLA / rotation-ARC / rotation-THM overlay hooks; hook 3 (spec path) must come AFTER rotation-MRD's `OF_MRD_CLASS_SPEC` line so this lane wins for WAR/MRD when its own switch is on. Both switches off = current behaviour.
- rotation-MRD `spec-rotations-class/war.json` (Lv30-49) and MRD Lv1-29: reused verbatim; if rotation-MRD is integrated first this lane only supersedes it for Lv50-100 plus the same lists (the lists are the same bytes; the test runs Lv30-45 with them).
- c5-hw/sb/shb/ew/dt-jobs: each defines WAR inventory rows (`e27-*-abilities/WAR.json`); every action id in them (22 ids total) is also in this lane's inventory except 418-421 and 505 in c5-ew (not WAR kit actions in this sheet export: INFERRED role/limit-break rows); no data overlap in files, so no apply conflict. Their level-bracketed ability lists should be read from `inventory.json` once this lane is integrated, to avoid two sources of truth.
- `blk-level-cap`: the rules cap is 100 but the original-client front caps at 50 (blk-level-cap HOOKS A1-A8); above Lv50 the kit is rules-level only until that lane is integrated.
- `data/jobs/curated/war.json` / `war.kit.json` / `spec-rotations/war.json` are replaced in memory (not on disk) by the e28 copies when the switch is on; any other lane editing those files must be re-diffed after integration (`build_e28_kit_war.py` regenerates from the generated sheet export).
- Not for `run-suites.sh`: a full 45 s sweep takes about 2 min per case (use `E28_LEVELS` / `E28_SECONDS` to select).

## Known open items (details in STATUS.md)
OPEN: crit/direct-hit model (Inner Release x1.5 mirrors the berserk placeholder), beastGauge client packet layout, AoE target threshold tuning (3 vs the guide's 4), AI tank role logic, 擺脫 shield scaling, 戮罪/復仇 mitigation statuses, level-gated `applyStatus` and status-stack conditions as engine features.
