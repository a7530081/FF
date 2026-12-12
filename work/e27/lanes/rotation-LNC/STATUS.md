# e27 lane rotation-LNC: automatic rotation for LNC 槍術士 / DRG 龍騎士, Lv1-50

Patch lane. The main tree is untouched apart from this folder. Labels used below: MEASURED (file:line or sheet row), INFERRED, OPEN.
This is engineering evidence only. Nothing here was run in the client, and nothing here claims client behaviour.

## Deliverables

| file | content | `git apply --check` (repo root, HEAD 2843b51) |
|---|---|---|
| `01-lnc-life-surge-data.patch` | data: 龍劍 (Action 83) added to the engine catalog, curated pool rows, a 櫻花怒放 rear positional, regenerated LNC/DRG spec rotations | passes |
| `02-lnc-rotation-checks.patch` | new test project `tests/Reimagined.LancerRotation.Checks` (new files only) | passes |

The two patches are independent. Patch 02 run against data without patch 01 fails 7 of its 15 checks; that failure is intended.

**Line endings.** The touched JSON files are stored CRLF in the index (`git ls-files --eol`: i/crlf w/crlf). The patch text is LF, and `core.autocrlf=true` is set.
- I applied both patches in a scratch git repo outside the main repo, using the same index state (CRLF blobs) and `core.autocrlf=true`.
- The result was byte-identical to the generator output, CRLF included.

## What the patch does

### Gap analysis: sheet vs engine, Lv1-50

Sources:
- Generated TC Action rows: `data/jobs/generated/{lnc,drg}/actions.json`, from the 7.3 TC sheets.
- Engine catalog: `data/jobs/lancer-starter.json`.
- Spec rotation: `data/jobs/spec-rotations/{lnc,drg}.json`.

The gap table at HEAD:

| Lv | action (TC name, id) | sheet facts (MEASURED, generated actions.json) | engine at HEAD | this patch |
|---|---|---|---|---|
| 1 | 精準刺 75 | GCD 2.5, potency 170 | lnc.true_thrust, ok | no change |
| 4 | 貫通刺 78 | combo after 75, potency 100, combo 250 | ok | no change |
| 6 | **龍劍 83** | oGCD (能力), recast 40 s, cooldown group 15, no combo break (preservesCombo). Text: 1 weaponskill crits and restores HP, 持續時間 5秒 | **missing from the catalog**. The spec dropped every 83 entry (`evidence/jobs/spec-rotation-coverage.json` LNC.L6..L26 "action not in catalog") | **added** as `lnc.life_surge` |
| 8 / 10 | 內丹 7541 / 掃腿 7863 | role actions | melee.second_wind / melee.leg_sweep (shared pugilist-starter.json) | no change |
| 12 | 浴血 7542 | role, recast 90, 20 s, "一部分" of damage to HP | not implemented | OPEN (no number in the sheet) |
| 15 | 貫穿尖 90 | GCD, 20 m, potency 150, preservesCombo, UnlockLink 65591 實力的證明 | catalog ok. No spec entry; used only by the `PlanDamageLoop` `ranged.uptime` fallback (RoleRotation.cs:246) | no data change; the behaviour is now tested |
| 18 | 開膛槍 87 | combo after 75, potency 100 / 210, 龍槍 30 s +10 % | ok. Status 2720 | no change |
| 22 / 32 / 50 | 牽制 7549 / 親疏自行 7548 / 真北 7546 | role | not implemented | OPEN (shared melee role table) |
| 26 | 直刺 84 | combo after 78, potency 100 / 380 | ok | no change |
| 30 | 猛槍 85 | recast 60, 20 s +10 %, UnlockLink 65975 勇氣的證明 | ok | no change |
| 30 | 跳躍 92 (DRG) | recast 30, 20 m, potency 250, UnlockLink 66603 龍眼 | ok | no change |
| 35 | 迴避跳躍 94 (DRG) | movement 15 m back, grants 貫穿尖效果提高 (Status 1870) 15 s, UnlockLink 66604 | not modelled (movement) | OPEN |
| 40 | 死天槍 86 (DRG) | GCD, line (CastType 4), range 10, potency 110, UnlockLink 66605 | approximated as a caster-centred circle of radius 10 | OPEN (no line shape key in the engine) |
| 45 | 龍翼滑翔 36951 (DRG) | movement, UnlockLink 66607 | not modelled | OPEN |
| 50 | 櫻花怒放 88 | combo after 87, potency 100, **rear 140**, combo 220, **combo rear 260**, DoT 40 for 24 s | combo and DoT ok; no positional | **added** `positional: rear` and `positionalPotency: 140` |
| 50 | 龍炎衝 96 (DRG) | recast 120, potency 500, radius 5, other targets -50 %, UnlockLink 66608 | ok | no change |

DRG traits up to Lv50: none. The first trait is 跳躍效果提高, Lv54, in `generated/drg/traits.json` (MEASURED). LNC has only role traits, at Lv94 and Lv98.

### Files changed by patch 01

All of these are this class's own files.

**`data/jobs/lancer-starter.json`**
- New ability `lnc.life_surge`, named 龍劍:
  - sourceActionIds [83], level 6, icon 304 (TC Action icon); jobIds LNC.
  - Gameplay: `ogcd`, `cooldownSeconds 40.0`, `castSeconds 0.0`.
  - `applyStatus`: self, `龍劍`, 5 s, `consumedBy: weaponskill`, `sourceStatusId 116`.
- Added to the `allowedSkillIds` of LNC and DRG.
- `lnc.chaos_thrust` gains a rear positional at 140.

**`data/jobs/curated/lnc.json` and `data/jobs/curated/drg.json`**
- The disposition reason for 83 now says it is implemented and that the crit and heal are not modelled.
- New draftPool entry 83 at minPermanentLevel 6. The pool is the loader's validation rule (E-pool-undeclared) and is not a Roguelike draft.

**`data/jobs/spec-rotations/lnc.json` and `data/jobs/spec-rotations/drg.json`**
- Regenerated, not hand-edited: `tools/job_audit/spec_rotations.py` ran in a scratch mirror against the patched catalog.
- With HEAD data the generator reproduced all 19 HEAD spec files byte-for-byte, plus the coverage evidence. With the patched catalog, only lnc.json and drg.json changed.

New spec oGCD entries:
- Lv6-17: `lnc.life_surge` when `level>=6`, `cooldown.ready`, `combo.last:lnc.true_thrust`. That is, it is woven before 貫通刺.
- Lv26-29: when `combo.last:lnc.vorpal_thrust`, so before 直刺.
- Lv30-51 (LNC and DRG lists): after 猛槍 / 跳躍 / 龍炎衝, when `combo.last:lnc.vorpal_thrust`.

The conditions come from the derived rotation `work/lane-rotations/derive/derived-rotations.json`, LNC.L6 and DRG.L30-L50 `ogcd_priority`.

### Not shipped (integrator)

- `evidence/jobs/spec-rotation-coverage.json`: the generator rewrites it. It is a shared file, so it is not in the patch. Rerun `py -B tools/job_audit/spec_rotations.py` after applying. In my run only the LNC/DRG kept/dropped counts change: LNC kept 341 / dropped 408, DRG kept 408 / dropped 341. `quest-locked-actions.json` did not change.
- `data/original-client/progression/LNC.json`: generated by `work/lane-jobs/gen_progression.py`. It carries `rulesImplemented` flags that will still say 83 is not implemented. Regenerate it with its own tool, not by hand.
- `tests/Reimagined.JobSim/starters-golden.txt`: unchanged. `starters` against the patched data gives 27 scenarios, 0 failures, and the output is byte-identical to the golden. JobSim does not use spec rotations.

## Switches

- **No new switch.** Once patch 01 is applied the change is live wherever spec rotations are on. `OF_SPEC_ROTATION` is on by default; `Program.cs:295` sets `SpecRotations` unless the variable is `"0"`.
- `OF_SPEC_ROTATION=0` returns to the E21 planner. JobSim starters golden is identical, so the E21 path does not pick 龍劍 in those scenarios (INFERRED from the golden).
- Code cannot gate one ability per job without touching shared code. Reverting the patch is the off switch.
- `OF_QUEST_LOCK_INTERIM` (default on) is unchanged. 貫穿尖 / 猛槍 / 跳躍 / 死天槍 / 龍炎衝 still count as owned while their gate quest is not reachable on this route.
- Patch 02 is a new, unregistered test project. It is not in any suite runner.

## Evidence labels

- **MEASURED**
  - Action rows 75/78/83/84/85/86/87/88/90/92/94/96/36951 and role actions, via the generated actions.json from the local 7.3 TC Action sheet.
  - Status rows, read in a bounded way from `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` with `tools/job_audit/local_excel.py`:

    | row | name | description |
    |---|---|---|
    | 116 | 龍劍 | 「下次發動的戰技必定打出暴擊，並且附帶吸收HP的效果…」 |
    | 2175 | 龍劍 | 「下次發動戰技造成的傷害提高」 |
    | 120 | 龍槍 | 「下次發動跳躍或破碎衝的傷害提高」 |
    | 2720 | 龍槍 | 「攻擊所造成的傷害提高」 |
    | 1864 | 猛槍 | (猛槍 status) |
    | 1870 | 貫穿尖效果提高 | (貫穿尖 status) |

    Both 116 and 2175 use icon 210302.
  - That 2720 is the existing disembowel status is consistent: its description matches the 龍槍 text of Action 87.
  - The derived conditions: derived-rotations.json LNC.L6..L26 and DRG.L30..L50.
- **INFERRED**
  - `sourceStatusId 116` for 龍劍. Its description matches the Action 83 text (crit plus HP). 2175 has the same name and icon. Which row the 7.3 server applies is not in the sheets.
  - `consumedBy: weaponskill` with 1 stack: Action text "1次戰技".
  - Solo field play at Lv6-17 does not use 龍劍, because the derived `solo_ogcd_priority` is `[]` (an empty list, not null). That is derive's choice, not mine.
- **OPEN**
  - 龍劍 damage effect: guaranteed crit, and the "受暴擊發動率提高" conversion. The engine has no crit model, so there is no multiplier.
  - 龍劍 HP restore amount: not in the sheet text.
  - **Lv18-25 has no 龍劍.** The derived entry `cooldown.ready:83 && combo.step.hit2 && status.self:龍槍 remaining>5s` is dropped: the generator maps `combo.step.hitN` only through the entry's own Action.ActionCombo, and 83 has none. Integrator hook: in `tools/job_audit/spec_rotations.py` `entries()`, for an oGCD with `combo.step.hit2`, map to `combo.last:<first action of the chain>` (75). This is a shared-tool change, so it is not done here.
  - Combo window seconds: not derivable from the sheets; the engine default is 30.
  - 櫻花怒放 combo rear 260: no `comboPositionalPotency` key in the engine.
  - DoT status row for 櫻花怒放: 118, 979 or 2719 by name.
  - 死天槍 line shape.
  - 浴血 / 牽制 / 親疏自行 / 真北 (shared melee role actions).
  - 迴避跳躍 and the 250-potency 貫穿尖 branch.
  - 龍翼滑翔.

## What I ran (scratch `%TEMP%/claude/.../scratchpad/e27lane-rotLNC-7f3a`, outside the repo)

1. Generator determinism: with HEAD data, the spec_rotations.py output matched HEAD for all 19 spec files and the coverage file. With the patched data, only lnc.json and drg.json differ.
2. The repo's dotnet (work/engine_route/dotnet), with `DOTNET_CLI_HOME`, `NUGET_PACKAGES`, `MSBuildEnableWorkloadResolver=false`, `-m:1` and a private `--artifacts-path`. Build: 0 warnings, 0 errors.
3. `Reimagined.LancerRotation.Checks <mirror>`: **15 passed, 0 failed**. Against HEAD data: 8 passed, 7 failed (the 龍劍 and positional checks), as intended.
   - Data: catalog vs TC row (name, level, recast, cast, potency, combo potency, DoT, rear positional, combo predecessor); quest gates equal Action.UnlockLink.
   - Lv1-15:
     - 精準刺 only at Lv3.
     - 精準刺→貫通刺 at Lv5, no 龍劍.
     - Lv6 party list: 龍劍 is woven between 精準刺 and 貫通刺, at least 40 s apart, and its status is applied.
     - Lv10 solo: 龍劍 is held.
     - Lv15 with the interim off and no 65591: 貫穿尖 is not owned.
     - With 65591 at 12 m: 貫穿尖 only, through `ranged.uptime`; in melee: never.
     - With the interim on: owned.
   - Lv16-30:
     - Lv20: 開膛槍 when 龍槍 is down, else 貫通刺; INFO that 龍劍 is not used.
     - Lv26: 直刺 only after 貫通刺, 龍劍 between them.
     - Lv30: 猛槍 only with 65975; never a DRG action; spec off still attacks with no spec rules.
   - Lv31-50:
     - DRG Lv40: 猛槍, 跳躍 and 龍劍.
     - DRG Lv40 with 66605 and 3 targets: 死天槍 from `spec.aoe`; never without the quest.
     - DRG Lv50: 櫻花怒放 only after 開膛槍, with its DoT, and 龍炎衝.
     - LNC Lv50: 櫻花怒放 and no DRG actions.
4. On the patched mirror:
   - `Reimagined.JobSim validate`: ok, 19 jobs, 165 level tables.
   - `starters`: 27 scenarios, 0 failures, golden byte-identical.
   - `roles`: 26 scenarios, 0 failures.
   - `Reimagined.JobEngine.Checks`: 55 passed, 0 failed, the same as HEAD data. The save-migration check ran without `state/`, which was not copied.
5. `git apply --check` of both patches from the repo root: passes.

Not run:
- Server.Checks PacingChecks (E22 spec / matrix): it needs config, state and spawn data I did not copy.
- `work/e14/run-suites.sh`, any server, the client.

## Questions only a live session can answer

1. Does Action 83 apply Status 116 or 2175 in this 7.3 TC client? Look at the buff icon tooltip after 龍劍.
2. Does the client's own hotbar accept the server's oGCD 龍劍 cast at the planned weave point, i.e. no animation-lock clip?
3. Live kill pacing at Lv6-17 with and without 龍劍, against the derived oracle in spec-rotations lnc.json.
4. Combo window length, for the server-side `comboSeconds`.
