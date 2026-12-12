# E27 lane rotation-PGL: PGL 格鬥士 / MNK 武僧 automatic rotation, Lv1-50

Patch lane. The only main-tree write is this folder. Every build and run happened in a scratch copy outside the repo
(`%TEMP%/claude/s/190163945200/scratchpad/pgl`). Headless engineering evidence only: nothing here shows client display, client behaviour or human play.

## Patches (choose ONE; both are full diffs against HEAD = current working-tree bytes of the touched files)

| file | what it does | `git apply --check` (repo root, 2026-12-12) |
|---|---|---|
| `01-pgl-mnk-data.patch` | data only, existing keys; no engine change | OK |
| `02-pgl-mnk-gauges-engine.patch` | superset of 01, plus the 功力 gauges and 鐵山鬥氣 (new engine file + 4 one-line hooks + 3 key rows) | OK |

- 02 already contains everything in 01. Apply 01 **or** 02, never both: the second one would fail.
- None of the touched files had uncommitted edits at the time of the check (`git status` clean for them; byte-compare with the scratch base = identical).
- Line endings: in the repo, `git apply` writes using the repo's `core.autocrlf=true`. In a non-repo scratch dir the same patch produced CRLF for Kit.cs, RoleRotation.cs, GameplayKeys.cs and starters-golden.txt, whose index form is LF. The content is identical (EOL-only difference, verified).

## What the patches change (PGL and MNK only)

### 01 (data)

**1. 鐵山靠 25761 is now implemented as `pgl.steel_peak`** (`data/jobs/pugilist-starter.json`; PGL and MNK allowedSkillIds)
- oGCD, potency 180, 3 m, recast 1.0 s, costs 5 鬥氣, usable only in combat (`requiresCombat`).
- Ownership: Lv15 and quest 66094 鬥魂不再, set automatically from Action.UnlockLink by `JobData.ApplyQuestLocks`.
- MEASURED from generated `data/jobs/generated/pgl/actions.json` row 25761:
  - ClassJobLevel 15, UnlockLink 66094, recast 10 (×0.1 s), CooldownGroup 1, PrimaryCostType 28 value 5;
  - tooltip「威力：180」「發動條件：自身處於戰鬥狀態且鬥氣5階」, Icon 2530.
- The curated pgl/mnk.json disposition changes from "not implemented" to implemented, and gains a draftPool entry (needed by the loader E-pool-undeclared check; the Roguelike pool itself is inactive).

**2. New kit resource `chakra` 鬥氣** (`curated/pgl.kit.json`, `curated/mnk.kit.json`)
- Maximum 5, unlock Lv15.
- MEASURED: Action 36940 tooltip「最多可以累積5階」; Status 793 鬥氣.

**3. 疾風迅雷 traits as `gcdSeconds` on the form weaponskills** (tag `form`)

| trait | level | value |
|---|---|---|
| 364 疾風迅雷 | Lv1 | 2.375 s |
| 365 疾風迅雷效果提高 | Lv20 | 2.25 s |
| 366 疾風迅雷效果提高II | MNK Lv40 | 2.125 s |

- MEASURED: trait tooltips 5% / 10% / 15% shorter weaponskill recast, from 2.5 s.
- Tick rounding: 142 / 135 / 128 ticks at 60 Hz. The rounding is INFERRED (Math.Round, banker's rounding).

**4. Spec rotations regenerated for pgl/mnk** with the unchanged `tools/job_audit/spec_rotations.py`
- L15+ brackets now keep the derived ogcd entry「25761 when 鬥氣>=5」(questLock 66094) instead of dropping it.
- Effect: PGL kept 368→382 entries, MNK 412→426.
- Only `spec-rotations/pgl.json` and `mnk.json` change. `evidence/jobs/spec-rotation-coverage.json` also changes when the generator runs but is NOT in the patch: the integrator should rerun the generator after applying.

**5. `tests/Reimagined.JobSim/starters-golden.txt`**
- The PGL L1/L18/L30 and MNK L30/L50/L50-pack sections are regenerated, and only those 6 sections change.
- The change is tick spacing from the traits: 150→142/135/128 ticks, so 48→51/54/57 GCDs in the window.

**6. New test project `tests/Reimagined.PglRotation.Checks`** (net8.0 exe)
- Run: `Reimagined.PglRotation.Checks <project root>`.
- There is no .sln in the repo, so the integrator builds it directly.

### 02 (adds)

**7. `src/Reimagined.Combat/PugilistGauges.cs`** (NEW, partial CombatWorld; no ability id in code). Three data keys:
- `gaugePotencyBonus {gauge: +N}`: the bonus is added when the gauge is at least 1, and one point is spent.
- `gaugeGainInStatus {status, gain}`: the gain applies only while the named self status is active before the action.
- `outOfCombatGaugeGain {gauge: N}`: fills the gauge out of combat and starts the global recast. In combat it is refused ("requires-out-of-combat").
- `PlanOutOfCombatGauge`: the AI uses it when it has no enemy.

**8. Kit data**
- New gauges:

| gauge | name | max | unlock |
|---|---|---|---|
| `raptorFury` | 盜龍功力 | 1 | L18 |
| `coeurlFury` | 猛虎功力 | 2 | L30 |
| `opoFury` | 魔猿功力 | 1 | L50 |

- `chakra.requiresAbility = pgl.steeled_meditation`.
- Gauge rules on abilities:
  - 雙掌打 gaugeGain raptorFury 1;
  - 破碎拳 gaugeGain coeurlFury 2;
  - 雙龍腳 gaugeGainInStatus 魔猿身形 → opoFury 1;
  - 正拳 +200 raptorFury; 崩拳 +150 coeurlFury; 連擊 +200 opoFury.
- New ability `pgl.steeled_meditation` 鐵山鬥氣 (36940): Lv15, quest 66094 (UnlockLink), icon 218, recast 1.0 s, out of combat 5 鬥氣.
- Spec regenerated again: PGL kept 403, MNK 447. The 功力 atoms now map to gauges, e.g. L18「雙掌打 when 盜龍功力==0」, then 正拳; L50「連擊 when 魔猿功力>=1」 before 雙龍腳.

**9. One-line hooks in shared files** (marked `E27 rotation-PGL hook`). All are inert unless an ability carries the new keys.

| file | hook |
|---|---|
| `Casting.cs` (potency) | `potency += GaugePotencyBonus(actor, ability);` after the positional line |
| `Casting.cs` (UseUtility) | `else if (OutOfCombatGaugeUse(actor, ability) is { } outOfCombat) { if (!outOfCombat.Accepted) return outOfCombat; }` before the generic data-utility comment |
| `Kit.cs` (GaugeTransactions) | `GaugeGainInStatus(actor, ability);` after the gaugeGain line |
| `RoleRotation.cs` (PlanRole) | `if (enemy is null) return;` → `if (enemy is null) { PlanOutOfCombatGauge(actor, owned); return; }` |
| `Reimagined.Runs/GameplayKeys.cs` | rows `gaugePotencyBonus` / `gaugeGainInStatus` (Parameter), `outOfCombatGaugeGain` (Behaviour) |

**10. Golden:** the starters golden for 02 is byte-identical to 01's. The outline planner used by JobSim (no SpecRotations) never reads 功力.

## Switches

- Rotation choices only take effect under `CombatRules(SpecRotations: true)`. OriginalFront sets this by default (Program.cs:295, `OF_SPEC_ROTATION`). JobSim's default world keeps the outline planner.
- Quest gating uses the existing path: ApplyQuestLocks plus RunService quest flags `jobquest.N`. With the default `OF_QUEST_LOCK_INTERIM` on, quest-gated actions are owned by level alone, as today for every job. The tests turn the interim off.
- 02's engine code is inert for any ability without the three new keys. Only PGL/MNK data carries them.

## Evidence labels

**MEASURED** (local TC 7.3 sheets via `data/jobs/generated/{pgl,mnk}/actions.json` and `traits.json`, and `data/original-client/progression/PGL.json`):
- Levels and unlocks:
  - 53 連擊 L1; 54 正拳 L4; 56 崩拳 L6; 61 雙掌打 L18; 62 破壞神衝 L26; 66 破碎拳 L30; 74 雙龍腳 L50;
  - 70 地烈勁 L30 (q66597); 16473 四面腳 L45 (q66600); 25761 / 36940 L15 (q66094).
- Potencies:
  - 53: 180, [50-100] 魔猿功力 380;
  - 54: 260, [18-100] 盜龍功力 460;
  - 56: 230, flank 290, [30-100] 猛虎功力 380/440;
  - 61: 340; 66: 280, rear 340; 74: 240; 25761: 180.
- Fury text:
  - 61「追加效果：盜龍功力」; 66「追加效果：2階猛虎功力」; 74「魔猿身形狀態中追加效果：魔猿功力」;
  - bonus lines「…的威力提升200/150/200」.
- 36940 tooltip: 5 stacks out of combat at once; condition 鬥氣 under 5; triggers the weaponskill recast.
- Traits 364 / 365 / 366: 5 / 10 / 15%.
- The local TC Status sheet has no 盜龍功力 / 猛虎功力 / 魔猿功力 rows. Searched by name; only 107-109 forms, 793 鬥氣 and 3001 功力 exist.

**INFERRED:**
- 功力 is a gauge, not a status (7.x job gauge).
- One point is spent per boosted hit; there is no expiry.
- Max values 1 / 2 / 1 (from「2階」for 猛虎).
- GCD tick rounding.
- The 鐵山鬥氣 global recast uses the 2.5 s base, not the trait-shortened value.

**OPEN** (left closed, not guessed):
- In-combat 鐵山鬥氣 gain per use (not in tooltip).
- 鬥氣 generation from weaponskill crits (MNK Lv38 trait 160, 80%): the engine has no crit model, so in combat 鬥氣 only comes from the pre-pull fill.
- 連擊 crit bonus in 魔猿身形.
- Auto-attack part of 疾風迅雷 (AutoAttack.cs fixed interval).
- 空鳴拳 25763 / 空鳴鬥氣 36941 (Lv40; line AoE not modelled for players).
- 震腳 69 (L50 form-skip, 2 charges).
- 輕身步法 25762 (L35).
- 真言 65 (L42).
- Melee role actions 浴血 / 牽制 / 真北 / 親疏自行. These are shared `melee.*` ids in pugilist-starter.json with jobIds PGL/LNC/ROG, a cross-lane collision, so they were not touched here.
- Quests 66094 / 66091 / 66090 / 66597 / 66600 not playable end-to-end in the client yet.

## What I ran (scratch copies; dotnet = work/engine_route/dotnet with the required env, `-m:1`, private `--artifacts-path` in scratch)

- `spec_rotations.py` on the unchanged base reproduced HEAD byte-identically. On 01 and 02 only pgl/mnk spec files changed.
- `Reimagined.PglRotation.Checks` (13 checks: band 1-15 ×5, 16-30 ×4, 31-50 ×4):
  - **01: 13 pass / 0 fail** (data-only mode).
  - **02: 13 pass / 0 fail** (功力 + 鐵山鬥氣 mode; checks pre-pull 鬥氣 5, one 鐵山靠 after pull, damage ratios 460/180, 380|440/180 and 380/240).
- `Reimagined.Combat.Checks`: base 114/2, 01 114/2, 02 114/2. The 2 failures exist on base too: the totorak checks need `config/dungeons/totorak-study.json` and `state/` conversion cache, which are not copied, by rule.
- `Reimagined.JobSim`:
  - validate ok (19 jobs, 167 level tables);
  - starters 27/0 with the updated golden (before the golden update: 1 failure, only the 6 PGL/MNK sections);
  - roles 26/0; rotation 12/0 — for both 01 and 02.
- `git apply --check` from the repo root: both patches OK. Applying each to a scratch copy of base reproduced the scratch result (EOL-only difference, see above).
- Not run: run-suites.sh, OriginalFront, the game or any server (forbidden); AutoRotationChecks weave-count exemption for PGL/MNK unchanged (lines 102-104).

## Integrator notes / collisions

- After applying, rerun `tools/job_audit/spec_rotations.py`. It also rewrites `evidence/jobs/spec-rotation-coverage.json`.
- `starters-golden.txt` is shared by all lanes: re-merge by section if another lane also changes it.
- The outline planner (non-spec, JobSim/AI default) still loops 雙龍腳 / 雙掌打 / 破碎拳 at L50 and never uses 正拳 / 崩拳 / 連擊 after L30. This is pre-existing behaviour and is only fixed on the spec path.

## Questions only a live session can answer

1. Does the client show 鬥氣 and the three 功力 on the MNK/PGL job gauge?
   - work/lane-gauges/gauge_wire.json has a ClassJob 2/20 entry: MonkGauge.Chakra byte at payload offset 2 (MEASURED-STATIC, line 228).
   - The front encoder `work/original-client-run/gauge_wire.py` has no MNK table today, so the rules' `chakra` / `*Fury` resources are not sent to the client yet. That is front work outside this lane, needed as a one-row table there.
   - The 功力 field offsets are not in the listed reference fields (OPEN).
2. Does the client grey out / enable 鐵山靠 and 鐵山鬥氣 correctly when the quest-completed flag for 66094 is sent?
3. The actual GCD at Lv1/20/40 in the client recast display (2.37 vs 2.38 s etc.).
