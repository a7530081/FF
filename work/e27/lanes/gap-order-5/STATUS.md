# e27 lane gap-order-5 (ORDER-ONLY scene-to-step mapping, slice 5 of 6)

Patch lane. ENGINEERING CHECK ONLY: nothing was run in the client or against a server; main tree untouched except this folder.

## Result
- Slice (MEASURED, quest-status.json): entries whose `reason` contains `order-dp` / `order alone` = 173, sorted by id, index % 6 == 4 -> 29 quests. The 19 entries "等實機 / 場景排序" are not in that set (they are 等實機, not OPEN) and were left out.
- 15 of the 29 are already covered by another lane's definition file (parsed from `diff --git a/data/original-client/quests/e27-*/<id>.json` headers in `work/e27/lanes/*/*.patch`; no register.json exists on disk): 65613 (gap-data-5), 65849 (class-MRD), 65889 (job-BLM, duty-2), 66103 (class-PGL, job-MNK), 66422 + 66477 (gap-cap-4), 66586 (job-WAR), 66598 (job-MNK), 66609 (job-BLM, duty-2), 66617 (job-WHM), 66634 (job-SCH), 66726 (gap-data-1, gap-data-4), 67060 (gap-unlock-1), 69398 (gap-cap-4, gap-data-4), 70127 (gap-cap-4, gap-data-3). Not re-done.
- Remaining 14 quests: **0 fully resolved, 3 partial, 11 still open**. 38 of 115 order-dp rows are pinned: 65771 3/6, 65960 6/7, 66064 29/33. A quest counts as resolved only when every order-dp row is uniquely pinned, so none does; every quest also keeps its other gates and stays closed.

## What the patch adds (new files only, `git apply --check` passes at HEAD a833cd8 + writer's uncommitted edits)
`gap-order-5.patch` -> `data/original-client/quests/e27-gap-order-5/`: `register.json` (per-quest/per-row result, candidate scenes with their first visible line, solver counts, covered list), `65771.json`, `65960.json`, `66064.json` (= definitions-e25d record with only the pinned interactions replaced: `confidence: e27-static-pin`, `e27Previous`, `e27Basis`; `gates` keep the order-dp text for the sequences still open; `sceneDispatch: incomplete`), `scenes/<id>.json` (scene map with the same pins), `check_gap_order5.py` (checker). Inert data, nothing registers or loads it; `e27-static-pin` is a new confidence label the integrator must map (suggest rank of order-exact only after a live pass). No shared list, index or playable.json is touched.
Lane folder: `solve_order.py` (solver), `validate_loo.py` + `validate_loo.json` (validation), `build_lane.py` (rebuilds the data files into `--out`), `make_patch.py`, the patch.

## Method (what the evidence is)
- MEASURED script facts (data/story/scenes/<id>.json): the IsAcceptEvent chain (event order), which speaker key each scene's `Talk(target,...)` uses, scene bodies (empty handler, SystemTalk, Inventory, NpcTrade, YesNoQuestBattle, cutscene), SEQ_ defines. Anchors = existing structure/join/define rows (work/e25c/tools/scene_event_order.py, imported read-only).
- INFERRED rules (solve_order.py docstring): K1 events take strictly increasing scene units; K2 one actor keeps one speaker key, different-name actors never share a key; K3 EObj events never take a scene where an actor talks to the player, an ACTOR event on an empty handler is allowed but the minimum-cost assignments are kept; K4 every unit with a Talk(target) speaker is owned by some event. A row is PINNED only if every kept assignment gives it the same head (strict tier).
- Tier P2 (also keep the assignment owning the fewest empty handlers) is NOT used for pins: in 65771 the pairs (10,11), (15,16), (18,19) are an empty handler followed by the SystemTalk scene of the same EObj, so the empty handler may be part of the event. P2 results are only recorded as `preferredByP2` in register.json.
- Validation (leave-one-out over join/structure rows of all quests, `validate_loo.json`, in-sample, talk rows only): 1109 rows tested; strict pinned 702 -> 692 right, 10 wrong (98.6%); 230 no solution (K1-K4 contradictory), 76 search budget hit, 95 left open (5 of them without the truth among candidates). 7 of the 10 misses are sequence-255 events, 3 are seq 1-2 talk rows. Consistency with existing order-exact rows: 639 equal, 2 differ (66280, 66897), 207 not pinned. EObj events are not covered by the leave-one-out (they have no join rows): their pins rest on K1/K3 and the order-exact consistency only.
- Row counts per tier: pinned rows with an ACTOR event on a content-free handler (the minimum-cost case) are listed with `candidates` in register.json; they are the least certain pins.

## Per-quest table (14 quests; rows = order-dp interaction rows)
| quest | rows pinned/total | result | other gates (verbatim reason) |
|---|---|---|---|
| 65604 西爾瓦爾的弓術訓練 | 0/17 | OPEN | quest battle 6 entry, EObj unplaced (class-ARC lane) |
| 65670 蕾伊・阿里亞珀的弓術訓練 | 0/16 | OPEN | EObj unplaced |
| 65711 尋找測量器材 | 0/4 | OPEN | - |
| 65771 主與僕 | 3/6 | PARTIAL: s2 ACTOR4 朧 -> 8, s3 ACTOR2 穆魯法・凱魯法 -> 13, s3 ACTOR5 吉爾平 -> 14 | - |
| 65883 迫近之危 | 0/4 | OPEN | - |
| 65960 乙太學者的再次調查 | 6/7 | PARTIAL: s1 ACTOR1 -> 2, s2 ACTOR1 -> 5, s255 ACTOR3/4/5/6 -> 7/8/9/10 | - |
| 65991 創造現實的魔紋 | 0/4 | OPEN | kill target BNpcBase 39 has no BNpcName |
| 66002 倒賣的疑惑 | 0/13 | OPEN (no assignment under K1-K4) | kill: event enemies + talk target (K2) |
| 66064 海都與森都 | 29/33 | PARTIAL | - |
| 66217 前行之路（黑渦團） | 0/3 | OPEN | quest battle (entry scene 6 is a battle-prompt unit) |
| 66251 初次接觸 | 0/1 | OPEN (no assignment under K1-K4) | - |
| 66358 蟲肉很美味 | 0/3 | OPEN | - |
| 66519 重振旗鼓 | 0/3 | OPEN (no assignment even without K4) | steps [1] have no scene mapping |
| 66658 復甦的上古武器（穿心槍蓋博爾格） | 0/1 | OPEN | - |
66064 holds 29 of the 38 pins; 22 of them differ from the old DP head. The 66064 sequence-255 duplicate listener rows (two rows per actor) pin to the same scene.

## Shortest live measurement for the open rows (what to watch; script bodies are MEASURED, nothing was seen live)
Needs only the play-through of the quest step with the server logging the scene id it sends in EventPlay and whether EventFinish returns.
- 65604 / 65670 seq 2 (8 弓術用的靶子 x 2 rows each, scenes 2-25 all identical empty handlers, search budget exceeded): nothing visible differs; per target send the first unused scene of the block and watch EventFinish and the UI8 counter. Needs EObj placement first.
- 65604 seq 4 指定地點 [27, 29]: both empty; 28 is the YesNoQuestBattle prompt (entry), watch which of them the prompt follows.
- 65711 seq 1 four pick-ups, candidates [1,2] [2,3] [3,4] [4,91], all empty handlers: nothing visible; watch the item/counter after each pick-up.
- 65771 seq 3 EOBJECT0 [10,11], seq 4 EOBJECT1 [15,16], seq 5 EOBJECT2 [18,19]: 10/15/18 empty; 11 and 16 show the system line 「看到可疑的身影向西北方去了……」, 19 shows 「看到可疑的身影向東北方去了……」. Watch whether that line appears (and whether the empty scene must be sent first).
- 65883 seq 2 EOBJECT0 (2 rows) candidates 2-5 (2 = Inventory, 5 = ScenarioMessage 「察覺到了敵人的氣息！」), seq 3 EOBJECT1 [3-6], EOBJECT0 [4-7]: watch where the message and the inventory window appear.
- 65960 seq 2 EOBJECT0 指定地點 [3, 4]: 3 empty; 4 is the 12-line investigation scene (庫爾特內 / 兀爾德泉). Watch whether the investigation scene plays when the point is used.
- 65991 seq 3 EOBJECT0/1, seq 4 EOBJECT2/1 (candidates 3-11): scene 4 = ScenarioMessage 「察覺到了敵人的氣息！」, scene 9 = 12-line cutscene 「從你的戰鬥方式上來看…」. Watch which box shows the message / plays the cutscene.
- 66002 (13 rows, K1-K4 contradictory; with K4 off: s1 ACTOR1 -> 1, s2 ACTOR3 -> 5, ACTOR4 -> 6, ACTOR1 -> 7, s3 ACTOR1 [16,18,24] (16 message, 18 「只要你快點救出我的死黨…」, 24 「大家都沒事吧…」), s5 ACTOR5 -> 33): talk to 賽弗林 at seq 3 and read the line.
- 66064 s2 EOBJECT0 [5,6,7], s3 EOBJECT1 飛空艇跳板 [6,7,8], s5 ACTOR5 贊特海爾 [15 cutscene, 16 NpcTrade 「遠道而來的客人啊…」, 18 cutscene], s7 EOBJECT3 飛空艇跳板 [27 cutscene, 28 empty, 29 YesNo 「要乘坐飛空艇嗎？」, 30 cutscene]: watch which of them shows the appraisal / ride prompt.
- 66217 seq 2: ACTOR4 飛空艇乘務員 -> scene 6 is the YesNoQuestBattle prompt (entry owner check, not a talk); EOBJECT0 [16,17,18], EOBJECT1 [17,18,19] all empty.
- 66251 seq 1 ACTOR1 阿姆蘭 [0 offer, 2 five-line talk 「你好像跟霍桑先生學習了很多風精靈族的習俗嘛。」]: talk to 阿姆蘭 at seq 1 and read the first line.
- 66358 seq 2 EOBJECT0 (2 rows) [2 Inventory, 3 empty], seq 3 EOBJECT1 [3,4] empty: watch the inventory window.
- 66519 seq 2 (ACTOR2 雅・修朵拉, EOBJECT0/1): contradictory constraints even without K4, and step 1 has no scene mapping; needs the full seq 1-2 walk with scene ids logged.
- 66658 seq 1 EOBJECT0 寶箱 [2, 3] both empty: nothing visible.

## Ran
`solve_order.py <ids>` (all 14 + diagnostics), `validate_loo.py` (GAP_CAP=1500, GAP_NODES=200000), `build_lane.py --out <scratch>` (GAP_CAP=20000, GAP_NODES=400000), `check_gap_order5.py --lane-dir <scratch>` -> 14 quests, 38 pinned rows, 0 issues (a tampered copy with scene 999 is flagged), `make_patch.py`, `git apply --check gap-order-5.patch` (ok). Python = work/original-client-study/venv, `-I -B -X utf8`. No server, game, installs or downloads.
