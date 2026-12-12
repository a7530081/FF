# e27 lane msq-a: main-story registration from work/e26/plan/msq-a.md

Engineering data only. Nothing here was played in the original client, no server or game was started, and no git write was made. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result

- Of the 28 msq-a quests that are not in playable.json, **1 can be registered**: **65949 警惕海盜的目光** (Limsa station L17, Lv 10). It uses only accept/talk/report and has no capability.
- The other **27 stay OPEN**. Each has an exact blocker in `register.json` `notRegistered` and in the table below. The checker verifies each blocker against the data.
- Four quests looked talk-only (65985, 66081, 66088, 66110) but are gated by a **worn-item check** in their scripts. No served capability covers this, and no playable quest has it (see below).

## Patch

`e27a-msq-register.patch`: one patch, 4 NEW files, nothing existing is modified. `git apply --check` passes from the repo root against the current tree (MEASURED, 2026-12-12).

| File | Content |
|---|---|
| `data/original-client/quests/e27-a/65949.json` | Playable-entry shape: the definitions-e25d.json object plus `order: -1`, `needsTestGrant: [65951]`, `prerequisitesInList: false`. Changes: seq 3 `scenes` filled with scene 3 (was `[]`); `e27Basis` added on the completing interactions of seq 2 and 3; an `e27` block (source, gatesAtSource, sceneEvidence, open). The `confidence` values are left as in the source (`order-dp`). The test "definition differs from definitions-e25d only where documented" enforces this. |
| `data/original-client/quests/e27-a/register.json` | `quests[]`: 1 entry (65949, route limsa, previous [65951], next 65950, needsTestGrant [65951], switches []). `notRegistered[]`: 27 entries with blockerKind `capability` or `equip-check`. |
| `tools/original-client/quests/check_e27a_register.py` | Read-only checker. Exit 0 = no problem. Usage: `[repo root [e27-a folder]]`. |
| `tools/original-client/quests/test_check_e27a_register.py` | 22 checks. Usage: `[e27-a folder [repo root]]`. Plain asserts, no pytest. |

The existing scene map `quests/scenes/65949.json` is used unchanged: its head scenes match (2 → 1002240, 3 → 1002463). The checker enforces this.

### Switches / inertness

- No switch is added. The folder is **inert until the integrator merges** `register.json` `quests[]` into playable.json.
- Evidence of inertness (MEASURED by grep):
  - Both quest loaders read playable.json only: `QuestCatalog.Load(path)` at ClientQuests.cs:140 and front `QuestPlans.load`.
  - The only quest-directory enumerations are `StoryQuests.cs:182` (`data/story/msq/quests`, not recursive) and `DutyQuestResults.cs:14` (duty result-contracts).
  - No `.cs`/`.py` under `src/` or `work/original-client-run/` names `e27-a`. The test checks this.
- Once merged, 65949 is offered only after its predecessor 65951 is completed. 65951 is TRIAL-only (event-enemies, `trial/65951.json`). So in practice the quest needs `questgrant 65951`, like the other GRANT rows of msq-a.

## Checker coverage (all against local data, not against the copied definition)

- **Names verbatim:**
  - Quest name = `data/story/scenes/<id>.json` name (decoded TC text sheet) = msq-arr.json name, for both the definition and the register.
  - Each ENpc name = the `ACTORn` define name in the decoded script and the placement name in `npcs/<territory>.json`.
- **Placements:** issuer, receiver and every step target need an `npcs/<territory>.json` row with the same base and Level row. The spawn policy must not be `skip`, and a quest-gated layer must list the quest id.
  - MEASURED for 65949: 1002238 阿特比爾姆 3766680, 1002237 吉姆托塔 3766655, 1002240 卡・南戈 3766692 are all standing in 135.
  - 1002463 可疑的海盜 3818489 is quest-gated, questIds [65949], layer QST_SUBSEA116_000.
- **Scenes:**
  - Every `scenes[]` and `playPlan` scene id exists in the decoded script.
  - The seq 0 head scene has QuestOffer, the seq 255 head scene has QuestReward, and talk scenes have Talk.
  - `scenes[]` equals the completing interaction's scene, and the scene map agrees for (seq, actor).
  - Every `order-dp` interaction needs a speaker key that no other interaction of the same sequence uses, plus an `e27Basis`.
- **Capabilities:** both lists are parsed from the code and must be equal: ClientQuests.cs `FrontServedCapabilities` and event_flow.py `SUPPORTED_CAPABILITIES` = {guild-join, scene-zone-move, hand-over, cutscene}.
  - A registered quest is rejected if it has:
    - a capability outside that set, a quest battle or an instance;
    - a kill target;
    - a step type outside accept/talk/report;
    - script hooks calling `IsItemsEquipped`/`GetNumOfItems`;
    - `GetNpcTradeItemInfo` without the hand-over capability.
  - An EObj listed on a talk step must be shown untargetable for that sequence by `IsTargetingPossible`.
- **Chain:**
  - previous equals msq-arr `previousQuests`, and each previous quest comes earlier in the route.
  - `next` is the following route entry.
  - `needsTestGrant` equals the previous quests that are missing from playable.json, and `prerequisitesInList` agrees.
- **OPEN entries:** the name is verbatim and the quest is not in playable.json.
  - `equip-check` requires one of the equip calls in the hooks.
  - `capability` requires an unserved capability or a quest battle/instance in msq-arr.

## 65949 scene mapping evidence

Steps (client-sheet, definitions-e25d.json):

| Seq | Type | NPC (Level row) | Scene |
|---|---|---|---|
| 0 | accept | 阿特比爾姆 | 0 |
| 1 | talk | 吉姆托塔 | 1 |
| 2 | talk | 卡・南戈 (3766692) | 2 |
| 3 | talk | 可疑的海盜 (3818489) | 3 |
| 255 | report | 吉姆托塔 | 12 |

The source generator rated seq 2 and seq 3 `order-dp`, which is why the playable builder excluded the quest. Additional evidence:

- **MEASURED (client-lua-static, data/story/scenes/65949.json):**
  - Scene 2 is the only scene with speaker key CNANGHO.
  - Scene 3 is the only one with CORSAIR. CORSAIRFOLLOWA/B appear only in scenes 4/5.
  - Scene 3 also spawns scene-local actors (CreateCharacter 1002534/1002535, CreateObject 2000768). It fades in, the actors walk out, and the scene ends on `FadeOut(FADE_SHORT)` before `return [1]`. The scene map has `fadeOutWithoutFadeIn: false`, so the front's fade gate does not hold it back.
  - Precedent for that FadeIn ... FadeOut shape on a completing mid-quest talk scene: 33 such scenes in playable.json. Examples: 65557/65558/65559 seq 1 scene 1, 65789 seq 1 scene 1, 65847 seq 1 scene 3, 65989 seq 1 scene 2, 66052 seq 1 scene 2 (MEASURED by scanning the decoded scripts). Whether the screen fades back in after scene 3 is still unmeasured on TC (live question 1).
  - Hook `IsAnnounce` is true at SEQ_3 only for ACTOR3 = 1002463. It is false for ACTOR4/5 (海盜手下) and for EOBJECT0/1.
  - Hook `IsTargetingPossible` returns false at SEQ_3 for EOBJECT0/1 (2000766/2000767 ×SubSea116：焚火1/2, empty-handler scenes 6/11). So no eobj-interact capability is needed.
- **MEASURED (scene map, client-sheet listener rows):** 卡・南戈 listenerRow 1, 可疑的海盜 listenerRow 2.
- **INFERRED:** speaker key to NPC (CNANGHO = 卡・南戈, CORSAIR = 可疑的海盜). No local data joins these keys to names. The confidence therefore stays `order-dp` and the evidence is listed in `e27Basis`.

## What I ran (all in the session scratch directory, repo read-only)

1. **Survey** of the 28 not-installed quests (`survey_not_installed.py`, a copy of the scratch script). For each quest it reads definitions-e25d capabilities, msq-arr questBattles and instances, decoded-script hook calls, scene-map `stepsWithoutMapping` / `stepsWithOrderDpOnly`, and fade-out-without-fade-in on completing scenes.
   - Precedent scan over the 187 playable quests' hooks: **no playable quest calls `IsItemsEquipped` or `GetNumOfItems`** (MEASURED). `GetNpcTradeItemInfo` appears in 27 of them (hand-over).
2. **Builder:** `build_e27a.py <repo> <scratch tree>` writes the two data files.
3. **Checker on the built files:** `check_e27a_register.py D:/Download/remake <scratch>/e27-a` gave `1 registered, 27 OPEN, 0 problems`, exit 0.
4. **Tests:** `test_check_e27a_register.py <folder> D:/Download/remake` gave **22 checks, 0 failed** (MEASURED). This ran twice: on the scratch tree, and on a scratch copy made by `git apply`-ing the final patch into an empty directory.
   - That copy came out CRLF because git follows the local `core.autocrlf`; the patch itself is LF. The tests compare parsed JSON, so line endings do not affect them.
   - 15 of the checks are negative mutations. Each mutation must produce its specific problem: mutated quest/register/ENpc name, wrong Level row, unknown territory, missing scene id, empty scenes, missing e27Basis, scene moved to 4 (asserts both the scene-map disagreement and "no speaker key of its own"), equip-gated 65985 registered, wrong next/previous/grant/route, false OPEN blocker, closed capability, kill target, unproven EObj.
   - A post-merge check: an identical playable.json entry passes and a different one is reported. The checker therefore stays green after the integrator copies the file unchanged; `needsTestGrant` stays [65951] while 65951 is not in playable.json.
   - The "front plan loader" check imports `event_flow`/`scene_flow` read-only. With `scenes_new` False and True, no step of 65949 is `scenesBlocked`, `unsupported_capabilities` = [], and `scene_interaction` picks scene 3 (1002463) for seq 3 and scene 2 for seq 2.
5. **.NET rules smoke** (`smoke-dotnet/`). I copied `src/Reimagined.Runs/*.cs` from the current tree into scratch and built with work/engine_route/dotnet using the private artifacts path and `-m:1`: 0 warnings, 0 errors. Result (MEASURED engineering output):
   - `QuestCatalog.Load` reads the file: 5 steps 0/1/2/3/255, caps [].
   - Accept is refused with `prerequisite` before 65951 is completed and with `level` at Lv 9, and is ok at Lv 10.
   - Talks: 卡・南戈 at seq 1 gives wrong-npc. 吉姆托塔 → seq 2, 卡・南戈 → seq 3. 海盜手下 at seq 3 gives wrong-npc. 可疑的海盜 → seq 255.
   - EObj 2000766 gives not-an-interact-step.
   - Completion is refused at 阿特比爾姆 and ok at 吉姆托塔.
   - `Reachable` = false, because 65951 is not listed.
6. `git apply --check -v e27a-msq-register.patch` from `D:/Download/remake`: all 4 files OK, exit 0.

**Not run:**
- work/e14/run-suites.sh (forbidden), the existing front test suites, the game, any server.
- `tools/job_audit/check_enemy_names.py`: no enemies are involved.
- No pytest: not installed in the venv; the tests are plain scripts.

## OPEN: not registered (blocker verified by the checker)

| Id | Name (TC) | Kind | Exact blocker |
|---|---|---|---|
| 65923 | 取回遺留的貨物 | capability | event-enemies; ToDo counts cargo EObj clicks; hidden hand-over (GetNpcTradeItemInfo) |
| 65697 | 蕾亞的遺物 | capability | quest-battle QB14; step 3 has no scene; order-dp steps 1, 2, 4 |
| 65983 | 大樹之蔭下蠢動的黑暗 | capability | eobj-interact + quest-battle QB12 |
| 65985 | 大御靈祭典 | equip-check | `IsItemsEquipped(RITEM0 2651)` at SEQ_1 for 艾斯塔娜: scene 3 (wearing) vs scene 5 (not wearing); 貝亞坦 scene 6 re-issues the mask. Then scene 4 = cutscenes 62/63/68, receiver in room 205 (POPRANGE1 3877982). The existing map uses scene 5 for step 1, the "put the mask on" line, so it is wrong (INFERRED from text). |
| 66043 | 海都與沙都 | capability | eobj-interact (airship chain) |
| 65950 | 烈火中的勝利號 | capability | eobj-interact + quest-battle QB24; step 3 has no scene |
| 66080 | 雨燕塔殖民地的黑暗 | capability | quest-battle QB36; fade-out without fade-in at seq 2 |
| 66081 | 後桅塔晚餐會 | equip-check | `GetNumOfItems(RITEM0 3760, …)` at SEQ_1 for 贊特海爾: scene 3 vs 5; 嘉・娜希姆 scene 6 re-issues. Then cutscenes 137/63/223, room 198 |
| 66082 | 森都與沙都 | capability | eobj-interact (airship chain) |
| 65872 | 銅刃之中的正義 | capability | quest-battle QB39 |
| 66087 | 至寶的暗影 | capability | eobj-interact + quest-battle QB38 |
| 66088 | 王宮的晚餐會 | equip-check | `IsItemsEquipped(RITEM0 4196)` at SEQ_1 for 巴薩羅繆: scene 3 vs 5; 賽倫蒂碧提 scene 6 re-issues. Then cutscenes 144/63/224 |
| 66064 | 海都與森都 | capability | eobj-interact (airship chain) |
| 65781 | 挑戰沙斯塔夏之人 | capability | instance-duty cfc 4 |
| 66213 | 在塔姆塔拉的深處 | capability | instance-duty cfc 2 |
| 66196 | 消失在銅鈴中的夢 | capability | instance-duty cfc 3 + quest-battle QB44; step 4 has no scene |
| 66154 | 背後的同謀 | capability | event-enemies (K2) |
| 66156 | 救濟之光 | capability | eobj-interact |
| 66157 | 同謀之影 | capability | event-enemies (K2) |
| 66158 | 空虛的財富 | capability | eobj-interact |
| 66110 | 消失之人的下落 | equip-check | `GetNumOfItems(RITEM0 2995 / RITEM1 3306, …)`: the disguise must be worn (桑克瑞德 scene 17/22 vs the villagers' scenes 3/6/9/12/15; scene roles INFERRED from the text) |
| 65879 | 凶猛火神伊弗利特 | capability | eobj-interact + instance-duty cfc 56 + quest-battle QB45 |
| 66047 | 英雄之卵 | capability | eobj-interact; step 2 has no scene |
| 66216 | 前行之路（雙蛇黨） | capability | quest-battle |
| 66217 | 前行之路（黑渦團） | capability | quest-battle |
| 66218 | 前行之路（不滅隊） | capability | quest-battle; step 2 has no scene |
| 66246 | 誘人的特產 | capability | event-enemies (K1) |

The four equip-check quests (65985, 66081, 66088, 66110) need a new rules + front capability, for example `equip-check`: the host reads the worn gear and picks the scene; the lost-item re-issue scenes hand the item back. That capability does not exist. Playing the "wearing" scene without checking would be an adaptation and is not registered. These are the cheapest next additions: each is talk-only apart from this check.

## Questions only a live session can answer

1. 65949 seq 2/3: does the client play scene 2 for 卡・南戈 and scene 3 for 可疑的海盜? Does the screen come back after scene 3's closing FadeOut (EventFinish fades in, as for the 33 playable precedents)? Do the quest-layer actors 1002463/1002464/1002465 appear for this quest?
2. 65949 seq 3 counter: the hooks read **UI8AL ≥ 1** for ACTOR3 at SEQ_3, but `GetTodoArgs` shows ToDo index 2 from **UI8AH** (the definition's step 3 todo counter is UI8AH). Which byte must be set after the pirate talk so the journal and markers are right? What does scene 3's return value [1] mean?
3. 65949 report: the 4 optional (choice) reward items need a choice window, and no front path for it was found (msq-a.md section 6 item 11). Does the reward scene return the choice index?
4. Equip-check quests: is the worn-item check evaluated by the client (scene variant) or must the server pick scene 3 vs 5? Is the room move after scene 4 (205/198) a zone move the server must send?
