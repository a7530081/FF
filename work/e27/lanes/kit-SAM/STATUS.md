# kit-SAM STATUS (SAM 武士, start Lv50 to Lv100)

Labels: MEASURED = read from a local sheet export / file:line; INFERRED = derived, not stated by a local sheet; OPEN = unresolved.
Engineering checks only: nothing here is client behaviour or human play.

## What was run (scratch copy outside the repo, hooks H1-H8 applied by tools/e28_kits/apply_sam_hooks.py; final run = tools/e28_kits/cleanroom.sh: fresh copies of src + data/jobs, `git apply` of kit-SAM.patch, apply_sam_hooks.py, build, run; output in checks-output.txt)
- Patch alone (`SamuraiGauges.cs` without hooks) compiles against the unmodified Combat/Runs/Geometry sources: build OK.
- `git apply --check work/e27/lanes/kit-SAM/kit-SAM.patch` from the repo root: OK (11 NEW files, no existing file edited).
- With hooks: `JobData.LoadManifest` loads SAM with zero validator errors (E-disp, E-pool, E-value, E-cast, E-recast, E-handler, E-bracket all clean).
- `tests/Reimagined.SamKit.Checks` (host path: `CombatRules{MovementInterruptsHardcasts,SpecRotations,OriginalLimitBreak}`, AutoAttacks, client-timed, every intent confirmed): **47 passed, 0 failed**.
  Boss dummy 100 s at Lv50,52,54,56,60,62,66,68,70,72,74,76,78,80,84,86,90,92,94,96,100; pack of 4 (60 s) at Lv50,56,66,78,84,96,100; determinism re-run at Lv50/74/100.
  Legality asserted per run: only owned actions (level, quest 68101/68106, Evolution replacement), 劍氣 within 0..100 and enough for the cost, each 閃 <= 1 and sen = setsu+getsu+ka,
  居合術 outcomes only with the exact 閃 count, 回返 only after the matching iaijutsu inside 30 s, 回返/殘心/奧義 only with their ready status, 天道 outcomes only while 天道 is up,
  GCD gap >= 2.5 s x 風花 (0.90, 0.87 from Lv78; 10 ms floor), oGCD recast incl. the shared 紅蓮/閃影 (120 s, 60 s from Lv94), 明鏡止水 charges (1, 2 from Lv76), no refused confirm, no cancelled cast.
  A mutation test feeds 9 forged violations to the same checker; each is caught.
- Patch applied WITHOUT hooks (fresh copy): builds; the checker prints `FAIL hook H1 missing ... (apply ... HOOKS.md)` and exits 2 (run, not assumed).
- Per-bracket openers (boss and pack) are recorded in spec-rotations/sam.json `oracle` (level, opener, openerAoe) from the planner path and asserted by the check `oracle_openers_per_bracket` (12 comparisons; rep levels 56,66,78,84,96,100).
- All `Samurai*` hook methods are gated on `actor.JobId == "SAM"`; gameplay keys that other lanes also use (`comboGaugeGainByLevel`, `statusPotency`) were renamed `samComboGaugeByLevel`, `samGaugeByLevel`, `samStatusPotency` so no lane's hook reads another lane's data. `comboPositionalPotency` stays shared with kit-DRG (same meaning).

## MEASURED (sheet rows are data/jobs/generated/sam/actions.json = TC 7.3 Action export)
- ClassJob 34, StartingLevel 50 (no base class), unlock quest 68095 武士之路 (traits.json job.unlockQuestId). 48 Action rows, 39 implemented as `sam.*`, role/limit rows dispositioned.
- Quest-locked actions (Action.UnlockLink): 默想 7497 -> quest 68101 極惡之人木枯; 必殺劍・紅蓮 7496 -> quest 68106 決戰龜甲島 (kit-inventory.json `questLock`; spec `questLock` equals it; JobData.ApplyQuestLocks agrees).
- Every action id, grant level, potency (flat value equals the level table at the grant level: E-value passes), cast, recast, range, kenki cost (cost type 39: 震天 25, 曉天 10, 夜天 10, 九天 25, 紅蓮 25, 閃影 25, 殘心 50), combo predecessor, positional and combo/positional potency come from those rows.
- All 17 traits are listed in curated/sam.kit.json with their carrier recorded in kit-inventory.json (0 unmapped).
- Kenki gains by level (tooltip text in the sheet): 刃風/陣風/士風/風雅 +5 from Lv62; 燕飛 +5 (Lv52) +10 (Lv62); 月光/花車/滿月/櫻花 combo +5 (Lv52) +10 (Lv62); 雪風 combo +10 (Lv52) +15 (Lv62); 風光 +10; 曉風 +5.
- 居合術 1.8 s, 1.3 s from Lv74 (trait 277); 風月 10 % (13 % Lv78), 風花 10 % haste (13 % Lv78) via trait 278; 明鏡止水 recast 55 s, 2 charges from Lv76 (trait 443); 紅蓮/閃影 recast 120 s, 60 s from Lv94 (trait 591).
- Gauge rows: generated/resources.json carries the parsed SAM kenki gains.

## INFERRED
- Kenki maximum 100 (no local sheet states it; 意氣衝天 +50 and 殘心 cost 50 fit; the official job guide page does not state it either). Gauge `kenki.maximum` is therefore INFERRED.
- 默想 gives 10 kenki per 3 s tick (and +1 劍壓 per tick from Lv80); the sheet says only "gradually". 天道 (30 s) -- the 天道雪月花/天道五劍 tooltips (36965/36966) say only "發動條件：天道狀態中且自身附加3種閃" and do not say it ends on use; lane CONSUMES it on use (under-use is legal, over-use might not be). OPEN. `sam.kaeshi_namikiri_ready` (名稱 回返斬浪預備) and `sam.hagakure_mark` (葉隱) are lane-internal markers (`laneMarker: true`) with NO local Status row; the front must never send them to the client. 回返斬浪預備 duration 30 s is INFERRED. Real statuses: 奧義斬浪預備, 燕回返預備 (statuses.json).
- Level-bracketed spec rotation ORDER is web-informed (job guide https://na.finalfantasyxiv.com/jobguide/samurai/ , plus the researched data/jobs/rotations/sam.json S4-S7). Ids, gauges, recasts and unlock levels are local.
- Cone/line attacks (風雅, 風光, 奧義斬浪, 殘心, 照破, 紅蓮) are modelled as circles around the caster (same adaptation as DRG 死天槍); damage events are therefore a rule-level approximation.
- The opening observed on the planner path at Lv50 (recorded in the test, asserted): 刃風, 明鏡止水, 月光, 彼岸花, 月光, 花車, 刃風, 雪風, 紛亂雪月花, 刃風.

## OPEN
- Not verified in the client or by play. No RunService career path to Lv50-100 SAM was exercised: the test builds the RunState with `RunService.PermanentlyEligible` (public) plus the Evolution replacement rule of `GrantOriginalKit`. The 武士之路 job-grant quest is unserved (c5-sb-jobs).
- Opener differs from the real 3-閃 opener (明鏡止水 is used whenever 閃 = 0; no downtime/opener timing concept).
- 默想 is never auto-cast (no downtime concept); 曉天/夜天 (gap close/back step), 葉隱 and 心眼/天眼通 are not in the spec rotation (movement/defence not modelled).
- Role actions 浴血 7542, 牽制 7549, 親疏自行 7548, 真北 7546 are not in the main catalogue (only `melee.second_wind`, `melee.leg_sweep`); left as dispositioned gaps so a shared melee-role lane owns the ids.
- 葉隱 carries the lane-internal marker `sam.hagakure_mark` only because Casting.cs:549 refuses an ability with no status/gauge effect; a `gaugeGain` placeholder would have let `PlanGaugeGenerator` cast it automatically.

## What the rules engine lacks for SAM (all worked around by the SamuraiGauges.cs hooks unless stated)
1. No combo bypass status (明鏡止水): hook H5 `ComboReady`.
2. Combo overwrites positional potency: hook H4 (also in lane kit-DRG as `ComboPositionalPotency`).
3. Flat `gaugeGain`/`comboGaugeGain` only (kenki gains change at Lv52/62): `gaugeGainByLevel`.
4. No counting of three distinct 閃 / one-of-each gauges; iaijutsu needs the exact count (`iaijutsuSen`).
5. No status-driven GCD haste (風花) and no status damage multiplier by level (風月): H6/H7.
6. No level gate on status application (燕回返預備 Lv74, 奧義斬浪預備 Lv90, 殘心預備 Lv96, 天道 Lv100) and four same-name statuses needing distinct ids: `levelStatuses`.
7. `CastDuration` ignores traits (居合術 1.3 s): `castSecondsByLevel`.
8. No channel: 默想 is a status ticking while stationary and in combat; breaks on any other action (H8, H3).
9. No hotbar morph / action replacement concept (居合術, 燕回返 become 12 outcome actions): modelled as separate actions with `morph` metadata; the AI chooses by gauge/status conditions.
10. No critical-hit model (必定暴擊 recorded as `guaranteedCrit` metadata only); no cone/line shapes; the -40 % secondary-target multiplier is not applied to caster-centred circles (added `secondaryTargetMultiplier` where the sheet has it, engine ignores it for centred areas).
11. No positional steering (the AI never moves to rear/flank) and no True North; no gap-close/back-step modelling; no mitigation-triggered kenki (心眼/天眼通 are inert statuses).
12. No downtime concept (默想), no party buffs/pets/ground targets (SAM does not need them); no tank/healer logic needed.
13. `BeginAbility` refuses a utility whose only effect is a Behaviour key (Casting.cs:549); lane works around it with the carrier status.
