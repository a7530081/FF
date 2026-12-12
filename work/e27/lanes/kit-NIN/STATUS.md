# kit-NIN STATUS (2026-12-13)

**Scope.** ROG 雙劍士 (ClassJob 29) Lv1-50 and NIN 忍者 (ClassJob 30) Lv30-100. This is a patch lane: it adds new files only.

**Build base.**
- The lane started at HEAD 4f1717d6. The final build is from HEAD 021a8c61.
- `git diff 4f1717d6 HEAD -- data/jobs src/Reimagined.Combat src/Reimagined.Runs tools/suite/tests` is empty, so the inputs did not move.

## Deliverables

- **Patch.** `kit-NIN.patch`: 15 new files, sha256 3088a2e5….
  - `git apply --check` passes from the repo root (HEAD 021a8c61).
  - The files:
    - `data/jobs/e28-kits/NIN/`: `build_kit.py`, `kit-table.json`, `rotation-brackets.json`, `build-manifest.json`, `README.md`, and `overlay/` (7 files);
    - `src/Reimagined.Combat/NinjaGauges.cs`;
    - `tests/Reimagined.NinKit.Checks/{Program.cs, Reimagined.NinKit.Checks.csproj}`.
- **Builder.** `build_kit.py` (lane copy = `stage/data/jobs/e28-kits/NIN/build_kit.py`).
  - Inputs: `git show HEAD:` of `data/jobs/generated/{rog,nin}/{actions,traits}.json`, `rogue-starter.json` and `curated/*`, plus the TC Status and Quest sheets (via `tools/job_audit/_skilldefs_sheets.py`).
  - It is deterministic: a rerun gives byte-identical output for all 10 json files (MEASURED).
- **Patch builder.** `make_patch.py`.

## What the kit holds (MEASURED from the sheets)

- **kit-table.json:**
  - 48 Action rows: ROG, NIN, the conditional ninjutsu rows and 6 role actions, with every sheet column and the tooltip brackets;
  - 25 Trait rows (ROG 4, NIN 21);
  - 25 Status rows;
  - 4 gauge rules;
  - 121 level rows (ROG 1-50, NIN 30-100), each with the owned actions, quest gates and traits.
- **Quest gates.** Each comes from the `Action.UnlockLink` of the generated sheet, with its name from the Quest sheet:
  - 65680 沉默的悲鳴: 飛刀
  - 65681 以命換金: 奪取
  - 65748 月與影: job, 天之印, 忍術, 風魔手裏劍
  - 65750 術與印: 地之印, 火遁, 雷遁
  - 65752 忍與盜: 縮地
  - 65768 攻與守: 人之印, 冰遁, 風遁, 土遁, 水遁
  - 65770 師與徒: 活殺自在
  - 67220 國與寶: 八卦無刃殺
  - 67221 追與逃: 強甲破點突
  - 67222 冰與命: 夢幻三段, Trait 515
  - 68488 影隱忍法帖: 天地人
- **Engine catalog.** 38 abilities: 31 new, plus the 7 existing ids kept.
  - **ROG rows:** 雙刃旋, 絕風, 飛刀, 奪取, 攻其不備, 旋風刃, 血雨飛花.
  - **NIN rows:** 斷絕, 夢幻三段, 風魔手裏劍, 火遁, 雷遁, 冰遁, 風遁, 水遁, 活殺自在 (plus 活殺 雷遁/火遁 variants), 劫火滅卻, 冰晶亂流, 天地人 (plus the 3 steps), 八卦無刃殺, 強甲破點突, 大蝦蟆, 介毒之術, 六道輪迴, 命水, 分身術, 殘影鐮鼬, 月影雷獸爪, 月影雷獸牙, 百雷銃, 蝦蟆仙, 是生滅法, 天理人道.
  - **Sheet values.** Every potency, combo, positional and conditional potency is a sheet bracket value, bound per level through `levelBindings`. The checker asserts this.
  - **Trait potency raises on ROG rows** (NIN-only `adaptedValues`), copied verbatim from the trait text:
    - 516 at Lv74: 絕風 120, 旋風刃 140
    - 522 at Lv84: 雙刃旋 220, 絕風 160, 飛刀 200
    - 661 at Lv94: 雙刃旋 300, 絕風 240, 旋風刃 220
- **Gauges** (NIN kit `resources`):
  - 忍氣 `ninki`: 0-100, from Lv62 (Trait 165).
  - 風纏 `kazematoi`: 0-5, from Lv54 (Action 3563 text, ability-gated by quest 67221).
  - 月影雷獸預備 `raiju`: 0-3, from Lv90 (Status 2690 Column7 = 3, Trait 441).
  - Trait 584 (Lv45): 戰技 GCD 2.5 × 0.85.
- **Spec rotations.** `overlay/spec-rotations/{rog,nin}.json` hold 13 ROG brackets (1-100) and 31 NIN brackets (30-100). Each has an st, aoe (3+ targets) and ogcd priority list. `rotation-brackets.json` gives the readable names.

## Labels

**INFERRED**, read from tooltip wording:
- 風纏: one point spent per 旋風刃.
- 忍氣 on combo: the extra is 0 / 5 / 10 over the per-hit 5, so 15 total at Lv84.
- One mudra charge per ninjutsu.
- 月影雷獸: one stack per use.
- 夢幻三段: 3 × 180 as one hit.
- 秘技預備 is consumed by 是生滅法 or 蝦蟆仙.
- Melee 戰技 (range -1/0) clear 月影雷獸預備.
- Status Column7 = max stacks.
- Target debuffs (攻其不備 / 百雷銃 / 介毒之術 / 奪取) use `damageTakenMultiplier`, which applies to every attacker. TC says "the player" for 攻其不備 and 百雷銃.

**OPEN:**
- The mudra press time. 0.5 s is used: ninjutsu GCD = presses × 0.5 + the sheet 1.5 s.
- The 天地人 step GCD (1.5 s, from the sheet 2265 / 2267 / 2271 rows).
- The 月影雷獸預備 30 s timer.
- The 忍氣 cap source: 100, from work/lane-gauge-audit gauge-rules.json.
- The auto-attack part of Trait 584.
- Combo + positional potency together: the engine takes comboPotency on a combo.
- Trait-raised combo and positional potencies on ROG rows. The trait text gives only the base potency.

**web-informed (order only).** Source: https://www.thebalanceffxiv.com/jobs/melee/ninja/basic-guide/.
- Suiton before Kunai's Bane.
- Raiton / Hyosho on 1-2 targets, Katon / Goka / Huton / Hellfrog / Deathfrog on 3 or more.
- Aeolian Edge only with 風纏 ≥ 1, otherwise Armor Crush.
- Pool 忍氣 for the buff windows, never overcap.
- Bunshin on cooldown.

## Checks run

All checks ran in scratch outside the repo, from `git archive HEAD` plus the patch. Nothing ran in the game, on a server or through run-suites.

**Tree p: patch only.**
- Every project builds: 0 warnings, 0 errors.
- NinKit.Checks exits 2 (`HOOKS MISSING`), as designed.
- JobSim:
  - validate ok (19 jobs, 165 level tables);
  - starters 27/0;
  - roles 26/0;
  - rotation 12/0.
- So the patch alone changes nothing.

**Tree i: patch + hooks C1-C3 + data D1-D7.**
- JobSim:
  - validate ok (19 jobs, 192 level tables);
  - roles 26/0;
  - rotation 12/0.
  - starters 27 / **1 failure**: only `## NIN L50 dummy` and `## NIN L50 pack` changed (52 → 61 lines; Trait 584 GCD 2.125 s on the E21 planner path). The integrator step is HOOKS E1.
- route_rotation and Reimagined.Combat.Checks, p vs i: see "Route and combat" below.

**Tree f: final patch + hooks.**
- `Reimagined.NinKit.Checks`: **38 passed, 0 failed**.
- On every one of 32 bracket scenarios:
  - L1: only owned actions are used.
  - L2: the sheet unlock level is met, and so is every quest of every source row.
  - L3: every resource stays in [0, max], and a spender is used only with the gauge paid.
  - L4: consecutive GCDs are at least the expected GCD apart (sheet recast × Trait 584, or ninjutsu presses + 1.5 s). The mudra charges are checked against an independent 2 × 20 s model. oGCDs respect the sheet recast or their shared group.
  - L5: no confirm is refused or cancelled.
  - L6: nothing but the 3 steps runs inside 天地人.
  - Every run is deterministic (2 runs identical).
  - Every key action of the bracket is used at least once.
- Kit table = sheets.
- Engine kit ⊆ the kit-table level row.
- Quest gates both ways:
  - no NIN without 65748;
  - 雷遁 needs 65750;
  - 天地人 needs 68488;
  - 67222 swaps 斷絕 → 夢幻三段;
  - 飛刀 needs 65680;
  - Lv66 介毒之術 replaces 奪取;
  - Lv92 百雷銃 replaces 攻其不備;
  - ROG owns no `nin.*`.
- The order 天地人 → 風魔 → 雷遁 → 水遁 holds.
- 風纏 ≤ 5, 忍氣 ≤ 100, 月影 ≤ 3; 0 忍氣 below Lv62; no NIN gauge on ROG.
- Weaponskill gaps: NIN Lv45 ≥ 127 ticks, ROG ≥ 149 ticks.

### Measured openers (tree i/f, single target unless noted; 60 ticks/s)

| Job / level | First actions |
|---|---|
| ROG L26 | 雙刃旋, 奪取, 絕風, 旋風刃, … |
| NIN L30 | 風魔, 奪取, 雙刃旋, 絕風, 旋風刃 |
| NIN L45 | 水遁, 攻其不備, 奪取, 斷絕, 雷遁, combo |
| NIN L50 | 水遁, 攻其不備, 奪取, 活殺自在, 活殺雷遁, 斷絕, 雷遁 |
| NIN L54 | … 雙刃旋, 絕風, 強甲破點突, then 旋風刃 alternating (風纏 max 2 = the spend works; without it 強甲 would fill to 5) |
| NIN L70 | 水遁, 攻其不備, 介毒, 活殺, 活殺雷遁, 天地人, 風魔, 雷遁, 水遁 (TCJ), 雷遁, 夢幻三段 |
| NIN L80 | … 活殺, 冰晶亂流, 天地人 ×3, 雷遁, 命水, 分身術 |
| NIN L100 | 水遁, 百雷銃, 介毒, 活殺, 冰晶亂流, 天地人 ×3, 雷遁, 天理人道, 命水 |
| NIN L100, 4 targets | 風遁, 百雷銃, 介毒, 活殺, 劫火滅卻, 天地人 ×3, 火遁, 天理人道, 命水 |

These are engineering facts of the rules engine only. They are not client behaviour and not human-play evidence.

## Route and combat (tree p vs i)

- **route_rotation** (`tools/suite/tests/route_rotation`, the host path): p 45/45, i 45/45.
- **Reimagined.Combat.Checks**: p 115/1, i 115/1.
  - The one failure is the same in both trees: `territory_totorak_pack_present`, because `state/conversion-cache` is not copied to scratch, by rule. It is environmental and not caused by this lane.
  - The runtime catalog grows from 207 to 238 abilities; the 3 unsupported ids are unchanged.
- **Final tree f** (final patch + C1-C3): `Reimagined.NinKit.Checks` gives **nin-kit: 38 passed, 0 failed** (exit 0, NIN_KIT_SECONDS=90).

## Engine gaps (what the rules engine lacks for this job)

1. **Mudra input.** There are no per-press mudras, 忍術 失敗 (通靈之術) or mudra order. Each ninjutsu is one folded GCD. The client action ids for the 天地人 / 活殺 variants (outside the generated rows) are OPEN for the wire.
2. **Pets / shadows.** 分身術 shadow hits (160/160/80, +5 忍氣 each) are not simulated, so the 忍氣 economy is lower than in the original.
3. **Ground zones.** 土遁之術 (zone, 18 s) and 縮地 (ground-target movement) are missing.
4. **Out-of-combat states.**
   - 隱遁 (non-combat only) is missing, and with it the pre-pull 攻其不備 for ROG 18-50 and NIN 18-44. 攻其不備 stays closed there.
   - The pre-pull 水遁 and the 隱遁 mudra reset are missing.
5. **Positionals with True North.** The melee role actions 真北, 牽制, 浴血 and 親疏自行 are not in the catalog; the shared set lives in pugilist-starter.json. Combo + positional potency are not combined.
6. **Shapes.** 介毒之術 cone (8 m) hits the main target only. 縮地 and 月影雷獸爪 have no gap-close movement.
7. **Statuses.**
   - Stack-accumulating statuses (月影雷獸預備) are modelled as a gauge, with no timer.
   - "Player-only" vulnerability (攻其不備 / 百雷銃) acts as party-wide.
8. **AI companions / party.** NIN has no party buff in 7.x beyond the target debuffs. Party-wide 受傷加重 sharing and multi-NIN debuff overlap are untested.
9. **Client wire.** `work/original-client-run/gauge_wire.py` has no NIN table. 忍氣, 風纏 and mudra are not sent to the client gauge (OPEN), so the job gauge UI cannot reflect them.
