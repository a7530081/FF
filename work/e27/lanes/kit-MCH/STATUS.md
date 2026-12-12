# kit-MCH STATUS

Lane: complete 機工士 (MCH, ClassJob 31) kit Lv30 -> 100 as data + gauge rules + level-bracketed automatic rotation specs.
Deliverable: `kit-MCH.patch` (11 NEW files, `git apply --check` from repo root: OK), `HOOKS.md`, `READY.md`. Main tree untouched (read-only git).

## What was run (engineering checks only, not client/human-play evidence)
- Scratch repo outside the tree = pristine `git ls-files` copy of src/Reimagined.{Combat,Domain,Geometry,Runs} + data/jobs, plus the patch files, then `tools/e28/mch_install.py` (hooks + data), private `--artifacts-path`, build 0 errors 0 warnings.
- `tests/Reimagined.MchKit.Checks` (MCH_SECONDS=60): **137/137 PASS** on the clean rebuild (pristine git src + data, patch files overlaid, installer run, 60 s simulated per case). Mode run: hooks APPLIED (there is no data-only mode; the data uses new gameplay keys).
- Path driven: `JobData.LoadManifest` (real validators E-pool-cond, E-grant-level, E-cast, E-recast, E-value, E-handler all pass) -> `RunService{OriginalKitRuns}` (ARC career Lv30 -> `jobquest.67232` -> UnlockJob MCH -> level grants -> EnterRun) -> `CombatWorld(SpecRotations:true)` auto-cast (SpecRotation.PlanSpecGcd/Ogcd, `outline-v1`).
- Per level 30,34,35,40,45,50,...,100 (30 levels) x ST boss and 4-target pack: owned set equals the sheet set (level + trait replacement + quest), resources within [0,max], no cancelled casts, only owned actions used, GCD gap >= 2.5 s (1.5 s only after overheated-family actions), own-recast uses <= charges + elapsed/recast (+15 s per Heat Blast on Gauss Round/Ricochet), overheated actions only inside a live 過熱 window, <= 5 per window, no early Hypercharge without 50 Heat / 超荷預備, determinism.
- Quest-gate states (host default `QuestLockInterim` is TRUE: RunService.cs:926, unplayable gate quests count as done; the explicit-grant checks use false): at Lv30/54/60/80/100 the same legality run passes with NO gate quests (interim off, ST + AoE), with interim on and no grants, and with only 67233. The spec lists keep unheated combo / Hot Shot fallbacks below the quest-locked entries, so the job keeps casting (>= 20 actions/60 s asserted).
- AoE: 4-mob pack >=12 m (Scattergun/Spread Shot) and a 6-mob crowd within 12 m at Lv72/90/100 asserting Bioblaster used and Auto Crossbow used when 過熱 occurs.
- Existing jobs unaffected (MEASURED): `tests/Reimagined.Combat.Checks` run on pristine git src vs the hooked tree gives identical output (114 pass, 2 fail in both; the 2 failures are missing local conversion-cache files in the scratch dir, same in both; only the timestamp line differs).
- Patch fidelity: `git apply` of kit-MCH.patch into an empty repo gives files identical (modulo CRLF from autocrlf) to the ones tested; `mch_install.py` second run leaves Kit.cs/Casting.cs/GameplayKeys.cs/manifest byte-identical (idempotent, MEASURED by md5).
- There is no separate opener list: the opener is the output of the per-bracket priority order (Hot Shot/Air Anchor, Drill, Chain Saw, Reassemble, Barrel Stabilizer, Hypercharge, Wildfire, ... as the conditions become true); `st`/`aoe`/`ogcd` are the only lists.
- Hypercharge discipline check: first Hypercharge without a prior Barrel Stabilizer needs >= 10 GCDs of heat (50 Heat at +5 per hit); no level escape.
- Hand-driven rule checks: heat +5/combo, battery +10 only from Lv40, combo potency 210 vs 100, Hypercharge costs 50 and gives 5 stacks, +20 potency single target, 1.5 s Heat Blast and Gauss/Ricochet -15 s, free Hypercharge once from 槍管加熱, Wildfire hit counting (100/hit, 240 from Lv78) and 起爆, Rook/Queen take whole gauge and strike at expiry / 超越 once, Drill+Bioblaster shared charges (1 -> 2 at Lv94), Chain Saw -> 掘地飛輪預備 from Lv96, 全金屬爆發預備 only at Lv100.

## MEASURED (local TC sheets, via data/jobs/generated/mch/*.json exported from named_tables)
- ClassJob 31 start level 30, unlock quest 67232; 44 Action rows (3 limit breaks, 6 role actions), 21 Trait rows (117,119,288-294,449-452,517,603-608,642,658); Status 2688/3149 過熱, 3864 超荷預備, 3865 掘地飛輪預備, 3866 全金屬爆發預備, 1323 野火, 1866 毒化衝擊.
- Quest-gated actions (Action.UnlockLink): 超荷 17209=67233, 高熱衝擊波 7410=67234, 車型浮游砲塔 2864=67235, 跳彈射擊 2890=67240, 自動連弩 16497=67242, 熱分裂彈 7411=67243, 策動 16889=67244, 鑽頭 16498=67246, 熱獨頭彈 7412=67248, 火焰噴射器 7418=68445.
- All potency, recast, cast, MP-less costs, charges, unlock levels are builder-asserted against the sheet (build_mch_kit.py aborts on mismatch); per-level text of every action is in `kit-inventory.json` (`ownedByLevel` 1-100).
- Names verbatim TC.

## INFERRED
- Heat and Battery maximum 100 (not in sheet text; web-informed); one 過熱 stack per Heat Blast; 超荷預備 consumed by the next Hypercharge; Queen/Rook strike scale linear over 50..100 battery (sheet text gives the range only); Rook/Queen only strike at expiry (no interval in local text); Barrel Stabilizer's free Hypercharge per Status 3864 text; Wildfire as a single-target self status with hit counter.

## OPEN
- Overheated GCD 1.5 s: web-informed (The Balance basic guide https://www.thebalanceffxiv.com/jobs/ranged/machinist/basic-guide/ : Hypercharge 50 Heat, 3 GCDs = 7.5 s, Wildfire with Hypercharge, Queen at 50-100 battery, do not Hypercharge with Chain Saw/Drill/Air Anchor <8 s left, AoE Scattergun 3+, Auto Crossbow 6+ ). Sheet Action recast says 2.5; Status 2688 text is an SeString without the number. Rotation ORDER only is web-informed; ids/potency/recast/cost/levels are local.
- Priority order inside brackets is web-informed, not a sim-optimised result.

## Engine gaps (cannot be expressed; approximated as noted)
1. Pets: Rook/Queen autonomous attacks (only the end strike is modelled); no pet actor/position/targeting.
2. Crit/direct hit: 整備's guaranteed crit and 全金屬爆發's are no-ops.
3. Cone/line AoE (Scattergun, Auto Crossbow, Bioblaster, Chain Saw): approximated as circles.
4. Channel/stationary (火焰噴射器): approximated as a DoT.
5. 武裝解除 effect, 策動 15% (Trait 607, Lv98), auto-attack-separate damage traits: not modelled.
6. Job start level 30: the MCH progression track starts at Lv1; `QuestCatalog.ClassJobIds` stops at NIN so quests 67232.. are not playable/mapped.
7. Ground targets, party buffs (策動 as party-wide effect), positional bonuses: not expressible; healer/tank role AI for companions: only `outline-v1` spec path exists for this DPS kit.
8. Overheated 1.5 s GCD is done by the new `overheatedGcdSeconds` key (hook), not a generic status-based GCD modifier.
