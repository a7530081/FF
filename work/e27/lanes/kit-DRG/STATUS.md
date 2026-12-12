# E28 patch lane kit-DRG: DRG 龍騎士 complete kit Lv1-100 (automatic rotation, AI companions on the same path)

Patch lane. The only main-tree write is this folder. All builds and runs were in a scratch copy outside the repo
(`%TEMP%/claude/s/190163945200/scratchpad/drg/tree`, made with `git archive HEAD` of src, data/jobs, the host quest/item files and the
route_rotation suite). Headless engineering evidence only: nothing here shows client display, client behaviour or human play.
Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Deliverables
| file | what |
|---|---|
| `kit-DRG.patch` | 10 NEW files, modifies nothing. `git apply --check` from the repo root: OK (HEAD 312b42e2, 2026-12-13). Applied into an empty git repo: content identical to the stage (EOL only, core.autocrlf=true). sha256 c4729444…c342 |
| `HOOKS.md` | nine one-line hooks (H1-H9) with anchors; `apply_hooks.py <root> [--check]` applies/checks them (check against the main tree: all nine anchors found exactly once, nothing written) |
| `build_kit.py` | regenerates every data file from data/jobs/generated/{lnc,drg} + the current lancer-starter.json / curated drg files (read-only) |
| `make_patch.py` | stage -> patch (new files only, LF) |

Files the patch creates:
- `data/jobs/e28-kits/DRG/catalog.json`: 26 abilities (21 new: 20 drg.* + lnc.life_surge; 5 replaced by id: lnc.vorpal_thrust, lnc.disembowel, lnc.chaos_thrust, drg.jump, drg.dragonfire_dive) and 21 ids appended to DRG.allowedSkillIds.
- `data/jobs/e28-kits/DRG/drg.kit.json` (29 level bindings, resource 天龍眼, all 15 traits), `drg.json` (curated: dispositions + draft-pool declarations the loader requires; the draft is inactive), `drg.spec.json` (28 brackets Lv1-100 with st / ogcd / aoe lists and an `oracle.opener`), `levels.json` (owned actions/traits/gauges per level 1-100 and the not-modelled list), `check_drg_kit.py`.
- `src/Reimagined.Runs/E28Kits.cs` (generic e28 kit loader: catalog extension + path resolve, switch RULES_E28_KITS), `src/Reimagined.Combat/DragoonKitRules.cs` (StatusAllowed, EndLinkedStatuses, ComboPositionalPotency, ComboRestriction; no ability id in code).
- `tests/Reimagined.DrgKit.Checks/` (net8.0 exe; refs Runs + Combat).

## What I ran (MEASURED, command output)
1. `build_kit.py` -> abilities 26, new 21, allowed+ 21, bindings 29, brackets 28.
2. `check_drg_kit.py <tree> --selftest`: Action/Trait exd read (TC export named_tables/exd via tools/job_audit/local_excel.py); `DRG KIT DATA PASS`; 10/10 mutations caught (recast, level, spec questLock, trait quest, gauge max, potency, name, bracket gap, levels.json, gap list).
3. Scratch tree with the patch + `apply_hooks.py`: `dotnet build tests/Reimagined.DrgKit.Checks` 0 warnings 0 errors; `Reimagined.DrgKit.Checks <tree>` -> **DRG KIT 106/106** (60 s per case, 5 min 56 s):
   - hooks_and_switch (RULES_E28_KITS=0 loads the shared files unchanged);
   - legal_L{30,40,50,52,54,56,58,60,62,64,68,70,72,74,76,80,82,84,86,88,90,92,94,96,100}_{boss,pack} (50 cases): every confirmed action owned, sheet unlock <= level, GCD spacing >= sheet recast, single-charge oGCD not reused before the sheet recast, resources within [0,max], confirm never refused, no cast cancelled, requiresStatus present before / consumesStatus gone after, requiresCombo only inside its combo, gaugeCost covered, every oGCD damage action inside the bracket's ogcd list, owned set == levels.json;
   - opener_L* (25): the first 12 GCDs on a boss equal the bracket opener of the independent reference model (build_kit.py simulate);
   - aoe_L* (24): with 4 enemies within 5 m only AoE-list GCDs; 山境酷刑 combo from 72, 龍眼蒼天 from 82;
   - status_gates, life_of_the_dragon_window, firstminds_focus, combo_positional_potency (櫻花怒放/直刺 = 0.685 vs 260/380 = 0.684 behind the boss), quest_gates (QuestLockInterim off), deterministic.
   - Path driven = the host path of tools/suite/tests/route_rotation: RunService{OriginalKitRuns} + AttachQuests(playable.json, shops), EnterFieldRun, CombatRules(MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak), AutoAttacks, SetClientTimed + ConfirmIntent.
4. `tools/suite/tests/route_rotation` rebuilt on the same hooked tree: **ROUTE ROTATION 45/45** (all starting classes Lv1-50, LNC included) — the hooks do not change other jobs.
5. Mutation: StatusAllowed hook removed (H5) -> see "Mutation" below.

## Kit (MEASURED from data/jobs/generated/{lnc,drg}/actions.json + traits.json, re-checked against the Action/Trait exd rows)
Per level the kit owns (Action id, quest = Action.UnlockLink): 1 精準刺 75; 4 貫通刺 78; 6 龍劍 83 (2 charges from Trait 438 Lv88); 15 貫穿尖 90 (65591);
18 開膛槍 87; 26 直刺 84; 30 猛槍 85 (65975), 跳躍 92 (66603); 40 死天槍 86 (66605); 50 櫻花怒放 88, 龍炎衝 96 (66608); 52 戰鬥連禱 3557 (67226);
56 龍牙龍爪 3554 (67229); 58 龍尾大迴旋 3556 (67230); 60 武神槍 3555 (67231); 62 音速刺 7397; 64 雲蒸龍變 36952; 68 幻象衝 7399; 70 死者之岸 7400 (68450);
72 山境酷刑 16477; 74 高跳 16478 (replaces 跳躍, Trait 275); 76 龍眼雷電 16479; 80 墜星衝 16480; 82 龍眼蒼天 25770; 86 蒼天刺 25771 / 櫻花繚亂 25772
(replace 直刺 / 櫻花怒放, Trait 437); 90 天龍點睛 25773; 92 龍炎昇 36953 (66608); 96 前衝刺 36954 / 螺旋擊 36955 (replace 貫通刺 / 開膛槍, Trait 582); 100 渡星衝 36956.
Role: 內丹 7541, 掃腿 7863 (existing melee.*). Gauge: 天龍眼 0-2 from Lv90 (Trait 508; 25773 PrimaryCostType 75 value 2).
Statuses (TC Status row from the action data): 龍槍 2720, 櫻花怒放 1312 (DoT 40 / 24 s), 櫻花繚亂 2719 (DoT 45), 猛槍 1864, 龍劍 2175 (INFERRED
candidate by name; rotation-LNC used 116: OPEN which row the client shows), 戰鬥連禱 786, 幻象衝預備 1243, 蒼天龍血 736 (+10 %, 60-69),
紅蓮龍血 3177 (+15 %, 70+, Trait 163 quest 68450), 死者之岸預備 3844, 龍眼 1863, 龍炎昇預備 3845, 渡星衝預備 3846 (ends with 紅蓮龍血).
Potency per level: level tables from the sheet brackets (e.g. 精準刺 170 -> 230 at 76; 雲蒸龍變 380/400/460 at 64/86/94; 死者之岸 600/720).

## Rotation (web-informed ORDER only; every number local)
Source: The Balance, Dragoon basic guide (https://www.thebalanceffxiv.com/jobs/melee/dragoon/basic-guide/, read 2026-12-12): two 5-step
combos alternated (TT > 螺旋擊 > 櫻花繚亂 > 龍尾大迴旋 > 雲蒸龍變, then TT > 前衝刺 > 蒼天刺 > 龍牙龍爪 > 雲蒸龍變), Lance Charge on cooldown,
Geirskogul opens 紅蓮龍血 (Nastrond + Stardiver once, Starcross after Stardiver), High Jump/Mirage Dive, Dragonfire Dive/Rise on cooldown,
Wyrmwind when focus allows, Life Surge on Heavens' Thrust / Drakesbane / Coerthan Torment, AoE = Coerthan combo at 3+ targets.
Implementation: branch choice = 開膛槍/螺旋擊 side when 龍槍 or the DoT has <= 13 s left (one branch = 5 GCDs = 12.5 s), else the 貫通刺 side
(INFERRED threshold). Lv100 opener produced by the engine (MEASURED): 精準刺 螺旋擊 櫻花繚亂 龍尾大迴旋 雲蒸龍變 龍眼雷電 前衝刺 蒼天刺 龍牙龍爪 雲蒸龍變 龍眼雷電 …
Brackets with a material change: 1, 4, 6, 15, 18, 26, 30, 40, 50, 52, 54, 56, 58, 60, 62, 64, 68, 70, 72, 74, 76, 80, 82, 86, 88, 90, 92, 96, 100.

## What the rules engine lacks for this job (OPEN; each simplified or skipped, never invented)
1. **Critical hits**: 龍劍 (guaranteed crit + HP) and 戰鬥連禱 (party crit rate +10 %) have no effect on damage; statuses only.
2. **Positionals for the AI**: potency is right when the AI happens to stand flank/rear (comboPositionalPotency now handled), but nothing
   moves the AI to the flank/rear of 龍牙龍爪 / 龍尾大迴旋 / 櫻花怒放; 真北 7546 not implemented.
3. **Line AoEs** (死天槍, 音速刺, 山境酷刑, 龍眼蒼天, 武神槍, 死者之岸, 天龍點睛; CastType 4) are caster-centred circles of the line length
   (same approximation as drg.doom_spike at HEAD), and caster-centred areas skip `secondaryTargetMultiplier` (Casting.cs: falloff applies only
   when the hit has a primary enemy), so 武神槍/死者之岸/天龍點睛 hit every target at full potency.
4. **Movement / gap closers**: 迴避跳躍 94 (and its 貫穿尖效果提高 → 貫穿尖 250/350 potency) and 龍翼滑翔 36951 are not modelled; jumps do not
   move the actor; 墜星衝's long animation lock (guide: do not weave) uses the default lock.
5. **"Any melee weaponskill removes 龍眼"** (Trait 247/435 text): only 龍眼雷電/龍眼蒼天 consume it; the rotation always spends it next, so the
   difference is unobservable in these runs (INFERRED).
6. **Trait quest gates on level tables**: 跳躍效果提高 (Trait 434, quest 67228) raises 跳躍 to 320 at 54 regardless of the quest (CompletedAbilityQuests only knows ability quests).
7. **Role actions** 浴血, 牽制, 親疏自行, 真北 (shared melee role table, other lane). **Party buffs** apply to allies within 30 m (target "party") but carry no crit model; AI companions use the same spec (no burst alignment with a party).
8. **Client gauge**: work/original-client-run/gauge_wire.py has no DRG payload (天龍眼 count, 紅蓮龍血 timer): the client job gauge is not fed (OPEN).
9. **Burst alignment**: 戰鬥連禱/猛槍 are used on cooldown (no 2-minute alignment, no hold of 龍劍 charges).
10. Above Lv50 the rest of the stack is still missing (blk-level-cap: EXP/stats/gear/monster HP beyond 50) — the kit is reachable in the host only when the level cap lane lands.

## Mutation (MEASURED)
- H5 (StatusAllowed) commented out in a scratch copy, DRGKIT_SECONDS=30: `FAIL status_gates: Lv60 武神槍 statuses battle_litany,blood_of_the_dragon,lance_charge,life_of_the_dragon,nastrond_ready` -> DRG KIT 105/106 (the Lv60 武神槍 then grants the Lv70 statuses). The checker reports the hooks missing (hooks_and_switch) when H1-H4/H9 are absent by construction.
- check_drg_kit.py --selftest: 10/10 data mutations caught.

## Not done / next
- No client run (forbidden in this lane): DRG job gauge on the wire, client hotbar replacement (高跳/蒼天刺/前衝刺…) and status icons are unverified.
- A second e28 kit lane must reuse E28Kits.cs and H1-H4 rather than add another loader.
