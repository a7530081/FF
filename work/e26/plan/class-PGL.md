# PGL 格鬥士 class quests Lv1-15 (read-only study, 2026-12-12)

Labels: MEASURED (file) = read from a local data file; INFERRED; OPEN. Nothing here was run in the client or the server; "live" below means only what docs/original-client-play.md E26-live2 states. Names are verbatim from the TC rows in data/original-client/quests/class-PGL-MNK.json (client-sheet).

## 1. Chain (Lv1-15; Lv20+ not covered)

Source: data/original-client/quests/class-PGL-MNK.json (order list), playable.json, coverage-arr-e25d.json, playable-blocked-e25d.json.
Guild NPC: 伽伽魯納 (行會接待員, ENpc 1001286, terr 130 烏爾達哈現世回廊, (-88.97, 2.55, -51.15)); guild master 哈蒙 (ENpc 1003817, terr 130, (-74.54, 2.00, -42.38)). All MEASURED client-sheet Level rows, AkuTrack agrees.

| id | TC name | Lv | issuer -> receiver | prev (join) | in playable.json | coverage status (e25d) |
|---|---|---|---|---|---|---|
| 65714 | 如何加入格鬥士行會 | 1 | 伽伽魯納 -> 伽伽魯納 | none | yes, tier A, cap guild-join, dispatch INFERRED | playable, front served |
| 66068 | 疾風迅雷的格鬥士 (all-job join variant) | 1 | 伽伽魯納 -> 哈蒙 | 65714 | yes, tier B, cap scene-zone-move | playable |
| 66069 | 疾風迅雷的格鬥士 (PGL start-class variant, alias of 66068) | 1 | 伽伽魯納 -> 哈蒙 | none; category 格鬥士, start class PGL | yes, tier A | playable |
| 66089 | 一擊 | 1 | 哈蒙 -> 哈蒙 | 66068 (all) | yes, tier A | playable |
| 66090 | 堅若磐石 | 5 | 哈蒙 -> 哈蒙 | 66089 or 66069 (any) | NO | blocked: "scene-map: order-dp only"; caps eobj-interact, event-enemies, hand-over |
| 66091 | 疾風迅雷 | 10 | 哈蒙 -> 哈蒙 | 66090 and 66069 (all) | NO | blocked: order-dp only; cap eobj-interact |
| 66234 | 疾風迅雷 (alternative of 66091) | 10 | 哈蒙 -> 哈蒙 | 66090 and 66089 (all) | NO | blocked: order-dp only; cap eobj-interact |
| 66094 | 鬥魂不再 | 15 | 哈蒙 -> 秋秋拓 (1003827, terr 130 (-65.66, 0.95, -51.98)) | 66091 or 66234 (any) | yes, tier D, needsTestGrant [66091, 66234], prerequisitesInList false | listed-held:eobj-interact+quest-battle, front NOT served |

Note: playable.json stores 66090 prev as listed in the class file; the class file's raw prev for 66091 is [66090, 66069] (all) and for 66234 [66090, 66089] (all); coverage-arr-e25d agrees (MEASURED). Pairing 66069/66068 is the alias map in playable.json ("aliases").
Front-served capabilities (MEASURED): ClientQuests.cs:101 `guild-join, scene-zone-move, hand-over, cutscene`; coverage-arr-e25d.json frontServedCapabilities lists `guild-join, hand-over, scene-zone-move` (the two lists differ by `cutscene`; OPEN which one the running front uses). Missing for this chain: `eobj-interact`, `event-enemies`, `quest-battle`.

## 2. Per quest detail

### 65714 如何加入格鬥士行會 (Lv1)
One step, guild-join-dialogue talk with 伽伽魯納 (YesNo); no reward (gil 0, exp factor 0). Scene dispatch incomplete in the class file ("unassignedContentScenes [0]"); playable.json builds it from E21 guild-join-results (join result 7, INFERRED shape of 65719). Live: not in E26-live2 log (OPEN).

### 66068 / 66069 疾風迅雷的格鬥士 (Lv1)
- 66068 (join variant): seq0 accept 伽伽魯納; seq255 report 哈蒙. Rewards: 風化骨拳 x1 (item 1680), expFactor 400, unlock images for class change / gear set / job (UNLOCK_IMAGE_CLASS_PGL, HOW_TO_CLASS_CHANGE, HOW_TO_GEAR_SET, HOW_TO_JOB). Zone-move scene capability. clientEvidenceComplete true.
- 66069 (PGL start-class): seq0 accept (伽伽魯納) -> seq1 talk 哈蒙 (ToDo "和哈蒙對話", UI8AL qty 1) -> seq2 kill, three targets x3 -> seq255 report 哈蒙. Kill targets (BNpcName verbatim, label INFERRED for ConditionType-1 = BNpcName row): 星點栗鼠 (BNpcName 262, base 351), 大黃蜂 (632, base 385), 猛烈鼩鼱 (318, base 205); counters UI8AL/UI8BH/UI8BL. Rewards: 栗鼠肉排 x5, expFactor 400, system reward 21 (妖怪大辭典 unlock: UNLOCK_IMAGE_MONSTER_NOTE 32, HOW_TO_MONSTER_NOTE 45). Missing in class file: "when the server credits a kill has no source".
- Spawn availability (MEASURED, data/original-client/spawns/{140,141}.json, tier legacy_layout_candidate from Sapphire 3.3 export plus Mappy observation; client LGB has 0 BattleNPC): 星點栗鼠 terr 140 (26 pts, Lv1-2) and 141 (50 pts, Lv1-2); 大黃蜂 terr 141 (92 pts, Lv1-4); 猛烈鼩鼱 terr 141 (71 pts, Lv3-4). Quest area row for the kill step is terr 141. No spawn file for terr 130 (none needed).
- Live (E26-live2, docs/original-client-play.md line 4510 item 5; logs work/original-client-run/logs/play-1797094550-rules.log lines 6509, 6862, 6542, 6881): 66069 accepted and talk to 哈蒙 (seq 1, "join" plan scene 3) ran with EventFinish. The kill step, the report scene, the reward were NOT played (OPEN). coverage liveVerified is null for all PGL quests.

### 66089 一擊 (Lv1)
seq0 accept 哈蒙; seq1 kill the same three (星點栗鼠, 大黃蜂, 猛烈鼩鼱; ToDoQty 0, script counter max 3, so qty 3 comes from Lua GetTodoArgs, playable.json qtySource "script counter max"); seq255 report 哈蒙. Reward gil 115, expFactor 400, no items. Playable, no capability needed. Live: none.

### 66090 堅若磐石 (Lv5)  BLOCKED
seq0 accept 哈蒙; seq1 interact-eobj x5 古舊金幣 (EObj 2001280-2001283, 2001285; event item 2000423; area rows in terr 130 (-155,7,49), (-249,8,80), (-23,0.4,-93), (40,-2,-99)...); seq2 deliver-item 古舊金幣 to 哈蒙 (NpcTrade, hand-over is served); seq3 kill 5x event enemy BNpcBase 131 spawned by 試煉之岩 (EObj 2001541-2001544, terr 140 area (232.7, 42.9, 46.0)); seq255 report. Event-enemy name: BNpcBase 131 maps to BNpcName 113 土元精 in spawns/140.json ambient (legacy candidate; quest kill row has no BNpcName binding: bindings in kill-bindings-e25d.json have no 66090 entry; the kill list in coverage shows bnpcNameId null x4). Rewards: 獸骨骨拳 x1; choice: 訂製襯衫, 鞣革眼罩, 鞣革半指護手, 改良型筒靴 or 亞拉戈錫幣 x5; expFactor 400. Blockers: order-dp scene mapping (unassignedContentScenes 13,15,17,19,21; "an issuer/target actor has no Level-sheet position": actors 2001280.. have no position), eobj-interact and event-enemies capabilities not front served. This is the first PGL gate (docs/original-client-play.md lines 3371, 3377 "先量首卡 ... 66090").

### 66091 / 66234 疾風迅雷 (Lv10)  BLOCKED
66091: seq1 interact-eobj 對木人施以連擊, qty 8 (木人 EObj 2001718-2001722 in terr 130 around (-108,5,-106)/(-75,5,-131), plus actors 2001514-2001518 and 10 ENpc 1004382-1004391 as dummies); seq2 talk 哈蒙 report; seq3 kill 盧恩族護甲手 (BNpcBase 771, listener ConditionType 0 so no BNpcName in the row; candidate BNpcName 266 盧恩族護甲手, terr 141, spawns Lv9, 23 pts, MEASURED in spawns/141.json) using 崩拳 3 times (journal text "施以3次連續攻擊的終結技崩拳"); seq255 report. 66234 is the same with EObj 2001798-2001802, 2001790-2001795. Rewards both: 牡羊角爪 x1 (66091 also system reward 6 妖怪大辭典, UNLOCK_IMAGE_CLASS_CANGE); choice 鞣革皮甲, 青銅角盔, 草布弓術手套, 鞣革長筒靴 or 亞拉戈銅幣 x2; expFactor 400. Blockers: order-dp, eobj-interact, "kill target without BNpcName/layout binding" (the kill needs the three-hit combo and requires the client to report combos: OPEN, no data says how the server credits "崩拳 used after 連擊/正拳"). Mismatch note: the quest text requires the combo finisher 崩拳, i.e. the Lv6 skill must be in the rotation and executed in sequence (the spec rotation does that at Lv6+).

### 66094 鬥魂不再 (Lv15)  BLOCKED, grants skills
- Steps (MEASURED class file): seq1 kill 毒蟾蜍 (BNpcName 216, base 26) x5, event item 毒蟾蜍腿肉 (2000408) [spawns/141.json: 8 pts, Lv14, popInterval 120 s, legacy candidate]; seq2 deliver-item to 哈蒙 at 黑塵驛站 (ENpc 1003822, terr 141 (-27.37, -2.06, -146.90)); seq3 talk x3 (茲茲梅達 1001578 (-35.4,-2.06,-154.9), 奧斯伯特 1001445 (-13.0,-2.07,-184.4), 秋秋拓 1004148 (5.72,-1.99,-172.8)); seq4 talk 哈蒙 (YesNoQuestBattle scene reachable here: Lua define QUESTBATTLE0 id 30); seq5 wait-at-location EObj 2001349 指定地點 terr 141 (-241.4, 8.10, -32.2); seq6 talk 哈蒙 (1004149, (-242.8, 7.41, -29.3)); quest battle 30 in terr 258; seq255 report 秋秋拓 (terr 130).
- Quest battle 30 (QuestBattle row, layout rows from pack-reference, terr 258): enemy pops INIT_POP_* use BNpcBase 690, 691, 692, 693, 694 (placements listed in class file, e.g. 694 at (-241.2, 6.67, -23.7), 692 at five points around (-258,3.6,-11) / (-227.7,2.3,1.1)), ENpc 1004988/1004989. Names for these bases are NOT bound (OPEN). Not in the data: enemy skill schedule, waves, win/lose, timer (completeness.missing), entry placement (afterSeq 6 only INFERRED). work/e24 note: "PGL 30" scripted battle, time limit 30 (INFERRED).
- Rewards: 硬革護拳 x1; choice 棉布襯衫, 狩獵帽, 硬革半指護手, 硬革尖頭靴 or 亞拉戈銅幣 x3; expFactor 400. **Skills unlocked: 鐵山靠 (25761, Lv15, cost type 28 value 5) and 鐵山鬥氣 (36940, Lv15, cost type 101 value 428)** (rewards.unlocks / jobQuest unlockActions, client-sheet; both usable by MNK too).
- Blockers: needs 66091 or 66234 (not playable) so playable.json marks needsTestGrant [66091, 66234]; capabilities eobj-interact (wait-at-location EObj), quest-battle; scene dispatch incomplete with 15 scenes ambiguous ("sceneSharedBetweenSteps [1,2,3,5,8,9,10,11,12,16,17,18,19,21,22]"; unassigned 6, 7). docs/original-client-play.md line 3018: PGL 66094 is the Lv15 first quest battle gate.

## 3. Quest-lock interplay

- evidence/jobs/quest-locked-actions.json lists 鐵山靠 and 鐵山鬥氣 (owner PGL, quest 66094) with catalogAbilities [] and inSpecFor [] (MEASURED).
- evidence/jobs/quest-lock-interim.json (57 gate quests the server treats as complete) does NOT contain 66094, 66091, 66234 or 66090 (checked all 57 ids). Consequence: the interim rule does not apply to this chain, but it also has no effect today because neither action has a catalog ability (see section 4); the day an ability is added, 66094 must either be playable or be added to the interim list or the action stays locked. INFERRED from RunService.cs:921-926 and the list.

## 4. Auto rotation at Lv1-15 vs original grants

Server side (MEASURED): CombatRules.SpecRotations (OriginalFront default on unless OF_SPEC_ROTATION=0, Program.cs:295) -> SpecRotation.cs PlanSpecGcd uses data/jobs/spec-rotations/pgl.json brackets; an entry fires only if OwnedAction (Decision.cs:95: ability in actor.Abilities, MinPermanentLevel <= level, Gameplay.Supported) and ready. Catalog abilities for PGL come from data/jobs/pugilist-starter.json (allowedSkillIds: pgl.bootshine, true_strike, snap_punch, twin_snakes, arm_of_destroyer, demolish, dragon_kick, melee.second_wind, melee.leg_sweep) and data/jobs/curated/pgl.kit.json (levelBindings the same, `resources: []`, `traits: []`, autoRotation model "outline-v1").

| Lv | original grants (progression/PGL.json byLevel = TC Action sheet) | spec bracket used by server | notes |
|---|---|---|---|
| 1-3 | 連擊 (53) | st: bootshine only | OK. 自動攻擊 (7) via AutoAttack.cs (3.0 s fixed, implementation_choice, not weapon delay) |
| 4-5 | 正拳 (54) | true_strike if 盜龍身形 present, else bootshine | OK for combo form logic as in rotations/pgl.json b2 (sourced S5) |
| 6-7 | 崩拳 (56) | bootshine (no form) / true_strike (盜龍) / snap_punch (猛虎) | OK, matches b3; flank bonus not used: spec rotation has no positional entry (rotations/pgl.json says flank 290 vs 230) |
| 8-9 | 內丹 (7541, role) | same GCD list | engine owns melee.second_wind (role duty, in RoleRotation outside the spec; trigger 50% HP placeholder tagged recall in rotations b3) |
| 10-11 | 掃腿 (7863, role) | same | melee.leg_sweep is in the catalog; the spec "ogcd" list is empty so its use is whatever RoleRotation does (OPEN, not read) |
| 12-14 | 浴血 (7542, role) | same | MISMATCH: no ability in catalog (rulesImplemented false, curated/mnk.json "tactical... later engine slice"); never used |
| 15-17 | 鐵山靠 (25761) and 鐵山鬥氣 (36940), both quest-gated by 66094 | same three GCDs; ogcd [] | MISMATCH x2: rotations/pgl.json b4 prescribes Steeled Meditation to 5 chakra out of combat then Steel Peak as a weave; curated/pgl.kit.json and pugilist-starter.json do not define either ability (curated/mnk.json: "not implemented in the engine yet"); PGL "resources: []" has no 鬥氣/chakra gauge; quest 66094 itself not playable. |

Additional mismatches (all MEASURED unless noted):
1. Trait 疾風迅雷 (Lv1, 5% faster GCD and auto-attack; Lv20 raises it): rotations/pgl.json b1 arithmetic GCD 2.5 x 0.95 = 2.375 s; kit "traits": [] and no `疾風迅雷` hit in src (grep), so the engine uses 2.5 s (recast 25 in the Action sheet) = INFERRED slower than original. Check Combat tests before assuming.
2. Form model: original Lv1 wording "Opo-opo/Raptor/Coeurl" forms are carried in one status 魔猿/盜龍/猛虎 (pugilist-starter scope note); derived simulation covers it (docs/original-client-play.md ~line 2615 "PGL 保留 368 entries").
3. The spec's Lv1 oracle opener "連擊 x12" is consistent with the original (only one GCD at Lv1).
4. Solo list (chain of at-level field monsters): bracket 20+ only has a solo list; Lv1-15 has `solo: null` so single-target list is used.
5. AoE: Lv<26 has no AoE skill (破壞神衝 62 is Lv26); spec `aoeMinTargets` null, correct.
6. Role action 浴血 (Bloodbath) is a Lv12 original grant not in the kit; 7542 appears only in curated/mnk.json as "tactical".
7. 鐵山靠/鐵山鬥氣 cost types (28 = chakra stacks, 101 = ?): meaning not recorded in the PGL.json (nonMpCost note: mapping measured only for type 10). OPEN.
8. Gauge layout for PGL/MNK is "unknown" (progression/PGL.json gauge): the client shows no 鬥氣 UI even if the rules tracked it.

## 5. Required work (ranked, planning only)

1. Fix the chain order of play: 66090 needs first-card client measurement of EObj interaction (古舊金幣 pickups, 試煉之岩) and `eobj-interact` + `event-enemies` front capability; names: 土元精 (BNpcName 113) for BNpcBase 131 needs placement evidence separate from the legacy candidate before binding (AGENTS.md BNpcName rule).
2. 66091/66234: 木人 interaction plus a combo-credit rule for 盧恩族護甲手 (BNpcBase 771 / BNpcName 266 candidate): decide how the rules credit "連擊→正拳→崩拳" kills; this needs enemy spawn only, which exists (terr 141, Lv9, legacy candidate).
3. 66094: `wait-at-location` EObj, quest battle 30 (terr 258) and the scene-order dispatch; then add 鐵山靠 / 鐵山鬥氣 to the PGL catalog and spec bracket 15 (or accept the interim list for 66094 until playable).
4. Add 浴血 (7542) and 疾風迅雷 trait to the kit.
5. Live-test the three playable Lv1 quests end to end (kill counts of 星點栗鼠, 大黃蜂, 猛烈鼩鼱 from 66069 and 66089; report scene and reward 栗鼠肉排 / gil 115): only accept and talk-to-哈蒙 have live evidence (E26-live2).

## 6. Sources read
data/original-client/quests/{class-PGL-MNK,playable,playable-blocked-e25d,coverage-arr-e25d,kill-bindings-e25d,spawn-groups-e25d}.json; data/original-client/spawns/{140,141}.json; data/original-client/progression/PGL.json; data/jobs/{rotations,spec-rotations}/pgl.json; data/jobs/{pugilist-starter,curated/pgl.kit,curated/mnk,generated/pgl}.json; evidence/jobs/{quest-lock-interim,quest-locked-actions}.json; src/Reimagined.Runs/ClientQuests.cs:101; src/Reimagined.Combat/{SpecRotation,Decision}.cs; docs/original-client-play.md lines 3018, 3371, 4510; work/original-client-run/logs/play-1797094550-rules.log.
