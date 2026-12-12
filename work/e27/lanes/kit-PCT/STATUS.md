# kit-PCT STATUS

Lane: the complete 繪靈法師 (PCT, ClassJob 42) kit from Lv1 to Lv100. It covers the data, the canvas/paint/palette rules, and level-bracketed automatic rotation specs.

Deliverable: `kit-PCT.patch` (11 NEW files; `git apply --check` from the repo root: OK), `HOOKS.md` and `READY.md`. The main tree is untouched apart from this lane folder (read-only git).

## What was run (engineering checks only; none of this is client or human-play evidence)
- Scratch repo outside the tree: a `git archive HEAD` copy of src/Reimagined.{Combat,Runs,Geometry}, data/jobs and the test projects. The lane stage files were overlaid, then `tools/e28/pct_install.py` ran (hooks + data). Builds used `work/engine_route/dotnet` with a private `--artifacts-path`: 0 errors, 0 warnings.
- `tests/Reimagined.PctKit.Checks` (PCT_SECONDS=60): **106/106 PASS** on a fresh rebuild after the last change (about 9 min).
  - Path: `JobData.LoadManifest` (the real validators E-pool-cond, E-grant-level, E-cast, E-recast, E-value, E-handler and the spec questLock/condition parsing all pass) -> `RunService{OriginalKitRuns}` (THM career Lv80 -> `jobquest.70390` -> UnlockJob PCT -> PCT levels -> EnterRun) -> `CombatWorld(SpecRotations:true)` auto-cast (RoleRotation outline-v1 -> SpecRotation.PlanSpecGcd/PlanSpecWeave).
  - Ownership: at 25 levels (1,5,10,15,20,25,30,35,45,50,54,60,70,74,80,82,84,86,88,90,92,94,96,98,100) the granted set equals the sheet set (Action.ClassJobLevel; no Action.UnlockLink rows exist).
  - Legality, ST boss plus a 4-mob pack at the same 25 levels (50 runs, 60 s each). Checked every tick:
    - only owned actions are used;
    - each action's prerequisites hold in the state before it: hue chain, 減色混合, paint, 色調反轉, canvases, creature order, portraits, hammer stack order from Lv86, 天星棱光預備;
    - every gauge stays within [0,max] and MP/HP stay in range;
    - no BLM element state appears (AF/UI/hearts/soul/polyglot/thunderhead);
    - no cancelled or fizzled casts;
    - the GCD gap is at least the previous GCD's sheet recast (2.5/3.3/4.0/6.0 s; x0.75 only for a GCD started under 繪靈幻景 + 星空構想);
    - each oGCD group's uses stay within charges + elapsed/recast;
    - at most 3 hammers per 重錘構想 and 3 subtractive spells per 減色混合; 隕星之黑 <= 減色混合; 天星棱光 <= 星空構想.
  - Client-timed player path (route_rotation's rules: MovementInterruptsHardcasts, OriginalLimitBreak, AutoAttacks, PendingIntent/ConfirmIntent) at Lv30/60/80/90/100: every intent is owned and confirmed, nothing is cancelled.
  - Shape checks:
    - Lv1: 火焰之紅 only. Lv15: 紅→綠→藍 chain.
    - Lv50: the prepull motifs are instant (cast-completed on the same tick); muses, hammers and 莫古利激流 all appear within 40 s.
    - Lv80: 星空構想, 減色混合 and the subtractive spells appear; no Lv90+ actions.
    - Lv86: 敲章→掠刷→拋光. Lv90: 隕星之黑. Lv92: 彩虹點滴. Lv96: claw/maw/fanged/馬蒂恩懲罰.
    - Lv100: 天星棱光 comes after 星空構想.
    - AoE uses the 中 chain from Lv25 and the subtractive II spells plus 神聖之白 at Lv90.
  - Hand-driven rule checks:
    - The hue chain; at Lv4 火焰之紅 can repeat.
    - Palette +25 from Lv60 only; paint +1 from Lv80 only.
    - 減色混合 costs 50, gives 3 stacks and blocks 火焰之紅.
    - MP 300/400.
    - Motifs: instant out of combat; in combat a 3.0 s cast and 4.0 s GCD.
    - Creature cycle and portraits at Lv30 and Lv96. Living muse charges 2 (Lv95) and 3 (Lv96).
    - 重錘構想: combat-only, 3 stacks, order from Lv86, 1→2 charges at Lv86.
    - Lv100 星空構想: +5% damage (measured on 火焰之紅), free 減色混合 with 減色混合預備, 5 stacks of 繪靈幻景 with a 0.75 cast and GCD, 彩虹點滴效果提高 after 5 spells, instant 彩虹點滴, and 天星棱光 once.
    - Lv81 has no 繪靈幻景; Lv91 has no 彩虹點滴效果提高.
    - 色調反轉 from Lv90 only; 神聖之白 and 隕星之黑 are exclusive.
    - 坦培拉塗層 shield is 20% max HP, replaced by 油性坦培拉塗層. 速塗 dashes 15 m; 速塗 status from Lv84.
  - Determinism across two runs.
  - Long pass (PCT_SECONDS=300) at Lv70/82/90/100 (ST + AoE) and client-timed Lv100, plus all rule/shape checks at 300 s: 31/31 PASS (before the stall check was added). The same auto/client subset was rerun with the stall assertion (at least secs/16 actions in the last quarter): 9/9 PASS (auto Lv70/82/90/100 ST+AoE, client-timed Lv100). The final code (stall check + engine InCombat) passes the full 60 s suite 106/106. This covers a second 星空構想 cycle (120 s recast), the in-combat 星空彩繪 repaint, living-muse recharge and MP over 5 min.
  - Composition with kit-MCH (MEASURED): both patches applied to one scratch tree. Installing in either order (mch then pct, pct then mch) succeeds; `pct_install.py --check` is OK afterwards; PctKit and MchKit checks both build with 0 warnings and 0 errors. In the pct-first tree, MchKit (MCH_SECONDS=30) passes 137/137. In the mch-first tree, the PctKit subset (data, owned_lv100, rule_*, auto_lv100) passes 19/19.
- Existing jobs are unaffected (MEASURED: pristine vs hooked tree, same scratch).
  - `tests/Reimagined.Combat.Checks`: identical results (114 pass, 2 fail in both, read from the JSON summary of each run). The two failures are local config/conversion-cache files missing from the scratch copy.
    - Before the RoleRotation hook and the family fix, `auto_weaves_fit_one_lock_window...` failed in the hooked tree ("PCT: only 0" weaves in outline mode). The 10th hook (outline fallback paints motifs) and per-action families fixed it, and the check now passes.
  - `tests/Reimagined.JobEngine.Checks`: identical except two NEW passing lines, `scripted_fight_pct_lv80/lv50_solo_and_with_companions` (55 pass, 2 fail vs 53/2; the same 2 failures in both).
  - `Runs.Checks` / `JobQuests.Checks` crash identically in both trees on files missing from the scratch copy (not evidence either way).
- Patch fidelity: `git apply` into an empty repo gives 11 files byte-identical to the tested ones (the builder copy equals the lane `build_pct_kit.py`). The installer's second run reports "none (already applied)". `pct_install.py <main repo> --check`: all 10 anchors present exactly once in the current main tree (read-only).
- Not run, by instruction: `work/e14/run-suites.sh`, `tools/suite/run.py` and `tools/suite/tests/route_rotation` (route_rotation only iterates starting classes, so PCT is not in it).

## MEASURED (local TC sheets)
Sources: `data/jobs/generated/pct/*.json` exported from named_tables, plus raw Action rows read with tools/job_audit/local_excel.py.
- ClassJob 42: StartingLevel 80, unlock quest 70390, soul crystal 41455, LB 203/204/34867.
- 51 Action rows: 42 catalog abilities (37 job actions + 5 role actions), 3 limit breaks, and 6 hotbar containers (34689/35347/34690/35348/34691/35349, text 「該技能設置到快速鍵時會變為不同的技能」).
- 18 Trait rows (537-546, 643, 644, 670-672, 676-678).
- No Action.UnlockLink: no quest-gated PCT action; every row is learned by level. ReplaceAction row 21 has no trait-based replacement.
- The builder asserts every copied number against the sheet export and aborts on mismatch: potency at the grant level plus levelBindings for later brackets (E-value), cast, recast/GCD, charges and their level steps (Lv86 Striking 2; Lv96 living muses 3), cooldown groups and unlock levels.
- Durations come from the action text: 乙太色調 30 s, 重錘連擊 30 s, 星空構想 20 s, 減色混合預備 30 s, 繪靈幻景 30 s, 彩虹點滴效果提高 30 s, 天星棱光預備 20 s, 坦培拉 10 s, 速塗 5 s.
- Stack counts: Status 3674 減色混合 3, 3680 重錘連擊 3, 3688 繪靈幻景 5.
- Raw cost columns: PrimaryCostType 96/92 values 3/4; type 94 bits 1/2/4/8/16/32 on the muses; type 95 values 0/1 on the portraits; 91 = 50 on 減色混合; SecondaryCostType 46/32 with values 3691/3674/3681. They are recorded in `kit-inventory.json` `rawSheetCostColumns`.
- Names are verbatim TC: actions, traits and statuses are taken from the exports and asserted for the key statuses.

## INFERRED
- MP cost = raw cost value x 100: 300 for the RGB/中 RGB/Holy family, 400 for the CYM/中 CYM/Comet family. Gamer Escape also lists 300 MP for Fire in Red and 400 MP for Blizzard in Cyan (https://ffxiv.gamerescape.com/wiki/Fire_in_Red, .../Blizzard_in_Cyan). This is web cross-check only; the value comes from the local column.
- Cost type 94 read as canvas bits, 95 as portrait index, Secondary 32/46 as "status present/absent", and 42 as "in combat". The canvases are modelled as ordinal gauges (creatureCanvas 1-4, creatureNext, portrait 1/2, weaponCanvas, landscapeCanvas).
- Hammer stack mapping: Stamp at 3, Brush at 2, Polishing at 1 (from Lv86). The sheet gives the order and the 3 stacks only.
- 減色混合 / 色調反轉 have no duration in the local text, so they are modelled as lasting until spent (3600 s).
- 1 white paint per 神聖之白 / 隕星之黑: the text says it consumes paint but the 92 cost column is the MP.
- Starry Muse's party +5% is applied to the caster's party within 30 m (the text says 自身和周圍隊員).

## OPEN
- Palette gauge maximum 100: not in the local text. It is web-informed from The Balance basic guide (https://www.thebalanceffxiv.com/jobs/casters/pictomancer/basic-guide/ : palette max 100, the basic combo gives 25 palette + 1 White Paint, Subtractive needs 50 or the Starry Muse free use, White Paint max 5, prepare Striking/Starry/Wing-Maw before the 2-min, motifs in downtime, Hyperphantasia's five spells then instant Rainbow Drip). That page is for 7.4 and some Black Paint details differ; the local 7.3 text wins.
- 彩虹點滴效果提高's shortened recast: the text says 縮短 with no number, so the sheet 6.0 s GCD is kept.
- Rotation ORDER is web-informed (The Balance), not sim-optimised. Ids, potency, cast, recast, cost and levels are local. There is no separate opener list: the opener is the per-bracket priority output (prepull motifs, then muses, hammers and 星空構想 as conditions become true).
- The hotbar containers (動物彩繪 etc.) are not-applicable. The original client is assumed to send the specific row id; this is unverified in the client.
- All of the above is engine-side; nothing is shown in the client. Display of canvases and the gauge in the original client is not verified.

## Engine gaps (cannot be expressed; approximated as noted)
1. No aspect typing: the engine's `element` fire/ice/thunder strings drive the BLM element engine (AF/UI, Thunderhead). Every PCT spell is therefore `unaspected`; the sheet aspect is kept only in kit-inventory.
2. 藝術空間 is a ground zone in TC (星空構想's art space; 繪靈幻景 works only inside it). It is approximated by the caster's own 星空構想 status (`effectRequiresStatus`), so there is no ground-target or zone geometry.
3. No pets/summons: living muses and portraits are modelled as instant oGCD attacks with no creature actor or positioning.
4. Guaranteed critical + direct hit on the hammers (必定暴擊並且直擊): there is no crit/DH model.
5. Line AoE (彩虹點滴, 莫古利激流, 馬蒂恩懲罰) is approximated as a 5 m circle around the target with reduced secondary damage.
6. Shield-break cooldown refunds (坦培拉 -60 s, 油性 -30 s when fully absorbed) are not modelled.
7. 速塗 has no facing model: it dashes along the move input or toward the target. The speed buff is a status only, with no movement-speed hookup.
8. Action-replacement slots: there are no hotbar container ids. The specific rows are separate abilities, and the condition atoms stand in for the button states.
9. The condition grammar has no stack-count atom (`status.self:X stacks==n`); the spec relies on the action's own gate (pctRequiresStacks).
10. Job start level 80 is not modelled: the PCT track starts at Lv1, so sub-80 brackets are level-sync/engine-only. `QuestCatalog.ClassJobIds` stops at NIN, so quest 70390 is not mapped to a playable quest.
11. Role logic for AI companions: PCT is a damage job, so no healer/tank logic is needed. Party-buff awareness (holding 星空構想 for party burst windows) and party shield targeting are absent; 油性坦培拉塗層 is applied to allies in 30 m.
12. Traits 670/671 (skill effect 1.1x/1.3x) apply to every ability, including auto-attacks (TC excludes auto-attacks).
13. route_rotation's R4 (GCD gap >= sheet recast) would conflict with 繪靈幻景's legal -25% if PCT were ever added there; this lane's checker allows x0.75 only under the status.
14. Without the SpecRotations rule (the default `CombatRules`), the generic outline loop plays a reduced kit. The 10th hook only paints motifs; subtractive/holy/comet logic needs the spec.
