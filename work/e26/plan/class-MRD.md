# MRD 斧術士 class quests Lv1-15 and Lv1-15 auto rotation (plan input, E26)

Written by a read-only probe. No client run, no server, no build. Labels: MEASURED (file / key / line), INFERRED, OPEN.
Everything under "data" is static data read from the repo, not client behaviour. No class quest of this chain has a live (client) run in any document I found (see section 4).

Sources read: `data/original-client/quests/class-MRD-WAR.json` (client sheet + Lua static), `playable.json`, `playable-blocked-e25d.json`, `data-ready-e25d.json`, `definitions-e25d.json`, `kill-bindings*.json`, `quest-kills.json`, `data/original-client/spawns/{134,135,138}.json`, `data/original-client/quest-battles/25.json`, `data/original-client/progression/MRD.json`, `data/jobs/rotations/mrd.json`, `data/jobs/spec-rotations/mrd.json`, `data/jobs/curated/mrd.kit.json`, `src/Reimagined.Runs/ClientQuests.cs`, `src/Reimagined.Runs/RunService.cs`, `src/Reimagined.Combat/{SpecRotation,RoleRotation}.cs`, `work/original-client-run/event_flow.py`, `docs/original-client-play.md`, `work/e26/ref/*`.

## 1. Quest table (8 rows, Lv1-15; 65715 is the guild join, 65847 is the start-class twin of 65846)

Guild NPCs (territory 128 利姆薩・羅敏薩上層甲板, Level-sheet positions, MEASURED class-MRD-WAR.json issuer/receiver): 布拉烏托塔 (行會接待員, ENpc 1000926, -10.037,45.0,-245.779), 威爾恩茲恩 (行會會長, ENpc 1000927, -1.185,44.968,-255.865).

| Quest id | TC name | Lv | Issuer -> receiver | Prev (join) | In playable.json | Blocker (data) |
|---|---|---|---|---|---|---|
| 65715 | 如何加入斧術士行會 | 1 | 布拉烏托塔 -> 布拉烏托塔 | none | yes, tier A, cap guild-join | none in data (guild-join is front-served). No reward. No live run. |
| 65846 | 壓制戰場的斧術士 | 1 | 布拉烏托塔 -> 威爾恩茲恩 | 65715 (all) | yes, tier B, cap scene-zone-move, scene dispatch `structure`, clientEvidenceComplete true | none in data |
| 65847 | 壓制戰場的斧術士 (start-class variant, ClassJobUnlock 3) | 1 | 布拉烏托塔 -> 威爾恩茲恩 | none (aliases 65846 <-> 65847) | yes, tier B, cap scene-zone-move, dispatch `speaker-join`, clientEvidenceComplete false | kill target bindings are `legacy_layout_candidate` (see 2); seq 1 talk uses `join` confidence |
| 65848 | 豪邁的大斧 | 1 | 威爾恩茲恩 -> 威爾恩茲恩 | 65846 (all; alias 65847 counts) | yes, tier A, no capability, dispatch `structure`, clientEvidenceComplete false | same kill-binding tier as 65847 |
| 65849 | 豪傑的試練與責任 | 5 | 威爾恩茲恩 -> 威爾恩茲恩 | 65847 or 65848 (any) | NO (blocked, `playable-blocked-e25d.json`) | quest battle 25 entry only at order-dp; steps 1-6, 8, 9 scene-mapped by order alone (order-dp); caps eobj-interact + quest-battle; front serves neither (`event_flow.py:370` SUPPORTED_CAPABILITIES = guild-join, scene-zone-move, hand-over, cutscene) |
| 65850 | 斧術的基石 | 10 | 威爾恩茲恩 -> 威爾恩茲恩 | 65847 and 65849 (all) | NO (`data-ready-e25d.json`: data gates pass, waits for front capability event-enemies) | event-enemies not served; tier A "incomplete" dispatch; 65849 unreachable so the chain is closed anyway |
| 65851 | 斧術的基石 (twin of 65850) | 10 | 威爾恩茲恩 -> 威爾恩茲恩 | 65848 and 65849 (all) | NO (data-ready, waits for event-enemies) | same as 65850 |
| 65852 | 斧刃之聲 | 15 | 威爾恩茲恩 -> 威爾恩茲恩 | 65850 or 65851 (any) | NO (blocked) | steps 1, 4, 5, 6 order-dp; caps eobj-interact + event-enemies; whistle step uses EObj 2000288 (levelType 45) |

"In playable.json" is MEASURED: the file lists exactly 65715, 65846, 65847, 65848 of this set. `QuestCatalog.Reachable` (ClientQuests.cs:106-117) therefore returns true for those four and false for 65849-65852.
Accept gating in code (MEASURED, ClientQuests.cs:299-313): level >= quest level, previous quests, StartClassJobId (65847 only for a character whose original class is MRD), CategoryJobs 斧術士 -> MRD/WAR, free log slot.

## 2. Objectives, monsters (BNpcName verbatim), spawn availability

Spawn data tier everywhere below: `legacy_layout_candidate` (old Sapphire 3.3 export, "nothing here is verified for the installed 7.3 client", spawns/*.json `fieldProvenance`). The installed TC level files list no BattleNPC instances for 134 (`clientLayoutFinding`). So all ambient placement is MEASURED-static as data but INFERRED as client truth. Territory names from spawns files: 134 中拉諾西亞, 135 拉諾西亞低地, 138 西拉諾西亞; 128 from class json.

| Quest / seq | Objective (TC todo text) | Monster (BNpcName id, base) | Spawn availability in our dataset |
|---|---|---|---|
| 65847 seq1 | 和威爾恩茲恩對話 (scene 3 has a YesNo) | none | NPC placed (128) |
| 65847 seq2 | 使用斧術討伐碼頭溝鼠 x2 / 迷途羔羊 x2 / 花甲蟲 x1 | 碼頭溝鼠 (417, base 347), 迷途羔羊 (392, base 338), 花甲蟲 (49, base 49) | 134: 碼頭溝鼠 41 pts Lv0-2, 迷途羔羊 34 pts Lv3-4, 花甲蟲 27 pts Lv1-4. 135: 碼頭溝鼠 36 (Lv1-2), 花甲蟲 50 (Lv1-4). Todo area rows are territory 134. Names bound by "BNpcBase seen with exactly one BNpcName in N captured instances" plus ToDo text match (quest-kills.json `nameTier` candidate-2-rules); class-MRD-WAR.json says `killTargetsBound` false for 65847/65848, while playable.json carries bnpcBaseId for all three. Kill credit rule has no source (counters UI8AL/UI8BH/UI8BL max 3; thresholds from ToDoQty). |
| 65848 seq1 | same three monsters, x2 / x2 / x2 (花甲蟲 is 2 here, 1 in 65847) | same | same |
| 65849 seq1-8 | talk 布倫巴爾 (1002680, 128) -> talk 羅特蓋姆 (1002108, 134, -57.2,43.8,45.3) -> use 重劈 on 堅硬的岩石 (EObj 2001480-2001482, near 無賴川, 134) -> talk -> second rock set (2001483-2001485) -> talk -> report 威爾恩茲恩 -> talk 索爾克維布 (1002679, 128) | none | NPCs placed; rocks are EObj placements (areaRows 134). Whether the rock is "interact" or "action used on object" is OPEN (todo text says 使用重劈, sheet type interact-eobj, no actionIds in data). |
| 65849 seq9-10 | 調查巨型陸蟹的巢穴 (EObj 2000284, 135, 125.7,26.8,37.3) then 救出西蓋爾德 (enter-area, quest battle 25, territory 262) | QB25 enemies (reference names only): 蛻皮陸蟹 (825, base 714, Lv5) x2/3/3/5 over 4 waves; 島嶼陸蟹 (827, base 957, Lv15) x1/1/2/2; allies 祝福人 索爾克維布 (824, Lv35) and base 715 (name candidate 碎岩斧 布倫巴爾, Lv40) | 25.json: names are "REFERENCE ... not bound as placement evidence". Win/lose/waves/enemy actions: none in any source (the file labels its proposal 改編). Time limit 30 (sheet; unit INFERRED minutes). Entry scenes 32/33 at order-dp. |
| 65850 seq1 | 使用斧術打倒嬰猴 x1 (area 135, 410.8,60.7,-332.1) | 嬰猴 (408, base 5) | 135: 13 pts, Lv8 (ambient). nameEvidence INFERRED in definitions-e25d. |
| 65850 seq3 | 調查貨車 (EObj 2000286, 134, -83.0,34.0,-302.3), kill the monster that appears | 平原闊步龍 (965, base 2), event enemy Level row 3633023 at -98.877,42.085,-303.441 (yaw 1.2323) | Event-enemy placement MEASURED (client-sheet listener row + Level row). Name from step text + Garland pairing (kill-bindings-e25d, IC-E25D-KILL-1, "MEASURED-static text match"). Also spawns/134 `separate.legacyQuest` 8 pts. |
| 65851 seq3 | same, twin (EObj 2000287) | 平原闊步龍 (965, base 2), Level row 3633026 at -97.537,42.035,-308.963 | same |
| 65852 seq1-3 | talk 雷恩弗雷德 (1002110, 138 小麥酒港, 319.9,-31.8,273.5) -> whistle at 指定地點 (EObj 2000288, 138, 99.2,-14.3,141.9), kill 帕崔帕坦豹 -> report 威爾恩茲恩 | 帕崔帕坦豹 (966, base 28), event enemy Level row 3633691 at 93.492,-13.843,150.939 | Placement MEASURED; spawns/138 has only the legacyQuest group (1 pt). Whistle: no source for what triggers it (emote or action). OPEN. |
| 65852 seq4-6 | talk 薩卡普夫吉姆 (1002111, 134, -206.8,41.8,-39.6) -> 使用重劈破壞沉重的巨岩 (EObj 2001486, 134, -217.9,32.1,-41.5) -> talk -> report | none | Placed; same rock trigger question as 65849. |

`tools/job_audit/check_enemy_names.py` was not run (read-only task); the names above are the TC strings as stored in the repo data.

## 3. Rewards and unlocks (client-sheet; EXP amount not recovered, only ExpFactor 400 on every row)

| Quest | Gil | Items | Optional (`optionalItems`, a choice) | Action / system reward |
|---|---|---|---|---|
| 65715 | 0 | none | none | none |
| 65846 | 0 | 風化戰斧 (1749) x1 | none | unlock params UNLOCK_IMAGE_CLASS_EXC 44, HOW_TO_CLASS_CHANGE 10, HOW_TO_JOB 94 |
| 65847 | 0 | 栗鼠肉排 (4639) x5 | none | system reward row 21 (name unresolved); unlock params UNLOCK_IMAGE_MONSTER_NOTE 32, HOW_TO_MONSTER_NOTE 45 (hunting log; no repo handler found) |
| 65848 | 115 | none | none | none |
| 65849 | 0 | 青銅戰斧 x1 | 訂製胸甲, 鞣革眼罩, 鞣革半指護手, 改良型筒靴, 亞拉戈錫幣 x5 | none |
| 65850 / 65851 | 0 | 陰雲戰斧 x1 | 鞣革皮甲, 青銅角盔, 草布弓術手套, 鞣革長筒靴, 亞拉戈銅幣 x2 | 65850 only: system reward row 6, unlock params UNLOCK_IMAGE_CLASS_CANGE 22, HOW_TO_GEAR_SET 38, UNLOCK_IMAGE_GEAR_SET 29 |
| 65852 | 0 | 黑鐵戰斧 x1 | 青銅胸甲, 青銅手鎧, 內襯草布軟甲褲, 青銅鎧靴, 亞拉戈銅幣 x5 | Action 46 飛斧 (Tomahawk): `rewards.action`, `unlocks[kind=action]`, "local-sheet Quest reward column" |

Skills unlocked by quest in Lv1-15: only 飛斧 (46) via 65852 (also `progression/MRD.json clientGates.questGated`, Action.UnlockLink 65852). No trait is quest-gated here (trait 318 防護精通 Lv1, quest 0). Whether the optional-item choice window is served is OPEN: no "reward-choice" capability appears in these quests' capability lists.

## 4. Live evidence in docs/original-client-play.md

- None for any of 65715, 65846-65852 as a quest run (searched docs/original-client-play.md, work/e26/live/*.md, work/codex/live-support/STATUS.md). The only quest-id hits are code semantics at line 4518 (65847 declined scene) and planning rows at lines 3018, 3370, 3508, 3633.
- Closest MEASURED live evidence for the generic path (other class, THM): guild-join dialogue screenshot (line 2083), 65881 report scene plays normally (line 2189), kill counters 1/3, 1/3, 2/3 then report (line 1282). Same front code, but nothing was run for MRD quests, so no MRD quest row may be called verified in the client.
- MEASURED live for MRD combat only: Lv1 kill times 13.1 / 13.8 / 12.0 / 12.0 / 11.4 s (e20-xmrd, line 2096); e19c-xmrd median 8.9 s over 17 kills (line 2029). Not quest evidence.
- Plan references: docs line 3018 (MRD 65849 Lv5 is the chain's first quest-battle block), lines 3370 and 3508 (65849 blocked by order-dp), `work/e26/ref/scene-order.md:83-86,115` (65849 scene order: seq1 -> scene 2; rock pairs (8,9)(10,11)(12,13) and (21,22)(23,24)(25,26); 2000284 may be scenes 32->33 rather than 31; "no source, measure"), `work/e26/ref/quest-battle-enemies.md:90,308` (QB25 route gives no DataId), `work/e26/live/00-merged-checklist.md:77` (a new MRD/THM character starts in 181 facing 利斯弗洛).
- Planned, not run: `work/codex/arr-base/live-batch.md` lines 460-466 list 65846-65852 as check rows (clue file only).

## 5. Automatic rotation (server) vs what the original grants, Lv1-15

Original grants (MEASURED, `progression/MRD.json actions`, TC Action sheet): 重劈 31 (Lv1), 凶殘裂 37 (Lv4, combo after 31), 狂暴 38 (Lv6), 鐵壁 7531 (role, Lv8), 超壓斧 41 (Lv10, AoE 5 m), 守護 48 (Lv10, stance), 下踢 7540 (role, Lv12), 飛斧 46 (Lv15, quest 65852, range 20, combo-preserving), 挑釁 7533 (role, Lv15). 插言 7538 is Lv18 (outside range). Traits: 防護精通 (318) Lv1 only.

Server (MEASURED): `data/jobs/spec-rotations/mrd.json` (`e22-spec-rotation-v1`, default on: Program.cs:295 `OF_SPEC_ROTATION != "0"`), planned by SpecRotation.cs plus RoleRotation.cs (tank-v1, `mrd.kit.json`). Every Lv1-15 action above has `rulesImplemented: true` and an ability id (mrd.heavy_swing, mrd.maim, mrd.berserk, tank.rampart, mrd.overpower, mrd.defiance, tank.low_blow, mrd.tomahawk, tank.provoke).

| Lv band | Spec GCD list (st) | oGCD in spec | AoE list | Role-duty code adds |
|---|---|---|---|---|
| 1-3 | 重劈 | none | 重劈 | none |
| 4-5 | 凶殘裂 if last was 重劈, else 重劈; solo (non-boss, no other living actor) = 重劈 only | none | same as st | none |
| 6-7 | as 4-5 (no solo list) | 狂暴 (no condition) | as st | none |
| 8-9 | as 6-7 | 狂暴 | as st | 鐵壁 (opener oracle shows it; mitigation duty) |
| 10-11 | 凶殘裂 / 重劈 | 狂暴 | 超壓斧 when enemies within 5 m of target >= 3, else st | stance 守護 auto-on, 鐵壁 |
| 12-14 | same | 狂暴 | same | plus 下踢 on interruptible casts |
| 15 | same (飛斧 not in the spec list) | 狂暴 | same | 飛斧 when out of reach of every melee action (RoleRotation.cs:239-246 "ranged.uptime"); 挑釁 on an enemy attacking a non-tank (RoleRotation.cs:363-368) |

Mismatches and risks (each is a plan item; none was run):

1. Tomahawk quest gate is bypassed. 飛斧 needs 65852, which is not reachable (not in playable.json), and the interim rule `QuestLockInterim` (RunService.cs ~920-927, default on, original-kit runs) counts every unreachable gate quest as done. So a Lv15 MRD owns 飛斧 without the quest (MEASURED in code; client effect unmeasured). Companions are exempt from quest gates by design (RunService.cs:913). The rule switches off per quest only when 65852 becomes Reachable, which needs eobj-interact and event-enemies served and the chain 65849-65850/65851 reachable (65849 needs quest-battle).
2. Overpower threshold is inconsistent between data: spec `aoeMinTargets` 3 at Lv10-17 (derived-rotations), kit `areaBreakpoints` {fromLevel 1, targets 2} and the rotations json duty rule (>= 2 and an enemy on someone else). The spec list wins when it fires; the legacy planner fallback uses 2. INFERRED which reaches the client; OPEN which is intended (design note in the kit says "MRD Lv10-25 n >= 2").
3. 狂暴 has no TTK/burst gate in the spec (`when: []` at Lv6+), while rotations/mrd.json and kit thresholds (`burstTtkMinSeconds` 15) gate it on target.ttk >= 15 s. INFERRED: the spec path may press it on trash; not checked.
4. Lv4-5 solo list is 重劈 only (no 凶殘裂). It is derived by simulating at-level field mobs (derived-rotations `solo_st_priority`), so it is deliberate data, but a lone MRD never throws 凶殘裂 at Lv4-5 (INFERRED from SpecRotation.SpecSolo).
5. Stance 守護 is pressed automatically (RoleRotation.cs:409-412, when no other tank holds a stance). In the original it is a manual toggle; this is an adaptation of "automatic best rotation" (implementation_choice).
6. Role actions (鐵壁, 下踢, 挑釁) are decided by role-duty code from thresholds that are implementer choices (rotations/mrd.json `openQuestions`: Rampart pack-size triggers, which weaponskills consume 狂暴 stacks, are unsourced; OPEN).
7. No missing level-based grant: every action granted at Lv1-15 is in the kit. MRD has no resource in Lv1-15 (`mrd.kit.json resources: []`); the MRD/WAR gauge packet layout is UNKNOWN (`progression/MRD.json gauge`).
8. Pacing: MRD single kills of 8.9-13.8 s at Lv1 are MEASURED live (docs lines 2029, 2096); offline matrix lines show MRD 2 hits / 2.5 s at Lv1. Nothing measured live at Lv4-15.

## 6. Plan inputs (ordered)

1. Run 65715 -> 65846 -> 65847/65848 first in the client (all four are in playable.json and front-served). Record which twin the front offers a freshly created MRD (65847 by StartClassJobId vs 65846 after the join quest), the 65847 seq1 YesNo scene 3 result, kill credits for 碼頭溝鼠 / 迷途羔羊 / 花甲蟲 in 134 and whether the client shows those names verbatim, rewards (栗鼠肉排 x5, 115 gil, 風化戰斧), and what to do with the monster-note unlock params (OPEN).
2. Unblock 65849: measure scene order (work/e26/ref/scene-order.md items for 65849), implement eobj-interact for the rocks (decide interact vs 重劈 action), implement quest battle 25 (enemy list and waves in 25.json are reference candidates; win/lose is 改編 and must be labelled).
3. Unblock 65850/65851: front capability event-enemies (cargo-wagon EObj 2000286/2000287 -> Level rows 3633023/3633026 -> 平原闊步龍); 嬰猴 kill in 135 (name evidence INFERRED; 13 ambient pts Lv8 for a Lv10 quest).
4. Unblock 65852: order-dp scenes 1, 4, 5, 6; whistle at EObj 2000288 (trigger unknown); event enemy 帕崔帕坦豹; rock EObj 2001486; reward 飛斧. When Reachable(65852) turns true the interim lock stops covering 飛斧, so re-run the Lv15 rotation check (飛斧 must then appear only after the quest).
5. Rotation: settle mismatch items 2 and 3 before the next pacing run; re-run the offline matrix for MRD Lv10/15.
