# ACN 秘術士 / 巴術士 class quests Lv 1-15 and the Lv 1-15 automatic rotation

Task name note: the TC sheet name is 巴術士 (ACN); "秘術士" in the task line is taken to mean the same class (ClassJob 26). Names below are verbatim from local TC data.
Labels: MEASURED (file / key) / INFERRED / OPEN. Nothing here was run; no client behaviour is claimed. All data are static reads of existing files (no rescan).
Sources read: `data/original-client/quests/class-ACN-SMN-SCH.json` (class data), `playable.json`, `coverage-arr-e25d.json` (blockedBy), `index-by-bnpcname.json` (spawn datasets), `data/original-client/quest-battles/{50,51}.json`, `data/original-client/progression/ACN.json`, `data/jobs/{rotations,spec-rotations,curated,arcanist-starter}`, `src/Reimagined.Runs/ClientQuests.cs`, `src/Reimagined.Combat/{SpecRotation,RoleRotation}.cs`, `docs/original-client-play.md`, `work/e26/specs/wp-level-bridge.md`, `work/e26/ref/{monsters,quest-battle-enemies}.md`.

## 0. Summary

- Chain Lv1-15 = 9 quest rows: 65987 join, 65988 / 65989 (Lv1 pair), 65990, 65991, 65992 / 65993 (Lv10 pair), 66639, 65994. Guild NPCs: 繆里 (行會接待員, 1000895) and 圖比爾蓋姆 (行會會長, 1000909), territory 129 (利姆薩・羅敏薩下層甲板), plus 克・莉霞 (1005199 etc.) for Lv10-15.
- In `playable.json` (5 of 9): 65987, 65988, 65989, 65990, 66639. Absent (4 of 9): 65991, 65992, 65993, 65994. Only the first four (65987-65990) are reachable for a new character; 66639 is listed but its prerequisites 65992/65993 are not playable (`needsTestGrant [65992,65993]`, `prerequisitesInList false`, coverage `reachableNewCharacter false`).
- Live evidence for any ACN quest: none found (OPEN). `docs/original-client-play.md` has no live line for 65987-65994/66639; only static plans (`work/e26/specs/wp-level-bridge.md` section 1.3/1.4, `cutscene-flags-arrival.md:36`) and an ACN rotation/gauge run (`e19c-xacn`, docs line 2030/2041) that is not a quest run.
- The only skill unlocked by quest in Lv1-15 is 黃寶石召喚 (25803, Lv15) from 66639 - and that quest is unreachable. The server has no implementation of it.
- Rotation: server plays Ruin (163) only for Lv1-9, Ruin plus Energy Drain oGCD from Lv10. Original grants 14 actions by Lv15 (11 class rows + 3 role rows): 7 class actions have `rulesImplemented false`, 3 role actions are not in ACN `allowedSkillIds`, 4 are usable (163, 181, 16508, 173). 潰爛爆發 (181) is in the kit but is probably never cast under the default spec path (section 5 item 3).
- Counts: 9 chain rows, 5 in playable.json, 4 reachable by a new character, 0 with live quest evidence.

## 1. Quest chain (MEASURED: class-ACN-SMN-SCH.json; playable.json; coverage-arr-e25d.json)

Prerequisites (Quest columns; join mode in parentheses): 65988 needs 65987. 65989 none (start-class variant; `aliases` 65988<->65989, playable.json). 65990 needs 65988 (all). 65991 needs 65989 or 65990 (any). 65992 needs 65989 + 65991 (all). 65993 needs 65990 + 65991 (all). 66639 needs 65992 or 65993 (any). 65994 needs 66639.

| id | TC name | Lv | issuer -> receiver | objectives (todo text verbatim) | quest battle | rewards (sheet) | playable.json | coverage blockedBy / capabilities |
|---|---|---|---|---|---|---|---|---|
| 65987 | 如何加入巴術士行會 | 1 | 繆里 (129) -> 繆里 | guild-join dialogue | - | none (EXP factor 0) | yes, tier A, cap `guild-join` | playable, reachableNewCharacter true |
| 65988 | 戰場上的謀略 (join variant) | 1 | 繆里 -> 圖比爾蓋姆 (1000909, 129) | accept; report 「和圖比爾蓋姆對話」 | - | 風化魔導書 x1, expFactor 400; unlock params UNLOCK_IMAGE_CLASS_ACN 45, HOW_TO_CLASS_CHANGE 10, HOW_TO_JOB 94 | yes, tier B, `scene-zone-move`, variantOf 65989 | playable, reachable true |
| 65989 | 戰場上的謀略 (start-class variant) | 1 | 繆里 -> 圖比爾蓋姆 | talk 「和圖比爾蓋姆對話」; kill 使用巴術討伐碼頭溝鼠 / 海月水母 / 花甲蟲 (3 each, Lua counter max 3); report 「向巴術士行會的圖比爾蓋姆報告」 | - | 葡萄乾 x5, expFactor 400; reward-other 21; unlock params UNLOCK_IMAGE_MONSTER_NOTE 32, HOW_TO_MONSTER_NOTE 45 | yes, tier B, `scene-zone-move` | playable, reachable true |
| 65990 | 魔導書與魔紋 | 1 | 圖比爾蓋姆 -> 圖比爾蓋姆 | kill 碼頭溝鼠 / 海月水母 / 花甲蟲 (3 each); report | - | gil 115, expFactor 400 | yes, tier A | playable, reachable true |
| 65991 | 創造現實的魔紋 | 5 | 圖比爾蓋姆 -> 圖比爾蓋姆 | seq1 kill 渡渡鳥 (qty 1) + 小曼德拉草 (qty 1); seq2 report 圖比爾蓋姆; seq3 「調查和風陸門南邊的〔…〕」 (eobj 訓練用的木箱 2002266 @134, spawns event enemies, see below); seq4 「獲取〔…〕」 (eobj 2002476); report | none | 鞣革魔導書 + choice of 訂製詠魔長袍 / 草布寬邊帽 / 獸骨戒指 / 紅銅手鏈 / 亞拉戈錫幣; expFactor 400 | NO | blocked: `kill: BNpcBase without BNpcName`, `scene-map: order-dp only`; caps cutscene, eobj-interact, event-enemies |
| 65992 | 策劃戰術的關鍵 (start-class variant) | 10 | 圖比爾蓋姆 -> 圖比爾蓋姆 | kill 使用巴術討伐妖紅花 + 狂野黑豺 (area T138); report; 「和巴術士行會的克・莉霞對話」 (1005199 @129); 「和中拉諾西亞的克・莉霞對話」 (1005200 @134); 「和克・莉霞對話」 (1005201 @134); eobj interactions 2001890 / 2002008; quest battle; report | QB 50 (T285) | 雕花鞣革魔導書 + choice of 業餘厚袍 / 業餘兜帽 / 草布禮服手套 / 業餘鴨嘴靴 / 亞拉戈銅幣; expFactor 400; unlock params HOW_TO_GEAR_SET 38, UNLOCK_IMAGE_GEAR_SET 29, UNLOCK_IMAGE_CLASS_CANGE 22 | NO | blocked: `scene-map: order-dp only`, `scene-map: unmapped step`; caps quest-battle, scene-zone-move |
| 65993 | 策劃戰術的關鍵 (join-variant sibling) | 10 | same | same shape (eobj 2002267 / 2002268, talk 1005202 / 1005203) | QB 50 (QB file says quest id 65993) | same as 65992 | NO | same blockers |
| 66639 | 黃玉的魔紋 | 15 | 圖比爾蓋姆 -> 圖比爾蓋姆 | talk 「和克・莉霞對話」 (1005199 @129 [-348.292,-2.374,11.939]); report 「和圖比爾蓋姆對話」 | - | action 黃寶石召喚 (25803), expFactor 200, reward-other 466; no items | yes, tier A, order 79 | status playable / frontServed true, but `reachableNewCharacter false` (prereqs 65992/65993 not served) |
| 65994 | 淒慘的臨檢戰術 | 15 | 圖比爾蓋姆 -> 圖比爾蓋姆 | 「和小麥酒港的克・莉霞對話」 (1005208 @138); kill step with 「和臨檢小艇的艇長對話」 (1005211 @138 [204.273,-36.423,306.172]) and two event enemies; 「再和臨檢小艇的艇長對話」; 「在臨檢小艇前等待」 (wait-at-location, eobj 2002009); quest battle; report | QB 51 (T286) | 硬革魔導書 + choice of 棉布僧袍 / 硬革手箍 / 棉布緊身褲 / 硬革筒靴 / 亞拉戈銅幣; expFactor 200 | NO | blocked: `kill: BNpcBase without BNpcName`, `kill: event enemies + talk (K2, OPEN)`, `scene-map: order-dp only`; caps eobj-interact, event-enemies, quest-battle (+ wait-at-location) |

`FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene (`src/Reimagined.Runs/ClientQuests.cs:101`). Anything with eobj-interact / event-enemies / quest-battle is refused at `ClientQuests.cs:112`. Docs line 3018 (E24 gate closure) states the same: ACN 65992 Lv10 is the first quest battle in the chain.
Data oddities (OPEN): (a) `quest-battles/index.json` has two `questBattleId 50` entries (65992 and 65993, both entry seq 4 / 克・莉霞 / scene 4, order-dp), while `quest-battles/50.json` names only 65993 as `quest.id`; both class-file entries carry the same raw `linkedQuest 852183` (meaning of that value unread, OPEN). So QB 50 is shared by both variants (MEASURED index.json); whether the client really uses one battle row for both is OPEN. (b) With the 65988<->65989 alias a start-class character could satisfy both 65992 (needs 65989) and 65993 (needs 65990 via alias); whether the original offers both is OPEN. (c) 65990 and 65989 use swapped Lua counters (UI8AL / UI8BL) for the same three names; names are bound INFERRED.

## 2. Kill targets and spawn availability in our dataset (MEASURED: index-by-bnpcname.json `spawnDatasets`; all tier `legacy_layout_candidate`, binding label INFERRED, i.e. Sapphire legacy layout, not TC placement)

| quest | BNpcName (TC) | BNpcBase | quest area territory | dataset spawn groups (territory: count, Lv) |
|---|---|---|---|---|
| 65989, 65990 | 碼頭溝鼠 (417) | 347 (+2239 quest group) | 135 | 134: 41, Lv0-2; 135: 36, Lv1-2 (+4 quest-group); 155: 9 quest-group |
| 65989, 65990 | 海月水母 (563) | 324 | 135 | 135 only: 32, Lv3-4 |
| 65989, 65990 | 花甲蟲 (49) | 49 | 135 | 134: 27; 135: 50; 140: 31; 148: 41; 154: 45 (Lv1-4) |
| 65991 | 渡渡鳥 (393) | 339 | 135 | 135: 51, Lv4-9; 138: 2 quest-group |
| 65991 | 小曼德拉草 (405) | 118 | 135 | 134: 67, Lv5-7; 135: 47, Lv5-8 |
| 65991 seq3 event enemies | 樹生蛞蝓 (39) | 39 | 134 (Level 4260926) | quest layout `134.quest.QST_ClsAcn050_000` 2 points; name from `work/e26/ref/monsters.md:66` (Sapphire layout, Lv5), not a TC placement binding; docs 3365/3507/3560 list it under "name candidates to check in the client" |
| 65992, 65993 | 妖紅花 (400) | 22 | 138 | 138: 8, Lv10 |
| 65992, 65993 | 狂野黑豺 (399) | 138 | 138 | 134: 26 (Lv11-13); 135: 26 (Lv10-14); 138: 8 (Lv11); 154: 2 quest-group |
| 65994 seq2 event enemies | 賊眉鼠眼的無賴 (1107), bases 317/318 | 317/318 | 138 | not in index-by-bnpcname (no kill binding); `work/e26/ref/monsters.md:67`, Sapphire layout `QST_ClsAcn150`, Lv15; enemies are `AfterInteraction` Combat spawns (`quest-battle-enemies.md:190`) |

Availability reading: Lv1 quests (65989/65990) are fully spawn-covered, with 海月水母 only in territory 135 and the known 3-kill ordering rule "kills before the talk step are not credited" (`wp-level-bridge.md` section 1.3, `ClientQuests.cs:516-538`). Lv5/Lv10 kill targets are spawn-covered in the dataset. The blockers for 65991/65992/65993 are not spawns but eobj interaction, event enemies and quest-battle runtime.
Quest battles (MEASURED, quest-battles/50.json, 51.json; names are reference candidates only, enemy layout `pack-reference`, proposal tier 改編):
- QB 50, T285 (e0053), level sync 14, time limit 30 (unit INFERRED): waves of 博伊爾斯托克斯一家的送貨員 (Lv9, 3+2+1) and 博伊爾斯托克斯一家的首長 (Lv10, 1+2); ally 先知 克・莉霞 (name candidate 1493, Lv12). No enemy skill timeline (`enemyActions` owner/schedule UNKNOWN). Entry scenes 3/4, confidence `order-dp`.
- QB 51, T286 (e0054), level sync 19: 啟明星號的掌帆員 x3, 操舵員 x8 across waves, 砲擊手 x3, 甲板員 x2, boss 啟明星號的航海長 (Lv16); allies 先知 克・莉霞, 暮風息 蓋斯夫林, 晨風息 艾爾斯托塔. Entry scenes 15/19, `order-dp`. The coverage note says the QB entry actor differs between sources (`quest-battle-enemies.md:317`: seq 3 / 1005210 vs seq 4 / 2002009 / T138) - OPEN.

## 3. Live evidence (docs/original-client-play.md and work/e26)

- No ACN quest has a live (client) record: grep of 65987-65994 and 66639 in `docs/original-client-play.md`, `work/e26/live/*.md`, `work/codex/live-support/*.md` finds only static material. `liveVerified` is null for all nine rows in coverage-arr / coverage-arr-e25d.
- Static simulation only: `work/e26/specs/wp-level-bridge.md` section 1.3 (65989 + 65990 kill table) and 1.4 (Lv3 start, Lv4 after kill 4 of 海月水母 in the lowest-spawn case; after 65989+65990, Lv6 407/600 lowest, Lv8 478/800 highest). `cutscene-flags-arrival.md:36`: scene flags 65988/2 and 65989/2 = 0x80C02 (static correlation).
- Related live item: `work/e26/live/intro.md:26` and docs 3795 - 65645 (巴術士 variant of 海洋之都 intro) is not in playable.json, so the Limsa main thread for an ACN start is not reachable in play; checklist `00-merged-checklist.md` step 1 uses "斧術士或巴術士" as a new character but only exercises 65643/65644.
- Rotation-side live data: `e19c-xacn` (setlevel run, docs 2030): 13 kills of 花甲蟲/星點栗鼠-class targets at Lv1, median 10.1 s (range 10.0-10.5); ACN Lv15 gauge byte @9 went 02 -> 01 in the sent packets (docs 2041). That run was E19 (before the E22 spec rotations, docs 2606-2620, installed 2026-12-08), so it reflects the E21 planner, not today's default spec path; it shows a stack was spent then, and says nothing about the current default (section 5 item 3). No quest, guild or quest-battle step was exercised. Other ACN table rows (docs 2644, 2716, 2767, 3213, kill-count / seconds pacing tables per level) are engineering pacing figures; whether any is a live Lv10/15 measurement was not established (OPEN). A grep of docs/original-client-play.md for 繆里, 圖比爾蓋姆, 戰場上的謀略, 魔導書與魔紋 finds no quest-play record either.
- docs/tasks.md:223 states the 巴術士 start remains "待開放" (not opened) in the creation gallery; tasks.md:231 lists the intended acceptance (summon, combat, heal, two soul crystals).

## 4. Skills the original gives by Lv15 (MEASURED: data/original-client/progression/ACN.json `actions`, sheet fields; classJob 26 unless noted)

| Lv | action (id) | note |
|---|---|---|
| 1 | 毀滅 163 | cast 1.5 s, recast 2.5 s, MP 300 (`primaryCostValue 3` x100), range 25 |
| 2 | 卡邦庫爾召喚 25798; 守護之光 25799 | pet summon; 30 s shield (recast 60 s) |
| 4 | 醫術 16230 | heal, MP 400 |
| 6 | 乙太蓄能 25800; 紅寶石召喚 25802; 寶石耀 25883 | Aethercharge, attunement cost type 71 |
| 8 | 昏亂 7560 (role, usable ACN/THM/BLM...) | role action |
| 10 | 潰爛爆發 181 (cost: aetherflow 1); 吸取能量 16508 (grants 2 stacks); 催眠 25880 (role) | |
| 12 | 復生 173 | |
| 14 | 醒夢 7562 (role) | |
| 15 | 黃寶石召喚 25803 (`unlockLink 66639`); trait 乙太蓄能效果提高 (Lv15) | only quest-gated action in range |
Caution: `ACN.json byLevel` also lists SCH-owned rows (17869 毀滅, 17864 毒化, 190 醫術, 17215 朝日召喚; classJob 28) at Lv1-4; these are the Scholar's own level-synced actions, not ACN actions.
Quest unlock params other than skills (65988/65989/65992 above) are guide/tutorial unlocks (INFERRED meaning).

## 5. What the server plays at Lv1-15 (MEASURED: data/jobs/*, src/Reimagined.Combat)

Path: `OF_SPEC_ROTATION` default on (`src/Reimagined.OriginalFront/Program.cs:174`) -> `SpecRotation.cs` per-bracket `st`/`aoe`/`solo` GCD list + `ogcd` weave -> otherwise fallback E21 planner (`RoleRotation.cs`, kit `autoRotation` model `outline-v1`, quality "outline ... not reviewed against a guide", `data/jobs/curated/acn.kit.json`). Docs 2618: ACN kept 91 entries, most Summoner/aetherflow entries dropped because "the engine has none".
ACN abilities in the rules (`data/jobs/arcanist-starter.json` `allowedSkillIds`): acn.ruin, acn.ruin_ii, acn.outburst, acn.energy_drain, acn.fester, acn.resurrection (+ smn.painflare for SMN). Kit `levelBindings`: ruin 163, ruin_ii 172, fester 181, energy_drain 16508, outburst 16511. Aetherflow resource max 3 unlocks Lv10 (implementation_choice for max).

Spec brackets (data/jobs/spec-rotations/acn.json):
| Lv | GCD list | oGCD list |
|---|---|---|
| 1-9 (brackets 1,2-3,4-5,6-7,8-9) | acn.ruin (mp>=300) | none |
| 10-17 (brackets 10-11, 12-13, 14, 15-17) | acn.ruin (mp>=300) | acn.energy_drain (no condition) |
The spec `oracle` opener for Lv6+ lists 乙太蓄能, 紅寶石召喚, 寶石耀 and (Lv10+) 吸取能量, 潰爛爆發 - the simulator's idea; the converted do-lists keep only Ruin and Energy Drain.

Mismatches versus the original grants (section 4):
1. 卡邦庫爾召喚 25798 (Lv2), 守護之光 25799 (Lv2), 醫術 16230 (Lv4), 乙太蓄能 25800 / 紅寶石召喚 25802 / 寶石耀 25883 (Lv6), 黃寶石召喚 25803 (Lv15): `rulesImplemented false` in ACN.json, not in `allowedSkillIds`, not in kit. The original ACN has no other attack than 毀滅 until Lv6, so Lv1-5 matches; from Lv6 the original rotation (Ruby attunement + Gemshine, Aethercharge) is replaced by Ruin spam. `data/jobs/rotations/acn.json` (guide-sourced) does describe these brackets; the engine just cannot execute them. Carbuncle is documented as not modelled (`arcanist-starter.json` scope).
2. Role actions 昏亂 7560 (Lv8), 催眠 25880 (Lv10), 醒夢 7562 (Lv14) show `rulesImplemented true` in ACN.json only because the ids exist in the THM/BLM catalog (`caster.addle/sleep/lucid`); ACN `allowedSkillIds` does not include them, so ACN probably cannot use them (INFERRED; `JobDefinition.CanUseClassSkill` rule per docs 2612, not read here). The spec rotation does not list them either.
3. 潰爛爆發 181 (Lv10): in the kit (`acn.fester`, sheet cost: aetherflow 1) but the spec oGCD list holds only Energy Drain; Fester entries were dropped because aetherflow was assumed zero by the converter (docs 2616). Static trace of the default path (INFERRED, nothing run): `RoleRotation.cs:308` `if (PlanSpecWeave(actor, enemy)) return;` runs before `PlanBurstWeave` (line 309); `PlanSpecWeave` (`SpecRotation.cs:83-91`) returns true whenever `SpecFor` finds a bracket, which it does for every ACN level 1-17 when `rules.SpecRotations` is on (`SpecRotation.cs:17-18`, default on `Program.cs:174`). The ogcd list of the Lv10-17 brackets contains only `acn.energy_drain`, and `PlanGaugeGenerator` (`RoleRotation.cs:316-324`) skips attacks. So with the spec on, Energy Drain adds 2 aetherflow stacks and nothing spends them (Fester is never planned); `OF_SPEC_ROTATION=0` returns to the E21 planner where `PlanBurstWeave` may use it. The e19c gauge change 02 -> 01 predates the spec path and does not contradict this.
4. 復生 173 (Lv12): present as `acn.resurrection` (required role ability).
5. Trait 乙太蓄能效果提高 (Lv15): not in kit traits (kit has only 技能效果提高 Lv20 and II Lv40); irrelevant while Aethercharge is absent.
6. 黃寶石召喚 is quest-locked to 66639 (`clientGates.questGated`); the client refuses it until the quest-completed flag is set, and the packet that sets it is UNKNOWN (ACN.json clientGates note). With 66639 unreachable (section 1) the unlock could not happen on the original route even if implemented; today only `OF_QUEST_TEST_AID=1` quest-grant can grant it (docs 2734).
7. Gauge HUD: ACN gauge layout is "UNKNOWN" per ACN.json `gauge`, though docs 2041 says byte @9 is encoded for ACN/SMN and sent in a live run; wire layout correctness vs. the client display is OPEN.

## 6. Next steps (priority order, all OPEN)

1. Reach for ACN Lv5-15 content in this order of unblock cost: 65991 needs eobj-interact + event-enemies (樹生蛞蝓 name verified in client first, docs 3365); 65992/65993 need quest-battle QB 50; 66639 then becomes reachable; 65994 needs QB 51 plus wait-at-location and event enemies with BNpcName 1107 binding.
2. Decide the 65992 vs 65993 / QB 50 link question (section 1 oddity a/b) from the Quest/QuestBattle sheets before wiring.
3. Decide Fester: add `acn.fester` (aetherflow >= 1) to the Lv10+ ogcd brackets or document the intended Ruin + Energy Drain only play; then replay a Lv10-15 ACN fight and read the action log.
4. Add 黃寶石召喚 and the Lv2-6 summon/Gemshine actions to the rules, or accept Ruin-only until the pet model exists; add role actions to ACN `allowedSkillIds` if the original allows them (they are role actions usable by ACN per `usableBy`).
5. Live-play 65987 -> 65990 (all four are reachable now); capture which kill ordering (talk before kill) the client accepts and the 海月水母 territory-135-only spawn.
