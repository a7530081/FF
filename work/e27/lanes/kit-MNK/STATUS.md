# kit-MNK status (2026-12-13)

Lane folder: work/e27/lanes/kit-MNK. The main tree is unchanged (`git status --short src data/jobs tests` is empty). All builds and runs were done in a
scratch copy outside the repo: `git archive aea32d93` of src, data/jobs, tests/Reimagined.JobSim, tools/suite/tests/route_rotation, plus
rotation-PGL FINAL 02, plus this patch, plus the six hooks (apply_hooks.py).

## Files
- kit-mnk.patch: 8 NEW files, `git apply --check` from the repo root OK (sha256 a68a742a…586d, 7290 lines).
  - data/jobs/e28-kits/MNK/abilities.json: 29 new MNK abilities plus allowedSkillIdsAdd.
  - data/jobs/e28-kits/MNK/kit.json: the full JobKit. It holds the 02 kit, the new levelBindings, the gauges, traits 364-367 and the `e28Monk` rules block.
  - data/jobs/e28-kits/MNK/spec-rotation.json: 7 brackets (30-49, 50-59, 60-69, 70-79, 80-89, 90-99, 100), each with st, solo, ogcd and aoe lists.
  - data/jobs/e28-kits/MNK/ownership.json: every MNK and PGL action row (Lv1-100) and every trait row, with level, quest and status.
  - src/Reimagined.Runs/E28KitMnk.cs: the overlay loader, switch OF_E28_KITS. It revalidates with the existing JobData.Validate, ValidateSpec and E-value checks.
  - src/Reimagined.Combat/E28MonkGauges.cs: the gauge and resource rules, a partial CombatWorld in the PugilistGauges.cs pattern.
  - tests/Reimagined.E28KitMnk.Checks: 17 checks on the rules-host path.
- build_kit_mnk.py: regenerates the four data files from the local sheet exports. It asserts the sheet facts it relies on.
- apply_hooks.py: applies the six hooks (see HOOKS.md).

## MEASURED (local sheets / exports)
- Every action id, name, unlock level, quest, GCD flag, cast, recast, charges, cooldown group and potency comes from the Action rows in
  data/jobs/generated/mnk/actions.json, which is the TC sheet export. Quests come from Action.UnlockLink:
  - 25761 and 36940: q66094.
  - 70: q66597. 25762: q66598. 25763 and 36941: q66599. 16473: q66600. 69: q66602.
  - 4262: q67563. 3547 and 36942: q67564.
  - 3543, 3545, 25764, 25765 and 25882: q67567. 7396: q67966.
  - The checks enforce them through the loader's E-grant-level, E-recast, E-value and E-spec-quest-lock checks, plus `names_levels_verbatim_from_sheet`.
- Traits come from data/jobs/generated/mnk/traits.json, which is the Trait sheet:
  - 160 (Lv38, 80 %) and 245 (Lv74, 100 %): 鬥氣 on a weaponskill crit.
  - 364-367 疾風迅雷: 5/10/15/20 % at Lv1/20/40/76.
  - 428 (Lv54, q67564), 429 (Lv74), 430 (Lv82), 512 (Lv86), 513 (Lv90) and 577 (Lv92): action upgrades.
  - 431 (Lv84): 輕身步法 3 charges. 432 (Lv88): 義結金蘭：鬥氣 always grants. 433 (Lv60, q67567): 震腳 grants 脈輪.
  - 518 (Lv84) and 660 (Lv94): potency raises.
  - 578 (Lv96, 絕空拳預備 15 s) and 579 (Lv100, 乾坤鬥氣彈預備 20 s).
- Statuses come from data/jobs/generated/mnk/statuses.json: 107-109 forms, 110 震腳 (3 stacks), 2513 無相身形, 1182/2173, 1185/2174, 1413,
  2687, 1179/2008 and 3841-3843.
- 鬥氣 cap: 5, and 10 under 義結金蘭：鬥氣. The source is the Action text of 3547/16476 in actions.json.
- 魔猿身形 conditional potency 120: `conditionalPotency.「魔猿身形」中` of Action 62 at Lv26.
- 六合星導腳 per-鬥氣 potency 80: `perStackPotency` of Action 16476 at Lv80.
- Gauge wire layout (work/lane-gauges/gauge_wire.json, MonkGauge) is MEASURED-STATIC only. It is not used by this patch.

## INFERRED (labelled in the data)
- Rotation ORDER is web-informed, from the sources already recorded in data/jobs/rotations/mnk.json:
  - S2-S3: TC/global official job guide.
  - S4-S7: The Balance MNK basic, leveling and advanced guides, and the 7.4 openers.
  - Each bracket's `basis` field names the source. No numbers were taken from the web.
- 必殺技 resolution:
  - 3 identical 脈輪 gives 蒼氣砲 / 真空波.
  - 3 distinct 脈輪 gives 爆裂腳 / 鳳凰舞.
  - 2 kinds gives 翻天腳.
  - Both 鬥氣 (太陰 and 太陽) gives 鬥魂旋風腳 / 夢幻鬥舞.
  - This follows the Action 25764 and blitz tooltips. The planner picks the outcome ability directly.
- 鬥氣 on crit: there is no crit model, so the rules use only the guaranteed-crit case. 魔猿身形 連擊/猿舞連擊/破壞神腳 crit always (tooltip), and Traits 160/245 supply the chance. Other weaponskill crits give nothing, so 鬥氣 flow is lower than in the game.
- Forms gate their skills via requiresStatus. 震腳 and 無相身形 bypass the gate through hook H3.

## OPEN
- The opener order in the sources is image-only, so each bracket's `openerNote` is web-informed text without an exact frame order.
- In-combat 鐵山鬥氣/空鳴鬥氣/陰陽鬥氣/萬象鬥氣 gain uses 02's outOfCombatGaugeGain. The in-combat value is unverified.
- Stat rows for Lv51-99 are OPEN (see the blk-level-cap lane). Damage numbers above 50 use the existing stat fallback.
- 25764 必殺技 client button: the mapping from the client hotbar id to the resolved outcome is unresolved in the front.
- The front gauge_wire.py has no MNK table, so the client gauge display is unverified.
- Role actions 內丹/掃腿/浴血/牽制/親疏自行/真北 are not defined here, to avoid a cross-lane `melee.*` id collision. They are recorded in ownership.json.
- Nothing here is client or human-play evidence.

## What was run (scratch)
- `dotnet build`, using the local SDK with the sandbox environment variables and a private --artifacts-path, of:
  - Reimagined.E28KitMnk.Checks
  - Reimagined.JobSim
  - Reimagined.PglRotation.Checks
  - Result: 0 errors.
- `Reimagined.E28KitMnk.Checks <scratch root>`: 17 passed / 0 failed.
  - Run 2 is in checks-run2.txt.
  - Run 3, after the class rename to E28KitMnk, is in the same scratch folder.
- With the switch off:
  - `JobSim validate`: 19 jobs, 167 tables.
  - `starters`: 27/0. `roles`: 26/0. `rotation`: 12/0.
  - `PglRotation.Checks`: 13/0. This shows the switch-off path is unchanged.
- With OF_E28_KITS=MNK, `JobSim validate` reports 19 jobs, 184 tables.
- Mutation checks:
  - Trait 367 gcd changed to 1.5 is caught by R4 (`90 ticks after … expected 120`).
  - 義結金蘭 granted at Lv69 refuses to load (E-grant-level).
  - A chakraCap mutation was not caught at Lv60, because 鬥氣 never exceeded 5 there. G2 only bites when the source overflows.
- Test coverage:
  - R1: owned only. R2: sheet unlock ≤ level. R4: GCD spacing against the trait-adjusted recast, and oGCD recast/charges. R5: confirm accepted.
  - R6: something used. R7: oGCD attacks are in the spec bracket. R8: deterministic.
  - G1: every resource within [0, max]. G2: 鬥氣 ≤ 5 outside 義結金蘭. G3: the 脈輪 count equals the kinds. G4: gaugeCost is met.
  - G5: blitz preconditions. G6: no 震腳 while 脈輪 are held (Lv60+).
  - Quest-gate negatives at 54, 60 and 70. Ownership at 30, 54, 59, 60, 92 and 100.
  - Single target at 30, 40, 50, 54, 60, 70, 80, 90, 92 and 100. AoE at 30, 50, 86 and 100.

## Engine lacks (to express MNK faithfully)
- A crit model: 鬥氣 on crit and the crit/DH buffs. 義結金蘭 party 鬥氣 is partial: only self and the party-chance roll.
- Positionals and 真北 planning: the rear/flank potencies of 破碎拳/雙龍腳/崩拳/虎襲崩拳 are not planned, and the planner never moves for them.
- Line AoE: 萬象鬥氣圈, 夢幻鬥舞 falloff, and 鳳凰舞/翻天腳 caster-centred falloff, since secondaryTargetMultiplier is not applied to caster-centred areas.
- Auto-attack haste from 疾風迅雷 and 疾風極意. Only the GCD part is modelled.
- 金剛極意 damage-reduction plus HoT and 金剛周天 heal, 真言 heal-received, 浴血 lifesteal and 內丹 self-heal. Defensive role logic for AI companions is limited to these.
- A gap closer on a utility, for 輕身步法 movement. It is planned only as a charge sink outside combat.
- Party buffs on AI companions: 義結金蘭 damage-up applies to the party, but companions do not plan around it.
- A client 必殺技 hotbar id that resolves to the outcome action.
