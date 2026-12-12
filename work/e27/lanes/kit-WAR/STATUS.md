# STATUS kit-WAR (lane E28) -- WAR 戰士 kit, Lv1 (MRD) to Lv100

Labels: MEASURED = read from a local sheet export / file or produced by a run in a scratch copy; INFERRED = derived, not directly stated; OPEN = not done or unknown.
Everything below is an engineering check in a scratch tree. Nothing was run in the original client; no client behaviour is claimed.

## What the patch contains (`kit-WAR.patch`, 14 NEW files, `git apply --check` OK from the repo root)
- `data/jobs/e28-kits/WAR/inventory.json` -- every WAR/MRD action (43 sheet rows), trait, the beastGauge definition, `ownedByLevel` 1..100. MEASURED: names/levels/recast/quests copied from `data/jobs/generated/war/{actions,traits}.json` (the TC sheet export).
- `catalog.json` (13 abilities), `overlay.json`, `curated/war.json`, `curated/war.kit.json` (incl. the `e28Rules` block), `spec-rotations/war.json` (Lv30-100, 24 brackets), `spec-rotations/mrd.json` (Lv1-29), `openers.json` (planner-recorded openers).
- `src/Reimagined.Runs/E28KitWar.cs` (switch `OF_E28_KIT_WAR`), `src/Reimagined.Combat/WarriorGauges.cs` (rules, `partial class CombatWorld`, same pattern as rotation-PGL `PugilistGauges.cs`).
- `tests/Reimagined.WarKit.Checks` (planner-path test), `tools/job_audit/check_kit_war.py` (data checker + 6 mutation controls), `tools/job_audit/build_e28_kit_war.py` (the generator).

## Sheet facts (MEASURED, asserted by the generator against tooltip text; sheet rows in `inventory.json`)
- 裂石飛環 3549 Lv54 威力520 (580 from Lv94) cost 50, quest 66124; 地毀人亡 3550 Lv60 威力180 cost 50, quest 66137; 狂暴 38 -> 原初的解放 7389 Lv70 recast 60 (trait 218, quest 68440), 3 stacks 15 s, cost waiver for 3549/3550.
- 混沌旋風 16463 Lv72 威力200; 狂魂 16465 Lv80 威力660 (both need 原初的混沌 from 戰嚎 52, Lv72+, 30 s; trait 157 戰嚎 recast -5 s from 3549/3550/16463/16465 hits at Lv66).
- 原初的解放 grants 蠻荒崩裂預備 at Lv90 and 原初的搏動 stacking to 原初的怒震預備 at Lv96 (sheet text of 7389). 蠻荒崩裂 25753 Lv90 威力700; 原初的怒震 36924 Lv96 威力700 (oGCD, condition status 原初的怒震預備); 盡毀 36925 Lv100 威力780 (condition status 盡毀預備, Status 3834); 群山隆起 25752 Lv86 威力150 shares recast with 動亂; 原初的血氣 25751 Lv82 (replaces 原初的直覺); 戮罪 36923 Lv92 (TC name of the Lv92 mitigation, status 3832); 擺脫 7388 Lv68 (cancels 戰慄/復仇/原初的直覺); 原初的勇猛 16464 Lv76.
- Beast gauge gains: 37 +10 / 42 +20 (from 35), 45 +10 (from 50), 16462 +20 (trait 268, Lv74), 52 +50. Quest gates: 66586, 66587, 66589, 66590, 66124, 66137, 68440, 66132, 66134.
- Status ids read directly from the Status sheet: 86 狂暴, 1177 原初的解放, 1897 原初的混沌, 2624 蠻荒崩裂預備, 2663 原初的覺悟, 2677 戰場風暴, 3832 戮罪, 3833 原初的搏動, 3834 盡毀預備. `check_kit_war.py` re-reads the Status sheet when present.
- INFERRED: 3901 原初的怒震預備 (id by adjacency in the Status sheet; the name is taken from the sheet row).
- OPEN: crit / direct-hit multiplier of the original (the rules engine has no crit model); the 原初的解放 x1.5 damage multiplier mirrors the existing berserk placeholder and is labelled OPEN in `e28Rules.damageMultipliers`.
- OPEN: the beastGauge client packet layout (lane-gauge-audit element "p2 BeastGauge" is the only evidence); HUD display not verified.

## Web-informed rotation order (order only; every number comes from local sheets)
- Source: The Balance WAR basic guide, https://www.thebalanceffxiv.com/jobs/tanks/warrior/basic-guide/ : combo Heavy Swing -> Maim -> Storm's Eye/Path; keep Surging Tempest up (refresh when low); only Fell Cleave/Decimate use Inner Release stacks; Primal Wrath after three Inner Release Fell Cleaves; Primal Rend then Primal Ruination; do not Infuriate at 60-100 gauge; Upheaval on cooldown; Onslaught 3-1 cycle; AoE at 4+ targets Overpower/Mythril Tempest then Decimate/Chaotic Cyclone then Orogeny, 3 targets Fell Cleave, <=2 single target.
- The rotation specs follow that priority; the recorded openers (below) were reviewed against it. The AoE threshold is `aoeMinTargets` 3 from Lv50 (the engine counts targets, not the guide's 4); INFERRED choice, OPEN to retune.

## What was run (scratch copy of HEAD d416723e, hooks applied from HOOKS.md; private artifacts path; no listeners, no game)
- `build_kit_war.py`: all sheet-text assertions pass; 13 abilities; 24 WAR brackets.
- Loader: `JobData.LoadManifest` with `OF_E28_KIT_WAR=1` initially rejected 4 pool entries (E-pool-cond 16463/16465/36924/36925, conditional follow-up actions); fixed in data by listing them as `projectAbilities` with `pool:false`. Loads clean now; with the switch off the catalog has no `war.inner_release` and WAR's spec is the generated one (asserted by the test).
- `Reimagined.WarKit.Checks` (45 s window per case, 1 target and 3 targets, every gate quest done; plus 1 target with NO gate quest): levels 30,35,45,50,54,60,66,70,72,74,76,80,82,86,88,90,92,96,100 -- every case PASS. Asserted per case: only owned abilities used; ownership vs sheet level/quest/trait replacement (a replaced predecessor is not owned unless it is a tactical row; quest-gated trait 68440 replaces nothing before its quest); every resource in [0,max] each tick; gauge balance >= cost at confirm unless an 原初的解放 stack is up (the engine clamps at 0, so this is checked at confirm); GCD spacing and oGCD / shared-group recast respected (charged abilities excluded); 混沌旋風/狂魂 only with 原初的混沌, 蠻荒崩裂/盡毀/怒震 only with their prepared status; 裂石飛環 not used while 原初的混沌 + gauge>=50 would make the transformed action available; kit actually used (Lv54+ spender, Lv70+ Inner Release, Lv72+ Infuriate, Lv64+ Upheaval, Lv90+ Rend, Lv100 Ruination); quest-gated abilities never used with their quest incomplete; AoE actually used with 3 dummies; determinism (every case run twice, identical); opener from `openers.json` reproduced; no cast cancelled / confirm refused.
- Not every level was run in one process (a single 45 s sweep takes ~2 min per case): levels 30-72 in one run, 74-100 in 6 parallel runs of the same binary; the final 20 s regression for 30/70/100 incl. openers: `WARKIT 40/40`.
- Negative control (`E28_NEGATIVE=1`, switch off): FAILS (37/55 pass) -- unowned/replaced actions, no Inner Release, no AoE, opener mismatch.
- `check_kit_war.py --mutations`: OK, 6/6 mutations caught (rename, potency, gauge cost, quest lock, unknown rule ability, ownedByLevel).
- Patch alone (applied to a pristine scratch copy, no hooks): builds 0 warnings / 0 errors; the test project reports hooks 0 and skips engine checks; the checker passes. Inert.
- Not run: the repo's own suites (forbidden), any client, any listener.

## Recorded openers (planner output, engineering record)
Lv30-49: Heavy Swing, Maim, Storm's Path loop (Berserk oGCD first). Lv54: HS, Maim, Storm's Eye, Fell Cleave x2 (two Infuriates first). Lv70: HS, Maim, Storm's Eye, Inner Release, Fell Cleave x5. Lv80: Inner Chaos second GCD. Lv100: HS, Inner Chaos, Maim, Storm's Eye, Fell Cleave x3, Primal Rend, Primal Ruination, Fell Cleave. Full lists in `openers.json`. Difference from the guide: the planner spends the first Infuriate at once (gauge 0 start) and uses Inner Chaos before Maim -- legal, OPEN whether that is the best order.

## Engine lacks (what the rules engine cannot express for this job)
1. No `fromLevel` on `applyStatus`; level-gated status grants needed the e28Rules hook (`WarKitTransactions`).
2. No status-stack condition in the spec grammar (`status.self` has present/absent/remaining only), so 搏動 stack counting and 原初的解放 stack count are decided by ability order, not by a condition.
3. No generic cost waiver (原初的解放 stack makes 3549/3550 free): new hook `WarKitRestriction` / `WarKitTransactions`.
4. No per-ability damage multiplier from a status (x1.5 under Inner Release): `WarKitOutgoing`; crit/direct-hit not modelled (OPEN).
5. No cooldown reduction on a charged ability from hits (戰嚎 -5 s): `WarReduceCooldown` shifts `ChargesFullAt`.
6. Shared recast groups (動亂/群山隆起, 原初的直覺/勇猛/血氣): implemented as `sharedCooldowns` rules in the hook; generic engine does not read the sheet group.
7. Tactical predecessors: `ReconcileGrantedAbilities` re-adds `war.raw_intuition` via `RequiredRoleAbilityIds`; evolutions replace only for Active/Evolution rows (so raw_intuition stays owned after Lv82 -- tolerated by the test as a tactical row).
8. Action transforms (裂石飛環 -> 狂魂, 地毀人亡 -> 混沌旋風) are modelled as separate abilities plus spec order, not as true transforms.
9. 擺脫 shield scaling (+2% per cancelled status), heal-on-hit statuses (原初的勇猛/血氣), 原初的覺悟 -- not modelled; 雪仇 has no MRD/WAR catalog ability.
10. Primal Rend leap is not a movement; no ground targets, pets, positionals or party buffs are needed by WAR.
11. AI companion tank/healer role logic (enmity, mitigation use, Shake It Off timing) is outside this lane; this kit only gives the DPS/resource rotation.
12. Client level cap 50 (blk-level-cap HOOKS A1-A8) blocks live testing above Lv50; above that only the rules/RunService path is tested.
