# STATUS: lane kit-PLD (騎士 PLD, GLA Lv1 / PLD Lv30 to Lv100)  2026-12-13, base HEAD e4d559b4 (first scratch runs on d416723e)

Nothing in the main tree was touched. Everything ran in scratch from `git archive HEAD` (src/Reimagined.{Runs,Combat,Geometry}, data/jobs) plus the lane stage files.
Not run: the game, any listener, run-suites, tools/suite/run.py. No client behaviour is claimed anywhere below; every result is a headless rules-engine check.

## What was run (all in scratch, private --artifacts-path, dotnet from work/engine_route)
- `build_kit_pld.py <root> <stage>`: reads data/jobs/generated/{gla,pld}/{actions,traits,statuses}.json (the sheet export), writes data/jobs/e28-kits/PLD/*. Result: abilities 21, bindings 17, brackets 20, sheet facts 46, traits 22.
- `Reimagined.KitPld.Checks <root>` (data mode, no engine hook): **74/74 pass**.
- Same plus the 5 hooks applied by `tools/e28_kits/apply_pld_hooks.py` to a scratch copy, `--hooks`: **78/78 pass**; repeated from a fresh `git archive` of HEAD e4d559b4 with only the patch and the hook script applied: 78/78.
- `git apply --check kit-PLD.patch` from the repo root: OK alone, 13 files, new files only; OK with rotation-GLA 0001/0002. rotation-PGL 01/02 no longer apply to HEAD e4d559b4 by themselves (pugilist-starter.json, pgl.kit.json hunks), so the hook script was not tried on top of them (the six anchors are plain text lines in Casting.cs, Planning.cs, RunService.cs).
- Checks cover: loader validation (E-grant-level, E-cast, E-recast, E-value, E-pool-undeclared, E-spec-quest-lock) with the overlay; spec brackets 1-100 contiguous; every spec entry's action is the sheet row and unlocks inside its bracket; owned set at every level 1..100 against the sheet (unlock level, quest);
  level tables equal sheet potency at every level; MP cost = sheet x100; planner drives (CombatWorld, SpecRotations on, auto-cast, auto-attacks, 30 s) at Lv 1,5,10,26,30,40,50,54,60,64,68,72,76,80,84,86,90,92,96,100, each with 1 mob / 3 mobs / no quests, run twice for determinism:
  R1 owned and eligible, R2 sheet unlock and quest, R3 MP/HP/resources/stacks never negative, oath <= 100, R4 GCD spacing and oGCD recast/charges, R5 no cancelled casts, R6 acts, R7 off-GCD damage is in the spec bracket, R8 deterministic, R9 follow-ups only under their status; PLD specifics (follow-up counts <= enablers, quest-gated actions absent without quest, oath only from Lv35, GLA-only below Lv30, burst chain present at Lv100, AoE actions at 3 mobs); one mutation (Lv100 kit at Lv60: the engine itself rejects it, "Illegal acquired ability").
- Hook mode adds: superseded actions leave the owned set at their level and are owned one level earlier; 聖靈 instant under 神聖魔法效果提高; 聖靈 MP cost 1000 at Lv70 (sheet 2000, trait 207 halves).

## MEASURED (sheet rows, local export data/jobs/generated/{gla,pld}; Action id, level, quest)
Action ids, levels, quests in `data/jobs/e28-kits/PLD/actions.json` (46 non-limit-break rows). Key unlocks: 先鋒劍 9 Lv1, 戰逃反應 20 Lv2, 暴亂劍 15 Lv4, 日全蝕 7381 Lv6, 戰女神之怒 21 Lv26, 深奧之靈 29 Lv30 (quest 66591), 盾陣 3542 Lv35 (66592),
日珥斬 16457 Lv40 (66593), 保護 27 Lv45 (66595), 厄運流轉 23 Lv50, 神聖領域 30 Lv50 (66596), 壁壘 22 Lv52, 瀝血劍 3538 Lv54 (67570), 聖光幕簾 3540 Lv56 (67571), 深仁厚澤 3541 Lv58 (67572), 王權劍 3539 Lv60 (67573), 干預 7382 Lv62, 聖靈 7384 Lv64, 調停 16461 Lv66 (2 charges, 30 s),
安魂祈禱 7383 Lv68, 武裝戍衛 7385 Lv70 (68111), 聖環 16458 Lv72, 贖罪劍 16460 / 祈告劍 36918 / 葬送劍 36919 Lv76, 悔罪 16459 Lv80, 聖盾陣 25746 Lv82, 償贖劍 25747 Lv86, 信念/真理/英勇之劍 25748-25750 Lv90, 極致防禦 36920 Lv92, 絕對統治 36921 Lv96, 榮耀之劍 36922 Lv100.
Traits (sheet ids): 207, 209, 246, 260-264, 317, 412-416, 504, 564-566, 639, 640, 650, 665 (descriptions verbatim in traits.json). Statuses: 2673 神聖魔法效果提高, 1368 安魂祈禱 (4 stacks), 3019 悔罪預備, 1902 贖罪劍預備, 3827 祈告劍預備, 3828 葬送劍預備, 3847 瀝血劍預備, 3831 榮耀之劍預備, 2674 聖盾陣, 2675 騎士的堅守, 2676 騎士的加護, 3829 極致防禦, 1362 聖光幕簾, 1174 干預, 2935 持續傷害.
Existing in the repo: `oath` resource 忠義 (max 100, from Lv35, +5 per auto attack) in data/jobs/curated/pld.kit.json. MP model: MaxMana 10000, sheet MP costs are x100 (聖靈 2000, 深仁厚澤 4000).
Engine behaviour measured by the checks (not by the client): see "What was run".

## INFERRED
- Opener = first spec entries of each bracket, derived from the priority list below; the guide's opener is an image only. Brackets 50/60/70/80/90/100 change the loop; AoE threshold from sheet potency arithmetic (2 targets Lv6-25, 3 at Lv26-39, 2 at 40-93, 3 at 94+).
- `manaPerThreeSeconds: 200` for PLD (the project value for the other starting classes; PLD has none so MP never regenerates).
- The 戰女神之怒 / 盾陣 / 深奧之靈 / 預警 / 安魂祈禱 replacements are modelled as "superseded at level" (hook 5) from the sheet's replace-action text.
- Combo window and 15 s statuses where the sheet text is silent use the engine defaults.

## web-informed (rotation ORDER and MP-restore amounts only; no id, potency, recast, cast or unlock came from the web)
- https://www.thebalanceffxiv.com/jobs/tanks/paladin/basic-guide/ : filler Fast Blade, Riot Blade, Royal Authority, then spend Atonement/Supplication/Sepulchre and Divine Might Holy Spirit before the next Royal Authority combo; Circle of Scorn and Expiacion on cooldown; burst under Fight or Flight: Imperator, Confiteor, Blade of Faith, Truth, Valor, Honor, Goring Blade, hold Intervene charges for the window; at 3+ targets Total Eclipse, Prominence, Holy Circle. The opener is an image only.
- https://www.thebalanceffxiv.com/jobs/tanks/paladin/skills-overview/ : MP restore Riot Blade 1000, Atonement/Supplication/Sepulchre 400, Prominence 500, Expiacion 500, Holy Spirit/Holy Circle 1000 (post trait 207), Clemency 2000. These feed `e28.restoreMana` (10% / 4% / 5% / 5%) and are not sheet-measured.

## OPEN
1. MP-restore fractions and the Confiteor-chain stack spending are web-informed; confirm against the sheet text if any local row states them.
2. 盾牌猛擊 (Action 16) is a GCD weaponskill in the sheet, a utility in the catalog (rotation-GLA OPEN-1); the R4 check exempts it.
3. 保護 (27) and 武裝戍衛 (7385) are not modelled (no engine mechanic; kit-overlay `notImplemented`). 親疏自行 / 退避 similar to GLA lane.
4. Level cap 50 in RunService: the drives hand-build the RunState (as the rotation-GLA lane does), so levels above 50 are not reachable through RunService.GrantOriginalKit until blk-level-cap lands. The route_rotation suite itself was not run.
5. With no hooks, 聖靈 stays a 1.5 s hard cast spammed from MP (rotation passes legally but is not the intended one); the intended behaviour needs hooks 1-4. Data mode asserts legality only.
6. No client or live-play evidence at all.

## What the rules engine lacks to express PLD (honest list)
- Cover/保護 redirect and 干預 (ally damage cut), 聖光幕簾 party shield and 深仁厚澤's ally target: no ally-buff targeting; only a self-heal is modelled for Clemency.
- 武裝戍衛 cone/stance cancel, 盾牌猛擊 as a GCD attack.
- Combo-conditioned MP restore (hook 4 supplies it via `e28.restoreMana`), status-conditioned potency and instant cast (hooks 1, 3), level-gated spell MP cost (hook 2), tactical replacement semantics (hook 5): all by lane hooks, not by existing keys.
- Tank role logic for AI companions: aggro/enmity, when to use 壁壘 / 神聖領域 / 干預 on others, party buffs (戰逃反應 is self only); ground targets and positionals: none needed for PLD.
- A trait-gated status duration key exists only as the lane convention `statusSeconds:<id>`; MP regeneration source for PLD jobs; combo window length key.

## Added after review
- Spec split to 22 brackets (64-65/66-67, 84-85/86-89) so 干預 and 償贖劍 appear in the bracket where they unlock; new check `data_every_owned_damage_ability_is_in_its_levels_spec_bracket` (exceptions listed in Program.cs: 盾牌猛擊, 下踢, 看破, 深仁厚澤, 投盾). Hooks traces at Lv86-100 show 償贖劍 fires and 深奧之靈 is gone.
- 聖盾陣 (82) and 極致防禦 (92) are not pressed by the rotation: the role-ability logic chooses 壁壘/預警-type defensives itself (OPEN, needs tank AI logic).
- The mutation test now builds a Lv100 actor and judges its uses as Lv60 without quests (flags them); hooks mode asserts follow-up counts versus enablers, MP movement and an MP-restore event. Not asserted: exact potency of status-boosted 聖靈 and self-heal amounts (hook 3 and the heal part of hook 4 compile and run, no value assertion).
