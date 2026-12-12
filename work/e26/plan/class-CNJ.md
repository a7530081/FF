# CNJ 幻術士 class quests Lv1-15: chain, dataset coverage, rotation vs original kit

Scope: read-only data probes (2026-12-12). Labels: MEASURED (file) / INFERRED / OPEN. Nothing here was played in the client by this probe; "live" below only quotes existing evidence.
Primary sources: data/original-client/quests/class-CNJ-WHM.json (build_quest_steps.py, installedBuild 2026.11.05, DATA ONLY), playable.json, coverage-arr-e25d.json, data/original-client/spawns/{148,152,154}.json, data/original-client/quest-battles/{54,16}.json, data/original-client/progression/CNJ.json, data/jobs/{conjurer-starter,curated/cnj.kit,spec-rotations/cnj}.json, src/Reimagined.Combat/{SpecRotation,RoleRotation}.cs, src/Reimagined.Runs/{RunService,ClientQuests}.cs.

## 1. Chain (TC names verbatim)

Prerequisite shape (MEASURED class-CNJ-WHM.json requirements; "all"/"any" = previousQuestJoin):
- Non-CNJ start: 65718 如何加入幻術士行會 (guild-join dialogue) -> 65669 融入自然的幻術士 (join variant) -> 65747 引導之杖.
- CNJ start: 65558 融入自然的幻術士 (alias of 65669 in playable.json `aliases`) -> 65747.
- 65584 土之試煉 needs 65558 or 65747 (any). 65627 風之試煉 needs 65584 + 65558 (all). 65683 風之試煉 (join variant) needs 65584 + 65669 (all). 65628 水之試煉 needs 65627 or 65683 (any).
- No quest in Lv1-15 grants an action or trait: rewards.action null, jobQuest.unlockActions/unlockTraits empty for all (MEASURED). First quest-gated actions are Lv30+ (progression CNJ clientGates.questGated: 135 中療傷 via 65977, 136 神速詠唱 via 66615, ...). So class quests do not change the Lv1-15 rotation.

| id | TC name | Lv | Issuer -> receiver (territory) | Reward (MEASURED client-sheet) |
|---|---|---|---|---|
| 65718 | 如何加入幻術士行會 | 1 | 瑪代勒 (行會接待員) @133 格里達尼亞舊街 | none; class change is server logic |
| 65558 | 融入自然的幻術士 | 1 | 瑪代勒 -> 艾・斯密・雅恩 (行會會長) @133 | EXP factor 400, 葡萄乾 x5, systemReward other-id 21 (name null); unlockParams HOW_TO_CLASS_CHANGE, UNLOCK_IMAGE_MONSTER_NOTE, HOW_TO_MONSTER_NOTE |
| 65669 | 融入自然的幻術士 (join variant) | 1 | 瑪代勒 -> 艾・斯密・雅恩 @133 | EXP 400, 風化牧杖 x1 (item 1995); UNLOCK_IMAGE_CLASS_CNJ, HOW_TO_JOB |
| 65747 | 引導之杖 | 1 | 艾・斯密・雅恩 -> same @133 | gil 115, EXP 400 |
| 65584 | 土之試煉 | 5 | 艾・斯密・雅恩 -> same @133 | EXP 400; 楓木幻杖, 楓木方盾; choose 1 of 訂製治癒長袍 / 草布寬邊帽 / 獸骨戒指 / 紅銅手鏈 / 亞拉戈錫幣x5 |
| 65627 | 風之試煉 | 10 | 艾・斯密・雅恩 -> same @133 | EXP 400; 楓木手杖; choose 1 of 業餘厚袍 / 業餘兜帽 / 草布禮服手套 / 業餘鴨嘴靴 / 亞拉戈銅幣x1; systemReward 6 = 妖怪大辭典; unlockParams UNLOCK_IMAGE_CLASS_CANGE, HOW_TO_GEAR_SET |
| 65683 | 風之試煉 (join variant) | 10 | same | same items, coin x2 (not x1), no 妖怪大辭典 row |
| 65628 | 水之試煉 | 15 | 艾・斯密・雅恩 -> same @133 | EXP 400; 梣木幻杖, 梣木方盾; choose 1 of 棉布僧袍 / 硬革手箍 / 棉布緊身褲 / 硬革筒靴 / 亞拉戈銅幣x3 |

EXP amount: only ExpFactor is a sheet value; amount needs ParamGrow (OPEN, quest-exp.json exists but not consulted here).
Note: the receiver of 65584/65627/65683/65628 is the guild master at 133, but the objective NPCs are in 154 (黑衣森林北部林區) and 152 (黑衣森林東部林區); 65627 quest battle is in territory 289, 65628 quest battle in territory 234.

## 2. Objectives, monsters/BNpcName, spawn availability in our dataset

65558 / 65747 (identical kill shape; 65558 steps: accept, talk 艾・斯密・雅恩, kill, report; 65747: accept, kill, report)
- Kill: 使用幻術討伐松鼠 x3 (BNpcName 37), 花甲蟲 x3 (BNpcName 49), 叢林魔菇 x3 (BNpcName 47). Names: 37/49 are pack-reference candidates, 47 is "INFERRED" (ConditionType 1 value read as BNpcName id) in class-CNJ-WHM.json; playable.json binds all three via legacy layout spawn groups (tier legacy_layout_candidate).
- Spawns (MEASURED spawns/*.json ambient groups): 148 黑衣森林中央林區: 松鼠 Lv1-2 x26, 花甲蟲 Lv1-4 x41, 叢林魔菇 Lv3-4 x35. 154: 松鼠 Lv1-2 x32, 花甲蟲 Lv1-4 x45 (no 叢林魔菇). 叢林魔菇 exists only in 148 -> any kill route must go through 148.
- Todo text says "使用幻術" (by Conjurer spells). Whether the server enforces the class/weapon of the killing blow: OPEN (not checked).
- Kills before the talk step are not credited in 65558 (ClientQuests QuestRules.Kill looks at current step; wp-level-bridge.md).

65584 土之試煉 (Lv5): accept; talk 諾拉內爾 (聖靈幼樹, @154); step 2 interact-eobj 調查土之濁 (area row Level 2320919, @154 (325.185,-5.217,390.488) r10) then kill 污濁的土元精 x1 (BNpcBase 294, cutscene 4); talk 諾拉內爾; report.
- Enemy name 污濁的土元精 (BNpcName 134) comes from Sapphire legacy quest layer QST_CLSCNJ001_001 (Lv5, x1) in spawns/154.json: legacy_layout_candidate, not client layout. The TC Level row carries no BNpcName. -> displayed-name rule (AGENTS.md) is only candidate-level here.
- Sheet-level status: coverage-arr-e25d "data-ready:cutscene+event-enemies".

65627 / 65683 風之試煉 (Lv10): accept; talk 伍爾夫尤 (盛花養蜂場, @152); interact-eobj 調查花蜜棧橋附近的泉水 (Level 3768148 @152 (-510.665,6.0,35.879) r6, BNpcBase 295, legacy name 蜜蜂群 BNpcName 553 Lv8); talk; interact-eobj 調查並淨化風之濁; talk; quest battle 54 (territory 289, levelSync 14, time limit sheet 30); report.
- QB 54 enemies (REFERENCE only, not placement evidence): 風元精 x3 (BNpcName 115, Lv8, group W), 生冷淤泥怪 (1910, Lv10, base 1660 "INIT_POP_WIND_PRIN"), 風之濁 (1420, Lv10, group Y); ally 伍爾夫尤法師 (1419). Win/lose and timing are "改編" (no source); entry scene prompt placement is order-dp (INFERRED, weak: battle-prompt-by-proximity). OPEN: quest-battle linkedQuest in class file = 852182 for 65627 vs quest-battles/54.json quest = 65683.
- Two ids (65627, 65683) share one quest battle and the same NPC ids except eobj actor ids (2000885/2000887 vs 2001229/2001230).

65628 水之試煉 (Lv15): accept; step 1 use 無濁的清水 (event item 2000121) on 水之濁 (Level 3799227 @152 (-276.907,11.366,366.504) r6, BNpcBase 297) + kill 污濁的水元精 x1 (legacy name BNpcName 136 Lv15); talk 若阿桑; talk 阿紐德; step 4 對身受重傷的鬼哭隊隊員施放療傷 (cast Cure on an NPC; todo text; 老練的幻術士 present); talk 老練的幻術士; talk 神勇隊隊員 (quest battle 16 entry, scenes 17/34); talk 希爾菲; report.
- QB 16 (territory 234): 幼年雄羚羊 x9 (BNpcName 142 Lv15, 3 waves), 水元精 x3 (BNpcName 56 Lv14), allies 鬼哭隊隊員 etc. (REFERENCE). Two cutscenes (ids 8, 9). Same adaptation caveats as QB 54; entry actor of QB 16 is a nameless NPC row (1006158, name null).
- Hard-new mechanic: "use Cure on a quest NPC" (a use-action-at-location / action-on-NPC step) is listed in the gate list of play.md section 4 (E24 gate-closure) as unimplemented; CNJ Cure at Lv2 exists in the kit so it is castable, but nothing credits it.

## 3. Playable.json status and blockers

| id | in playable.json (current) | coverage-arr-e25d status | blockers (MEASURED) |
|---|---|---|---|
| 65718 | yes, tier A, capability guild-join | playable, frontServed true | none |
| 65558 | yes, tier B, scene-zone-move, order 10, clientEvidenceComplete false | playable, frontServed true, liveVerified null | none listed; sceneDispatch speaker-join (INFERRED) |
| 65669 | yes, tier B, scene-zone-move, clientEvidenceComplete true | playable, frontServed true | none |
| 65747 | yes, tier A, no capability, order 25, clientEvidenceComplete false | playable, frontServed true | none |
| 65584 | NO | data-ready:cutscene+event-enemies | needs front capabilities event-enemies + cutscene (+ interact-eobj for 土之濁, in play.md E25 gate list). ClientQuests.FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene -> event-enemies/eobj-interact/quest-battle not served |
| 65627 | NO | blocked | scene-map: order-dp only (E25-D); capabilities eobj-interact, event-enemies, quest-battle, scene-zone-move |
| 65683 | NO | blocked | same as 65627 |
| 65628 | NO | blocked | scene-map: order-dp only + unmapped step; capabilities event-enemies, quest-battle; event item hand-over of 無濁的清水; Cure-on-NPC step |

(Older coverage-arr.json still lists 65558/65747 blocked by "kill: BNpcBase without BNpcName"; current playable.json supersedes it via legacy spawn groups.)
Net: the CNJ chain is front-servable up to 65747 (Lv1 class quests). The first non-servable class quest is 65584 (Lv5), matching play.md E25-D "職業鏈第一個卡點: CNJ 65584 資料完整，等 cutscene＋event-enemies" and E24 note that CNJ 65627 is the first quest battle (Lv10).

## 4. Live evidence for these quests (docs/original-client-play.md)

- Quest chain 65558/65747/65584/65627/65683/65628: NO live play evidence found (grep of play.md, work/e26/live, specs, codex live-support; only static/data rows: play.md ~3018, 3367, 3502, wp-level-bridge.md section 1 table [engineering simulation of Lv gain]). liveVerified null in coverage-arr-e25d.
- Related live/engineering evidence for the class (not the quests): e18-cnj / e19c-xcnj / e20-xcnj CNJ auto-battle in 148 (Stone kills, pacing: 5 runs 23.2/20.1/20.2/15.1/15.4 s, "not met" at the time, play.md ~2098); e21-ecc THM->CNJ guild-join/class change via questop test aid (play.md ~2191, only that direction measured); partylist CNJ ally MP drop after Stone (play.md ~303); eraise CNJ ally cnj.raise offer (play.md ~2754, status 148 60 s, acceptance not measured). E26-live1/live2 (GLA, PGL openings) did not touch CNJ.
- adventurer-intro.md row "65660 (CNJ 6)" is the opening/intro quest, not a class quest.

## 5. Automatic rotation (server) vs original actions at Lv1-15

Original grants at level (MEASURED progression/CNJ.json from TC Action sheet; byLevel): Lv1 巨岩 119 (cast 1.5, MP 200, potency 140); Lv2 療傷 120 (1.5 cast, MP 400, heal 450); Lv4 勁風 121 (instant, MP 200, 50 + DoT 30 for 30 s); Lv8 沉靜 16560 (role, 2.5 cast, sleep); Lv10 醫治 124 (cast 2.0, MP 900, area heal 300) and 復原 7568 (role Esuna); Lv12 復活 125 (cast 8, MP 2400); Lv14 醒夢 7562 (role oGCD, 60 s); next: Lv18 中巨岩 127 (190) + 即刻詠唱 7561. Traits <=15: none (Lv18 巨岩精通, Lv20 技能效果提高). Quest-gated actions in 1-15: none.

Server kit (INFERRED from RunService.GrantOriginalKit + conjurer-starter.json + curated cnj.kit.json): every Active/Evolution ability with an Action source whose MinPermanentLevel <= level and whose requiredQuestId is met; passives excluded. For Lv1-15 that is cnj.stone(1), cnj.cure(2), cnj.aero(4), healer.repose(8), cnj.medica(10), cnj.esuna(10), cnj.raise(12), healer.lucid_dreaming(14). Ids, action ids, unlock levels, MP costs, cast times, potencies (140 / 50+30 DoT 30 s / heal 450 / medica 300) all agree with the Action sheet and tooltips (MEASURED data/jobs/generated/cnj/actions.json parsed text for Cure 450). Draft-only passives cnj.earth_attunement / efficient_cast / quick_prayer (project-original, no TC row) are not granted in the original-kit path (passives excluded); they remain in allowedSkillIds as disabled historical data.

Damage rotation (data/jobs/spec-rotations/cnj.json, "e22-spec-rotation-v1", derived/simulated; used by SpecRotation.PlanSpecGcd when rules.SpecRotations):
| Lv | ST list | solo list (alone vs non-boss) | oGCD | oracle first mob / s per mob |
|---|---|---|---|---|
| 1 | Stone | - | none | 3 casts / 6.5 |
| 2-3 | Stone | - | none | 4 / 9.0 |
| 4-7 | Aero (if no Aero DoT) > Stone | Stone only | none | 5 / 11.5 |
| 8-9 | Aero > Stone | Stone only | none | 7 / 16.5 |
| 10-13 | Aero > Stone | none (falls to ST) | none | 8 / 19.0 |
| 14-17 | Aero > Stone | none | none | 8 / 21.0 |
Role duties come first (RoleRotation healer-v1): raise, area heal (Medica when >=2 allies within 15 m, avg <=0.75), single heal forecast, Esuna, Lucid Dreaming when MP <= 70% (role.lucid). Repose is "manualIntervention", never auto-cast. Healing needs allies; a solo player with no party member gets damage only (INFERRED; whether the player heals themself with Cure when solo and low HP was not traced here: OPEN).

Mismatches / observations (none are action-id or level mismatches):
1. M1 (INFERRED, derived data): solo list at Lv4-9 drops Aero (Stone only) but Lv10-17 has no solo list, so alone vs a field monster the rotation changes from Stone-only to Aero-first at Lv10 (and 14+ oracle gets slower, 21.0 s per mob). Looks like an artifact of derive brackets, not an original rule. OPEN whether intended.
2. M2 (MEASURED play.md ~2098, 2748, 2928, 3203; matrix-spec.tsv): CNJ is the slowest class in pacing (Lv10 10 hits / 13.8 s live; target about 10-20 s); noted repeatedly and not adjusted. The CNJ x1.25 parity multiplier is off in the original route (play.md ~2522).
3. M3 (OPEN): Aero DoT is 50 direct + 30/30 s from the TC tooltip (MEASURED, jobdata/CNJ.json); no live trace of CNJ DoT ticks was found.
4. M4 (OPEN): rotation never uses Repose (Lv8) or Esuna outside party cleanse conditions, Raise only with a fallen ally (and the E26 "recruit party only when content needs one" rule means a solo field run never exercises Cure/Medica/Raise). Quest 65628 step "對身受重傷的鬼哭隊隊員施放療傷" requires a Cure cast on an NPC, which the auto-rotation would never do (it targets party members/hostiles): needs a quest-driven forced cast or a hook.
5. M5 (INFERRED, stale data): conjurer-starter.json gameplay for cnj.stone still has potencyPerRank 30 / maxRank 4 draft fields; original-kit grants rank 1 so no effect.
6. M6 (OPEN, play.md 2502/2624): CNJ 7571 營救 (Lv48) was missing from the kit at E21 and added in E22; irrelevant to 1-15.

## 6. Gaps to close for a full CNJ Lv1-15 chain (ordered)
1. Live-test 65718 -> 65669/65558 -> 65747 end to end in the client (no CNJ quest live evidence at all; only engineering coverage). Confirm kill order (talk before kill), counters UI8AL/UI8BH/UI8BL, reward 葡萄乾 / 風化牧杖, class change.
2. Serve event-enemies + eobj-interact + cutscene for 65584 (data-ready); bind 污濁的土元精 name from client layout rather than Sapphire candidate if a client source exists (spawns/154.json: Level 2320919 carries no BNpcName).
3. 65627/65683: resolve scene-map order-dp for the 3 talk/eobj scenes, 蜜蜂群 event enemy, and quest battle 54 (entry prompt placement, adapted win/lose).
4. 65628: event item 無濁的清水, Cure-on-NPC step, 6 talk scenes (unmapped step), quest battle 16.
5. Name check: run tools/job_audit/check_enemy_names.py after any generation touching these (legacy-candidate names listed above).
