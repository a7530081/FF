# rotation-THM lane: STATUS (2026-12-12)

Scope: automatic rotation for THM 咒術士 Lv1-50 and its job BLM 黑魔道士 Lv30-50 on the original kit (owner 2026-12-08 rule: best damage
rotation the currently owned skills allow; owned = level + completed class/job quest). Patch lane: nothing in the main tree was written;
deliverables are the three patches below plus two helper scripts in this folder.

## Patches (all `git apply --check` OK from the repo root against the working tree of 2026-12-12 ~20:40)

| Patch | Files | What | Switch |
|---|---|---|---|
| 0001-thm-spec-overlay-and-checks.patch | NEW `src/Reimagined.Runs/SpecOverlay.cs`; NEW `data/jobs/spec-rotations/overlays/thm.json`, `.../overlays/blm.json`; NEW `tests/Reimagined.ThmRotation.Checks/` (csproj, Program, Harness, Checks, Probe, Variants) | Per-class overlay loader and the THM/BLM overlay data, plus the checks | Inert: nothing reads the overlays until 0003 (or an equivalent line) is registered. New files only. |
| 0002-spec-target-for-element-transitions.patch | `src/Reimagined.Combat/SpecRotation.cs` (one expression in `SpecTarget`, line 42) | Aims 大火焰 152 / 大暴雪 154 spec entries at the enemy | Not switchable; optional. It changes BLM too (measured below). Shared file, so the integrator decides. |
| 0003-jobdata-overlay-hook.patch | `src/Reimagined.Runs/JobData.cs` (+1 line after line 56) | The hook | This is the registration. |

The hook, if added by hand: in `JobData.LoadManifest`, right after `kit.Spec = StrategyConditions.ReadSpec(specPath);` (JobData.cs:56) add
`jobErrors.AddRange(SpecOverlay.Apply(kit.Spec, jobsDirectory, abbr));`. It must come before `ValidateSpec`, because ValidateSpec
parses the conditions in place. An unparsed entry fires unconditionally (seen once in this lane's own test, then fixed).

## Findings

1. **THM Lv35-51 stall (MEASURED in the scratch harness, cause MEASURED in code and data).**
   - Cause: `tools/job_audit/spec_rotations.py:207` gives a class its job's brackets from Lv30, and drops the job-only entries. evidence/jobs/spec-rotation-coverage.json `jobs.THM.dropped` lists e.g. BLM.L35.st action 154 and BLM.L35.ogcd action 158, "action not in catalog for THM".
   - THM does not own 大暴雪 154 or 魔泉 158: both are ClassJob 25 (data/original-client/progression/THM.json:354 and :481).
   - What is left at Lv35-44 has no ice entry and no oGCD. Lv45-51 has no Thunder (大雷電 153 was dropped).
   - Result: Fire III, Fire until MP is gone, then 暴雪 from Astral Fire, which only clears it (TC text of 142: 在處於星極火狀態時只會解除該狀態). Then there is no MP and no rule. Idle 66-69 s of 90 s (99 of 120, 279 of 300) at Lv35/38/42/45/50, with or without quests.
   - Lv1-34 THM and BLM Lv30-50 single-target idle ≤ 1.8 s per 90 s.
2. **Fix (0001 thm.json, INFERRED order).**
   - Lv35-41 / 42-44 / 45-49 / 50-51 (the generated Lv50-51 bracket is one unit, so Lv51 is included).
   - Single-target list: Fire III on 火苗 (trait 32, Lv42); 火焰 in Astral Fire while affordable; 雷電 on 雷雲 with the target DoT ≤ 3 s and ttk ≥ 12; 暴雪 in Umbral Ice below 9600 MP; Fire III from Umbral Ice or neutral at ≥ 9600 MP.
   - oGCD list: 星靈移位 in Astral Fire when Fire cannot be paid (no 火苗, cooldown ready); 醒夢 in Umbral Ice below 6000 MP in combat.
   - AoE list: the generated Lv35 head (Fire II from ice ≥ 9000 MP, Thunder II, Fire II in fire, Blizzard II at 3+ targets), then the single-target list.
   - Thresholds and conditions are copied from the generated THM Lv30-34 / BLM brackets. None is a new number.
   - The order was chosen by dummy damage over 300 s in the harness (`variants_w.py`):

     | Variant | Lv35 | Lv42 | Lv50 |
     |---|---|---|---|
     | w1 | 38170 | 47485 | 47885 |
     | w3 (no 醒夢) | 38170 | 47885 | 47485 |
     | w5 (中暴雪 to UI3) | 37074 | 48029 | 48029 |
     | w2 (Transpose to fire instead of Fire III) | 36565 | 46865 | 46865 |

     w2 also idles 6.6-7.2 s. Differences within w1/w3/w6 are ±1 % (火苗 RNG).
   - Shipped w6 (= w1 plus the Fire III entries). With 0002 those entries are live and w6 rises to 51327 at Lv42/50 (+8 %). Without 0002 they are dead and behaviour equals w1; the fallback `PlanElemental` casts Fire III, as before.
3. **Spec Fire III / Blizzard III entries never fire (MEASURED).**
   - `SpecTarget` (SpecRotation.cs:42) targets the caster unless the ability has potency or dotPotency.
   - `blm.fire_shift` / `blm.ice_shift` have no potency key: Casting.cs:271 uses 290 by default, which matches the sheet's 290 for 152 and 154.
   - So the cast is refused, and every generated spec entry for them (THM and BLM, many brackets) is dead. Fire III/Blizzard III only ever came from the `PlanElemental` fallback (trace: `elemental.neutral.fire3`, never `spec.st blm.fire_shift`).
   - 0002 fixes it.
   - BLM dummy damage over 300 s, without → with 0002:

     | Quests | Lv35 | Lv42 | Lv45 | Lv50 |
     |---|---|---|---|---|
     | all | 40295 → 40295 | 50346 → 53767 | 51845 → 55356 | 51760 → 53296 |
     | only 66609 | 36629 → 36629 | 45909 → 50103 | 45457 → 52873 | 45087 → 48832 |

     With 0002, BLM Lv42+ (all quests) no longer casts 魔泉 in 300 s. Damage is higher, but whether that is right is OPEN for a BLM lane.
   - Side effect of 0002 (INFERRED from code, not measured): Fire III / Blizzard III would start through `RoleUse` (RoleRotation.cs:53) instead of `PlanElemental.Try` (ElementalRotation.cs:143-171). That path skips the E9/E10/E19 overkill guard (no hard cast on a target the party is about to kill) and the Swiftcast/Triplecast preparation while moving.
   - The harness is solo against an inert dummy, so it cannot see this. Do not read 0002 as a pure damage gain. It needs a party measurement (live question 4).
4. **BLM Lv40-49 AoE without 冰寒 (66611) never leaves ice (MEASURED in the harness).** The generated AoE lists for 40-49 lack the "中火焰 from Umbral Ice" entry that 35-39 and 50 have, so the job casts 中暴雪 forever (31662 dmg / 300 s at Lv42). 0001 blm.json copies those four generated brackets unchanged and inserts that one entry after 冰寒. Measured over 300 s on three targets:
   - Without 66611: 31662 → 50442-51111 at Lv40/42/45/49.
   - With all quests: identical to base (55536, 冰寒 x119), so there is no behaviour change when 冰寒 is owned.
   - The overlay note records the sha256 of the generated blm.json, and the overlay check fails when blm.json changes. Rerun `make_overlays.py` then.
5. **Already present, no change needed (MEASURED in the harness).**
   - 崩潰 156 is cast only while moving (`elemental.move.scathe`), only from Lv15, and only with 65886; without the quest it is neither owned nor cast.
   - 魔法護盾 157 is owned only with 65889. It is cast by the existing `barrier-when-low` selector (strategies/thm.json, below 40 % HP, implementation_choice threshold, not sheet).
   - Lv1 casts only 暴雪. 火焰 from Lv2, 雷電 from Lv6, 中暴雪 / 中火焰 / 中雷電 on packs at the bracket's aoeMinTargets (4 at Lv12-13 and 20-25 by the derived spec).
   - BLM quest gates hold: 大暴雪 66610, 冰寒 66611, 大雷電 66612, 火光 66614 are never used without their quest.
6. **Value parity (MEASURED).** For every THM/BLM action learnt by Lv50, the engine's potency (level tables or catalog), DoT potency and seconds, cast (GCD attacks and transitions), MP (PrimaryCostType 3) and oGCD recast equal `data/jobs/generated/{thm,blm}/actions.json`, the TC sheet read with description text per level bracket. The check `value_parity_thm_blm_lv1_50_against_tc_sheet_extract` reports zero mismatches.

## Tests (scratch build outside the repo; dotnet from work/engine_route, private --artifacts-path)

`tests/Reimagined.ThmRotation.Checks <root> [--with-0002]`, 7 checks. Each band runs with gate quests absent and complete.

| Check | Covers |
|---|---|
| overlay_loads_validates_and_keeps_thm_coverage_contiguous_1_to_100 | Coverage stays contiguous Lv1-100 after the overlay |
| band_1_15_thm_uses_only_owned_actions_never_idles_and_scathe_needs_65886 | Lv1-15, including the 崩潰 / 65886 gate |
| band_16_30_thm_area_spells_by_level_and_quest_gated_manaward | Lv16-30 AoE spells, 魔法護盾 / 65889 gate |
| band_31_50_thm_class_returns_to_ice_and_keeps_casting | THM Lv35-50 stall fix |
| band_31_50_blm_job_quest_gates_and_area_without_freeze | BLM Lv30-50 quest gates and AoE without 冰寒 |
| value_parity_thm_blm_lv1_50_against_tc_sheet_extract | Engine values against the sheet extract |
| patch_0002_spec_fire_iii_entry_is_aimed_at_the_enemy | Only with --with-0002 |

What was run:

| Setup | Result | Notes |
|---|---|---|
| Fresh copy + 0001 only | 6 PASS | `--with-0002` there FAILS the 0002 check as expected (first rule `elemental.neutral.fire3`), a negative control. Info line: the loader without the hook still idles 69 s. |
| Fresh copy + 0001 + 0002 + 0003 | 7/7 PASS | Info line shows the hook path: 0 s idle |
| Overlay removed | 3 FAIL | Shows the checks detect the gaps |
| Existing `tests/Reimagined.Combat.Checks`, before and after 0002 + 0003 | 115 PASS / 1 FAIL in both, identical lists | The fail is `territory_totorak_pack_present`: state/ was not copied, by rule |

Combat.Checks does not prove 0002 safe: no test there enables `SpecRotations` (grep of tests/: only `tests/Reimagined.Server.Checks/PacingChecks.cs` sets it). So 0002 and 0003 are exercised only by this lane's checks and by the unrun PacingChecks.

Not run: Reimagined.Server.Checks (PacingChecks, which has E22 spec checks for THM Lv20/40), JobSim golden traces, run-suites.sh (forbidden), any client or server session. PacingChecks THM Lv40 asserts only class-usable actions; the overlay keeps that true, but it was not executed.

Harness differences from the host (INFERRED from code):
- The harness sets `QuestLockInterim = false` and does not pass `CombatCapabilities.Supports` to RunService.
- On the host, OF_QUEST_LOCK_INTERIM defaults to on (RunService.cs:926). Today's live THM Lv15 therefore owns 崩潰 without 65886 while 65886 is not reachable, and the same holds for the other gate quests that are not playable.

Intermittent movement with the overlay (2 s walk / 4 s stand, 90 s, hook build):
- THM Lv35 and Lv50 with all quests: 0 s idle.
- Without 65886: 19.1 s idle. That is below the 30 s spent walking and is expected: no instant spell is owned, and 雷電 needs 雲砧.

Harness limits (INFERRED):
- An inert dummy at 16 m and engine-internal damage numbers (no player stats); the damage values are only comparable with each other.
- Idle is sampled every 6 ticks.
- The "wander" pattern (2 s walk, 4 s stand) shows a timing artefact: a 3.5 s Fire III started ~1 s before the next walk is cancelled. That is not a rule defect, so it is not patched.

## Evidence labels

- MEASURED (sheet / file):
  - Action rows and unlocks: progression/THM.json actions/clientGates (152 Lv35 ClassJob 7; 154/158/159/153/162 ClassJob 25 with UnlockLink 66610/66609/66611/66612/66614; 156 UnlockLink 65886; 157 UnlockLink 65889).
  - Description values: generated/thm|blm/actions.json:
    - 141 Fire: 180 potency, 2.0 s, 800 MP; 火苗 40 % from Lv42.
    - 142 Blizzard: 180 potency, 2.0 s, 400 MP; only clears Astral Fire.
    - 144 Thunder: 100 + 45 potency DoT, 24 s; needs 雲砧, which is gained on entering or swapping an element.
    - 149 Transpose: switches to stage 1 of the other element, recast 5 s.
    - 152 Fire III: 290 potency, 3.5 s, 2000 MP; Astral Fire max.
    - 25793 Blizzard II from Lv35: Umbral Ice max.
    - 156 Scathe: 100 potency, 800 MP, 20 % double.
    - 7562 Lucid Dreaming: 21 s.
    - 158 Manafont at Lv30-57: all MP, Astral Fire max, 雲砧, recast 120 s.
  - Generator cause: spec_rotations.py:207. SpecTarget: SpecRotation.cs:42. Default 290: Casting.cs:271. Hook site: JobData.cs:56.
- MEASURED (scratch harness, engine only): the idle and damage numbers above. Not client evidence.
- INFERRED: entry order (simulated damage, single seed), the 9600 / 6000 / 9000 MP gates (copied from the generated brackets, simulator-derived), aoeMinTargets.
- OPEN:
  - 崩潰's 20 % double damage is not modelled in the catalog.
  - Catalog against sheet text at Lv30-57 (text facts, not numbers, BLM lane):
    - 魔泉 grants 雲砧 in the sheet, but the catalog does not. The catalog grants 3 Umbral Hearts at Lv30, which the sheet does not mention before Lv58.
    - 冰寒 grants hearts in the catalog; the sheet text at Lv40-57 has none.
    - 靈極魂 restores 2500 / 5000 / 10000 MP by stage in the sheet; the catalog models a heart.
  - Whether 中火焰 / 中暴雪 at Lv18-34 should grant 3 stages (catalog) when the text says only "星極火 / 靈極冰"; capped by the engine's per-level element maximum (not checked).
  - 昏亂 7560, 催眠 25880, 沉穩詠唱 7559, 乙太步 155 and out-of-combat 靈極魂 have no sheet-sourced trigger, so none is added.
  - The 醒夢 contradiction in data/jobs/rotations/thm.json openQuestions.
  - The 雷雲 duration (permanent per the TC text; another guide says 30 s).

## Questions only a live session can answer

1. A THM Lv35+ in the original client, after the Fire phase: does the server-driven 星靈移位 (149) then 暴雪 (142) show the client's Umbral Ice gauge stage 1 and the 雲砧 status, and does the client accept Fire III (152) from Umbral Ice at ≥ 9600 MP without a refusal?
2. Is 崩潰 (156) accepted from the server while the human walks (the spec `moving` condition reads MoveInput only; the fallback also counts ClientWalking)?
3. With 0002: does a spec-started 大火焰 / 大暴雪 produce the same cast bar, VFX and result packets as the fallback-started cast?
4. With 0002 in a party (AI companions): are there more cast cancellations or fizzles on targets the party kills mid-cast? 0002 bypasses the overkill guard for 152/154.

## Further OPEN

- THM Lv52+ still uses generated brackets under the same drop rule. This lane does not measure it (out of scope).
- BLM's own Lv30-50 values listed under OPEN above belong to a BLM lane.

## Helper files in this folder (not part of any patch)

- `make_overlays.py <tree>`: writes overlays/thm.json and overlays/blm.json into a tree. The BLM copy reads that tree's generated blm.json.
- `variants_w.py <scratch>`: writes the w1-w6 comparison overlays, for use with `... variants LEVELS file.json`.
