# Lane job-MNK: 武僧 job quests Lv30-50 (inventory + held definitions)

Result: 12 new data files + 1 checker in `job-MNK.patch` (13 files, `git apply --check` OK from repo root). Nothing registered: the whole chain is blocked by capabilities the front does not serve. Nothing was run in the client or server; all checks are engineering checks on data files.

## Files (patch job-MNK.patch, all new)
- `data/original-client/quests/e27-job-MNK/<id>.json` x11: ids 66098, 66102 (class prerequisites Lv20/25), 66103 (Lv30), 66597, 66598, 66599, 66600, 66601, 66602, 66657, 67562. Each holds `inventory` (steps, NPCs, rewards incl. granted actions, quest battles, instances), `blockers` (missing capabilities, definition gates, coverage status), and `definition` = the definitions-e25d.json entry verbatim (+ sha256), i.e. the playable.json shape.
- `register.json`: `register` is EMPTY; `held` lists all 11 with missing capabilities and gates.
- `check_job_mnk.py [--root <repo>]`: result PASS on current HEAD data; a negative test (registering 66103) FAILs as intended. Checks: names/levels verbatim vs class-PGL-MNK.json, embedded definition == definitions-e25d.json (drift detector), blockers == capability gap vs served set (event_flow.py SUPPORTED_CAPABILITIES AND ClientQuests.cs FrontServedCapabilities, both = cutscene, guild-join, hand-over, scene-zone-move), reward actions agree with evidence/jobs/quest-locked-actions.json, register lists only quests with no gap/gate and previous quests playable or registered, register/held partition.
- Switches: none. Files are inert (not in playable.json, no loader reads the folder). Integrator: add a register entry only after the checker passes it. Generator (not in patch): `work/e27/lanes/job-MNK/build_job_mnk.py`.

## Chain inventory (MEASURED: class-PGL-MNK.json client-sheet rows; coverage-arr-e25d.json; definitions-e25d.json gates)
Job unlock = 66597 (MEASURED: data/story/jobquests/MNK.json classJob.unlockQuestId 66597; reward otherReward 武僧之證 id 11, soul crystal item 4543). Level here = quest Level column.

| id | TC name | Lv | issuer -> receiver | prev (all) | steps | quest battle | rewards | missing capabilities | other gates |
|---|---|---|---|---|---|---|---|---|---|
| 66098 | 點燃鬥魂 | 20 | (class file) | 66094 | accept, talk, kill x7 (no BNpcName), deliver-item, talk, quest-battle, report | QB 31 | none granting actions | event-enemies, quest-battle (hand-over, scene-zone-move served) | kill BNpcBase 139 no BNpcName; steps with no scene mapping |
| 66102 | 烈火光明星，馳騁奔流星 | 25 | | 66098 | accept, talk, talk, interact-eobj, talk, quest-battle, report | QB 32 | | eobj-interact, quest-battle | order-dp step; unmapped step |
| 66103 | 拳聖 | 30 | 哈蒙 (terr 130) -> 哈蒙 | 66102 | accept; talk 哈蒙 (遺忘綠洲, terr 146); kill 沙蠕蟲 (BNpcName 290) x1; talk 哈蒙; talk 維格法爾 (terr 130); quest-battle x2; report 哈蒙 | QB 33 (terr 261), QB 34 | 白鋼爪; choice 巨蟾蜍革皮甲/白鋼角盔/巨蟾蜍革護臂/巨蟾蜍革腿甲靴/亞拉戈銀幣; expFactor 400 | quest-battle | QB 34 no entry interaction aligned; order-dp; unmapped step |
| 66597 | 亡國的雷鳴 | 30 | 伽伽魯納 (130) -> 艾里克 (131) | 66103, 66049 青葉的思考 (MSQ Lv20) | accept; talk 艾里克; interact-eobj 指定地點 (2002439); interact-eobj 乙太測量儀 (2002440); quest-battle; report 艾里克 | QB 70 (terr 314), entry scene 5 | **地烈勁 (70)**, 武僧之證 (job unlock), expFactor 400 | eobj-interact, quest-battle | entry only order-dp; steps 2,3 order-dp; scene 10 unassigned |
| 66598 | 藍色的戰場 | 35 | 艾里克 (131) -> 艾里克 | 66597 | accept; kill x4 (event enemies at 指定地點 in 鮮血濱); interact-eobj 乙太測量儀; report | none | **輕身步法 (25762)**, expFactor 400 | eobj-interact, event-enemies | step 2 order-dp; scene 6 unassigned; kill BNpcName null |
| 66599 | 不和的旋律 | 40 | 艾里克 -> 艾里克 | 66598 | accept; talk 維達蓋爾特 (146); kill x4 (蛇蛻林); interact-eobj; report (2 items) | none; cutscene 339 (scene 7, jobmnk00020) | **空鳴拳 (25763)**; 空鳴鬥氣 (36941) per jobQuest.unlockActions | eobj-interact, event-enemies | step 3 order-dp; scenes 7,8 unassigned |
| 66600 | 脈輪的波紋 | 45 | 艾里克 -> 艾里克 | 66599 | accept; kill x7 (百靈啼); interact-eobj (terr 152); report | none | **四面腳 (16473)**, expFactor 200 | eobj-interact, event-enemies | step 2 order-dp; scene 6 unassigned |
| 66601 | 無明的內地 | 45 | 艾里克 -> 艾里克 | 66600 | accept; talk 維達蓋爾特; interact-eobj 贓物木箱 x3 (浪人墳, 焚者群落, 艾瑪姬娜秘銀廢礦); talk; kill (BNpcBase 348, 81, 345 near 盧恩族商人, terr 135); talk x2; report | none | none (expFactor 200) | eobj-interact, event-enemies | BNpcBase 348/81/345 no BNpcName; K2 kill requirement OPEN; steps 2,5 order-dp |
| 66602 | 廢王的回歸 | 50 | 艾里克 -> 維達蓋爾特 (156) | 66601 | accept; enter-area (銀淚湖北岸); quest-battle; report | QB 71 (terr 315, boss BNpcBase 1600 row) | **震腳 (69)**, 昭武鬥服, 泰武裝備箱（品級90）, expFactor 400 | eobj-interact (enter-area), quest-battle | entry only order-dp; scene 11 unassigned |
| 66657 | 復甦的上古武器（釋法來） | 50 | 蓋羅爾特 (154) -> 蓋羅爾特 | 66602, 66241 傳說中的武器工匠 | 20 steps: eobj, 7 deliver-item, 6 instance-entry (死化奇美拉討伐戰, 邪教駐地無限城古堡, 海德拉討伐戰, 真 伊弗利特/迦樓羅/泰坦殲滅戰), kill 不悔槍兵/不悔拳手/不悔弓手, talks | none | 釋法來 (weapon), expFactor 0 | eobj-interact, hand-over(served), instance-duty | steps order-dp; scenes 11,12,13,16,19,21,25 unassigned; story reading: instance territories not built |
| 67562 | 全新的脈輪 | 50 | 艾里克 -> 維達蓋爾特 (156) | 66602, 65964 希望的燈火 (MSQ Lv50) | accept; talks (維達蓋爾特, 德・杰恩茶, 奧・夏可哈); kill x2 events (BNpcBase 777 no BNpcName); report | none | gil 1018, expFactor 400 | event-enemies | kill K2 OPEN; scene 6 unassigned; BNpcBase 777 no BNpcName |

Prerequisite MSQ/other quests (not in this lane's files): 66049 青葉的思考 (Lv20, coverage data-ready:cutscene, held), 65964 希望的燈火 (Lv50, listed-held:cutscene), 66241 傳說中的武器工匠 (name only from the class file's previousQuests; no record/level found locally: OPEN).
Details per quest are in each file's `inventory` and `blockers`; the table abbreviates (e.g. quest-battle placement, Level rows, ToDo texts).

## Exact blockers (summary)
1. `eobj-interact` not served by front (event_flow.py:374; ClientQuests.cs:101). Needed by 66102, 66597-66602, 66657.
2. `quest-battle` not served: 66098, 66102, 66103, 66597, 66602. Battle schedule, waves, win/lose and timer are not in any local source (class-file completeness; quest-lock-interim 'missing'). Entry interaction for QB 34 (66103) not aligned; QB 70/71 entry only order-dp.
3. `event-enemies`: 66098, 66598-66601, 67562. Kill rows have BNpcName null; 66601 (BNpcBase 348, 81, 345), 67562 (777), 66098 (139) have no BNpcName candidate; per AGENTS.md, no name may be invented, so these stay closed.
4. `instance-duty`: 66657.
5. Scene dispatch is order-dp or unmapped for every quest in the chain (each file lists the scene numbers); first measurement in the client is required.
6. Reward gap in the playable shape: `definition.rewards` carries only gil/items/expFactor. The granted actions (地烈勁, 輕身步法, 空鳴拳, 空鳴鬥氣, 四面腳, 震腳), the job unlock and 武僧之證 (66597) live in `inventory.rewards`/`jobQuest`. I found no src consumer of unlocksJob/jobCertificate/otherReward (grep of src/*.cs: only mount unlock hits). INFERRED: job change on this route needs a rule that reads it.
7. Quest-lock interplay (MEASURED evidence/jobs/quest-lock-interim.json): only 66597 and 66600 are in the interim list (treated complete because unplayable); 66598, 66599, 66602 are not, and their actions (輕身步法, 空鳴拳, 空鳴鬥氣, 震腳) have no catalog ability (quest-locked-actions.json catalogAbilities []). Whether the locks of 66598/66599/66602 should join the interim list is an integrator decision.

## Evidence labels
MEASURED: names, levels, NPCs, positions, rewards, actions, gates, coverage, capability sets (cited files above). INFERRED: item 6 consumer absence (grep only), the `needs` texts for capabilities (taken from E24 builder comments in work/e24/quest-tools/build_playable_general.py, may be stale after E26/E27 work such as work/e26/specs/wp-quest-battle.md). OPEN: 66241 name/level source, all BNpcName bindings above, battle behaviour, live behaviour of everything.

## Ran / not run
Ran: venv python `-I -B -X utf8` generator and checker (PASS), a negative checker test in a scratch dir, `git apply --check` on the patch (OK). Not run: .NET, any server/front, client, run-suites. Questions for a live session: which scene the client plays for the EObj interactions (指定地點 2002439, 乙太測量儀 2002440, 贓物木箱), the QB 70/71 entry flow, and whether the Lv30 job-unlock scene (66597 scene 9 reward) shows the 武僧之證 grant.

## FINAL pass
FINAL pass 2026-12-12: see FINAL/READY.md. The patch is unchanged. FrontServedCapabilities is at ClientQuests.cs:105 (the :101 reference above is stale). Checker PASS after a real apply in scratch.
