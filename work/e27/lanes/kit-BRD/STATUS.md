# kit-BRD status (lane: complete BRD 吟遊詩人 kit Lv30-100)

Labels: MEASURED = read from a local sheet export / source line; INFERRED = derived, not in a sheet; OPEN = not resolved. Web = identification / rotation ORDER only ("web-informed").

## What was built (all NEW files, patch 01-kit-brd.patch, `git apply --check` OK from repo root)
- data/jobs/e28-kits/BRD/abilities.json: 15 new abilities (brd.iron_jaws 3560, caustic_bite 7406, stormbite 7407, refulgent_arrow 7409, shadowbite 16494, burst_shot 16495, apex_arrow 16496, blast_arrow 25784, ladonsbite 25783, radiant_finale 25785, heartbreak_shot 36975, resonant_arrow 36976, radiant_encore 36977, troubadour 7405, natures_minne 7408), gameplay patches of existing abilities (arc.barrage/straight_shot/wide_volley, brd.pitch_perfect/songs/empyreal_arrow), per-level tables, role grants.
- kit.json (soulVoice gauge max 100 from Lv80, all BRD traits of the sheet with text, outline-v1 autoRotation block), spec-rotation.json (28 brackets Lv30-100, st/aoe/ogcd, opener oracle), ownership.json (per-level events: actions, traits, gauges, unused role actions).
- src/Reimagined.Combat/BardGauges.cs (partial CombatWorld: BardPotency, BardAfterHit, BardAfterUtility, BardRestriction, BardOnRepertoire), src/Reimagined.Runs/BardKitE28.cs (Merge/Finish loader), tools/job_audit/e28_kit_brd.py (generator), hooks/apply_hooks.py, tests/Reimagined.BrdKit.Checks.

## Facts
- MEASURED (data/jobs/generated/brd/actions.json, traits.json = TC Action/Trait sheets): unlock levels, UnlockLink quests (伶牙俐齒 Lv56 q67252, 九天連箭 Lv54 q67251, 側風誘導箭 Lv60 q67254, 輝煌箭 Lv70 q68430, songs 66621/66623/67250), recasts, potencies per level (輝煌箭 260→280 at Lv94, 爆裂射擊 200→220, 絕峰箭 100~500 / 120~600 from Lv94, 爆破箭 600, 共鳴箭 640, 碎心箭 180, 影噬箭 200/300 under 紛亂箭, 百首龍牙箭 140, 完美音調 100/220/360), 行吟 120 s / 90 s from Lv88, 光明神的最終樂章 110 s 20 s, 返場餘音預備 30 s, 靈魂吟唱 trait 287 (+5 per 詩心, Lv80).
- MEASURED (engine): src/Reimagined.Runs/JobData.cs rejects duplicate job ids, so new abilities enter through job.RequiredRoleAbilityIds; GameplayKeys.All must list every key (hook H1); outline-v1 (RoleRotation.PlanRole) is selected by a kit autoRotation block; BRD had none, so its legacy spec was dead.
- MEASURED (web, identification, 2026-12): Radiant Finale lasts 20 s, Radiant Encore Ready 30 s (consolegameswiki / Gamer Escape Radiant Finale); rotation order from The Balance 7.4 already recorded in data/jobs/rotations/brd.json (web-informed).
- INFERRED: Apex Arrow potency between gauge 20 and 100 is linear; Army's/Mage's/Minuet coda tracking (one 尾聲標識 per song played, cleared by Radiant Finale), duration 120 s.
- OPEN: 尾聲標識 (coda) duration is in no local sheet nor found on the web (120 s project value); 中毒 status ids are ambiguous (left unset); Army's Paeon stacks (4) and haste, Army's Muse, 後躍射擊 (112) are not modelled.

## What was run (scratch copy outside the repo; main tree untouched)
- dotnet build src/Reimagined.Combat with hooks H1-H8 + new files: 0 warnings, 0 errors. Checks project build: 0/0.
- tests/Reimagined.BrdKit.Checks (headless CombatWorld, SpecRotations, outline-v1, boss 1 target + pack of 3, 100 s each, 28 bracket levels, auto-cast): 204 checks, see checks-result.json (first full run 204/204 PASS; rerun after adding 猛者強擊 to the grants: rerun after adding 猛者強擊 to the role grants: 204/204 PASS, checks-output.txt). Per level it asserts: only owned actions (level, quest, replaced predecessor never cast), resources within [0,max] sampled every 6 ticks, GCD spacing >= 2.5 s, oGCD recast respected, charged-arrow pool, songs never cut before 45 s, DoTs not spammed, Iron Jaws refreshes both DoTs, Blast Arrow only after Apex (>=80 gauge, Lv86+), Resonant after Barrage, Encore after Finale, area action used on a pack, determinism (two runs equal), spec membership. Unit-level: Pitch Perfect 100/220/360 and spends all stacks; Apex Arrow 100..500 and 120..600, spends all; Blast Arrow ready only from gauge 80 and Lv86.
- Engineering checks only. Nothing here claims client behaviour or human-play quality.

## Rules-engine gaps for this job (cannot be expressed today)
1. Pets/summons: none for BRD, but Army's Muse/Paeon haste (戰歌 speed buff) has no GCD-haste status key.
2. Positionals: none needed; 絕峰箭/爆破箭 are lines, 連珠/百首龍牙箭 are cones; the engine has only target and caster circles, so these are approximated (12 m circle, single target).
3. Ground targets: 戰鬥之聲/光明神的最終樂章/行吟 are party-wide; party buffs apply as stand-in damage multipliers, there are no direct-hit/crit rolls (戰歌 direct hit, 小步舞曲 crit, 戰鬥之聲 direct-hit buffs are approximations).
4. Support role logic for AI companions: 行吟 (party mitigation), 大地神的抒情戀歌 (heal received), 光陰神的禮讚凱歌 (rez/ward) have no AI casting logic; they are owned but unused by the planner.
5. Per-song coda state, and Army's Paeon 詩心 stacks, were added as data keys here (codaBuff etc.); other jobs have no generic equivalent.
6. Charged-arrow selector (arrowChargeGroup) still uses the legacy selector (">=3" area threshold, rotation-ARC H2).
7. Ownership of tactical/role actions: GrantOriginalKit grants only Active/Evolution abilities; 猛者強擊 etc. need role grants (added here for 猛者強擊 in this lane).
