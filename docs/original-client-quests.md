# Quest step tables for the original-client server (data only)

Status 2026-12-06: **engineering data, nothing verified in the client or in a running server.** Everything below was built by reading the installed TC sheets, our existing decoded quest Lua (`data/story/scenes`), our per-quest records (`data/story/quests`), and the world-evidence packs (v2–v5). No source or data file that existed before was edited. Links from `docs/research-sources.md`, `docs/progress.md` and the docs index to this page are left for the coordinator.

## Files

All new. Data in `data/original-client/quests/` (about 22.6 MB):

| File | Content |
|---|---|
| `class-GLA-PLD.json`, `class-PGL-MNK.json`, `class-MRD-WAR.json`, `class-LNC-DRG.json`, `class-ARC-BRD.json`, `class-CNJ-WHM.json`, `class-THM-BLM.json`, `class-ACN-SMN-SCH.json` | the eight starting classes with their jobs, Lv1–50: guild-join quest, class quests, job-unlock and job quests, alternatives (start-city / grand-company variants), Lv50 relic weapon quests. 19 records each, 28 for ACN-SMN-SCH |
| `class-ROG-NIN.json` | **extra** (22 records). Rogue is not a starting class (it is unlocked at Lv10 from another class), so it is outside "the eight", but the data was cheap |
| `msq-arr.json` | every ARR (新生艾奧傑亞) quest on the three start-city routes of `data/story/msq/chain.json` (Limsa 246, Gridania 247, Ul'dah 248; 298 distinct in the union). Includes the side quests the route needs. `convergenceSuffix` = longest common suffix of the three routes (221 quests, first is 65781 挑戰沙斯塔夏之人, Lv15) |
| `unlocks.json` | unlock sets (`dungeon-unlock` 56, `grand-company` 6, `mounts` 6, `aetheryte-tutorial` 8) plus the records that are in no other file |
| `index-quests.json` | one line per quest: file, groups, step count, dispatch status, completeness flags, missing reasons |
| `index-by-territory.json` | per territory (79): ENpcs, EObjs, Aetherytes and area targets that must exist, with ENpcBase ids, positions, Level row ids, quest uses |
| `index-by-bnpcname.json` | kill targets by TC BNpcName (51 bound names), kill targets without a name binding (192 BNpcBase, with candidate names), quest-battle enemy bases, and where `data/original-client/spawns/*.json` already has them |
| `index-cutscenes.json` | 288 cutscene ids with `.cutb` path, quests, scene and step that play them |

Generators and checks (new, `work/quest-data/`): `common.py`, `scope.py`, `lua_hooks.py`, `build_aku_cache.py`, `build_quest_steps.py`, `build_indexes.py`, `check_quest_data.py`. Run in this order with `work/original-client-study/venv/Scripts/python.exe -I -B`. `build_aku_cache.py` streams the 233 MB AkuTrack gz once (local file, no network) into `work/quest-data/cache/`. The cache directory also keeps `records.json` (all 521 records) and `check-result.json`.

Total 521 quest records, 521 TC quest names checked.

## Record layout

One record per quest: `questId`, `nativeId`, `name`, `level`, genre/journal fields, `memberships` (why it is in scope), `requirements` (class/job category, required job, start-class variant, grand company, previous quests from Quest columns 9/11/12 with their join type, quest lock, accept checks), `issuer` and `receiver` (ENpc/EObj id, TC name, title, territory, Level row, position, AkuTrack cross-check), `rewards`, `steps`, `luaBindings`, `scenesSummary`, `questBattles`, `instances`, `cutscenes`, `listenerParamsRaw`, `packEvidence`, `completeness`, `evidence`.

Each step: `seq` (0 accept, N, 255 report), `type`, `alsoTypes`, `typeWhy`, `actors` (role `issuer|target|area-target|enemy|enemy-target|present|special`; Level row and position for targets), `todos` (TC ToDo text, qty, area Level rows, Lua counter and `IsTodoChecked` result), `kill` (BNpcBase, BNpcName, the listener's own ToDo index and ToDoQty, Lua counter variable and maximum, `bindingReference`), `scenes` (`mapped` scene numbers, `basis`, `calls` = the Lua calls seen in those scenes: talk lines, speakers, cutscene ids, YesNo, QuestBattle start, NpcTrade, learn, tutorial, created actors), `journalText` (TC journal row), `questBattleEntry`, `cutscenes`, `luaEventItems`, `luaTradeItems`, and `evidence`.

Step types produced: `accept`, `accept-and-complete`, `guild-join-dialogue`, `talk`, `deliver-item`, `investigate`, `interact-eobj`, `wait-at-location`, `use-emote`, `use-action-at-location`, `attune-aetheryte`, `enter-area`, `kill`, `quest-battle`, `instance-entry`, `report`, `unknown` (3 steps).

### Evidence labels

Allowed values, checked mechanically: `client-sheet` (read from an installed TC EXD sheet), `client-lua-static` (decoded client Lua bytecode, nothing executed), `pack-reference` (evidence pack: emulator source, community routes, AkuTrack; not TC 7.3), `video-observation` (2015 CN footage), `INFERRED` (derived by a rule on this page), `unknown`. Fields carry a label inline (`*Label`, `label`) and each record/step has an `evidence` map.

What is which:

- Quest name, level, previous quests, issuer/receiver ids, ToDo text and quantity, rewards, listeners, Level rows, QuestParams: `client-sheet`.
- Step sequence structure: from the sheet's ToDo `CompleteSeq` and listener table; step type from the listener kinds is `client-sheet`, refinements from ToDo text (deliver, investigate, emote, action, wait) are `INFERRED`.
- Counters: `GetTodoArgs` (todo index to counter variable and maximum) is `client-lua-static`. For a kill listener the counter is joined through the listener's own ToDo index (`todoIndex` of the listener, the sequence, and `GetTodoArgs` for that index); the earlier join through `IsAcceptEvent` was wrong and produced 10 false disagreements. With the corrected join the Lua counter maximum equals the sheet ToDoQty for every kill listener that has both (0 disagreements; `luaAcceptEventThreshold` is kept as a separate informational field). The project's own decode of `IsTodoChecked` (`luaIsTodoChecked`) is **lossy**: it returns `true` where the client code is `N <= GetQuestUI8xx(...)`, and its `GetTodoArgs` max is often 0 for expression returns. For the 19 THM/BLM target quests the pack's 96 real `IsTodoChecked` expressions are attached as `packEvidence.packIsTodoChecked` (`pack-reference`; the sequence guard and earlier-return order are in the pack's full predicate record, not here). Their thresholds agree with the sheet ToDoQty (or 1 where ToDoQty is 0) except 7 rows (65884 and 65885 todo 1 and 3; 66659 todos 9 to 11), where the same todo index appears under several sequences and the guard is not joined; listed in `check-result.json`.
- Kill target BNpcName: the quest listener has `ConditionType 1` and a `ConditionValue` that is a valid BNpcName row (derived meaning, so `INFERRED`); `ConditionType 3` values are Level row ids and are recorded as `layoutLevelRow` (the sheet gives no name for them). Both are now joined to `data/story/msq/enemy-bindings.json` (166 MSQ quests; our earlier build that binds a BNpcName through a 3.x spawn capture with matching base and position) by quest id and `layoutInstanceId == layoutLevelRow` (fallback: BNpcBase id for `name-bound` entries); the result is `bindingReference` (`pack-reference`, includes the TC name, checked against BNpcName by the check script) and fills `bnpcNameId` where the listener gave none. 169 of 532 kill targets carry a binding; 203 have a BNpcName in total. Joining the layout rows to `data/original-client/spawns/*.json` by instance id gave 0 of 408 hits (those sets use different ids) and is not used. `textHasBNpcNameMacro` marks ToDo texts that contain an unresolved `〔…〕` BNpcName macro (492 todos); those texts are not verbatim names.
- Journal text per step: the TC `SEQ_nn` rows mapped to sequences by ordinal (`INFERRED`; checked by hand on 65882 and 65887).
- Quest battle layout rows: QuestBattle parameter value equals a Level row id (pack cross-check), Level row read from the TC sheet here. Enemy identity names (e.g. QB43 茉門 Lv31) come from the Sapphire layouts matched by the pack and are `pack-reference`; each name was re-checked against TC BNpcName by `check_quest_data.py`.
- Enemy action candidates: QuestBattle `DEF_ACTION_*` parameter plus an existing TC Action row (names verified). Owner, schedule and probability are written as `UNKNOWN`.
- Video casts (THM/BLM Lv5–50): names stay in the simplified-Chinese transliteration of the footage and are attached to the quest only through the pack's episode-to-quest candidates; they are episode-level context, not per-enemy schedules.

## What "complete" means here

- `stepListComplete`: every step typed, issuer/targets have a Level-sheet position, every kill target has a BNpcName (ConditionType 1) or layout Level row, every QuestBattle entry is placed in a step, no scene is mapped by more than one step (a shared scene is ambiguous and is not attached to any step or cutscene), and the scene dispatch basis is `structure` or `speaker-join`. A quest-battle entry counts as placed when the scene map puts its entry scene in exactly one step, or (INFERRED, `questBattleEntryPlacement`) when the sheet's own duty-entry (5010000) step is the only one and the quest has exactly one QuestBattle; otherwise an explicit `seq: null` step is added.
- `clientEvidenceComplete`: as above with dispatch basis `structure` only and every quest-battle entry placed by the scene map (not by uniqueness).
- `battleBehaviourComplete` is never true: no source gives enemy skill schedules, waves, win/lose conditions or timers for 2.x quest battles.

Result (521 records): `stepListComplete` 112, `clientEvidenceComplete` 84. Dispatch basis: structure 95, speaker-join 48, inferred 144, incomplete 234. 128 records contain at least one scene mapped by two steps. Of the 99 quests with a quest battle, 6 are placed by scene map, 12 by the unique sheet step (INFERRED) and 81 remain unplaced. These numbers fell compared with the first run (114 / 80) because the ownership rule is stricter.

| Group | Quests | stepListComplete | clientEvidenceComplete | with kill steps | with quest battle |
|---|---:|---:|---:|---:|---:|
| GLA-PLD | 19 | 3 | 2 | 14 | 8 |
| PGL-MNK | 19 | 3 | 2 | 14 | 6 |
| MRD-WAR | 19 | 1 | 1 | 12 | 6 |
| LNC-DRG | 19 | 1 | 1 | 15 | 4 |
| ARC-BRD | 19 | 1 | 1 | 9 | 6 |
| CNJ-WHM | 19 | 1 | 1 | 13 | 7 |
| THM-BLM | 19 | 3 | 2 | 11 | 6 |
| ACN-SMN-SCH | 28 | 3 | 2 | 14 | 12 |
| ROG-NIN (extra) | 22 | 3 | 3 | 7 | 11 |
| MSQ Ul'dah route (ARR) | 248 | 67 | 47 | 57 | 25 |
| MSQ Gridania route (ARR) | 247 | 64 | 44 | 58 | 25 |
| MSQ Limsa route (ARR) | 246 | 63 | 44 | 58 | 25 |
| unlock: dungeons | 56 | 13 | 9 | 10 | 2 |
| unlock: grand company enlistment | 6 | 3 | 3 | 0 | 3 |
| unlock: mounts | 6 | 0 | 0 | 0 | 1 |
| unlock: aetheryte tutorials | 8 | 0 | 0 | 0 | 0 |

(The groups overlap: a quest is in one file but can belong to several groups. 65719-type guild-join quests, 冒險者入門 and the dungeon quests inside MSQ routes are counted in each group they belong to.)

Class counts match the chain data: per two-class family 1 guild-join + 10 class + 8 job quests (16 chain + 2 alternatives + 1 join); ACN-SMN-SCH 1 + 11 + 16; THM-BLM covers the same 19 quests as the pack's evidence matrix except that the pack lists 66106 (Ul'dah 冒險者入門, which is in `msq-arr.json` here) and not 67214 (塵封的禁書，黑色的秘術, Lv50), which our job chain has. The relic weapon quests (復甦的上古武器，e.g. THM/BLM 66659) are inside the job chains already.

## Most common unknowns

1. **Which scene the server plays for which interaction** (`sceneDispatch` incomplete or inferred in 378 of 521). The client scripts never say; `data/story/quests/scene-map.json` (our earlier build) derives it from QuestOffer/QuestReward structure, speaker joins and order. Hints that this build adds without changing completeness: `scenesSummary[].textKeyIndexRange` (the numeric tail of text keys such as `NAME_000_030` rises with story order; 200 and above mark idle/repeat lines; INFERRED).
2. **Quest battle launch**: for 81 of the 99 quests with a quest battle the YesNoQuestBattle scene is not tied to a sequence or actor. Those records carry an explicit `quest-battle` step with `seq: null` and a `placementCandidate` (last non-report sequence, INFERRED). (The earlier doc claim that 103 steps arise "because some quests chain two" was not verified and is withdrawn: part of the surplus was a `seq: null` step added next to the sheet's own duty-entry step, which is now merged.)
3. **Quest battle behaviour** (99 records): skill owner, cadence, waves, win/lose conditions, timers, HP. Only action candidates, enemy layout rows and (THM/BLM) video observations exist.
4. **Kill credit** (176 records): the Lua gives counters and thresholds, nothing says when the server increments them; the pack notes the same.
5. **Actor placement** (101 records have at least one target or area object without a Level-sheet position): mostly in-area `EObj` collectibles and NPCs that appear only in a sequence; `placementCandidates` (Level rows whose Object equals the actor id, derived) are listed where they exist.
6. **Kill targets without a BNpcName** (329 of 532 kill targets after the binding join; 19 records have neither a name nor a layout row): the sheet ties most of them only to a spawn-layout Level row. `enemy-bindings.json` (MSQ only) names 169; the rest, and all class-quest kill targets, need the BNpcName for that layout, which no local source states. AGENTS.md requires the BNpcName for every playable monster; these remain open.
7. **EXP amounts**: only `ExpFactor` is a sheet value; `expAmount` is null for every quest (ParamGrow formula not recovered).
8. **Scripted encounters inside steps** (e.g. 65887 sequence 5 "在指定地點等待", the imps that appear): the client Lua shows triggers (`IsBattleNpcTriggerOwner`) but not their layout; not reconstructed.
9. Three steps are typed `unknown`: only `present` actors, no typed listener.

## Unlock sets

- **Dungeons** (56 quests, `unlocks.json` group `dungeon-unlock`): role `instance-unlock` where `Quest.InstanceContentUnlock` points to a ContentFinderCondition of ContentType 迷宮挑戰 (e.g. 66233 魔獸領域日影地修練所, 66300, 66457, 66515, 66550, 66406; `rewards.instanceContentUnlock` carries the duty); role `instance-requires` where a quest only references such a duty through an `INSTANCEDUNGEON#` parameter (the duty is entered or required, not unlocked by that quest). Level 50 or lower, ARR only. Each record says which of the two it is.
- **Grand company** (6): the enlistment quests carry `HOW_TO_GRANDCOMPANY` (66219, 66220, 66221, Lv20; their variants 66216 to 66218 have previous quest 66047 and are listed as prerequisites). The earlier heuristic (65665/65856/66005 via `GCTypeReward`) was wrong and is removed. The meaning of the parameter comes from its name only.
- **Mounts** (6): 我的專屬陸行鳥（雙蛇黨／黑渦團／不滅隊） 66236 / 66237 / 66238 (Lv20; reward item 陸行鳥笛, QuestRewardOther 17, `HOW_TO_CHOCOBO`), plus `REWARD_MOUNT_OPEN` 66572 and 70057 and `UNLOCK_FARMING_CHOCOBO` 67096. There is no TC quest called 我的小陸行鳥. QuestRewardOther 17 has an unreadable name, so "this row is the chocobo companion" is INFERRED from the quest name and item. Whether the chocobo quests require a grand company is read from their previous-quest columns (see each record), not assumed.
- **Aetheryte / teleport**: no ARR quest rewards the GeneralAction 傳送 (7) or 返回 (8) in the TC sheet, so teleport is not quest-gated in this data. The aetheryte tutorials are the 冒險者入門 quests (65621, 65644, 65645, 65659, 65660, 66104, 66105, 66106) whose first ToDo target is the city Aetheryte (Level type 12); other aetheryte attunements are inside trial quests at Lv50 and out of scope.

## Checks (`work/quest-data/check_quest_data.py`)

All engineering checks, re-reading the TC sheets independently of the generator: 521 quest names, native ids, levels, previous-quest columns 9/11/12, issuer/receiver ids and Level-row positions and territories, ENpc/EObj names, reward item and system-reward names, gil and ExpFactor, ToDo quantities and complete-seq against the sheet, every sheet ToDo covered by exactly one step, steps ascending with 255 last, BNpcName names, event item names, emote and action names, cutscene ids in the Cutscene sheet and in `data/story/cutscenes`, quest battle Level rows and Action names, label vocabulary. The ToDo texts of 2,124 todo rows equal the TC `TODO_nn` text rows. Chain order: the three ARR routes have 0 violations of the previous-quest columns (join type respected), the class lists 0. Result of the last run: 0 failed checks. The starting classes come from `data/story/opening/character-creation.json` via the job-chain data.

AkuTrack cross-check (international-client observation list, positions where an actor was seen; `_TW_7_3_verified` is false for every row): of the issuer/receiver placements 1,026 agree within 3 yalms of the TC Level-sheet position, 0 disagree, 11 have no placement and 5 have no observation, and 2,398 step actors agree (8 without observation). Issuer 1034221 (blank name) is the "no NPC" placeholder used by duty-triggered quests. Agreement with the Level sheet is not independent confirmation of the TC position, since AkuTrack is an international-client list.

## Other things to know

- Pack references that are attached but not promoted: Sapphire state-write lines and enemy contracts for the THM quests (emulator, 3.x), the Questionable route waypoints for the 18 THM/BLM quests (player waypoints, not spawn points) and combat/duty step markers for the other quests in the community route set, and the v4 evidence matrix summary.
- Sources are used as data only. No pack script was run; the one script that reads the large AkuTrack file is local and reads a local gz.
- Dungeon, grand-company, mount and teleport sets are derived from sheet rows by rule; the rule is in `scope.py`.
- Not done: HW and later content (the Lv50 relic weapon quests are included in the job chains), tank/healer behavioural data, battle schedules, and anything requiring the client. No quest was run, and the Aku, Sapphire and video items are reference material, not TC behaviour.
