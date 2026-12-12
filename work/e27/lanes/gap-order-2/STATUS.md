# Lane gap-order-2 - STATUS

Work list: `work/codex/arr-base/quest-status.json`, group ORDER-ONLY MAPPING (reason contains `order-dp` / `order alone`; same filter and 173 entries as the sibling lane gap-order-1), sorted by quest id, slice 2 of 6 (index % 6 == 1) = **29 quests**. Patch: `gap-order-2.patch` (5 new files under `data/original-client/quests/e27-gap-order-2/`, HEAD 1d5c77b). `git apply --check` from the repo root: **passes**.

**Tally: 1 pinned and gate-cleared (65637, SOLE), 1 partial (66337: step 4 pinned by the speaker join, step 1 open), 1 scene-immaterial / head OPEN (66392), 11 covered by other lanes and skipped (findings noted only), 15 open with a live measurement. 0 playable: every pinned quest still has other blockers (column last). Nothing was run in the client or against any server; every label is static.**

## What the patch adds (all new files, one folder)
- `scenes/65637.json`, `scenes/66337.json`: copy of the repo scene map `scenes/<id>.json`; pinned interactions go `order-dp` -> `order-exact` (basis `e27gap2:<RULE>`, fields `e27GapOrder2`, `e27GapOrder2Previous`), `readiness` recomputed. Head scenes, actors and roles unchanged: a pin only confirms the DP's own choice.
- `register.json`: all 29 entries (result, findings, immaterial candidates, readiness before/after, other blockers copied from the work list, `liveMeasurement`).
- `build_gap_order_2.py` (generator, writes only to `--out`; `--validate` reproduces the NAMEORD check) and `check_gap_order_2.py` (checker).
No `supplements/`: quests that another lane already carries a definition record for are skipped (11): 65607 job-BRD, 65855 class-MRD+job-WAR, 65974 class-LNC, 66090 class-PGL (blocker record), 66591 job-PLD, 66601 job-MNK, 66612 job-BLM+duty-2, 66621 job-BRD, 66655 job-WAR, 66661 job-BRD, 67207 job-SCH. My findings for them are in their register entries as text. Notable: 66601 seq 5 盧恩族商人 -> scene 18 (NAMEORD) for lane job-MNK. The other 18 quests are only mentioned as blocked in msq-a/b/c lists (no definition).

## Rules (what counts as static evidence)
The map already uses `SEQ_x_ACTORk` defines and the event-order rule (work/e25c/tools/scene_event_order.py); these interactions are what they left.
- **SOLE** (MEASURED-static, counts): the script has one scene and the map one interaction. 65637: scene 0 (guild-join dialogue), no other scene exists.
- **NAMEORD** (INFERRED): for one actor name, the events (distinct seq, actor id, no two on the same seq) and the talk scenes spoken only by that name's speaker keys are equally many; pair in seq order. Speaker key -> name = the decoded script's `speakers` join, or elimination (one unresolved key, one remaining candidate). `build_gap_order_2.py --validate` (anchors ignored by the rule, compared afterwards, all 521 maps): **214 groups agree, 1 disagrees (66057 希德)**; 11 order-dp events sit in agreeing groups. Applied: 66337 seq 4 于爾桑代爾 -> scene 5; (66601 seq 5 -> scene 18, covered).
- **NOOP** (INFERRED, **not a pin**): all candidate handlers for the interaction are return-only in the decoded script (every scene of the interaction, and every unclaimed scene between the nearest earlier- and later-seq confident anchors). So the scene is immaterial, but the head is OPEN: pools are twice the object count (e.g. 10 scenes for 5 coins), the same two-scenes-per-object layout as the 試煉之岩 pairs, so the DP head may not be the real head. Confidence stays `order-dp`; the register records `candidateScenes`. Found for: 66392 (3 spots, candidates 2-7), covered: 66090 (5 coins), 66601 (3 crates), 66655/66661 (chest), 67207 (seal wedge).
Gate reproduction: my recomputation of `stepsWithOrderDpOnly` equalled the stored value for all 29 quests before any pin.

## Per-quest result
| quest | result | pins seq/actor RULE->head | immaterial (NOOP) seq/actor candidates | order-dp steps before -> after | covered-by / other blockers (work list) |
|---|---|---|---|---|---|
| 65589 第四分隊的危機 | open | - | - | [5] -> [5] | - / steps [2] have no scene mapping; kill: event enemies + talk target (K2): kill requirement OPEN; kill target BNpcBase 3566 has no BNpcName |
| 65607 霧中的歧路 | covered-skipped | - | - | [4] -> [4] | job-BRD / - |
| 65637 如何加入雙劍士行會 | scene-gate-cleared | 0/1009944 SOLE->0 | - | [0] -> [] | - / - |
| 65684 不動搖的決意 | open | - | - | [2, 4] -> [2, 4] | - / steps [5] have no scene mapping; kill target BNpcBase 2864 has no BNpcName; kill target BNpcBase 2865 has no BNpcName; kill target BNpcBase  |
| 65751 朧與鴉 | open | - | - | [1, 3] -> [1, 3] | - / steps [5] have no scene mapping |
| 65798 箭雨中的勝機 | open | - | - | [2] -> [2] | - / steps [4] have no scene mapping |
| 65855 斬斷宿怨之日 | covered-skipped | - | - | [1, 2, 6] -> [1, 2, 6] | class-MRD, job-WAR / kill target BNpcBase 9 has no BNpcName |
| 65886 狂猛之危 | open | - | - | [2, 3] -> [2, 3] | - / quest battle 40: no entry interaction aligned |
| 65939 燈塔異狀 | open | - | - | [1, 2] -> [1, 2] | - / - |
| 65974 功勳卓越之人 | covered-skipped | - | - | [1, 3, 5, 7, 10] -> [1, 3, 5, 7, 10] | class-LNC / - |
| 65994 淒慘的臨檢戰術 | open | - | - | [1, 3] -> [1, 3] | - / kill target BNpcBase 317 has no BNpcName; kill target BNpcBase 318 has no BNpcName; kill: event enemies + talk target (K2): kill requirement |
| 66043 海都與沙都 | open | - | - | [1, 2, 4, 5, 6, 8] -> [1, 2, 4, 5, 6, 8] | - / - |
| 66090 堅若磐石 | covered-skipped | - | 1/2001280 cand [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; 1/2001281 cand [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; 1/2001282 cand [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; 1/2001283 cand [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; 1/2001285 cand [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] | [1] -> [1] | class-PGL (blocker record) / - |
| 66157 同謀之影 | open | - | - | [1] -> [1] | - / kill: event enemies + talk target (K2): kill requirement OPEN |
| 66237 我的專屬陸行鳥（黑渦團） | open | - | - | [2] -> [2] | - / not an MSQ or class/job quest (groups ['unlock:mounts']); grand company requirement |
| 66337 達爾坦庫爾家的悲劇 | partial | 4/1006263 NAMEORD->5 | - | [1, 4] -> [1] | - / - |
| 66392 口哨隨風 | scene-immaterial-head-open | - | 1/2002083 cand [2, 3, 4, 5, 6, 7]; 1/2002084 cand [2, 3, 4, 5, 6, 7]; 1/2002085 cand [2, 3, 4, 5, 6, 7] | [1] -> [1] | - / - |
| 66457 獻給親愛的戰友 | open | - | - | [1] -> [1] | - / not an MSQ or class/job quest (groups ['unlock:dungeon-unlock']) |
| 66503 瘋狂的歌聲 | open | - | - | [1, 2, 4] -> [1, 2, 4] | - / - |
| 66541 魔導兵器所見之夢 | open | - | - | [10] -> [10] | - / - |
| 66591 自由騎士的誓約 | covered-skipped | - | - | [3] -> [3] | job-PLD / event enemy BNpcBase 18: name inferred, spawn membership and trigger unverified; event enemy BNpcBase 19: name inferred, spawn membership an |
| 66601 無明的內地 | covered-skipped | 5/1007877 NAMEORD->18 | 2/2002447 cand [3, 4, 5, 6, 7, 8]; 2/2002448 cand [3, 4, 5, 6, 7, 8]; 2/2002548 cand [3, 4, 5, 6, 7, 8]; 4/2002559 cand [12, 13, 14, 16, 17] | [2, 5] -> [2] | job-MNK / kill target BNpcBase 348 has no BNpcName; kill target BNpcBase 81 has no BNpcName; kill target BNpcBase 345 has no BNpcName; kill: event ene |
| 66612 勸誘的迷霧，陰沉的門扉 | covered-skipped | - | - | [1, 2, 3] -> [1, 2, 3] | job-BLM, duty-2 / - |
| 66621 詩與弓交織的旋律 | covered-skipped | - | - | [2, 3, 4] -> [2, 3, 4] | job-BRD / - |
| 66655 復甦的上古武器（勇悍斧） | covered-skipped | - | 1/2002491 cand [2, 3] | [1] -> [1] | job-WAR / - |
| 66661 復甦的上古武器（月神之弓） | covered-skipped | - | 1/2002497 cand [2, 3] | [1] -> [1] | job-BRD / - |
| 66894 逝於海中的生命 | open | - | - | [1] -> [1] | - / steps [3] have no scene mapping |
| 67207 再會石綠湖 | covered-skipped | - | 3/2005519 cand [10, 11] | [3] -> [3] | job-SCH / - |
| 69419 手握武器的人們 | open | - | - | [2] -> [2] | - / kill: event enemies + talk target (K2): kill requirement OPEN |
Labels: SOLE = MEASURED-static (counts); NAMEORD, NOOP = INFERRED; names = MEASURED (checker reads Quest Name, ENpcResident Singular, EObjName from the installed TC sheets for every entry and every actor id in findings and measurements); remaining order-dp = OPEN.
Other blockers of the pinned quests are untouched: 65637 and 66337 per the work list column (66337 also needs the instance entry via eobj/duty).

## Shortest live measurement for what is still open
Per step: reach it, use the listed actor once, write down which scene plays (first dialogue line, cutscene or nothing). The DP column is only the DP's guess; rows tagged "speaker does not match actor" have a DP scene spoken by a different name, so do not take it as an expectation, just record. Rows tagged immaterial: use the object once, no text/cutscene should appear and the ToDo count should tick. Several actors of one step can be measured in one visit.
- 65589 step 5 (talk): 阿麗亞娜 1009112 -> DP [39] (first line: 等你好久了！ / 負傷的同伴已經平安)
- 65607 step 4 (talk): 蕾伊・阿里亞珀 1000534 -> DP [5, 7] (first line: 等一下！這個冒險者不是敵人！)
- 65684 step 2 (deliver-item): 黑市商人 1010252 -> DP [18, 19] (first line: 這不是盜賊<08>嗎？ / 我的護衛)
- 65684 step 4 (talk): 維・凱碧 1010251 -> DP [38] (first line: 你是來幫我的？我一個人也能…… / )
- 65751 step 1 (interact-eobj): 東方木人 2004928 -> DP [3] (first line: 立著東方風的木人……); 東方木人 2004928 -> DP [4] (no dialogue; calls: none)
- 65751 step 3 (interact-eobj): 東方木人 2004929 -> DP [13] (first line: 立著東方風的木人……); 東方木人 2004929 -> DP [14] (no dialogue; calls: none)
- 65798 step 2 (talk): 負傷的劍術士 1004224 -> DP [15] (first line: 謝謝你救了我。 / 看來我的劍術還差)
- 65855 step 1 (talk): 西蓋爾德 1002115 -> DP [2] (first line: 啊……<08>……你來啦…… / 離)
- 65855 step 2 (talk): 索爾克維布 1002686 -> DP [3] (first line: 聽說庫加塔出現了。 / 我可不能看你); 布倫巴爾 1002713 -> DP [4] (first line: 或許你覺得有點多管閒事吧…… / 不)
- 65855 step 6 (interact-eobj): 翻倒的貨車 2000299 -> DP [15] (first line: 察覺到了敵人的氣息！)
- 65886 step 2 (talk): 生氣的商人 1002300 -> DP [3] (first line: 我、我知道你沒幹什麼壞事啦…… / ); 生氣的商人 1002300 -> DP [4] (first line: 喂！乙太藥小偷！ / 打算什麼時候把); 憤怒的商人 1002301 -> DP [5] (first line: 喂！你若不是趁火打劫的小偷， / 就); 憤怒的商人 1002301 -> DP [6] (first line: ……我也不想對你發火啊。 / 都怪那) ...
- 65886 step 3 (talk): 可可貝吉 1001711 -> DP [9] (first line: ……這、這樣。想喝乙太藥想到哭嗎。 )
- 65939 step 1 (talk): 康希斯 1003246 -> DP [1] (first line: ……是黃衫隊讓你來的？ / 哼，是想)
- 65939 step 2 (interact-eobj): 指定地點 2001260 -> DP [2] (no dialogue; calls: Inventory); 指定地點 2001260 -> DP [6] (first line: 察覺到了敵人的氣息！)
- 65974 step 1 (talk): 馬泰奧米 1000756 -> DP [1] (first line: 你就是傳聞中的那個槍術士吧。 / 我)
- 65974 step 3 (talk): 馬泰奧米 1000756 -> DP [14] (first line: 你回來了啊。 / 我見識到了你出色的)
- 65974 step 5 (interact-eobj): 米斯塔爾之槍 2000921 -> DP [16] (no dialogue; calls: Inventory); 米斯塔爾之槍 2000921 -> DP [18] (no dialogue; calls: none)
- 65974 step 7 (talk): 沃克萊爾 1002815 -> DP [20] (first line: 你就是那個冒險者啊。 / 我叫沃克萊)
- 65974 step 10 (talk): 沃克萊爾 1002815 -> DP [29] (first line: 你毫不動搖地面對紅氣球怪的火炎，並戰)
- 65994 step 1 (talk): 克・莉霞 1005208 -> DP [2] (first line: 現在開始執行作戰行動。 / 你去找碼)
- 65994 step 3 (talk): 臨檢小艇的艇長 1005211 -> DP [12] (first line: ……看來已經沒有可疑的傢伙了。 / )
- 66043 step 1 (talk): 繆恩 1000100 -> DP [3] (no dialogue; calls: CloseHowTo)
- 66043 step 2 (talk): 利翁內萊 1000106 -> DP [4] (first line: 這裡是高風飛行社， / 此處是搭乘前)
- 66043 step 4 (talk): 黑渦團儀仗兵 1002693 -> DP [14] (first line: <29>大人！ / 您做好準備了嗎？)
- 66043 step 5 (investigate): 贊特海爾 1001029 -> DP [22] (first line: <29>大人！ / 您做好準備了嗎？)
- 66043 step 6 (talk): 黎・諾芙蘿 1002695 -> DP [27] (no dialogue; calls: CloseHowTo)
- 66043 step 8 (talk): 不滅隊儀仗兵 1004336 -> DP [36] (first line: 您是來自格里達尼亞的使者吧！ / 歡)
- 66090 step 1 (interact-eobj): 古舊金幣 2001280 -> DP [1] (no dialogue; calls: none) [immaterial: no text expected]; 古舊金幣 2001281 -> DP [2] (no dialogue; calls: none) [immaterial: no text expected]; 古舊金幣 2001282 -> DP [8] (no dialogue; calls: none) [immaterial: no text expected]; 古舊金幣 2001283 -> DP [9] (no dialogue; calls: none) [immaterial: no text expected] ...
- 66157 step 1 (talk): 衣衫襤褸的少年 1003976 -> DP [2] (first line: ……你、你是冒險者對不對？拜託你救人)
- 66237 step 2 (talk): 陸行鳥 1006002 -> DP [4] (first line: 咕哎！)
- 66337 step 1 (interact-eobj): 莊園大門 2001999 -> DP [3] (no dialogue; calls: ScreenImag)
- 66392 step 1 (interact-eobj): 指定地點 2002083 -> DP [2] (no dialogue; calls: none) [immaterial: no text expected]; 指定地點 2002084 -> DP [3] (no dialogue; calls: none) [immaterial: no text expected]; 指定地點 2002085 -> DP [7] (no dialogue; calls: none) [immaterial: no text expected]
- 66457 step 1 (interact-eobj): 指定地點 2001019 -> DP [2] (no dialogue; calls: Inventory); 指定地點 2001019 -> DP [5] (no dialogue; calls: none)
- 66503 step 1 (talk): 彌彌德亞 1006507 -> DP [2] (first line: 是<29>啊。 / 島上的情況如何？)
- 66503 step 2 (talk): 彌彌德亞 1007716 -> DP [3, 9] (first line: 我在海岸上準備了篝火，你在那裡稍稍觀)
- 66503 step 4 (talk): 彌彌德亞 1007716 -> DP [15] (first line: 幹得漂亮，<29>！ / 但讓那傢伙)
- 66541 step 10 (talk): 畢格斯 1006560 -> DP [43, 44] (first line: ……)
- 66591 step 3 (interact-eobj): 篝火鐵籠 2002345 -> DP [5] (no dialogue; calls: Inventory); 篝火鐵籠 2002345 -> DP [6] (no dialogue; calls: Inventory)
- 66601 step 2 (interact-eobj): 贓物木箱 2002548 -> DP [3] (no dialogue; calls: none) [immaterial: no text expected]; 贓物木箱 2002447 -> DP [4] (no dialogue; calls: none) [immaterial: no text expected]; 贓物木箱 2002448 -> DP [5] (no dialogue; calls: none) [immaterial: no text expected]
- 66612 step 1 (interact-eobj): 長滿苔蘚的石碑 2002433 -> DP [3] (first line: 佇立著長滿苔蘚的石塔。)
- 66612 step 2 (talk): 第269團募緣修士 韃札 1007866 -> DP [4] (first line: 成功啦 <29>！ / 成功驅散 妖)
- 66612 step 3 (talk): 德佐爾・梅羅克 1007867 -> DP [5] (first line: 成功了啊！ / 你身上的妖霧已經完全)
- 66621 step 2 (talk): 普庫諾・珀奇 1007834 -> DP [3] (first line: 咕波！ / 咕波、咕波、咕波、咕波、)
- 66621 step 3 (interact-eobj): 被盜的貨箱 2002364 -> DP [6] (first line: 盜賊逃到枯葉堆了咕波， / 請你去那) [speaker does not match actor]
- 66621 step 4 (investigate): 普庫諾・珀奇 1007834 -> DP [11] (first line: 學會了新職業！ / 透過裝備領取的靈)
- 66655 step 1 (interact-eobj): 寶箱 2002491 -> DP [3] (no dialogue; calls: none) [immaterial: no text expected]
- 66661 step 1 (interact-eobj): 寶箱 2002497 -> DP [3] (no dialogue; calls: none) [immaterial: no text expected]
- 66894 step 1 (talk): 黑渦團二等甲兵 1008683 -> DP [2] (first line: 呃……誰……誰來救救我…… / 我被) [speaker does not match actor]; 黑渦團二等甲兵 1008683 -> DP [3] (first line: 啊……得救了，謝謝你。 / 法爾克布) [speaker does not match actor]
- 67207 step 3 (interact-eobj): 封印楔石 2005519 -> DP [11] (no dialogue; calls: none) [immaterial: no text expected]
- 69419 step 2 (talk): 難民風貌的男人 1009050 -> DP [9] (no dialogue; calls: LogMessage)
Notes: 66337 step 1 (莊園大門 EObj 2001999): candidates are scene 3 (dungeon-unlock ScreenImage + LogMessageContentOpen) and return-only scene 2; watch whether the unlock image shows on touching the gate or only on entering the duty. 66457 step 1 (指定地點 EObj 2001019, two rows at seq 1 plus one at 255): the only non-empty candidate is scene 2 (Inventory(True)); watch which use yields the event item. Quest-battle entries (65607, 65751, 65798, 65855, 65994, 66503, 66541, 66612 "entry only at order-dp"; 65886 "no entry interaction aligned") are a separate blocker this lane did not touch.

## What I ran
Python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8; scratch dir outside the repo. Read-only inputs: scene maps, data/story/scenes, work/quest-data/cache/records.json (untracked cache; the generator embeds the step targets in each output file, the checker does not need it), TC sheets through tools/story/_msq_schema.py (Quest schema from state/test-work/story-schemas).
- `build_gap_order_2.py --repo <repo> --out <scratch>`: 29 quests, 2 scene files + register.
- `build_gap_order_2.py --validate`: 214 agree / 1 disagree.
- `check_gap_order_2.py --repo <repo>` run from the patch applied into an empty directory: 2 scene files, 29 register entries, 0 errors. Negative run (mutated quest name, actor name in a measurement row, emptied measurement list, earlier also a head scene / readiness / actor name in scene files): errors reported for each.
- `git apply --check` from the repo root and `git apply` into an empty dir: pass, no whitespace warnings (LF).
Not run: dotnet, front tests, the game, any server. Not claimed: any client behaviour.

## Caveats
- The scratchpad directory is shared between lanes: early on I wrote helper files there under generic names (dump.py, rule.py, solve.py, ...) before moving to a private subfolder, so another lane's same-named file may have been overwritten. Nothing in the repo was touched.
- The generator reads an untracked cache (records.json) and the work list; both are inputs only.
