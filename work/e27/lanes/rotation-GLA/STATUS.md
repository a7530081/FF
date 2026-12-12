# Lane rotation-GLA: 劍術士 (GLA) Lv1-50 and 騎士 (PLD) Lv30-50 automatic rotation

Labels: MEASURED (file:line or sheet row read in this lane) / INFERRED / OPEN. Engineering checks only. Nothing ran in the client, no server was started, and no git write was made. Rules-level test results are not client behaviour.

## Deliverables (against HEAD 2843b51; both pass `git apply --check` from the repo root, separately and together)

| patch | files (all NEW except the hook) | effect |
|---|---|---|
| `0001-gla-pld-spec-overlay.patch` | `src/Reimagined.Runs/GlaSpecOverlay.cs`, `data/jobs/spec-overlays/gla.json`, `data/jobs/spec-overlays/pld.json`, `tests/Reimagined.RotationGLA.Checks/{Program.cs,Reimagined.RotationGLA.Checks.csproj}` | Overlay applier, overlay rules, and 13 checks. Inert: nothing calls the applier. |
| `0002-optional-loader-hook.patch` | `src/Reimagined.Runs/JobData.cs` (1 line, line 56) | The one-line hook. Needs 0001. Even with the hook, nothing changes unless `OF_GLA_SPEC_OVERLAY=1`. |

The hook replaces `kit.Spec = StrategyConditions.ReadSpec(specPath);` with
`kit.Spec = GlaSpecOverlay.Apply(StrategyConditions.ReadSpec(specPath), jobsDirectory, abbr);`
It sits before `ValidateSpec`, so the overlaid entries are parsed and checked, including the questLock against RequiredQuestId. Only `gla` and `pld` are touched. Every other job gets back the same instance.

Switches: `OF_GLA_SPEC_OVERLAY` is off by default. The overlay acts only when the variable equals `1`. If an overlay op straddles a bracket edge (for example after the generator changes its brackets), loading fails with a message and nothing is half-applied. The durable fix is to move these rules into the generator input (`tools/job_audit/spec_rotations.py` / `work/lane-rotations/derive/derived-rotations.json`). After that, delete the overlay.

The generated `data/jobs/spec-rotations/gla.json` and `pld.json` ("do not edit by hand") are not modified.

## Original kit vs. what the engine does (Lv1-50)

Source: MEASURED `data/original-client/progression/GLA.json` (TC Action / ClassJobCategory / Trait sheets) and potencies from `data/jobs/generated/{gla,pld}/actions.json` (parsed ActionTransient text, client 2026.11.05). The quest names come from `work/e26/plan/class-GLA.md` and progression `jobStone`.

| Lv | Action (id) | sheet facts | engine before (generated spec + tank duties) | lane change |
|---|---|---|---|---|
| 1 | 先鋒劍 (9) | GCD 2.5 s, potency 150 | spec st | none |
| 2 | 戰逃反應 (20) | oGCD 60 s, +25% 20 s | spec ogcd, no condition. MEASURED here: fired as `spec.ogcd.clip` at 0.0 s with the target 12 m away | `combat.in_melee_range` added (GLA brackets 2-51, PLD 30-51) |
| 4 | 暴亂劍 (15) | combo after 9, 100 / combo 260 | spec st | none |
| 6 | 日全蝕 (7381) | caster circle r5, 120 | AoE at 3 or more targets in every bracket | Lv6-25: 2 or more targets (see arithmetic) |
| 8 | 鐵壁 (7531, role) | 90 s | tank.mitigate-low | none |
| 10 | 盾牌猛擊 (16) | GCD weaponskill 100 + stun 6 s | catalog utility (stun only, no potency), used by tank.interrupt | none (OPEN-1) |
| 10 | 鋼鐵信念 (28) | stance toggle | tank.stance | none |
| 12 | 下踢 (7540, role) | 25 s stun | tank.interrupt | none |
| 15 | 投盾 (24), quest 65798 箭雨中的勝機 | range 20, 100, preservesCombo | not in spec. Fallback PlanDamageLoop step 0 `ranged.uptime` (RoleRotation.cs:246) already throws it. MEASURED: 3 lobs at 12 m, none without 65798 | appended as the last st/aoe entry (questLock 65798), so the spec states it. Same behaviour |
| 15 | 挑釁 (7533, role) | 30 s | tank.provoke-loose | none |
| 18 | 插言 (7538, role) | 30 s | tank.interrupt | none |
| 22 | 雪仇 (7535, role) | 60 s | tank.reprisal | none |
| 26 | 戰女神之怒 (21) | combo after 15, 100 / 330 | spec st | none (AoE threshold 3 is kept from 26; see arithmetic) |
| 30 PLD | 深奧之靈 (29), quest 66591 自由騎士的誓約 | oGCD 30 s, 270 | spec ogcd. MEASURED: used with the quest, absent without it | none |
| 32 | 親疏自行 (7548, role) | 120 s | no rule found that presses it (OPEN-4) | none |
| 35 PLD | 盾陣 (3542), quest 66592 | Oath 50, -15% 4 s | gauge.sheltron / tank.mitigate-short (RoleRotation.cs:395-406) | none; not exercised by lane tests |
| 38 | 預警 (17) | 120 s, -30% 15 s | tank.mitigate-low (MEASURED in the Lv45 drives) | none |
| 40 PLD | 日珥斬 (16457), quest 66593 | combo after 7381, 100 / 220, caster circle r5 | AoE at 3 or more targets | Lv40-51: 2 or more targets when 日珥斬 is owned |
| 45 PLD | 保護 (27), quest 66595 | Oath 50, 20 m, 12 s | rulesImplemented false, so no ability and no rule | none (OPEN-2) |
| 48 | 退避 (7537, role) | 120 s | catalog `shirk`, no automatic use seen | none |
| 50 | 厄運流轉 (23) | oGCD 30 s, caster circle 140 + DoT 30 for 15 s | spec ogcd (MEASURED in use). Catalog has no DoT | none (OPEN-3) |
| 50 PLD | 神聖領域 (30), quest 66596 | invulnerable 10 s, 420 s | tank.invulnerable | none |

Traits: 防護精通 (317, Lv1, -20%) and 忠義精通 (209, PLD Lv35, quest 66592). They are not changed here.

## AoE breakpoint arithmetic (INFERRED from MEASURED sheet potencies; recomputed by the test from the generated sheet files)

This compares the average potency per GCD with the combo always kept, ignoring the cost of switching between chains.
- **Lv6-25:** the single-target loop is (150+260)/2 = 205. 日全蝕 does 120 × N, so N=2 gives 240 > 205. **The threshold becomes 2.** The project's own `data/jobs/rotations/gla.json` GLA.b3-b5 `aoe.threshold 2` and `curated/gla.kit.json areaBreakpoints` agree. The generated spec used 3.
- **Lv26-50, GLA, and PLD without 日珥斬:** the loop is (150+260+330)/3 = 246.7, and N=2 gives 240 < 246.7. **Threshold 3, unchanged.**
- **PLD Lv40-51 with 66593:** the AoE loop is (120+220)/2 = 170 × N, so N=2 gives 340 > 246.7. **Threshold 2.** The 2-target 日全蝕 entry carries `can_use:pld.prominence`. Without the quest the bracket therefore behaves like the generated spec: 2 targets fall through to the single-target combo.
- The new AoE entries count enemies around the caster (`enemies.near.self(5)`), because 7381 and 16457 are caster-centred with EffectRange 5. The list choice still uses the engine's target-centred count (SpecRotation.cs:23).
- class-GLA.md mismatch 3 recorded the threshold as an owner decision. This patch takes the sheet arithmetic. The owner can still refuse it by leaving the switch off.

## Tests (tests/Reimagined.RotationGLA.Checks, inside 0001)

They were run in a scratch copy of HEAD (`git archive HEAD src/Reimagined.{Runs,Combat,Geometry} data/jobs`) under the session temp dir. The build used `work/engine_route/dotnet` with a private `--artifacts-path`, `-m:1`, `MSBuildEnableWorkloadResolver=false` and TreatWarningsAsErrors, and gave 0 warnings and 0 errors.
- **Without the hook:** 13/13 passed with `OF_GLA_SPEC_OVERLAY=0` and with `=1`.
- **With the 0002 hook** (scratch copy): 13/13 passed with `=0` and with `=1`. The run printed `loader hook active: yes` only when the switch was on.

The checks:
- **Data:**
  - `data_overlay_thresholds_match_sheet_potency_arithmetic`: GLA Lv6-50 and PLD Lv30-50 against the generated sheet potencies.
  - `data_overlay_is_inert_without_switch_and_keeps_quest_locks`: same instance returned when disabled; other jobs untouched; bracket edges unchanged; brackets above Lv51 identical; every questLock equals RequiredQuestId.
- **Band 1-15:**
  - GLA Lv1 uses 先鋒劍 only.
  - GLA Lv5 runs the combo plus 戰逃反應, with no AoE.
  - GLA Lv10 with 2 mobs uses 日全蝕 with the overlay and not with the generated spec; with 1 mob it runs the combo.
- **Band 16-30:**
  - GLA Lv20 with 2 mobs uses 日全蝕.
  - GLA Lv28 runs the 先鋒劍→暴亂劍→戰女神之怒 order and keeps threshold 3: no AoE on 2 mobs, AoE on 3.
  - GLA Lv20 at 12 m: 投盾 only with 65798, and never in melee.
  - 戰逃反應 waits for melee reach (it does fire at 12 m with the generated spec).
  - PLD Lv30 uses 深奧之靈 only with 66591.
- **Band 31-50:**
  - GLA Lv45 uses no AoE on 2 mobs, AoE on 3, and no PLD action.
  - PLD Lv45 with 2 mobs alternates 日全蝕/日珥斬 only with 66593 and the overlay.
  - PLD Lv50 on a single target uses 厄運流轉, 深奧之靈 and the 戰女神之怒 combo.

Not run: the repo's existing suites (`work/e14/run-suites.sh` is forbidden; the lane changes no shared file while the hook is absent), any client or server, and any drive with real field monsters or a party.

## OPEN (not in the patch)

1. **盾牌猛擊 (16)** is a GCD weaponskill in the sheet (ActionCategory 3, recast group 58, potency 100, stun 6 s). The catalog `gladiator-starter.json` keeps it as an off-GCD stun with no potency. Fixing it changes PlanInterrupt timing for every user of the catalog. It never wins on damage (100 < 150).
2. **保護 (27, PLD Lv45, quest 66595):** there is no catalog ability and no redirect mechanic in the engine. Its role-appropriate trigger has no source.
3. **厄運流轉** DoT 30 / 15 s (sheet text) is missing from the catalog, so the engine under-counts it. Its ordering against 深奧之靈 is unaffected.
4. **No automatic rule was found** that presses 親疏自行 or 退避, and none was added. Whether they should be pressed is OPEN.
5. **戰逃反應 ttk gate:** `rotations/gla.json` says `target.ttk>=15`, but the generated spec has none, and on field chains it is unclear that holding it is better. This was not added.
6. **Not in the local sheets:** combo window length, auto-attack weapon delay (AutoAttack.cs uses 3.0 s / 90 as an implementation choice), and the TP/MP costs of 7.x (none listed for GLA weaponskills).
7. **Live dummies receive interrupts.** In the drives, 盾牌猛擊, 下踢 and 插言 fire as `tank.interrupt` against plain dummies that have no attacks. This is existing engine behaviour and was not changed.

## Questions only a live session can answer

- **AoE breakpoint:** does a GLA at Lv6-25 with 2 pulled field mobs actually press 日全蝕, and does the original client show the hits on both targets?
- **投盾 and 戰逃反應 on approach:** does the player-controlled GLA, walking in from range, use 投盾 and then 戰逃反應 only after arriving in melee?
- **PLD after 66593:** does the 日全蝕→日珥斬 combo display in the client, and are the TC names correct in the log?
- **Sheltron overcap:** does the gauge.sheltron overcap rule fire at Oath 100 in a real PLD fight? Not exercised by these tests.
