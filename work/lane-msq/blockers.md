# Blockers: capabilities the server lacks for the A Realm Reborn 2.0 main scenario

Built 2026-12-07 by the lane-msq builder from `out/msq-2.0-plan.json`. Engineering analysis only; nothing was played. Server status is read from code and docs on 2026-12-07 (cited per capability); `src/` is being edited by other agents, re-check the citations before relying on them.

Scope: 219 quests (218 patch-2.0 ScenarioTree quests plus 66060, see summary.md). Quests with no hard blocker: **38**; with no capability need at all: **6**.

Categories: engine-missing (no implementation), engine-unmeasured (state machine exists, client side unmeasured or gated), content-missing (territory pack), data (data gap), soft (quest completes with reduced fidelity).

## Ranking (quests needing the capability)

| # | Capability | Cat | Quests needing | Sole blocker | Sole hard blocker | Earliest Ul'dah | Earliest Gridania | Earliest Limsa |
|---|---|---|---:|---:|---:|---|---|---|
| 1 | `scene-map-unconfirmed` | data | 122 | 1 | 5 | #2 66104 冒險者入門 | #1 65575 歡迎來到森林之都 | #1 65643 歡迎來到海洋之都 |
| 2 | `level-gate` | soft | 116 | 12 | 0 | #54 66251 初次接觸 | #53 66251 初次接觸 | #52 66251 初次接觸 |
| 3 | `hand-over` | engine-unmeasured | 86 | 7 | 29 | #6 66207 美味的慰勞品 | #7 65981 追蹤可疑者 | #3 65645 冒險者入門 |
| 4 | `reward-choice` | soft | 81 | 16 | 0 | #5 66131 前往烏爾達哈調車庫 | #5 65564 前往烤餅練兵所 | #4 65998 前往盛夏農莊 |
| 5 | `npc-placement-missing` | data | 49 | 0 | 4 | #1 66130 歡迎來到沙漠之都 | #1 65575 歡迎來到森林之都 | #1 65643 歡迎來到海洋之都 |
| 6 | `cutscene-play` | engine-unmeasured | 43 | 0 | 1 | #1 66130 歡迎來到沙漠之都 | #1 65575 歡迎來到森林之都 | #1 65643 歡迎來到海洋之都 |
| 7 | `kill-count-missing` | data | 38 | 0 | 1 | #10 65843 礦石狂 | #19 65923 取回遺留的貨物 | #8 66002 倒賣的疑惑 |
| 8 | `reward-unlock-apply` | soft | 34 | 0 | 0 | #2 66104 冒險者入門 | #2 65621 冒險者入門 | #2 65644 冒險者入門 |
| 9 | `eobj-interaction` | engine-missing | 30 | 0 | 0 | #37 66156 救濟之光 | #7 65981 追蹤可疑者 | #6 66079 海詞石窟的潛伏者 |
| 10 | `kill-credit-unspawned-bnpcname` | data | 30 | 0 | 0 | #10 65843 礦石狂 | #17 65917 調查飛行的魔物 | #8 66002 倒賣的疑惑 |
| 11 | `quest-battle` | engine-unmeasured | 30 | 0 | 0 | #7 66086 大霸王樹下 | #7 65981 追蹤可疑者 | #6 66079 海詞石窟的潛伏者 |
| 12 | `zone-move-scene` | engine-unmeasured | 26 | 0 | 1 | #7 66086 大霸王樹下 | #1 65575 歡迎來到森林之都 | #21 66080 雨燕塔殖民地的黑暗 |
| 13 | `area-trigger` | engine-missing | 15 | 0 | 0 | #23 66087 至寶的暗影 | #22 65983 大樹之蔭下蠢動的黑暗 | #19 65950 烈火中的勝利號 |
| 14 | `zone-not-served` | content-missing | 11 | 0 | 0 | #28 65781 挑戰沙斯塔夏之人 | #27 65781 挑戰沙斯塔夏之人 | #26 65781 挑戰沙斯塔夏之人 |
| 15 | `duty-entry` | engine-missing | 10 | 0 | 0 | #28 65781 挑戰沙斯塔夏之人 | #27 65781 挑戰沙斯塔夏之人 | #26 65781 挑戰沙斯塔夏之人 |
| 16 | `aetheryte-attune` | engine-missing | 8 | 0 | 0 | #2 66104 冒險者入門 | #2 65621 冒險者入門 | #2 65644 冒險者入門 |
| 17 | `emote-step` | engine-missing | 8 | 0 | 0 | #54 66251 初次接觸 | #53 66251 初次接觸 | #8 66002 倒賣的疑惑 |
| 18 | `guild-join-class-variant` | engine-missing | 8 | 0 | 0 | #2 66104 冒險者入門 | #2 65621 冒險者入門 | #2 65644 冒險者入門 |
| 19 | `kill-name-unresolved` | data | 7 | 0 | 2 | #14 66039 奪回娜夏孔雀石！ | #13 65912 制裁侵略者！ | #10 66004 海盜往事 |
| 20 | `other-unclassified-step` | engine-missing | 3 | 0 | 0 | #68 66280 蠻神拉姆 | #67 66280 蠻神拉姆 | #66 66280 蠻神拉姆 |

Route index = position inside that city's 2.0 route (`cityRoutes` in the plan).

Notes:

- `hand-over` counts the quests with an item hand-over anywhere: 30 quests have a deliver-item step, the rest turn collected items in on the report step (the scene map flags the NpcTrade scene). `work/lane-scenes/build_playable_scenes.py` tags hand-over only for deliver-item steps, so its `capabilities` list is narrower than this one.
- `reward-choice`, `reward-unlock-apply` and `level-gate` are soft: the quest can complete without them (existing playable.json quests such as 66131 already finish without a choice). They are listed because the user-visible reward is incomplete.
- `scene-map-unconfirmed` is any step whose NPC interaction is mapped only by order alignment (order-dp, precision about 0.55) or not mapped; a client measurement or a better mapping removes it.
- `kill-credit-unspawned-bnpcname` is judged against `data/original-client/spawns/<territory>.json`, whose placements are legacy/observation candidates (the installed client layout holds no BattleNPC instances); it says 'no source places this monster', not 'the monster cannot exist'.
- Territory 212 (砂之家) is served as an indoor map but has no NPC dataset, so every step with an NPC there is `npc-placement-missing`; the opening territories 181/182/183 hold NPCs in layers the NPC dataset skips by policy (opening-only).
- Statuses were read from code/docs on 2026-12-07; no run in a client or server backs any of them.

## Greedy unblock order (hard capabilities only)

Implementing the capabilities in this order unblocks the most additional quests at each step (a quest counts only when all its hard needs are covered).

| Step | Capability | Newly unblocked | Cumulative unblocked (incl. 38 with no hard need) |
|---|---|---:|---:|
| 1 | `hand-over` | 29 | 67 |
| 2 | `scene-map-unconfirmed` | 10 | 77 |
| 3 | `npc-placement-missing` | 12 | 89 |
| 4 | `cutscene-play` | 11 | 100 |
| 5 | `eobj-interaction` | 12 | 112 |
| 6 | `quest-battle` | 9 | 121 |
| 7 | `zone-move-scene` | 13 | 134 |
| 8 | `area-trigger` | 12 | 146 |
| 9 | `emote-step` | 7 | 153 |
| 10 | `kill-count-missing` | 7 | 160 |
| 11 | `kill-credit-unspawned-bnpcname` | 30 | 190 |
| 12 | `kill-name-unresolved` | 7 | 197 |
| 13 | `other-unclassified-step` | 3 | 200 |
| 14 | `zone-not-served` | 1 | 201 |
| 15 | `duty-entry` | 10 | 211 |

## Capability evidence

### `scene-map-unconfirmed` (data)

Scene-to-sequence mapping only by order (order-dp) or absent

- work/lane-scenes/PATCH.md section 2 (order-dp precision about 0.55; never counted as playable)
- data/original-client/quests/scenes/<id>.json confidence
- quests: 122

### `level-gate` (soft)

Quest level above the current selection threshold (maxLevel 20)

- work/lane-scenes/build_playable_scenes.py MAX_LEVEL = 20 (implementation_choice threshold); event_flow.py:_available also requires mirror.level >= quest level
- quests: 116

### `hand-over` (engine-unmeasured)

Item hand-over scene (NpcTrade answer carrier)

- work/original-client-run/event_flow.py:293 (quest with capability hand-over is not offered unless OF_QUEST_ALLOW_HANDOVER=1)
- work/lane-scenes/PATCH.md section 5 item M2
- src/Reimagined.Runs/ClientQuests.cs:193-203 (rules side exists)
- quests: 86

### `reward-choice` (soft)

Optional reward item selection

- work/original-client-run/event_flow.py:703-726 (_apply_quest_msg only applies reward.loot; no choice message)
- src/Reimagined.Runs/ClientQuests.cs:18 (OptionalItems carried, no selection API)
- quests: 81

### `npc-placement-missing` (data)

Issuer/target NPC not in the server NPC dataset for its territory (or no Level placement)

- data/original-client/npcs/<territory>.json (22 territories)
- quests: 49

### `cutscene-play` (engine-unmeasured)

Play a cutscene scene (EventPlay with cutscene flags)

- work/original-client-run/scene_flow.py:46 (CUTSCENE_FLAGS_CANDIDATE is a REFERENCE value, default 0)
- work/lane-scenes/PATCH.md section 5 item M1 (flags unmeasured)
- quests: 43

### `kill-count-missing` (data)

Kill/collect count unknown (ToDoQty 0 and no Lua counter maximum)

- data/original-client/quests/msq-arr.json todos[].qty 0
- quests: 38

### `reward-unlock-apply` (soft)

Apply reward unlocks (duty, emote, aetheryte, system feature, action)

- grep 'unlock' in event_flow.py and ClientQuests.cs found none on 2026-12-07; duty unlock list is data only (catalogue unlocksDuties)
- quests: 34

### `eobj-interaction` (engine-missing)

Interact with an EObj (search/ground target) to progress a step

- work/original-client-run/event_flow.py:360-364 (EObjs not spawned by default) and :945 (non-Talk starts unrouted)
- data/original-client/quests/playable.json selection.excludes (interact steps)
- quests: 30

### `kill-credit-unspawned-bnpcname` (data)

Kill target BNpcName is not placed in the territory by the spawn dataset (nothing to kill)

- src/Reimagined.Runs/ClientQuests.cs:208 (credit by BNpcName id only)
- data/original-client/spawns/<territory>.json (legacy_layout_candidate / observation tiers; no client_layout)
- quests: 30

### `quest-battle` (engine-unmeasured)

Quest battle (solo duty zone-in, director, result, waves)

- work/original-client-run/scene_flow.py:262-310 (QuestBattleRun emits requests only; zone-in packets untraced, M4)
- work/lane-scenes/PATCH.md section 5 item M4 and 'Quest battle win/lose, waves, enemy AI: no source, adapted only'
- quests: 30

### `zone-move-scene` (engine-unmeasured)

Scripted zone move (FadeOut-only scene)

- work/lane-scenes/PATCH.md section 5 item M3
- work/original-client-run/scene_flow.py:311 zone_move_hint (hint only)
- quests: 26

### `area-trigger` (engine-missing)

Reach-location / enter-area / investigate (range or territory event) step

- work/original-client-run/event_flow.py:945 (range/territory/say starts answered by the unhandled-start safety net)
- quests: 15

### `zone-not-served` (content-missing)

Territory is not served (no baked pack / not in served-index; sibling not listed)

- data/territories/served-index.json
- src/Reimagined.Server/Territories.cs:94 (Map(id) exact ids only)
- src/Reimagined.OriginalFront/Program.cs:1457 ('territory is not served by this host')
- quests: 11

### `duty-entry` (engine-missing)

Enter an instanced duty / dungeon / trial from a quest step

- work/original-client-run/event_flow.py:945 (client range/territory/duty starts have no route)
- work/original-client-run/duty_flow.py (engineering state machine; 'nothing accepted by a running client')
- data/original-client/duties/index.json (duty datasets for CFC 4, 2, 3, 56, 66 only)
- data/original-client/quests/playable.json selection.excludes (instance steps)
- quests: 10

### `aetheryte-attune` (engine-missing)

Quest step satisfied by attuning an aetheryte

- work/original-client-run/event_flow.py:874-875 (attune op exists for the aetheryte menu, not wired to quest step progress)
- data/original-client/quests/playable.json selection.excludes (attune steps)
- quests: 8

### `emote-step` (engine-missing)

Emote-at-target step

- work/original-client-run/event_flow.py:945 (client-initiated emote start has no route); no emote handling found in event_flow.py/scene_flow.py/ClientQuests.cs by grep 2026-12-07
- quests: 8

### `guild-join-class-variant` (engine-missing)

Class-specific start variant / guild join (ClassJobUnlock, startClassVariant)

- data/original-client/quests/playable.json selection.excludes (guild-join) and variantsNotListed
- work/lane-scenes/build_playable_scenes.py (start-class variant dropped unless THM)
- quests: 8

### `kill-name-unresolved` (data)

Kill target has no BNpcName in the sheet or the evidence pack

- data/original-client/quests/msq-arr.json kill[].bnpcNameId null
- quests: 7

### `other-unclassified-step` (engine-missing)

Step not classified by the quest-step generator (unknown)

- data/original-client/quests/msq-arr.json step type 'unknown'
- quests: 3

## Per quest (needs)

Full detail in `blockers.json` (`perQuest`). Hard needs per quest, route order of the longest city route:

| Quest | Name | Lv | Hard needs |
|---|---|---:|---|
| 66130 | 歡迎來到沙漠之都 | 1 | cutscene-play, npc-placement-missing |
| 66104 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 66105 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 66106 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 66131 | 前往烏爾達哈調車庫 | 4 | - |
| 66207 | 美味的慰勞品 | 4 | hand-over, scene-map-unconfirmed |
| 66086 | 大霸王樹下 | 4 | cutscene-play, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 65839 | 預約的禮品 | 4 | hand-over |
| 69388 | 備戰 | 4 | - |
| 65843 | 礦石狂 | 4 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65856 | 成功的兩面 | 9 | cutscene-play, hand-over, quest-battle, scene-map-unconfirmed |
| 66159 | 前往地平關 | 10 | - |
| 65864 | 寶石商人的憂鬱 | 10 | hand-over |
| 66039 | 奪回娜夏孔雀石！ | 10 | hand-over, kill-count-missing, kill-name-unresolved, scene-map-unconfirmed |
| 65865 | 嗡嗡嗡的傢伙們 | 10 | kill-name-unresolved |
| 65866 | 貧民區的聯隊長 | 10 | hand-over |
| 69389 | 其名為屈伊伯龍男爵 | 10 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65868 | 世代相傳的護身刀 | 10 | hand-over |
| 65869 | 前往足跡谷 | 10 | - |
| 65870 | 下酒還得有魚肉 | 10 | - |
| 65872 | 銅刃之中的正義 | 14 | quest-battle, scene-map-unconfirmed |
| 66164 | 落日下的銀胄團 | 14 | hand-over |
| 66087 | 至寶的暗影 | 14 | area-trigger, cutscene-play, hand-over, npc-placement-missing, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66177 | 籌備晚餐會 | 14 | hand-over, npc-placement-missing |
| 66088 | 王宮的晚餐會 | 14 | scene-map-unconfirmed |
| 66064 | 海都與森都 | 14 | area-trigger, cutscene-play, hand-over, scene-map-unconfirmed |
| 66209 | 海都的工作 | 14 | - |
| 65781 | 挑戰沙斯塔夏之人 | 15 | duty-entry, scene-map-unconfirmed, zone-not-served |
| 66212 | 森都的工作 | 15 | - |
| 66213 | 在塔姆塔拉的深處 | 16 | duty-entry, scene-map-unconfirmed, zone-not-served |
| 66214 | 沙都的工作 | 16 | - |
| 66196 | 消失在銅鈴中的夢 | 17 | cutscene-play, quest-battle, scene-map-unconfirmed |
| 66045 | 拂曉血盟 | 17 | cutscene-play, npc-placement-missing |
| 66046 | 前往枯骨營地 | 17 | cutscene-play, npc-placement-missing |
| 66154 | 背後的同謀 | 17 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66155 | 窮人的想法 | 18 | hand-over |
| 66156 | 救濟之光 | 18 | eobj-interaction, scene-map-unconfirmed |
| 66157 | 同謀之影 | 19 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66158 | 空虛的財富 | 19 | eobj-interaction, hand-over, scene-map-unconfirmed |
| 66110 | 消失之人的下落 | 19 | npc-placement-missing, scene-map-unconfirmed |
| 65808 | 生命、魔晶石，萬物的答案 | 19 | hand-over, npc-placement-missing |
| 65879 | 凶猛火神伊弗利特 | 20 | area-trigger, cutscene-play, npc-placement-missing, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66047 | 英雄之卵 | 20 | cutscene-play, eobj-interaction, npc-placement-missing, scene-map-unconfirmed |
| 66216 | 前行之路（雙蛇黨） | 20 | npc-placement-missing, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66217 | 前行之路（黑渦團） | 20 | npc-placement-missing, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66218 | 前行之路（不滅隊） | 20 | npc-placement-missing, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66219 | 森林的意志給我指引 | 20 | cutscene-play, npc-placement-missing |
| 66220 | 直至大海吞噬一切 | 20 | cutscene-play, npc-placement-missing |
| 66221 | 為了財富為了國家 | 20 | cutscene-play, npc-placement-missing |
| 66049 | 青葉的思考 | 20 | cutscene-play, npc-placement-missing |
| 69392 | 花蜜之路 | 20 | - |
| 66245 | 另類的招呼 | 20 | - |
| 66246 | 誘人的特產 | 20 | hand-over, kill-count-missing, scene-map-unconfirmed |
| 66251 | 初次接觸 | 21 | emote-step, scene-map-unconfirmed |
| 69393 | 輕快的問候 | 21 | emote-step, scene-map-unconfirmed |
| 69394 | 林中摯友 | 21 | hand-over, scene-map-unconfirmed |
| 66255 | 陌生人 | 21 | hand-over, kill-count-missing, scene-map-unconfirmed |
| 66260 | 克拉克希奧的決心 | 22 | quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66261 | 飄蕩的族長 | 22 | - |
| 69395 | 巴斯卡隆的規矩 | 22 | - |
| 69396 | 永不忘懷 | 23 | hand-over |
| 69397 | 佳釀 | 23 | hand-over |
| 66273 | 成熟的友情 | 23 | hand-over |
| 66274 | 穿針引線 | 23 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 69398 | 浮出水面的犯人 | 23 | kill-count-missing, kill-credit-unspawned-bnpcname, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66050 | 千獄深處的響聲 | 24 | cutscene-play, duty-entry, scene-map-unconfirmed, zone-not-served |
| 66279 | 巴斯卡隆的禮物 | 24 | hand-over |
| 66280 | 蠻神拉姆 | 24 | cutscene-play, hand-over, other-unclassified-step, scene-map-unconfirmed |
| 66282 | 從森林歸來 | 24 | cutscene-play, npc-placement-missing, other-unclassified-step |
| 66283 | 不祥的感覺 | 24 | npc-placement-missing, scene-map-unconfirmed |
| 66284 | 橋上的證言 | 24 | scene-map-unconfirmed |
| 66292 | 佯動的狼煙 | 25 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66293 | 向小阿拉米格出發 | 25 | - |
| 66297 | 外來者的奮鬥 | 25 | hand-over |
| 66298 | 故鄉之土重於金 | 25 | npc-placement-missing |
| 66299 | 阿拉米格解放軍 | 26 | npc-placement-missing |
| 66301 | 冷酷的森林聖靈 | 26 | scene-map-unconfirmed |
| 66310 | 獸角製藥帶來的緣份 | 27 | hand-over, kill-count-missing |
| 66311 | 異邦的羈絆 | 27 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66312 | 再次光臨小阿拉米格 | 27 | hand-over |
| 66313 | 秘密企圖 | 27 | - |
| 66314 | 威爾雷德的邀請 | 27 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66318 | 小阿拉米格的大麻煩 | 27 | area-trigger, hand-over, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66319 | 瞬間的返回 | 27 | npc-placement-missing |
| 69399 | 浮村怪事 | 27 | npc-placement-missing, scene-map-unconfirmed |
| 69400 | 席茲之亂 | 28 | - |
| 66323 | 怨念之岩 | 28 | eobj-interaction, hand-over, scene-map-unconfirmed |
| 66322 | 眼中的災禍之光 | 28 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66335 | 推理的熱情 | 28 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66336 | 白百合的秘密 | 28 | area-trigger, hand-over, scene-map-unconfirmed |
| 66337 | 達爾坦庫爾家的悲劇 | 28 | cutscene-play, duty-entry, eobj-interaction, npc-placement-missing, scene-map-unconfirmed, zone-not-served |
| 66052 | 海都的仇敵 | 30 | cutscene-play, npc-placement-missing |
| 66345 | 泰蛋討伐勇武傳 | 30 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66346 | 泰蛋討伐勇武後傳 | 30 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66347 | 憤怒的風車看守人 | 30 | quest-battle, zone-move-scene |
| 66348 | 維斯凱特的考驗 | 30 | eobj-interaction, hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66350 | 艾奧傑亞的珍味 | 30 | - |
| 69401 | 堅鋼龜的巨蛋 | 30 | eobj-interaction, hand-over, kill-count-missing, scene-map-unconfirmed |
| 66357 | 烏氏的試煉 | 31 | eobj-interaction, hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66358 | 蟲肉很美味 | 31 | eobj-interaction, hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66367 | 回憶的土產酒 | 31 | hand-over |
| 66368 | 布雷福洛克斯的乳酪 | 32 | duty-entry, hand-over, scene-map-unconfirmed, zone-not-served |
| 69402 | 美酒配佳餚 | 32 | hand-over |
| 66376 | 夏馬尼・洛馬尼所追求的酒香 | 32 | - |
| 66379 | 酒神傳說 | 32 | - |
| 66381 | 密林中的男人 | 33 | hand-over |
| 66382 | 蟲音繞梁 | 33 | kill-count-missing |
| 66384 | 友情之果 | 33 | eobj-interaction, hand-over, scene-map-unconfirmed |
| 66386 | 人的命運，酒的命運 | 33 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66391 | 永遠的海雄旅團 | 33 | cutscene-play, eobj-interaction, npc-placement-missing, scene-map-unconfirmed |
| 66392 | 口哨隨風 | 33 | eobj-interaction, scene-map-unconfirmed |
| 66393 | 憤怒土神泰坦 | 34 | cutscene-play, duty-entry, eobj-interaction, scene-map-unconfirmed, zone-move-scene, zone-not-served |
| 66053 | 陰雲籠罩 | 34 | area-trigger, cutscene-play, npc-placement-missing, other-unclassified-step, scene-map-unconfirmed |
| 69403 | 靜止的時間 | 35 | hand-over |
| 66412 | 寂靜的葬送 | 35 | hand-over, scene-map-unconfirmed |
| 66414 | 落葉歸根 | 35 | hand-over |
| 66054 | 遠方來客 | 35 | cutscene-play, hand-over, kill-count-missing, kill-credit-unspawned-bnpcname |
| 66419 | 尋找企業號 | 36 | - |
| 66420 | 越過那座高山 | 36 | - |
| 66422 | 冰雪大地 | 36 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66423 | 狄蘭達爾家的作風 | 36 | - |
| 66425 | 回收遺失的貨物 | 36 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66426 | 艾因哈特家遇難 | 36 | scene-map-unconfirmed |
| 66433 | 四大名門 | 37 | - |
| 66446 | 洗清嫌疑 | 38 | kill-count-missing, kill-name-unresolved, scene-map-unconfirmed |
| 66447 | 線索 | 38 | area-trigger, eobj-interaction, hand-over, scene-map-unconfirmed |
| 66448 | 異端審問 | 38 | quest-battle, scene-map-unconfirmed, zone-move-scene |
| 69404 | 天上飛過之物 | 38 | hand-over |
| 66460 | 冷淡的前哨 | 39 | hand-over |
| 66463 | 炊事前線 | 39 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 69405 | 技術進步 | 39 | hand-over |
| 66474 | 異端審問官的側面 | 40 | - |
| 66475 | 埋藏在雪中的真相 | 40 | eobj-interaction, hand-over, kill-count-missing, scene-map-unconfirmed |
| 66476 | 雪夜的回憶 | 40 | area-trigger, emote-step, eobj-interaction, hand-over, scene-map-unconfirmed |
| 66477 | 對抗巨龍的歷史 | 40 | quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66488 | 石衛塔霸主 | 41 | cutscene-play, duty-entry, scene-map-unconfirmed, zone-not-served |
| 66489 | 暴風突破口 | 41 | cutscene-play |
| 66491 | 首席弟子 | 41 | hand-over |
| 66492 | 翻越火牆 | 41 | area-trigger, eobj-interaction, hand-over, scene-map-unconfirmed |
| 66495 | 真首席弟子 | 41 | hand-over |
| 66496 | 停滯的航船 | 42 | - |
| 66497 | 幻影群島怪談 | 42 | hand-over |
| 66498 | 才、才不怕鬼！ | 42 | hand-over |
| 66499 | 波濤之間 | 42 | - |
| 66503 | 瘋狂的歌聲 | 42 | area-trigger, hand-over, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 69406 | 最後的偏屬性水晶 | 43 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname |
| 66511 | 企業號準備就緒！ | 43 | hand-over |
| 66055 | 暴虐風神迦樓羅 | 44 | cutscene-play, duty-entry, npc-placement-missing, zone-not-served |
| 66056 | 星星之火 | 44 | cutscene-play, npc-placement-missing, zone-move-scene |
| 66514 | 反攻的佈局 | 44 | npc-placement-missing |
| 66516 | 帝國的動向 | 44 | hand-over |
| 66517 | 雪中的腳印 | 44 | eobj-interaction, scene-map-unconfirmed |
| 66518 | 尋找畢格斯 | 44 | kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66519 | 重振旗鼓 | 44 | quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66520 | 兵聚中央堡 | 44 | zone-move-scene |
| 66522 | 變裝潛入作戰 | 44 | eobj-interaction, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed, zone-move-scene |
| 66537 | 帝國頻道阻塞干擾 | 45 | hand-over, kill-count-missing, scene-map-unconfirmed |
| 66538 | 另一類軍禮 | 45 | kill-count-missing, kill-name-unresolved, scene-map-unconfirmed |
| 69407 | 另一類軍裝 | 45 | area-trigger, hand-over, kill-name-unresolved |
| 66540 | 奪取魔導裝甲 | 46 | emote-step, eobj-interaction, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66541 | 魔導兵器所見之夢 | 46 | emote-step, hand-over, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66057 | 逃離中央堡 | 46 | cutscene-play, emote-step, eobj-interaction, hand-over, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66058 | 王狼的最後通牒 | 46 | cutscene-play, npc-placement-missing, scene-map-unconfirmed |
| 70057 | 賢者行軍行動 | 49 | cutscene-play, eobj-interaction, npc-placement-missing, quest-battle, scene-map-unconfirmed |
| 66573 | 通往決戰地點 | 49 | - |
| 69408 | 士氣如火 | 49 | emote-step, scene-map-unconfirmed |
| 69409 | 南方堡死戰 | 50 | cutscene-play, duty-entry, scene-map-unconfirmed, zone-move-scene, zone-not-served |
| 66060 | 超越幻想，究極武器 | 50 | cutscene-play, duty-entry, npc-placement-missing, scene-map-unconfirmed, zone-move-scene, zone-not-served |
| 70058 | 超越幻想，究極武器 | 50 | cutscene-play, npc-placement-missing, quest-battle, scene-map-unconfirmed, zone-move-scene, zone-not-served |
| 65575 | 歡迎來到森林之都 | 1 | cutscene-play, npc-placement-missing, scene-map-unconfirmed, zone-move-scene |
| 65621 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 65659 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 65660 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 65564 | 前往烤餅練兵所 | 4 | - |
| 65737 | 傭兵之道 | 4 | - |
| 65981 | 追蹤可疑者 | 5 | cutscene-play, eobj-interaction, hand-over, quest-battle, scene-map-unconfirmed |
| 69390 | 沙蚤的卵袋 | 4 | hand-over |
| 65711 | 尋找測量器材 | 4 | eobj-interaction, scene-map-unconfirmed |
| 69391 | 森林面對的威脅 | 4 | hand-over, scene-map-unconfirmed |
| 65665 | 牢獄之影 | 9 | cutscene-play, quest-battle, scene-map-unconfirmed |
| 65712 | 彎枝牧場的邀請 | 10 | - |
| 65912 | 制裁侵略者！ | 10 | kill-name-unresolved |
| 65913 | 蒼月茸的威脅 | 10 | eobj-interaction, scene-map-unconfirmed |
| 65915 | 潛入牧場的黑影 | 10 | eobj-interaction, scene-map-unconfirmed |
| 65916 | 傳閱傳令信 | 10 | hand-over, scene-map-unconfirmed |
| 65917 | 調查飛行的魔物 | 10 | kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65920 | 無聲的警鐘 | 10 | - |
| 65923 | 取回遺留的貨物 | 10 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65697 | 蕾亞的遺物 | 14 | hand-over, quest-battle, scene-map-unconfirmed |
| 65982 | 不安的預兆 | 14 | - |
| 65983 | 大樹之蔭下蠢動的黑暗 | 14 | area-trigger, cutscene-play, hand-over, npc-placement-missing, quest-battle, scene-map-unconfirmed |
| 65984 | 祭典的準備 | 14 | hand-over, npc-placement-missing |
| 65985 | 大御靈祭典 | 14 | npc-placement-missing, scene-map-unconfirmed |
| 66043 | 海都與沙都 | 14 | area-trigger, cutscene-play, hand-over, npc-placement-missing, scene-map-unconfirmed |
| 66210 | 海都的工作 | 14 | - |
| 65643 | 歡迎來到海洋之都 | 1 | cutscene-play, npc-placement-missing, scene-map-unconfirmed |
| 65644 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, npc-placement-missing, scene-map-unconfirmed |
| 65645 | 冒險者入門 | 1 | aetheryte-attune, guild-join-class-variant, hand-over, npc-placement-missing, scene-map-unconfirmed |
| 65998 | 前往盛夏農莊 | 4 | - |
| 65999 | 猛者的風度 | 4 | - |
| 66079 | 海詞石窟的潛伏者 | 5 | cutscene-play, eobj-interaction, hand-over, quest-battle |
| 66001 | 海盜登陸 | 5 | - |
| 66002 | 倒賣的疑惑 | 5 | emote-step, eobj-interaction, hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 66003 | 芳香的陸上勇者 | 5 | eobj-interaction, scene-map-unconfirmed |
| 66004 | 海盜往事 | 5 | hand-over, kill-name-unresolved |
| 66005 | 背叛的代價 | 9 | cutscene-play, quest-battle, scene-map-unconfirmed |
| 65933 | 前往天梯 | 10 | - |
| 65938 | 土地的希望 | 10 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65939 | 燈塔異狀 | 10 | eobj-interaction, hand-over, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65942 | 前往莫拉比造船廠 | 10 | - |
| 65948 | 杳無音訊的造船師 | 10 | - |
| 65951 | 不見蹤影的造船師 | 10 | hand-over, kill-count-missing, kill-credit-unspawned-bnpcname, scene-map-unconfirmed |
| 65949 | 警惕海盜的目光 | 10 | scene-map-unconfirmed |
| 65950 | 烈火中的勝利號 | 14 | area-trigger, quest-battle, scene-map-unconfirmed |
| 66225 | 藍色的刺青 | 14 | hand-over |
| 66080 | 雨燕塔殖民地的黑暗 | 14 | cutscene-play, hand-over, quest-battle, scene-map-unconfirmed, zone-move-scene |
| 66226 | 紳士淑女的嗜好 | 14 | hand-over |
| 66081 | 後桅塔晚餐會 | 14 | npc-placement-missing, scene-map-unconfirmed |
| 66082 | 森都與沙都 | 14 | area-trigger, cutscene-play, hand-over, npc-placement-missing, scene-map-unconfirmed |
