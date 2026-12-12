# Lane job-SMN: 召喚士 job quests Lv30-50 and the prerequisite ACN chain (Lv20-30)

Result: inventory + 11 per-quest definition files + checker, delivered as one patch. Nothing is registered: no quest of this lane can be offered by the current front. Nothing was run in the client or against a server; all labels below are static.

## Deliverable
- `job-SMN-0001-quest-inventory.patch` (15 NEW files, `git apply --check` from repo root: OK, writes nothing). Files:
  - `data/original-client/quests/e27-job-SMN/{65995,65996,65997,66627,66628,66629,66630,66631,66632,66662,67636}.json`: per quest the playable-shaped `definition`, compact `steps` (todo text, NPCs with territory/position, eobj ids, kills, interaction scene + confidence), `rewards` (items, option items, reward action, unlocked actions/traits, system reward ids, unlockParams), `questBattles` (sheet row summary + enemy name CANDIDATES), `instances` (duty file summary) and `inventory` (capabilities, unserved capabilities, blockers, prerequisites, evidence labels).
  - `.../e27-job-SMN/index.json` (one row per quest + external prerequisites) and `.../register.json` (`register: []`, plus `held` with exact blockers, `alreadyInPlayableJson`).
  - `tools/e27-job-SMN/build_job_smn.py` (generator; reads only existing sheet-derived files, no invented value) and `tests/e27-job-SMN/check_job_smn.py` (checker).
- Switches: none. The data folder is not read by any code (inert until the integrator wires it); `register.json` is empty on purpose.
- Checker: `python -I -B -X utf8 tests/e27-job-SMN/check_job_smn.py [repo_root]` checks: all SMN job quests + ACN Lv20-30 quests present; name/level/previous/issuer/receiver/step-seq/reward action id/EXP factor/items equal the class sheet file; quest-battle and duty ids agree with the definitions; unserved capabilities recomputed from coverage-arr-e25d and `FrontServedCapabilities`; no held quest registered; QB enemy names carry the "reference candidate only" label; generator regenerates identical bytes.

## What I ran
- Builder + checker on a scratch copy outside the repo (result `OK: 11 quest files, 11 held, 0 registrable`); a mutated copy made the checker fail (3 failures), so it does detect drift. `git apply --check` on the patch: OK.
- NOT run: .NET build/tests, any front/server, the client, `check_enemy_names.py` (the lane adds no enemy binding).

## Inventory (MEASURED = sheet row / class-ACN-SMN-SCH.json; blockers MEASURED from coverage-arr-e25d.json + definitions-e25d.json gates)
Quest chain (prerequisite lists: Quest sheet PreviousQuest columns): 65995 -> 65996 -> 65997 (+ MSQ 66049 青葉的思考) -> 66627 -> 66628 -> 66629 -> 66630 -> 66631 -> 66632 -> {67636 (+65964), 66662 (+66241)}. Issuer/receiver: 圖比爾蓋姆 (1000909, T129) for ACN quests and 66627; 雅・蜜朵拉 (1006756, T133) from 66627 on; 66662 uses 蓋羅爾特 (T154).

| id | TC name | Lv | unserved capabilities (front serves cutscene/guild-join/hand-over/scene-zone-move) | blockers | quest battle / duty | rewards (sheet) |
|---|---|---|---|---|---|---|
| 65995 | 固執的夾擊戰術 | 20 | eobj-interact, quest-battle | none listed (data-ready) | QB 52 | 雕花硬革魔導書 + choice of 5; EXP factor 400 |
| 65996 | 灑脫的佯攻戰術 | 25 | emote, eobj-interact, event-enemies | kill BNpcBase without BNpcName; scene-map order-dp (steps 1,2,3,7); event enemy BNpcBase 39 name inferred | none | 紫杉巫書 + choice of 5; EXP 400 |
| 65997 | 巴術最高級命題的證明 | 30 | quest-battle (hand-over is served) | scene-map order-dp (steps 4,7); QB 53 entry order-dp | QB 53 (T288, no enemy layout) | 雕花山羊革魔導書 + choice of 5; action 中毀滅 (172); system reward 217 |
| 66627 | 業火的召喚 (job unlock) | 30 | instance-duty, quest-battle | step 3 has no scene mapping | QB 79 (T323, 伊弗利特-艾基 candidate); duty cfc 56 伊弗利特討伐戰 | 召喚士之證 (soul 4549); action 火神召喚 (25805); system reward 468; unlockParams UNLOCK_IMAGE_JOBCHANGE 1207 |
| 66628 | 大地的召喚 | 35 | instance-duty, quest-battle | none listed (data-ready) | QB 80 (T324, 泰坦-艾基 candidate); cfc 57 | action 土神召喚 (25806); system rewards 469, 19 |
| 66629 | 黑色召喚士的暗影 | 40 | event-enemies | kill target BNpcBase 1946/1947 without BNpcName; event enemies + talk (K2, OPEN) | none | action 痛苦火光 (3578) |
| 66630 | 亞拉戈裝束 | 45 | eobj-interact, event-enemies | event enemies + talk (K2, OPEN) x3 (亞拉戈魔鏡騎士 BNpcName 2054 appears as event enemy) | none | EXP factor 200 only |
| 66631 | 烈風的召喚 | 45 | instance-duty, quest-battle | none listed (data-ready) | QB 81 (T325, 迦樓羅-艾基 candidate); cfc 58 | action 風神召喚 (25807); trait 綠寶石召喚精通 (470); system rewards 470, 20 |
| 66632 | 邪道與正道 | 50 | eobj-interact, quest-battle | scene-map order-dp (step 3); QB 82 entry order-dp | QB 82 (T326, 黑夜火 特里斯坦 candidate) | 喚靈長衫, 喚心裝備箱（品級90）; system reward 471 |
| 66662 | 復甦的上古武器（綠瞳列傳） | 50 | eobj-interact, instance-duty | scene-map order-dp (step 1); prerequisite 66241 unlisted | duties 74, 14, 75, 59, 61, 60 | 綠瞳列傳 (item); EXP 0 |
| 67636 | 亞拉戈的遺物 | 50 | none by definition (coverage says eobj-interact; its only "investigate" step has no targetEobj) | scene dispatch incomplete; prerequisites 66632/65964 not served | none | gil 1093, EXP 400 |

Counts: 11 quests inventoried (3 ACN prerequisites + 8 SMN job quests); 1 already in playable.json (67636, listed with `needsTestGrant [66632]`, not reachable); 0 registrable; 3 are "data-ready" (65995, 66628, 66631) but wait for quest-battle / instance-duty / eobj capabilities in the front.
Actions granted by the chain (reward rows): 中毀滅 172 (65997), 火神召喚 25805 (66627), 土神召喚 25806 (66628), 痛苦火光 3578 (66629), 風神召喚 25807 (66631); trait 綠寶石召喚精通 470 at 66631. Server action rules for them are outside this lane; the existing in-project promotion design in `data/jobs/job-quests.json` replaces the quests with a "qualification only" objective (3 effective actions) - that is a project adaptation, not the original quest content.

## Exact blockers, ordered by how much they unlock
1. `quest-battle` capability (+ `instance-duty` for the duty listing) is not in `FrontServedCapabilities` (src/Reimagined.Runs/ClientQuests.cs:101): holds 65995, 65997, 66627, 66628, 66631, 66632. The job-unlock quest 66627 also has step 3 with no scene mapping and its QB 79 entry is only INFERRED (confidence `join`, scenes 2/3).
2. `eobj-interact`: 65995, 65996, 66630, 66632, 66662 (eobj ids in each file's steps; most have no name/position, label `unknown`).
3. `event-enemies` with the K2 rule (kill credit + talk target OPEN): 65996, 66629, 66630; 66629's three kills have BNpcBase 1946/1947 and no BNpcName, so no verbatim enemy name can be written (kept OPEN, content closed).
4. Scene dispatch `order-dp only` (needs client measurement): 65996, 65997, 66632, 66662.
5. Out-of-lane prerequisites: MSQ 66049 (listed, capability cutscene, front does not serve MSQ prerequisites 66219-66221), MSQ 65964 (listed-held:cutscene), 66241 傳說中的武器工匠 (name only in class sheet previousQuests; absent from index-quests/coverage/definitions: OPEN, no definition exists).
6. Quest-battle enemy names are reference candidates (Sapphire layout), not bound placements; enemy skill timelines UNKNOWN in all local sources (`enemyActions` owner/schedule OPEN).

## Evidence labels used
MEASURED: quest names, levels, issuers/receivers/positions, previous quests, reward items/actions/traits/system reward ids, EXP factor, todo text, capability and blocker lists (all copied from class-ACN-SMN-SCH.json, definitions-e25d.json, coverage-arr-e25d.json, quest-battles/*.json, duties/cfc-*.json). INFERRED: scene-to-interaction mapping where confidence is join/order-dp; the meaning of listed `instances` (cfc 56/57/58 are the Egi-lineage trials named by the quests' COMPLETED_CONTENTS defines; whether they gate or unlock is not read); QB time limit unit. OPEN: all client behaviour; 66241; K2 kill credit; QB enemy names/skills; whether 66630's 魔鏡騎士 spawns need talk before kill.

## Questions only a live session can answer
- Does quest battle 79 (業火的召喚) start from scenes 2/3 of the step-1 talk with 雅・蜜朵拉 (T133 碧企鵝瀑布) as the `join` mapping says, and does the client show 火神召喚 learn on completion?
- Which of cfc 56/57/58 is actually entered during the job quests versus being a post-quest unlock (QB territories are 323/324/325; duty cfc 56 is T1045, cfc 58 is T1047).
- 66630/66629 event-enemy spawn timing and whether kill credit needs the preceding talk (K2).
