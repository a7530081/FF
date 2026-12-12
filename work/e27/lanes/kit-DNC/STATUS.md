# kit-DNC STATUS

Legend: MEASURED = read from a local sheet export or measured by the checker (file:line / row); INFERRED = my reading; OPEN = unresolved.

## What was run
- Generator: `python -I -B -X utf8 data/jobs/e28-kits/DNC/build_dnc_kit.py <root>` (46 abilities, 28 level bindings; deterministic).
- Scratch tree (stripped copy of src/ + data/jobs outside the repo) with H1-H8 applied by tools/e28/dnc_apply_hooks.py (applied; second run reports "already present"); `dotnet build` of tests/Reimagined.DncKit.Checks: 0 warnings 0 errors (TreatWarningsAsErrors).
- Checker all levels 1-100 (4 scenarios each, 2 runs each): 400/400 PASS (`results-all-levels.json`). Default levels at 60 s: 76/76. Wall time all levels ~6.5 min.
- `git apply --check work/e27/lanes/kit-DNC/kit-DNC.patch` from the repo root: OK. Nothing in the main tree except this folder was touched.

## Ownership (MEASURED, data/jobs/generated/dnc/actions.json sheet.unlockLevel / unlockLink; ownership-by-level.json lists every level)
- Start: DNC is Lv60 start (job-quests.json 68785 舞者降臨, kind promotion); Lv1-59 rows are sync-only. 50 sheet rows: 46 implemented as engine abilities, 3 limit breaks (4238/4239/17106) and 18073 解除閉式舞姿 (toggle-off) not applicable.
- 瀑瀉 15989 L1, 噴泉 15990 L2, 傷腿 7554 L6, 內丹 7541 L8, 傷足 7553 L10, 風車 15993 L15, 標準舞步 15997 L15 (+ steps 15999-16002, finishes 16003/16191/16192), 逆瀑瀉 15991 L20, 速行 7557 L20, 傷頭 7551 L24, 落刃雨 15994 L25,
  扇舞・序 16007 L30, 親疏自行 7548 L32, 升風車 15995 L35, 墜噴泉 15992 L40, 落血雨 15996 L45, 扇舞・破 16008 + 前衝步 16010 L50, 治療之華爾滋 16015 L52, 防守之桑巴 16012 L56, 閉式舞姿 16006 L60, 進攻之探戈 16011 L62,
  扇舞・急 16009 L66, 技巧舞步 15998 + finishes 16004/16193-16196 L70 (UnlockLink 68790), 百花爭艷 16013 L72, 劍舞 16005 L76, 即興表演 16014 + 即興表演結束 25789 L80, 提拉納 25790 L82, 扇舞・終 25791 L86, 流星舞 25792 L90,
  落幕舞 36983 L92, 結束動作 36984 L96, 拂曉舞 36985 L100. Charges 前衝步 2 at L68, 3 at L78; 防守之桑巴 recast 90 s from L88 (cooldownByPermanentLevel).
- Potency tables by level (L94 trait: 瀑瀉 220, 噴泉 120/combo 280, ...) come from the generated levelBrackets through `levelBindings` (loader E-grant-level/CheckValues passes); finish potency per correct-step count is bound as `conditionalPotency.成功K次`.
- Traits: all 18 listed in dnc.kit.json with level and what implements them (effects are in ability data, not a trait engine; 傷害提高 x1.1 L50 / x1.2 L60 traits = OPEN, no engine key).

## Gauges (MEASURED rules, INFERRED engine names)
- 幻扇 feathers max 4 from L30: +1 at 50% from 逆瀑瀉/墜噴泉/升風車/落血雨 (gaugeChance), -1 per 扇舞・序/破. 伶俐 Esprit max 100 from L76: +5 per GCD hit (+10 for the four proc GCDs from L84) while the finish buff status is active, 劍舞/拂曉舞 cost 50, 提拉納 +50.
- 舞步 `dance_steps` 0-4 is engine-internal (the game shows it on the dance gauge); name is not a TC resource name.

## Rotation (spec-rotations/dnc.json; basis per entry: sheet-order / web-informed / inferred / project-data)
- 30 brackets, a new bracket at every level where the owned set changes, ST list, AoE list from L15 (aoeMinTargets 2), oGCD list. web-informed orders from The Balance via data/jobs/rotations/dnc.json (earlier lane): burst Technical Step on cooldown with ttk >= 25,
  Standard Step when Technical Step is >= 6 s away, Devilment after the Technical Finish, Flourish when no Fan Dance III prep, spend feathers at 4 or in burst, Saber Dance at Esprit >= 80 (>= 50 under the finish buff), Tillana at Esprit <= 30.
- Measured by the checker: Lv100 player ST in 240 s uses technical/standard step + all steps + finishes, Flourish, Devilment, Fan Dance I/III/IV, Saber Dance, Starfall, Tillana, Last Dance, Finishing Move, Dance of the Dawn.

## Engine facts the kit relies on
- MEASURED (src, `Reimagined.Combat/SpecRotation.cs` PlanSpecGcd/SpecOffGlobal): a non-attack ability without `ogcd` is classed off-GCD, so dance starts/steps need H2; UseUtility's generic branch needs status/gauge effects, so steps need H4; the utility path never starts the GCD, hence H8.
- `Reimagined.OriginalFront/Program.cs:1138` ApproachStandOff 16 m for ranged jobs vs sheet finish radius 15 m from the caster (castType 2, rangeMeters 0, effectRange 15): the finishes/Tillana/Finishing Move are modelled target-centred radius 15 with range 25 (INFERRED deviation, else the host never reaches them); Fan Dance IV (sheet range 15, cone) uses the weapon range likewise.

## Engine gaps (what the rules engine cannot express for this job)
1. Opener: Standard Step ~15.5 s before the pull, Peloton, potion; the planner cannot hold a GCD for a sequence or act pre-pull.
2. Dance partner (閉式舞姿/舞伴): partner selection, partner Esprit from the partner's hits, partner's finish buffs and Devilment/Technical buff sharing to the party; only the self status exists (OPEN: party buff with the finish damage multipliers).
3. Party buffs by step count: 單/雙/三/四色 finishes give party damage buffs (2/5% standard, 1/2/3/5% technical) to allies; modelled self only (`damageDealtMultiplier` on self).
4. Devilment crit/direct hit +20% and Starfall guaranteed crit: no crit/DH model for the status (stored as critRateBonus/directHitRateBonus data, unused by the engine).
5. Improvisation rising-rhythm stacks (up to 4, shield amount by stacks, break on any action) and 即興表演結束 shield scaling: partial (flat 5%).
6. Step order randomness and per-step timeout (the real game draws the order; the dance lasts 15 s): order fixed, one 15 s status for the whole dance.
7. Cone/line AoE geometry (Fan Dance IV cone, Starfall Dance line, Saber/Dance of the Dawn circle around target): radius approximations with secondaryTargetMultiplier.
8. En Avant is a directional dash (client moves the dancer); the rules host spends the charge only. Positionals: none needed.
9. Combat-only / "while dancing" restrictions are modelled for dancer abilities only; auto-attack stopping while dancing/Improvisation is not.
10. AI-companion role logic for a damage dancer (partner choice: the best DPS ally; Curing Waltz/Shield Samba triggers use `party.below.hp.pct` and `incoming.raidwide`).
11. Leg/foot graze status ids (加重/束縛): `sourceStatusId` 0 (OPEN, no unique row resolved); role actions are per-file `dnc.*` copies (same shapes as arc).
12. Status id ambiguities: 伶俐 2025 (standard) / 2051 (technical) used; 1847/1848 variants and which one the client shows OPEN. 3017/3018 are not in generated statuses.json; names read from the local TC Status sheet column 0.
13. Standard/Technical Step own GCD length 1.5 s is INFERRED (the sheet row gives the 30 s/120 s own recast and GCD group; steps are 1.5 s rows).
14. Level sync below 60: DNC is a Lv60 start; rows below 60 are only owned through sync.

## Web (identification only; order, never numbers)
- The Balance DNC guides (via data/jobs/rotations/dnc.json sources S2/S3) and the official job guide (S4): recorded earlier; no new page was fetched in this lane.
