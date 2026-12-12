# kit-AST status (占星術師, ClassJob 33, Lv30-100)

Engineering evidence only. Nothing here is client behaviour or human play: the original client has not been run with this kit.

## Deliverable
- `kit-AST.patch`: 12 NEW files, no existing file edited:
  - `data/jobs/e28-kits/AST/astrologian.json`: catalog part (job AST, 47 abilities `ast.*`, build `ast.foundation`);
  - `ast.json` (curated: 57 dispositions = every generated action), `ast.kit.json` (9 gauges, 21 traits, 23 level bindings,
    autoRotation healer-v1, `astRules`), `strategy.json`, `ast.spec.json` (7 brackets 30/50/60/70/80/90/100, st / aoe / ogcd + opener
    oracle), `kit-table.json` (per-level owned set Lv30-100, every action row with level tables, traits, gauges, gaps);
  - `src/Reimagined.Combat/AstrologianGauges.cs` (draw alternation, set clear, draw MP +20%, level-gated 神諭預備 / 太陽星座預備,
    光速 cast reduction), `src/Reimagined.Runs/E28KitFiles.cs` (e28-kits path pick);
  - `tests/Reimagined.AstKit.Checks` (planner checks K1-K12), `tools/e28/kit_ast/check_ast_kit.py` (raw-sheet cross-check A1-A7),
    `tools/e28/kit_ast/build_ast_kit.py` (the generator; lane copy `build_ast_kit.py` is identical).
- `HOOKS.md`: 7 one-line hooks (manifest entry, 3 JobData path lines, 2 Kit.cs lines, 1 Casting.cs line); `apply_hooks.py` applies them
  by anchor. Evidence files: `run-final.log`, `result-final.json` (every action sequence of the final run).

## MEASURED (local sheets; file:line or sheet row)
- Job: raw ClassJob row 33 Column0 `占星術師`, Column1 `AST`; start level 30 and unlock quest 67548 from the
  `data/jobs/generated/ast/actions.json` `job` header (startingLevel / unlockQuestId).
- Every ability against the raw Action row (check_ast_kit.py A1, 0 failures, 47 abilities): Name, ClassJobLevel, Cast100ms, Recast100ms,
  PrimaryCostType 3 / PrimaryCostValue x100 (MP), MaxCharges, Range, UnlockLink. Examples: 3596 凶星 L1 cast 1.5 MP400; 3598 災星 L54
  UnlockLink 67558; 25874 大宇宙 L90 recast 180 MP600; 3606 光速 recast 90 MaxCharges 2; 37017 星極抽卡 / 37018 靈極抽卡 L30 recast 55
  CooldownGroup 17; 37029 神諭 L92; 37031 太陽星座 L100.
- Potencies / heals / HoTs / DoTs / charges per level: `parsed.levelBrackets` of `data/jobs/generated/ast/actions.json` (the local
  tooltip tables) -> `kit-table.json actions[*].*ByLevel` and level bindings (25871 落陷凶星 250 -> 270 at 94; 3614 先天稟賦 charges 2 at
  78, 3 at 98; 16556 天星交錯 2 at 88).
- Hand-typed values (A7, 0 failures): each found in the local tooltip text of its action and equal to the kit value: 建築神之塔 恢復力400,
  太陽神之衡 其他職業 3%, 戰爭神之槍 遠程 6%, 放浪神之箭 +10%, 世界樹之幹 / 擢升 / 太陽星座 -10%, 占卜 +6%, 大宇宙 others -40%, 神諭 others
  -50%, 光速 -2.5 秒, 命運之輪 5 秒 / 15 秒 / 8 米, 天星交錯 shield 200% of the heal, draws +20% of maximum MP. Mutating a name, a level and a
  percentage in a copy made the checker report 5 failures (A1, A5, A7), so it is not vacuous.
- Traits: all 21 rows with ClassJob 33 plus role trait 644 (raw Trait sheet, A2 0 failures). Trait 189 Level 68 Value -300 (光速 90 -> 60),
  Trait 644 Level 94 Value -200 (即刻詠唱 60 -> 40), 122 L20 / 125 L40 multipliers, 631 L70 王冠, 632 L92 神諭預備, 635 L100 太陽星座預備.
- Statuses: 22 named statuses checked against the raw Status sheet (A3 0 failures); 光速 = Status row 841 (not in the generated export).
- Quest gates (Action.UnlockLink -> RequiredQuestId via JobData.ApplyQuestLocks): 3601 陽星相位 67551, 3615 重力 67553, 3612 星位合圖 67554,
  3598 災星 67558, 3613 命運之輪 67560, 16553 天星衝日 67561.
- Engine path (code read, not client): from Lv70 the first 星極抽卡 is chosen by the generic healer weave `PlanGaugeGenerator`
  (src/Reimagined.Combat/RoleRotation.cs:317, an oGCD whose gains all fit under their maxima) before the spec weave; below 70 the
  王冠 gauges have maximum 0, so the generator skips it and the spec plays it. The draw is the same either way (on cooldown).

## INFERRED
- Gauge model of the 7.3 draw: 9 resources (6 arcana, 王冠之領主 / 王冠之貴婦 from 70, `umbralDraw` alternation). That a new draw
  discards the unplayed card of the other set is INFERRED from the one-card-per-出卡-slot wording (astRules gaugeClear).
- Card values on the AST itself: 3% 太陽神之衡 (healer = other job), 6% 戰爭神之槍 (healer counted as ranged: web-informed S3).
- aoeMinTargets 2: arithmetic from local potencies (重力 120 x2 > every 凶星 rank; 中重力 130/140 x2 > 落陷凶星 250/270).
- healer-v1 thresholds copied from the WHM kit (implementation_choice).
- Rotation ORDER, web-informed from `data/jobs/rotations/ast.json` S2 https://www.thebalanceffxiv.com/jobs/healers/astrologian/leveling-guide/
  and S3 https://www.thebalanceffxiv.com/jobs/healers/astrologian/basic-guide/ (patch 7.3): DoT refresh at <= 3 s then the best 凶星;
  占卜 from 5 s of combat (S3: after the third GCD), then on cooldown; 神諭 when ready; 光速 at 2 charges or inside 占卜; damage cards and
  王冠之領主 inside 占卜 or when 占卜 is >= 15 s away; heal cards below 80% HP or within 3 s of the next draw; 中間學派 below 80% average
  HP; 太陽星座 when prepared. No new page was read in this lane; the repo's earlier research was reused.
- Opener: measured Lv100 `焚灼, 星極抽卡, 光速, 落陷凶星, 落陷凶星, 占卜, 神諭, 太陽神之衡, …`. The S3 text opens with a pre-pull 落陷凶星
  (the engine has no pre-pull, so it starts with the DoT) and puts 占卜 after the third GCD. The measured order matches that shape but
  not the guide's exact sequence. The oracle lists in ast.spec.json are documentation; K12 asserts the shape.

## Runs (scratch, outside the repo: `git archive` of HEAD b688cdf0 + `git apply kit-AST.patch` + apply_hooks.py)
- `git apply --check work/e27/lanes/kit-AST/kit-AST.patch` from the repo root: exit 0. The applied files are byte-identical to stage/.
- Build (work/engine_route/dotnet, DOTNET_CLI_HOME / NUGET_PACKAGES / MSBuildEnableWorkloadResolver=false, private --artifacts-path):
  0 warnings, 0 errors (TreatWarningsAsErrors).
- `check_ast_kit.py` against the raw exd: 47 abilities, 21 traits, 22 statuses, 71 levels, 0 failures.
- `Reimagined.AstKit.Checks` (one complete run, no timeout wrapper, `run-final.log`): **AST KIT 95/95**. The cases:
  - 28 levels 30-100: a 130 s single-target client-timed run (repeated at 30/50/60/70/80/90/100 for K10), a 60 s three-dummy AoE run,
    and a 90 s rules-timed "AI" run with every gate-quest flag;
  - quest-free runs at 45/54/60/64/100;
  - a 90 s "dmg" run at 30/60/78/88/98/100 (the dummy hits the AST for 30% HP every 4 s).
  Results:
  - no failure, and no GCD outside the spec bracket;
  - Lv100 single target in 130 s: 52 GCDs, 2 占卜, 2 神諭, 2 王冠之領主, 光速 instants 14;
  - Lv90 AoE opens with 大宇宙 then 中重力, and Lv45 AoE uses 重力;
  - quest-free Lv54/60 keep 凶星 (no 災星);
  - the heal side used 吉星, 先天稟賦, 吉星相位, 天星交錯, 王冠之貴婦, 中間學派 and 太陽星座 (Lv100), with minimum HP 395-500 of 1000 and no
    death.
- Not run: tools/suite (forbidden for lanes); tests/Reimagined.Runs.Checks / JobSim with AST in the catalog. OPEN: suites that count
  every catalog job may change once H1 lands.

## What the rules engine lacks to express AST (OPEN)
1. Ground-targeted placement and delayed detonation: 地星 7439 / 星體爆轟 8324 (owned, never used).
2. Channelled actions that end on movement/action: 命運之輪 3613 (one application only).
3. HP-scaled heals: 先天稟賦 400-900 by missing HP (flat 400).
4. Heal-received multiplier (放浪神之箭 +10%), heal +20% (中間學派), heal mirroring (星位合圖), heal at status expiry (擢升 500),
   stored-damage heals (大宇宙 / 小宇宙), delayed party heals (天宮圖 / 陽星天宮圖 16557/16558), the 中間學派 barriers.
5. Critical hits (Trait 124 福星效果提高).
6. Level tables for status values: `hotPotency` is not a top-level gameplay key, so the Lv85 HoT increases (trait 499) cannot be bound.
7. Party buff targeting: cards target self in solo (SpecTarget = self for non-attacks). Job-type card values (melee/ranged) need a role
   tag on the recipient. An AI AST in a party should play 太陽神之衡 on a melee member and 戰爭神之槍 on a ranged member.
8. NaturallyInstant does not see 光速, so a walking client refuses a 光速 spell ("client-walking").
9. Job start at 30: the AST track starts at Lv1 after UnlockJob (the test grants 50*L*(L-1) experience). The flag jobquest.67548 is not
   wired to a playable quest on the route. ClassJobIds (front) stops at NIN (c5-hw-jobs note). The front gauge wire has no AST card gauge.
10. AI companion AST: Companions.Candidates needs StartingTownId or CompanionWeaponId, which AST lacks (not a starting class), so AST is
    never recruited. Party healing is the generic healer-v1 tier; there is no AST-specific party logic.
11. No pre-pull actions (the S3 opener starts with a pre-pull 落陷凶星 and a pre-placed 地星).

## Known limits / next
- No check failure. Limits:
  - 王冠之貴婦 and the heal cards are played only below 80% HP or within 3 s of the next draw; otherwise the next draw discards them.
  - 地星 is never used.
  - Cards always go to the AST itself.
- Next: front gauge wire for the cards, CompanionWeaponId for AST, a recipient role tag for cards, the healer-side gaps above.
