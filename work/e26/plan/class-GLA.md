# Class quests Lv1-15 for GLA 劍術士 (plan input, read-only survey)

Labels: MEASURED (file:line or file path, data read here) / INFERRED / OPEN. Nothing below was run in the client or the server; "MEASURED" means a data file or code line was read in this pass. Names are verbatim from the local TC sheets as stored in the project data. No game was started, nothing re-extracted.

Sources read: data/original-client/quests/class-GLA-PLD.json (TC Quest sheet + client Lua static), playable.json (187 quests), coverage-arr-e25d.json, playable-blocked-e25c/e25d.json, kill-bindings-e25d.json, spawn-groups-e25d.json, index-by-bnpcname.json, data/original-client/spawns/{140,141}.json, data/original-client/quest-battles/{19,20}.json, data/original-client/progression/GLA.json, data/jobs/{gladiator-starter,curated/gla.kit,rotations/gla,spec-rotations/gla}.json, evidence/jobs/quest-lock-interim.json, src/Reimagined.Combat/{RoleRotation,SpecRotation,AutoAttack}.cs, docs/original-client-play.md.

## 1. Chain (Lv1-15) and prerequisites

TC ClassJobCategory 劍術士 (id 2), ClassJob required id 1. All eight quests below are in `class-GLA-PLD.json` (MEASURED). Guild: 烏爾達哈 (territory 131 來生回廊); guild master 密拉 (ENpc 1001739, 131, pos -94.53 6.5 39.811, Level row 2617212); receptionist 露露茨 (ENpc 1002277, 131, pos -97.52 6.973 23.606, Level row 3279279).

Two variants exist (same name, `playable.json aliases`: 65821<->65789):
- Start-class chain (character created as GLA): 65789 -> 65792 -> 65797 -> 65798.
- Guild-join chain (character joined later): 65713 -> 65821 -> 65822 -> 65792 -> 65824 -> 65798.
Prerequisite columns (TC, "client-sheet"): 65792 prev {65789 any 65822}; 65797 prev {65792 AND 65789}; 65824 prev {65822 AND 65792}; 65798 prev {65797 any 65824}; 65822 prev {65821}; 65821 prev {65713}; 65789 and 65713 none (65789 only for start class 1).

## 2. Quest table

| id | TC name | Lv | issuer -> receiver | in playable.json | status in coverage-arr-e25d | live evidence |
|---|---|---|---|---|---|---|
| 65713 | 如何加入劍術士行會 | 1 | 露露茨 -> 露露茨 | YES, tier A, cap guild-join, sceneDispatch incomplete | playable, frontServed, liveVerified null | none |
| 65789 | 最強劍術士之路 (start-class variant, ClsGla020_00253) | 1 | 露露茨 -> 密拉 | YES, tier B, cap scene-zone-move, dispatch speaker-join, clientEvidenceComplete false | playable, frontServed, liveVerified null | none |
| 65821 | 最強劍術士之路 (join variant, ClsGla011_00285) | 1 | 露露茨 -> 密拉 | YES, tier B, scene-zone-move, dispatch structure, clientEvidenceComplete true | playable, liveVerified null | none |
| 65822 | 持劍在手 (ClsGla021_00286) | 1 | 密拉 -> 密拉 | YES, tier A, no capability, structure, clientEvidenceComplete true | playable, liveVerified null | none |
| 65792 | 粉碎戰斧的劍風 (ClsGla050_00256) | 5 | 密拉 -> 密拉 | NO | blocked (e25c) / blocked-e25d | none |
| 65797 | 折斷長槍的劍光 (ClsGla100_00261) | 10 | 密拉 -> 密拉 | NO | blocked | none |
| 65824 | 折斷長槍的劍光 (join variant, ClsGla101_00288) | 10 | 密拉 -> 密拉 | NO | blocked | none |
| 65798 | 箭雨中的勝機 (ClsGla150_00262) | 15 | 密拉 -> 密拉 | NO | blocked | none |

Live evidence (MEASURED, docs/original-client-play.md): no section mentions any of these eight ids as played. The only GLA live runs are (a) e11-cm2 login, line 937/1058 (GLA at 130, hotbar empty), (b) E26-live1 line 4449 (owner played a 烏爾達哈 GLA through the opening MSQ 66130/66104, 131 露露茨 scene 3 for the MSQ, 莫莫蒂 report; this is not 65713/65821). Class-quest ids 65789/65713/65821 appear only as codex plan lines (work/codex/arr-base/live-batch.md lines 430-457, a clue file, not evidence). So "playable.json = YES" means engineering-ready data only; liveVerified is null for every one.

## 3. Per-quest detail

### 65713 如何加入劍術士行會 (Lv1)
- Steps: seq 0 guild-join-dialogue, target 露露茨 1002277 (131). Reward: none (exp factor 0). MEASURED class-GLA-PLD.json.
- Answer = YesNo boolean 1 for every class (guild-join-results.json note, MEASURED). Blocker listed in e25d: none; `sceneDispatch: incomplete` (scenes not stated by client Lua; INFERRED dispatch).
- Reachable only for a non-GLA character (a GLA-created character gets 65789 directly).

### 65789 最強劍術士之路 (Lv1, start-class)
- seq 0 accept (露露茨) -> seq 1 talk 密拉 (scene 1, "join"; the fade-out-without-fade-in zone move of scene 1 was the old batch2 blocker, now capability scene-zone-move) -> seq 2 kill 3 each: 星點栗鼠 (BNpcName 262, BNpcBase 351, counter UI8AL), 大黃蜂 (632, base 385, UI8BH), 猛烈鼩鼱 (318, base 205, UI8BL) -> seq 255 report 密拉.
- Kill names: bound from the TC ToDo text + Sapphire/Garland pairing, `nameEvidence INFERRED` (playable.json). Spawn availability MEASURED in our dataset (spawns/*.json, tier legacy_layout_candidate, Sapphire 3.3 reference): 星點栗鼠 140 x26, 141 x50 (Lv 1-2); 大黃蜂 141 x92 (Lv 1-4); 猛烈鼩鼱 141 x71 (Lv 3-4). Todo area rows: territory 141 radius 305 (for 星點栗鼠/大黃蜂), 猛烈鼩鼱 area centre differs (68.7,-12.7,344.5). Territories 140/141 are the TC territory ids stored in the data; their displayed place names were not re-read here.
- Rewards: 栗鼠肉排 x5, exp factor 400, system reward id 21 (name unresolved), unlockParams UNLOCK_IMAGE_MONSTER_NOTE 32, HOW_TO_MONSTER_NOTE 45. No skill. Exp amount via original-front-quest-exp-v1 formula (data/original-client/quests/quest-exp.json), not measured.
- Flagged gaps (completeness): kill-credit timing has no source (only ToDoQty); scene dispatch "speaker-join".

### 65821 最強劍術士之路 (Lv1, join variant)
- seq 0 accept (露露茨) -> seq 255 report 密拉 (scene 1 = zone-move). Reward 風化短劍 x1, exp 400, unlockParams UNLOCK_IMAGE_CLASS_GLA 36, HOW_TO_CLASS_CHANGE 10, HOW_TO_JOB 94. No blockers.

### 65822 持劍在手 (Lv1)
- seq 0 accept 密拉 -> seq 1 kill 3x 星點栗鼠 / 大黃蜂 / 猛烈鼩鼱 (same bindings and spawns as 65789) -> seq 255 report 密拉. Reward: gil 115, exp 400. No blockers. Kill threshold = sheet ToDoQty 3 (INFERRED credit timing).

### 65792 粉碎戰斧的劍風 (Lv5) - NOT playable
- seq 0 accept 密拉 -> seq 1 use-emote 「展示」 x4 on the 斧術士 in front of 流沙屋 (態度惡劣的斧術士 1003984, 人品低下的斧術士 1003990, 目光銳利的斧術士 1003992, 傲慢無禮的斧術士 1003994; territory 130; area row 44.87,-3.09,-136.53 r204; placements INFERRED from Level rows with Object = actor) -> seq 2 use-emote on 法爾莫爾 (1004222, 130, 21.93 7.2 -97.37) -> seq 3 talk 莫莫蒂 (1001353, 130) -> seq 4 talk 密拉 -> seq 5 talk 害怕的商人 (1003985, territory 140, 201.5 52.0 149.4) -> seq 6 kill+interact-eobj: EObj 運輸商品 2001408 (154.4 52.6 200.9) and 2001409 (141.8 53.0 221.6), two event enemies, counter UI8AH max 2 -> seq 7 deliver-item to 害怕的商人 -> seq 255 report 密拉.
- Enemy bindings (kill-bindings-e25d): base 1246 -> BNpcName 1179 粗野的斧術士 (Garland sole pairing, T3, INFERRED; spawn-groups placement Level row 3968834 at 154.0 53.0 207.8, territory 140, spawn seq 6, despawn 255); base 1390 -> BNpcName 1178 疾風怒濤 法爾莫爾 (T3 legacy layout + Garland, INFERRED; docs line 3558 notes 908/1178 ambiguity; Level row 4148249). Name must be re-checked in client (AGENTS rule). Which EObj spawns which enemy: OPEN.
- Rewards: 變種劍 x1; choose 1 of 訂製胸甲 / 鞣革眼罩 / 鞣革半指護手 / 改良型筒靴 / 亞拉戈錫幣 x5; exp 400. No skill.
- Blockers (blocked-e25d, MEASURED): scene of step 5 mapped by order-dp only; "event enemy BNpcBase 1390: name inferred, spawn membership and trigger unverified"; capabilities emote, event-enemies, hand-over (emote and event-enemies are not in FrontServedCapabilities = guild-join, hand-over, scene-zone-move per coverage-arr-e25d). Scene 25 is mapped by more than one step (ambiguous). Also seq 1 area-target use-emote = 4 targets (qty 4).

### 65797 折斷長槍的劍光 (Lv10, start-class variant) - NOT playable
- seq 0 accept 密拉 -> seq 1 kill+talk: 懦弱的劍術士 (1002296, territory 141, -139.4 4.18 205.1) plus event enemies base 1245 x2 = BNpcName 923 黑影之民傭兵 (Garland sole pairing + Sapphire reference, INFERRED; placement Level row 3976825 at -128.4 3.2 211.3, spawn seq 1, despawn 0), counter UI8AL max 2 (Sapphire 3.3 = sheet 2, adopted) -> seq 2 talk 懦弱的劍術士 -> seq 3 talk 密拉 (131) -> seq 4 wait-at-location EObj 2001426 指定地點 (141, 27.22 13.0 51.85) with 劍術士前輩 布魯斯 (1003945) present -> quest battle 19 -> seq 5 talk 布魯斯 (141, 24.9 13.0 50.2) -> seq 255 report 密拉.
- Quest battle 19 (data/original-client/quest-battles/19.json, MEASURED data, no client run): territory 253 (e0019), entry via 密拉 (join confidence, scenes 5/7; for the 65824 variant scenes 5/7 as well), timeLimit 30 (minutes, INFERRED unit), levelSync 14, ally layout base 625 劍術士布魯斯 (Lv10), enemies 7: waves 1-3 of 626/627 黑影之民傭兵 (Lv8/9) and 628 黑影之民傭兵隊長 (Lv10). Enemy names there are only "nameCandidate (Sapphire layout, base id matched; not bound as placement evidence)" - per AGENTS rule the BNpcName binding for QB enemies is OPEN. No enemy skill schedule, win/lose, waves timing in any source (completeness battleBehaviourComplete never true). Director 0x8006 not wired (coverage duties list: "rules data (QuestBattleDef); director 0x8006 not wired").
- Rewards: 梣木石刃棒 x1, 青銅重盾 x1; choose 1 of 鞣革皮甲 / 青銅角盔 / 草布弓術手套 / 鞣革長筒靴 / 亞拉戈銅幣 x2; system reward 妖怪大辭典 (Monster Note, id 6); exp 400; unlockParams UNLOCK_IMAGE_LEVE 20, UNLOCK_IMAGE_CLASS_CANGE 22, UNLOCK_CHECK_LEVE_REWARD 5, HOW_TO_GEAR_SET 38, UNLOCK_IMAGE_GEAR_SET 29. No skill.
- Blockers: step 5 mapped by order-dp (blocked-e25d); capabilities eobj-interact, event-enemies, quest-battle all not front-served. gate-closure (docs line 3018): GLA 65797 is the first quest battle in the GLA chain (Lv10).

### 65824 折斷長槍的劍光 (Lv10, join variant) - NOT playable
- Same step list as 65797 but EObj 指定地點 is 2001756; kill counter policy OPEN: Sapphire ClsGla101 counts 2 (UI8AL==2), TC ToDo qty is 1 (docs line 3582); "kill target 黑影之民傭兵: ToDo 0 has no UI8 counter"; seq 2 todo qty 4 (data oddity, OPEN); order-dp for steps 2 and 5. Shares quest battle 19 (data file 19.json names this quest id as owner). Rewards identical to 65797 (no skill, no Monster Note system reward in this variant).

### 65798 箭雨中的勝機 (Lv15) - NOT playable, grants 投盾
- seq 0 accept 密拉 -> seq 1 kill+talk: 負傷的劍術士 (1004224, territory 145, -220.9 -38.4 63.9) plus event enemies base 1244 x2 = BNpcName 1177 蜥蜴人破壞者 (T1: the TC step text names 蜥蜴人破壞者; placement Level row 3982631 at -221.0 -37.7 81.6, spawn seq 1; present EObj 2001430-2001433, 害怕的商人 1004090) -> seq 2 talk 負傷的劍術士 -> seq 3 talk 密拉 -> seq 4 talk 阿爾迪斯 (1004091, territory 130 流沙屋, 24.1 7.2 -102.8) with no scene mapping -> quest battle 20 -> seq 255 report 密拉.
- Quest battle 20 (20.json): territory 254, entry actor 負傷的劍術士 scenes 27/40, entry confidence order-dp (owner check), timeLimit 30, levelSync 19, ally base 629 納爾之劍 阿爾迪斯, 21 enemies in 3 waves (669/630/631/632/670 named 神秘的襲擊者 / 矮小的襲擊者 as Sapphire candidates, Lv14-20). Enemy skills/win-lose not in any source.
- Rewards: 黃銅手半劍 x1; choose 1 of 青銅胸甲 / 青銅手鎧 / 內襯草布軟甲褲 / 青銅鎧靴 / 亞拉戈銅幣 x5; exp 400; **skill 投盾 (Action 24, Lv15, UnlockLink 65798)** - the only class skill unlock in Lv1-15 (data progression/GLA.json unlockLink).
- Blockers: QB 20 entry only by order-dp; step 4 no scene mapping; step 2 order-dp only; capabilities event-enemies, quest-battle.

## 4. What blocks the chain overall (INFERRED summary of the MEASURED rows)
Playable data today covers only the guild/start part: 65713, 65789, 65821, 65822 (Lv1). First blocker is 65792 (Lv5): needs the emote capability (use-emote, 4+1 targets), event-enemies, hand-over verified, order-dp scene mapping for step 5 and name verification of base 1390 in client. 65797/65824 add eobj-interact (wait-at-location EObj) and the first quest battle (19, director 0x8006 not wired); 65798 adds quest battle 20 with order-dp entry. Because 65798 is not playable, the interim switch OF_QUEST_LOCK_INTERIM (default on, Program.cs:207, RunService.cs:921-927) marks it as satisfied (evidence/jobs/quest-lock-interim.json: `questId 65798 ... interimSatisfied true, abilities gla.shield_lob`), so 投盾 is available at Lv15 without playing the quest (adaptation, differs from the original, which grants it on completion).

## 5. Original actions granted at Lv1-15 vs the server rotation

Original (MEASURED, progression/GLA.json from TC Action sheet): 

| Lv | Action | id | type | note |
|---|---|---|---|---|
| 1 | 先鋒劍 | 9 | GCD, recast 2.5 s | combo start |
| 2 | 戰逃反應 | 20 | oGCD 60 s | +25% damage 20 s (catalog) |
| 4 | 暴亂劍 | 15 | GCD, combo from 9 | |
| 6 | 日全蝕 | 7381 | GCD AoE, range 0 (self) | radius 5 in catalog |
| 8 | 鐵壁 | 7531 | role oGCD 90 s | -20% |
| 10 | 盾牌猛擊 | 16 | GCD (ActionCategory 3, group 58), stun | sheet potency 100 per rotations/gla.json |
| 10 | 鋼鐵信念 | 28 | stance toggle | |
| 12 | 下踢 | 7540 | role oGCD 25 s, stun 5 s | |
| 15 | 挑釁 | 7533 | role oGCD 30 s | |
| 15 | 投盾 | 24 | GCD, range 20 | UnlockLink quest 65798 |
Trait 防護精通 (Lv1, -20% damage). Next: 插言 Lv18, 雪仇 Lv22, 戰女神之怒 Lv26.

Server rule (MEASURED reads): tank-v1 model. With `OF_SPEC_ROTATION` default on (Program.cs:295) PlanSpecGcd (SpecRotation.cs) takes data/jobs/spec-rotations/gla.json brackets; PlanTankDuties (RoleRotation.cs:343) runs before it for duties; PlanDamageLoop is the fallback when no GCD entry fires.
- Lv1: 先鋒劍 only. Lv2-3: 先鋒劍; oGCD 戰逃反應 (no condition).
- Lv4-5: 暴亂劍 if combo.last 先鋒劍 else 先鋒劍; 戰逃反應 oGCD.
- Lv6-14 (brackets 6-7, 8-9, 10-11, 12-14): same single target loop; AoE list: 日全蝕 when enemies.near.target(5)>=3 (aoeMinTargets 3), else the loop; 戰逃反應 oGCD. Lv15-17 same. Opener oracle: 先鋒劍, 戰逃反應, (鐵壁 from Lv8) , 暴亂劍, 先鋒劍...
- Tank duties: 鐵壁 via mitigation ladder (predicted HP < 0.6 or tank buster in 4 s window), 挑釁 on a loose enemy attacking a non-tank (tank.provoke-loose), 鋼鐵信念 pressed when stance absent (tank.stance, also out of combat), interrupt/stun via PlanInterrupt (tank.interrupt) uses 下踢 (oGCD, non-boss) and 盾牌猛擊.
- Auto-attack (AutoAttack.cs, docs line 585): GLA melee, 3.0 s interval, power 90, "implementation_choice, weapon delay not taken".
- Catalog entries (gladiator-starter.json): fast_blade potency 150; riot_blade 100 / combo 260; fight_or_flight +25% 20 s / 60 s; total_eclipse 120 area r5; rampart 0.2 / 20 s / 90 s; shield_bash stunSeconds 6, range 3, cooldownSeconds 2.5; iron_will stanceEnmityMultiplier 10; low_blow oGCD stun 5 s 25 s; provoke oGCD 30 s range 25; shield_lob weaponskill potency 100 range 20 enmityMultiplier 3 requiredQuestId 65798.

### Mismatches and gaps (original vs server)
1. 投盾 (Lv15): present in catalog with quest lock 65798, but no spec-rotation list (st/solo/aoe/ogcd) contains `gla.shield_lob`; it is therefore only reachable through the legacy fallback planner when no spec GCD entry fires. The original usage (ranged pull / enmity) is not modelled in the spec. Also unlocked by the interim switch without the quest (section 4). INFERRED from reading the three spec files, not run.
2. 盾牌猛擊 (Lv10): original is a GCD weaponskill (ActionCategory 3, recast group 58, potency 100 + stun per rotations/gla.json). The starter catalog entry is a "tactical" ability with only stunSeconds 6 and no potency and no weaponskill flag, so the engine treats it as an off-GCD utility (SpecOffGlobal true: not attack/heal) and it deals no damage. Usage only inside PlanInterrupt on interruptible enemy casts.
3. 日全蝕 AoE threshold: spec-rotations/gla.json uses >=3 targets from Lv6 (what runs by default); curated gla.kit.json areaBreakpoints and rotations/gla.json b3-b5 say threshold 2 for Lv<26 (arithmetic 240 > 205 loop average) and 3 from Lv26. Two internal sources disagree; which is "best damage" is unresolved (OPEN, owner decision; original game has no threshold).
4. 戰逃反應 gate: rotations/gla.json requires target.ttk>=15 s; PlanBurstWeave (legacy) also gates on 15 s or boss; spec ogcd entries have no condition. With spec on (default) it fires on every pull including 1-2 s kills (wastes the 60 s cooldown on Lv1-5 field mobs). INFERRED from code reading; not measured.
5. 鋼鐵信念 (Lv10): pressed automatically by tank.stance whenever no other tank holds a stance; the original has no auto stance, the rule is a project decision (docs/auto-rotation-design 3.6.9). Lv10-15 solo GLA therefore runs with stance on (enmity x10 per catalog).
6. 鐵壁 Lv8 / 下踢 Lv12 / 挑釁 Lv15 are shared role actions (ids 7531/7540/7533, owner "role"); level/recast match the sheet. They are mapped through gla.* / tank.* duplicates (docs line 2626, ability-not-acquired fix for 插言 in e22-pgla2). Measured only for 插言 (Lv30), not for Lv<=15 role actions.
7. Quest-locked actions in range: only 投盾 (65798). All other Lv1-15 actions are level-learned; matches the sheet (UnlockLink 0).
8. Auto-attack interval 3.0 s and power 90 are implementation choices (no weapon delay); the original weapon delay is not used (OPEN).
9. Live evidence of GLA auto combat: e18-gla FAIL (docs 1859: 67 `target-gone`, "目標在射程之外"; Approach returns early), e19-gla 217.9 s continuous (docs 1977), later matrices 2639-2753. Whether the e18 defect (docs 1929 "意圖未完成時不會靠近") was fixed was not re-verified here; read those lines before relying on GLA melee behaviour.
10. Level scaling: kill quests spawn Lv1-4 mobs (星點栗鼠 Lv1-2, 大黃蜂 Lv1-4, 猛烈鼩鼱 Lv3-4); event enemies Lv8-10 for 65797, Lv14-20 QB 20 candidates (Sapphire levels, INFERRED); GLA is Lv10 at 65797 and Lv15 at 65798 per level-sync 14/19 in the QB sheet rows (levelSync is a sheet value, how the front applies it is OPEN).

## 6. Suggested order for the plan (INFERRED)
1. Live-test the four already-listed quests (65713 for non-GLA, 65789, 65821/65822) with a fresh GLA, because they have no live evidence at all.
2. 65792: needs use-emote capability, event-enemy trigger for EObj 2001408/2001409, name check of base 1390 in the client, resolve step-5 order-dp.
3. 65797/65824: wait-at-location EObj + QB 19 director; resolve 65824 counter policy and the QB enemy BNpcName bindings.
4. 65798: QB 20 entry (order-dp), scene for seq 4, then retire the interim lock for 投盾 and add 投盾 use to the spec; fix 盾牌猛擊 catalog (GCD weaponskill with potency).
