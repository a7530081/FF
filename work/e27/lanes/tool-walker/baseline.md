# tool-walker baseline: the 2.0 chain walk against HEAD c40df4f4 (2026-12-13)

**Engineering only.** These are host-protocol results from the real rules host (`Reimagined.OriginalFront`). The host was built from `git archive c40df4f4 src` into a private artifacts path. It was started as a child process with these settings:
- an ephemeral 127.0.0.1 port;
- a temp `--state`;
- profile `live3` (work/e28/live3.md session B switches plus Play-Trial.cmd lines 4-8).

It read data from the main working tree. That tree held the writer's uncommitted data edits as of 02:12-03:08 on 2026-12-13, the run window.

**Nothing here is client behaviour.** The walker bypasses the front's routing, the client's markers and proximity; see the `front` column. Per-quest outcomes after the first break were reached with labelled TEST AIDs. They show only whether the host can process the quest in isolation.

Budgets per class:
- 75 s per kill target species;
- 60 s grind per level gate;
- 60 s quest battle;
- 120 s duty;
- 3300 s wall time per class.

All eight classes ran in parallel. Source of this report: `walk-report.md` of that run. A compact JSON is in `evidence/walk-results-compact.json`.

## Findings in one place (labels: MEASURED = host answer in this run; INFERRED; OPEN)

1. **Limsa start (MRD, ACN): the first MSQ quest is not registered.** The host answers `unknown-quest` to 65643 歡迎來到海洋之都.
   - It is not in `data/original-client/quests/playable.json`: a check of the quests[] ids found it absent.
   - It exists only as `data/original-client/quests/trial/65643.json`, and the live3 `OF_QUEST_TRIAL` list is 65913,66003,66207,69389.
   - So every Limsa quest is normal-flow unreachable from quest 1. MEASURED.
2. **Ul'dah start (GLA, PGL, THM): normal flow works through six quests, then breaks at 66086.**
   - The normal-flow quests: 66130, the city's 冒險者入門 variant, the class quest with real field kills, the guild join, 66131 and 66207.
   - The first break is 66086 大霸王樹下: `battle-enter` is refused with `quest-battle-entry-not-served` under OF_QUEST_BATTLE=prompt. 66079 breaks the same way. MEASURED.
3. **Gridania start (LNC, ARC, CNJ): normal flow works through six quests, then breaks at 65981.**
   - The normal-flow quests: 65575, 冒險者入門, the class quest with kills, the guild join, 65564 and 65737.
   - The first break is 65981 追蹤可疑者: `unknown-quest`, not registered. MEASURED.
4. **Registered:** 117-125 of each class's 265-274 targets.
   - The targets are the msq-arr.json city route plus the class file order.
   - The host completed all but 1-9 registered quests per class with aids (CNJ: 79 completed, because it hit its time limit at Lv49 with 86 targets left).
   - 142-154 targets per class are not registered. MEASURED.
5. **Field kills.** Real kills credit quest counters, but only when the walker does what a client does:
   - it targets a spawned enemy of the step's BNpcName (`player-target`);
   - it answers its own character's `intent` with `confirm` (client-timed casts).

   Without the confirm, THM, CNJ and ACN killed nothing: walker revision 1, 0 deaths in 13 fights each.

   46 kill fights stayed below the ToDo count after 75 s, typically 2/3. The affected quests: 65747, 65912, 66004, 66094, 66310, 66382, 69397, 69400, 69405. MEASURED counters.

   Cause (INFERRED, not checked): the number of living targets of that BNpcName near the point, or the respawn time.
6. **Level gates.**
   - Each class hits 32-34 gates on its way to Lv50.
   - Kills in the 60 s grind windows raised 0-4 levels in total per class.
   - The EXP shortfall summed over all gates is about 75,000-80,000 per class. It is computed with the host's own project rule 100 x Lv (RunService.cs:828), so the size is INFERRED.
   - Quest EXP from the registered quests cannot carry a character through 2.0 without long kill grinding.
   - Every gate was passed with the labelled `setlevel`.
7. **Job change.**
   - GLA, LNC and THM had no soul crystal in the inventory when the first job quest was refused with `class`. That refusal is MEASURED.
   - ACN had item 4550. The walker moved it to Equipped slot 13 with `inv-op move`. The host threw `HANDLE ERROR Stored operation receipt is invalid.` (evidence/host-handle-errors.txt) and sent no inv-result. MEASURED.
   - Job quests 66595, 66608, 67214 and 67636 stay `class`-refused.
8. **Travel (partly a walker limitation, OPEN).**
   - No zone-line path exists in travel/zone-lines.json into the indoor territories 351, 212 and 205, or across the sea (e.g. 212->128, 138->133).
   - Teleport was refused `in-combat` at least 45 times (the top-25 refusal counts).
   - The walker does not use room warps or ferries yet, so those legs used the labelled `travel to`. That is why most later quests show "aid inside the quest: travel to".
9. **Event enemy.** 69389 其名為屈伊伯龍男爵: the step's event enemy has no placement in the loaded catalogue. MEASURED (`event-enemy-without-placement`).

## Summary

| class | targets | registered | reach | done | aided | first normal break | final Lv/job | aids | seconds | abort |
|---|---|---|---|---|---|---|---|---|---|---|
| GLA | 267 | 125 | 7 | 6 | 257 | 66086 大霸王樹下: battle-enter quest-battle-entry-not-served | 50 GLA | 229 | 3237.5 |  |
| PGL | 267 | 125 | 7 | 6 | 258 | 66086 大霸王樹下: battle-enter quest-battle-entry-not-served | 50 PGL | 228 | 3024.6 |  |
| MRD | 265 | 117 | 0 | 0 | 264 | 65643 歡迎來到海洋之都: accept not-registered (host: unknown-quest) | 50 MRD | 238 | 3143.4 |  |
| LNC | 266 | 120 | 6 | 6 | 256 | 65981 追蹤可疑者: accept not-registered (host: unknown-quest) | 50 LNC | 229 | 3184.3 |  |
| ARC | 266 | 119 | 6 | 6 | 257 | 65981 追蹤可疑者: accept not-registered (host: unknown-quest) | 50 ARC | 234 | 3312.5 |  |
| CNJ | 266 | 120 | 6 | 6 | 171 | 65981 追蹤可疑者: accept not-registered (host: unknown-quest) | 49 CNJ | 159 | 3327.7 |  |
| THM | 267 | 125 | 7 | 6 | 257 | 66086 大霸王樹下: battle-enter quest-battle-entry-not-served | 50 THM | 230 | 3144.1 |  |
| ACN | 274 | 120 | 0 | 0 | 271 | 65643 歡迎來到海洋之都: accept not-registered (host: unknown-quest) | 50 ACN | 243 | 3099.6 |  |

Break reasons over all classes (op: host reason):

- accept: not-registered (host: unknown-quest) x1119
- aid: aid inside the quest: travel to (report) x124
- walk: deadline x86
- aid: aid inside the quest: travel to (talk) x48
- kill: not-full-in-budget x46
- aid: aid inside the quest: travel to (talk), travel to (report) x14
- accept: class x13
- accept: alias-taken x8
- aid: aid inside the quest: travel to (after accept 65808), travel to (report) x8
- aid: aid inside the quest: travel to (after accept 66220), travel to (report) x8
- aid: aid inside the quest: travel to (after accept 66283) x8
- aid: aid inside the quest: travel to (after accept 66052), travel to (talk) x8
- aid: aid inside the quest: travel to (after accept 69403) x8
- aid: aid inside the quest: travel to (after accept 66511) x8
- aid: aid inside the quest: travel to (after accept 66711) x7
- aid: aid inside the quest: travel to (after accept 69416) x7
- aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) x7
- aid: aid inside the quest: travel to (after accept 65590) x7
- aid: aid inside the quest: travel to (after accept 65906), travel to (report) x7
- aid: aid inside the quest: travel to (after accept 65961), travel to (report) x7
- battle-enter: quest-battle-entry-not-served x5
- accept: host: class x4
- kill: event-enemy-without-placement x3
- aid: aid inside the quest: travel to (after accept 66177) x3
- aid: aid inside the quest: travel to (after accept 65984) x3
- aid: aid inside the quest: travel to (after accept 66210), travel to (report) x2
- aid: aid inside the quest: travel to (after accept 65989) x1
- aid: aid inside the quest: travel to (after accept 66214) x1

## EXP shortfalls per level gate

| class | quest | gate | Lv/exp at gate | shortfall (INFERRED 100xLv) | grind spot | grind s | Lv by kills | aid |
|---|---|---|---|---|---|---|---|---|
| GLA | 65856 成功的兩面 | 9 | 8/756 | 44 | 141 歐羅彭 | 7.2 | 1 |  |
| GLA | 65797 折斷長槍的劍光 | 10 | 9/116 | 784 | 141 歐羅彭 | 46.1 | 1 |  |
| GLA | 65872 銅刃之中的正義 | 14 | 13/876 | 424 | 140 光蚊群 | 53.1 | 1 |  |
| GLA | 66213 在塔姆塔拉的深處 | 16 | 15/1340 | 160 | 148 幼體樹妖 | 60.1 | 0 | setlevel 16 -> Lv16 |
| GLA | 66196 消失在銅鈴中的夢 | 17 | 16/632 | 968 | 140 巨龜 | 60.1 | 0 | setlevel 17 -> Lv17 |
| GLA | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| GLA | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| GLA | 65799 蠢動的黑暗 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| GLA | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 55.1 | 1 |  |
| GLA | 69396 永不忘懷 | 23 | 22/1138 | 1062 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| GLA | 66050 千獄深處的響聲 | 24 | 23/1686 | 614 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| GLA | 65800 利劍與鐵拳的交鋒 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 25 -> Lv25 |
| GLA | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| GLA | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| GLA | 69400 席茲之亂 | 28 | 27/2170 | 530 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| GLA | 65801 納爾札爾雙劍 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| GLA | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.1 | 0 | setlevel 31 -> Lv31 |
| GLA | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| GLA | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| GLA | 66393 憤怒土神泰坦 | 34 | 33/1234 | 2066 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| GLA | 66592 敬仰的背影 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| GLA | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| GLA | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| GLA | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| GLA | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| GLA | 66593 失望、憤怒、責任 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| GLA | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| GLA | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| GLA | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| GLA | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| GLA | 66594 勾心鬥角 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| GLA | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 145 石英礦妖蟲 | 60.1 | 0 | setlevel 46 -> Lv46 |
| GLA | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 146 熊熊燃燒的聖火台 | 60.1 | 0 | setlevel 49 -> Lv49 |
| GLA | 66596 高舉騎士的聖劍 | 50 | 49/527 | 4373 | 140 第四大隊劍鬥士 | 60.1 | 0 | setlevel 50 -> Lv50 |
| PGL | 66091 疾風迅雷 | 10 | 9/90 | 810 | 140 哥布林劫匪 | 55.1 | 1 |  |
| PGL | 65872 銅刃之中的正義 | 14 | 13/1055 | 245 | 140 光蚊群 | 23.1 | 1 |  |
| PGL | 66196 消失在銅鈴中的夢 | 17 | 16/1447 | 153 | 140 巨龜 | 52.1 | 1 |  |
| PGL | 66155 窮人的想法 | 18 | 17/1255 | 445 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| PGL | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| PGL | 66098 點燃鬥魂 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| PGL | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 53.1 | 1 |  |
| PGL | 69396 永不忘懷 | 23 | 22/1138 | 1062 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| PGL | 66050 千獄深處的響聲 | 24 | 23/1809 | 491 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| PGL | 66102 烈火光明星，馳騁奔流星 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 25 -> Lv25 |
| PGL | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| PGL | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| PGL | 69400 席茲之亂 | 28 | 27/2170 | 530 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| PGL | 66103 拳聖 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| PGL | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.1 | 0 | setlevel 31 -> Lv31 |
| PGL | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| PGL | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| PGL | 66393 憤怒土神泰坦 | 34 | 33/1148 | 2152 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| PGL | 66598 藍色的戰場 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| PGL | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| PGL | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| PGL | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| PGL | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| PGL | 66599 不和的旋律 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| PGL | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| PGL | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| PGL | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| PGL | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| PGL | 66600 脈輪的波紋 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| PGL | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| PGL | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| PGL | 66602 廢王的回歸 | 50 | 49/527 | 4373 | 147 土元精 | 60.1 | 0 | setlevel 50 -> Lv50 |
| MRD | 65850 斧術的基石 | 10 | 9/59 | 841 | 135 地靈侍者 | 60.2 | 0 | setlevel 10 -> Lv10 |
| MRD | 65950 烈火中的勝利號 | 14 | 11/666 | 2934 | 135 巨型陸蟹 | 60.1 | 1 | setlevel 14 -> Lv14 |
| MRD | 66213 在塔姆塔拉的深處 | 16 | 15/1312 | 188 | 148 幼體樹妖 | 60.3 | 0 | setlevel 16 -> Lv16 |
| MRD | 66196 消失在銅鈴中的夢 | 17 | 16/632 | 968 | 140 巨龜 | 60.5 | 0 | setlevel 17 -> Lv17 |
| MRD | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| MRD | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| MRD | 65853 移動山脈庫加塔 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| MRD | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 60.1 | 0 | setlevel 22 -> Lv22 |
| MRD | 69396 永不忘懷 | 23 | 22/1070 | 1130 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| MRD | 66050 千獄深處的響聲 | 24 | 23/1809 | 491 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| MRD | 65854 突破阻隔 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 25 -> Lv25 |
| MRD | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| MRD | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| MRD | 69400 席茲之亂 | 28 | 27/2259 | 441 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| MRD | 65855 斬斷宿怨之日 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| MRD | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.1 | 0 | setlevel 31 -> Lv31 |
| MRD | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| MRD | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| MRD | 66393 憤怒土神泰坦 | 34 | 33/1234 | 2066 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| MRD | 66586 破壁 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| MRD | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| MRD | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| MRD | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| MRD | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| MRD | 66587 原始熔岩 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| MRD | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| MRD | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| MRD | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| MRD | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| MRD | 66588 英雄巡禮 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| MRD | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| MRD | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| MRD | 66590 頂級戰士 | 50 | 49/527 | 4373 | 147 土元精 | 60.1 | 0 | setlevel 50 -> Lv50 |
| LNC | 65571 勇氣之卵石 | 10 | 9/181 | 719 | 154 奧猴 | 43.1 | 1 |  |
| LNC | 65697 蕾亞的遺物 | 14 | 13/31 | 1269 | 148 凶蛛蠍 | 60.1 | 0 | setlevel 14 -> Lv14 |
| LNC | 66213 在塔姆塔拉的深處 | 16 | 15/1312 | 188 | 148 幼體樹妖 | 60.1 | 0 | setlevel 16 -> Lv16 |
| LNC | 66196 消失在銅鈴中的夢 | 17 | 16/632 | 968 | 140 巨龜 | 60.2 | 0 | setlevel 17 -> Lv17 |
| LNC | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| LNC | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| LNC | 65592 命運的長槍 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| LNC | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 53.1 | 1 |  |
| LNC | 69396 永不忘懷 | 23 | 22/1138 | 1062 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| LNC | 66050 千獄深處的響聲 | 24 | 23/1809 | 491 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| LNC | 65974 功勳卓越之人 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 25 -> Lv25 |
| LNC | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| LNC | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| LNC | 69400 席茲之亂 | 28 | 27/2170 | 530 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| LNC | 65975 勇氣的證明 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| LNC | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.2 | 0 | setlevel 31 -> Lv31 |
| LNC | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| LNC | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| LNC | 66393 憤怒土神泰坦 | 34 | 33/1234 | 2066 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| LNC | 66604 戰神之槍 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| LNC | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| LNC | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| LNC | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| LNC | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| LNC | 66605 無法抹消的爪痕 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| LNC | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| LNC | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| LNC | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| LNC | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| LNC | 66606 雙龍邂逅 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| LNC | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| LNC | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| LNC | 66608 蒼天之龍騎士 | 50 | 49/527 | 4373 | 147 土元精 | 60.1 | 0 | setlevel 50 -> Lv50 |
| ARC | 65603 蕾伊・阿里亞珀的弓術訓練 | 10 | 9/438 | 462 | 148 安樂蜥 | 47.1 | 1 |  |
| ARC | 65697 蕾亞的遺物 | 14 | 12/1044 | 1456 | 148 凶蛛蠍 | 60.1 | 1 | setlevel 14 -> Lv14 |
| ARC | 66213 在塔姆塔拉的深處 | 16 | 15/1312 | 188 | 148 幼體樹妖 | 60.2 | 0 | setlevel 16 -> Lv16 |
| ARC | 66196 消失在銅鈴中的夢 | 17 | 16/632 | 968 | 140 巨龜 | 60.2 | 0 | setlevel 17 -> Lv17 |
| ARC | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| ARC | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| ARC | 65606 射向黑暗之箭 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| ARC | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 60.1 | 0 | setlevel 22 -> Lv22 |
| ARC | 69396 永不忘懷 | 23 | 22/1070 | 1130 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| ARC | 66050 千獄深處的響聲 | 24 | 23/1809 | 491 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| ARC | 65607 霧中的歧路 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 25 -> Lv25 |
| ARC | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| ARC | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| ARC | 69400 席茲之亂 | 28 | 27/2170 | 530 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| ARC | 65612 毫無迷惘的眼瞳 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| ARC | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.1 | 0 | setlevel 31 -> Lv31 |
| ARC | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| ARC | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| ARC | 66393 憤怒土神泰坦 | 34 | 33/1148 | 2152 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| ARC | 66622 弓兵的戰歌 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| ARC | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| ARC | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| ARC | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| ARC | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| ARC | 66623 光陰神的境地 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| ARC | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| ARC | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| ARC | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.2 | 0 | setlevel 43 -> Lv43 |
| ARC | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| ARC | 66624 罪孽深重的愚者 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| ARC | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| ARC | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| ARC | 66626 生命的讚歌 | 50 | 49/527 | 4373 | 147 土元精 | 60.1 | 0 | setlevel 50 -> Lv50 |
| CNJ | 65627 風之試煉 | 10 | 9/11 | 889 | 154 奧猴 | 60.1 | 0 | setlevel 10 -> Lv10 |
| CNJ | 65697 蕾亞的遺物 | 14 | 12/908 | 1592 | 148 凶蛛蠍 | 60.1 | 0 | setlevel 14 -> Lv14 |
| CNJ | 66213 在塔姆塔拉的深處 | 16 | 15/1312 | 188 | 148 幼體樹妖 | 60.1 | 0 | setlevel 16 -> Lv16 |
| CNJ | 66196 消失在銅鈴中的夢 | 17 | 16/632 | 968 | 140 巨龜 | 60.2 | 0 | setlevel 17 -> Lv17 |
| CNJ | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| CNJ | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| CNJ | 65629 希爾菲的試煉 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| CNJ | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 60.1 | 0 | setlevel 22 -> Lv22 |
| CNJ | 69396 永不忘懷 | 23 | 22/1070 | 1130 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| CNJ | 66050 千獄深處的響聲 | 24 | 23/1686 | 614 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| CNJ | 65976 心為森所惑 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 25 -> Lv25 |
| CNJ | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| CNJ | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| CNJ | 69400 席茲之亂 | 28 | 27/2081 | 619 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| CNJ | 65977 領悟自然 | 30 | 28/607 | 5093 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| CNJ | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.1 | 0 | setlevel 31 -> Lv31 |
| CNJ | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| CNJ | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| CNJ | 66393 憤怒土神泰坦 | 34 | 33/1062 | 2238 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| CNJ | 66616 森林的哀嘆 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| CNJ | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| CNJ | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| CNJ | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| CNJ | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| CNJ | 66617 角尊的榮譽 | 40 | 39/1108 | 2792 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| CNJ | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| CNJ | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| CNJ | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| CNJ | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| CNJ | 66618 偉人的足跡 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| CNJ | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| CNJ | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| THM | 65884 凋零之危 | 10 | 9/90 | 810 | 140 哥布林劫匪 | 60.1 | 0 | setlevel 10 -> Lv10 |
| THM | 65872 銅刃之中的正義 | 14 | 13/878 | 422 | 140 光蚊群 | 57.1 | 1 |  |
| THM | 66213 在塔姆塔拉的深處 | 16 | 15/1342 | 158 | 148 幼體樹妖 | 60.1 | 0 | setlevel 16 -> Lv16 |
| THM | 66196 消失在銅鈴中的夢 | 17 | 16/632 | 968 | 140 巨龜 | 60.1 | 0 | setlevel 17 -> Lv17 |
| THM | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| THM | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| THM | 65887 圍困之危 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| THM | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 60.1 | 0 | setlevel 22 -> Lv22 |
| THM | 69396 永不忘懷 | 23 | 22/1070 | 1130 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| THM | 66050 千獄深處的響聲 | 24 | 23/1686 | 614 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| THM | 65888 射向深淵的光 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.2 | 0 | setlevel 25 -> Lv25 |
| THM | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| THM | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| THM | 69400 席茲之亂 | 28 | 27/2170 | 530 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| THM | 65889 膽小之人的勇氣 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| THM | 66357 烏氏的試煉 | 31 | 30/1641 | 1359 | 153 中原禿鷹 | 60.1 | 0 | setlevel 31 -> Lv31 |
| THM | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| THM | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| THM | 66393 憤怒土神泰坦 | 34 | 33/1148 | 2152 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| THM | 66610 預言的時刻，獻祭的鮮血 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| THM | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| THM | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| THM | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| THM | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| THM | 66611 他鄉的知己，異族的友人 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| THM | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| THM | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| THM | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| THM | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| THM | 66612 勸誘的迷霧，陰沉的門扉 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| THM | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| THM | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| THM | 66614 黑魔的引導，法師的真實 | 50 | 49/527 | 4373 | 147 土元精 | 60.1 | 0 | setlevel 50 -> Lv50 |
| ACN | 65992 策劃戰術的關鍵 | 10 | 9/750 | 150 | 134 落地劫匪 | 14.1 | 1 |  |
| ACN | 65950 烈火中的勝利號 | 14 | 11/696 | 2904 | 135 巨型陸蟹 | 60.1 | 0 | setlevel 14 -> Lv14 |
| ACN | 66196 消失在銅鈴中的夢 | 17 | 16/774 | 826 | 140 巨龜 | 60.3 | 0 | setlevel 17 -> Lv17 |
| ACN | 66155 窮人的想法 | 18 | 17/1220 | 480 | 145 公洞山羊 | 60.1 | 0 | setlevel 18 -> Lv18 |
| ACN | 66157 同謀之影 | 19 | 18/595 | 1205 | 145 公洞山羊 | 60.1 | 0 | setlevel 19 -> Lv19 |
| ACN | 65995 固執的夾擊戰術 | 20 | 19/583 | 1317 | None  | 0.0 | 0 | setlevel 20 -> Lv20 |
| ACN | 66260 克拉克希奧的決心 | 22 | 21/1910 | 190 | 152 凝血巨蠅 | 52.1 | 1 |  |
| ACN | 69396 永不忘懷 | 23 | 22/1138 | 1062 | 153 小口歐羅彭 | 60.1 | 0 | setlevel 23 -> Lv23 |
| ACN | 66050 千獄深處的響聲 | 24 | 23/1809 | 491 | 153 傷痕羚羊 | 60.1 | 0 | setlevel 24 -> Lv24 |
| ACN | 65996 灑脫的佯攻戰術 | 25 | 24/1530 | 870 | 153 傷痕羚羊 | 60.2 | 0 | setlevel 25 -> Lv25 |
| ACN | 66299 阿拉米格解放軍 | 26 | 25/1500 | 1000 | None  | 0.0 | 0 | setlevel 26 -> Lv26 |
| ACN | 66310 獸角製藥帶來的緣份 | 27 | 26/962 | 1638 | 153 水元精 | 60.1 | 0 | setlevel 27 -> Lv27 |
| ACN | 69400 席茲之亂 | 28 | 27/2170 | 530 | None  | 0.0 | 0 | setlevel 28 -> Lv28 |
| ACN | 65997 巴術最高級命題的證明 | 30 | 28/712 | 4988 | 154 席茲 | 60.1 | 0 | setlevel 30 -> Lv30 |
| ACN | 66357 烏氏的試煉 | 31 | 30/2188 | 812 | 137 碧企鵝 | 60.1 | 0 | setlevel 31 -> Lv31 |
| ACN | 66368 布雷福洛克斯的乳酪 | 32 | 31/536 | 2564 | 137 大水牛 | 60.1 | 0 | setlevel 32 -> Lv32 |
| ACN | 66381 密林中的男人 | 33 | 32/1617 | 1583 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 33 -> Lv33 |
| ACN | 66393 憤怒土神泰坦 | 34 | 33/1234 | 2066 | 137 利螯陸蟹 | 60.1 | 0 | setlevel 34 -> Lv34 |
| ACN | 66628 大地的召喚 | 35 | 34/0 | 3400 | 137 叢林夸爾 | 60.1 | 0 | setlevel 35 -> Lv35 |
| ACN | 66419 尋找企業號 | 36 | 35/1088 | 2412 | 146 火元精 | 60.1 | 0 | setlevel 36 -> Lv36 |
| ACN | 66433 四大名門 | 37 | 36/1635 | 1965 | 155 冰元精 | 60.1 | 0 | setlevel 37 -> Lv37 |
| ACN | 66446 洗清嫌疑 | 38 | 37/535 | 3165 | 155 冰元精 | 60.1 | 0 | setlevel 38 -> Lv38 |
| ACN | 66460 冷淡的前哨 | 39 | 38/537 | 3263 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 39 -> Lv39 |
| ACN | 66629 黑色召喚士的暗影 | 40 | 39/1166 | 2734 | 155 丘崗龍鳥 | 60.1 | 0 | setlevel 40 -> Lv40 |
| ACN | 66488 石衛塔霸主 | 41 | 40/556 | 3444 | 155 中音巨鱷 | 60.1 | 0 | setlevel 41 -> Lv41 |
| ACN | 66496 停滯的航船 | 42 | 41/1659 | 2441 | 138 胡鷲 | 60.1 | 0 | setlevel 42 -> Lv42 |
| ACN | 69406 最後的偏屬性水晶 | 43 | 42/2204 | 1996 | 138 亡者的嘆息 | 60.1 | 0 | setlevel 43 -> Lv43 |
| ACN | 66055 暴虐風神迦樓羅 | 44 | 43/550 | 3750 | 148 隕坑魔像 | 80.2 | 0 | setlevel 44 -> Lv44 |
| ACN | 66630 亞拉戈裝束 | 45 | 44/2196 | 2204 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 45 -> Lv45 |
| ACN | 66540 奪取魔導裝甲 | 46 | 45/0 | 4500 | 156 夜蟾蜍 | 60.1 | 0 | setlevel 46 -> Lv46 |
| ACN | 70057 賢者行軍行動 | 49 | 46/0 | 14100 | 156 基迦巨人僧侶 | 60.1 | 0 | setlevel 49 -> Lv49 |
| ACN | 66632 邪道與正道 | 50 | 49/527 | 4373 | 147 土元精 | 60.1 | 0 | setlevel 50 -> Lv50 |

## GLA

Start: {"city": "uldah", "classJob": 1, "startTerritory": 130, "openingTerritory": 182, "entered": {"territory": 182, "level": 1, "jobId": "GLA", "characterId": "walk-gla"}, "catalogueSize": 193, "targets": 267}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 66130 歡迎來到沙漠之都 | 1 | msq | y | n | y | y | y |  | 2 |
| 2 | 66104 冒險者入門 | 1 | msq | y | n | y | y | y |  | 3 |
| 3 | 65789 最強劍術士之路 | 1 | class | y | y | y | y | y |  | 5 |
| 4 | 65713 如何加入劍術士行會 | 1 | class-join | y | y | y | y | y |  | 5 |
| 5 | 65821 最強劍術士之路 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 66131 前往烏爾達哈調車庫 | 4 | msq | y | y | y | y | y |  | 6 |
| 7 | 66207 美味的慰勞品 | 4 | msq | y | n | y | y | y |  | 6 |
| 8 | 66086 大霸王樹下 | 4 | msq | y | n | y | n | y | battle-enter: quest-battle-entry-not-served @2 | 6 |
| 9 | 65839 預約的禮品 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 10 | 69388 備戰 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 11 | 65843 礦石狂 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 12 | 65792 粉碎戰斧的劍風 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 13 | 66105 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 14 | 66106 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 15 | 65822 持劍在手 | 1 | class | y | y | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 8 |
| 16 | 65856 成功的兩面 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 66159 前往地平關 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65864 寶石商人的憂鬱 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 19 | 66039 奪回娜夏孔雀石！ | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 20 | 65865 嗡嗡嗡的傢伙們 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 21 | 65866 貧民區的聯隊長 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 22 | 69389 其名為屈伊伯龍男爵 | 10 | msq | y | n | n | n | y | kill: event-enemy-without-placement @1 | 12 |
| 23 | 65868 世代相傳的護身刀 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 24 | 65869 前往足跡谷 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 25 | 65870 下酒還得有魚肉 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 26 | 65797 折斷長槍的劍光 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 27 | 65824 折斷長槍的劍光 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 28 | 65872 銅刃之中的正義 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 29 | 66164 落日下的銀胄團 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 30 | 66087 至寶的暗影 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 31 | 66177 籌備晚餐會 | 14 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66177) @None | 15 |
| 32 | 66088 王宮的晚餐會 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 33 | 66064 海都與森都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 34 | 66209 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 35 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 36 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 15 |
| 37 | 65798 箭雨中的勝機 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 38 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 39 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 40 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 41 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 42 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 43 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 44 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 45 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 46 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 49 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 50 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 55 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 56 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 57 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 58 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 59 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 60 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 61 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 65799 蠢動的黑暗 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 64 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 65 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 67 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 68 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 70 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (talk) @None | 23 |
| 71 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 72 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 73 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 75 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 76 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 77 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 79 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 80 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 81 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 82 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 84 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 85 | 65800 利劍與鐵拳的交鋒 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 86 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 88 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 89 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 90 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 92 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 94 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 95 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 96 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 97 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 102 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 103 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 105 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 106 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 107 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 108 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 65801 納爾札爾雙劍 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66591 自由騎士的誓約 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 111 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 113 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 114 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 115 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 118 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 119 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 120 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 124 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 126 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 127 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 128 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 129 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66592 敬仰的背影 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 131 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 132 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 133 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 134 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 135 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 136 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 137 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 138 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 141 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 142 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 143 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 144 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 145 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 146 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66593 失望、憤怒、責任 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 150 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 151 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 152 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 153 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 154 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 155 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 159 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 160 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 161 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 162 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 163 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 164 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 165 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 166 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 168 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 169 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 170 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 171 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66594 勾心鬥角 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 176 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 179 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 180 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 181 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 182 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 183 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 184 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 185 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 186 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 187 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 188 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 189 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 190 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 191 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 192 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 193 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 194 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 195 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 197 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 198 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 199 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 200 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 201 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 202 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 203 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 204 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 205 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 206 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 207 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 208 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 209 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 210 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 211 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 212 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 213 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 214 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 215 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 216 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 217 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 218 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 219 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 220 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 221 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 222 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 224 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 225 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 226 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 227 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 228 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 230 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 231 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 232 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 233 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 234 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 235 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 236 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 237 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 238 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 239 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 240 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 241 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 242 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 243 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 244 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 245 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 246 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 248 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 249 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 250 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 251 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 252 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 253 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 254 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 255 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 256 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 257 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 258 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 260 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 261 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 262 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 263 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 264 | 66596 高舉騎士的聖劍 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 265 | 66656 復甦的上古武器（無鋒劍柯塔納） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 266 | 67568 尋找聖劍 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 267 | 66595 各懷異心 | 45 | job | y | n | n | n | ? | accept: host: class @None (walk stalled here; walker order hint: class) | 50 |

## PGL

Start: {"city": "uldah", "classJob": 2, "startTerritory": 130, "openingTerritory": 182, "entered": {"territory": 182, "level": 1, "jobId": "PGL", "characterId": "walk-pgl"}, "catalogueSize": 193, "targets": 267}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 66130 歡迎來到沙漠之都 | 1 | msq | y | n | y | y | y |  | 2 |
| 2 | 66105 冒險者入門 | 1 | msq | y | n | y | y | y |  | 3 |
| 3 | 66069 疾風迅雷的格鬥士 | 1 | class | y | y | y | y | y |  | 5 |
| 4 | 65714 如何加入格鬥士行會 | 1 | class-join | y | y | y | y | y |  | 5 |
| 5 | 66068 疾風迅雷的格鬥士 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 66131 前往烏爾達哈調車庫 | 4 | msq | y | y | y | y | y |  | 6 |
| 7 | 66207 美味的慰勞品 | 4 | msq | y | n | y | y | y |  | 6 |
| 8 | 66086 大霸王樹下 | 4 | msq | y | n | y | n | y | battle-enter: quest-battle-entry-not-served @2 | 6 |
| 9 | 65839 預約的禮品 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 10 | 69388 備戰 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 11 | 65843 礦石狂 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 12 | 66090 堅若磐石 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 13 | 66104 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 14 | 66106 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 15 | 66089 一擊 | 1 | class | y | y | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 65856 成功的兩面 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 66159 前往地平關 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65864 寶石商人的憂鬱 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 19 | 66039 奪回娜夏孔雀石！ | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 20 | 65865 嗡嗡嗡的傢伙們 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 21 | 65866 貧民區的聯隊長 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 22 | 69389 其名為屈伊伯龍男爵 | 10 | msq | y | n | n | n | y | kill: event-enemy-without-placement @1 | 12 |
| 23 | 65868 世代相傳的護身刀 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 24 | 65869 前往足跡谷 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 25 | 65870 下酒還得有魚肉 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 26 | 66091 疾風迅雷 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 27 | 66234 疾風迅雷 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 28 | 65872 銅刃之中的正義 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 29 | 66164 落日下的銀胄團 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 30 | 66087 至寶的暗影 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 31 | 66177 籌備晚餐會 | 14 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66177) @None | 14 |
| 32 | 66088 王宮的晚餐會 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 33 | 66064 海都與森都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 34 | 66209 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 35 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 36 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 15 |
| 37 | 66094 鬥魂不再 | 15 | class | y | n | n | n | y | kill: not-full-in-budget @1 | 16 |
| 38 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 39 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 40 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 41 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 42 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 43 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 44 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 45 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 46 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 49 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 50 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 55 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 56 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 57 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 58 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 59 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 60 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 61 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 66098 點燃鬥魂 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 64 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 65 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 67 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 68 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 70 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (talk) @None | 23 |
| 71 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 72 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 73 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 75 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 76 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 77 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 79 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 80 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 81 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 82 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 84 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 85 | 66102 烈火光明星，馳騁奔流星 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 86 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 88 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 89 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 90 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 92 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 94 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 95 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 96 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 97 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 102 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 103 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 105 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 106 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 107 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 108 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 66103 拳聖 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66597 亡國的雷鳴 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 111 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 113 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 114 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 115 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 118 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 119 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 120 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 124 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 126 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 127 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 128 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 129 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66598 藍色的戰場 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 131 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 132 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 133 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 134 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 135 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 136 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 137 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 138 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 141 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 142 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 143 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 144 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 145 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 146 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66599 不和的旋律 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 150 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 151 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 152 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 153 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 154 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 155 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 159 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 160 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 161 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 162 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 163 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 164 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 165 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 166 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 168 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 169 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 170 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 171 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66600 脈輪的波紋 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 66601 無明的內地 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 176 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 179 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 180 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 181 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 182 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 183 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 184 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 185 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 186 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 187 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 188 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 189 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 190 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 191 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 192 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 193 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 194 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 195 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 197 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 198 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 199 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 200 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 201 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 202 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 203 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 204 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 205 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 206 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 207 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 208 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 209 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 210 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 211 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 212 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 213 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 214 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 215 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 216 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 217 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 218 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 219 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 220 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 221 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 222 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 224 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 225 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 226 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 227 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 228 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 230 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 231 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 232 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 233 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 234 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 235 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 236 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 237 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 238 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 239 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 240 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 241 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 242 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 243 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 244 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 245 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 246 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 248 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 249 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 250 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 251 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 252 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 253 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 254 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 255 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 256 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 257 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 258 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 260 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 261 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 262 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 263 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 264 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 265 | 66602 廢王的回歸 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 266 | 66657 復甦的上古武器（釋法來） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 267 | 67562 全新的脈輪 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |

## MRD

Start: {"city": "limsa", "classJob": 3, "startTerritory": 129, "openingTerritory": 181, "entered": {"territory": 181, "level": 1, "jobId": "MRD", "characterId": "walk-mrd"}, "catalogueSize": 193, "targets": 265}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 65643 歡迎來到海洋之都 | 1 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 1 |
| 2 | 65644 冒險者入門 | 1 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 2 |
| 3 | 65645 冒險者入門 | 1 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 2 |
| 4 | 65847 壓制戰場的斧術士 | 1 | class | y | n | n | n | y | normal flow already broken earlier (aided history) | 4 |
| 5 | 65715 如何加入斧術士行會 | 1 | class-join | y | y | n | n | y | normal flow already broken earlier (aided history) | 4 |
| 6 | 65846 壓制戰場的斧術士 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 4 |
| 7 | 65998 前往盛夏農莊 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 5 |
| 8 | 65999 猛者的風度 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 6 |
| 9 | 66079 海詞石窟的潛伏者 | 5 | msq | y | n | n | n | y | battle-enter: quest-battle-entry-not-served @2 | 6 |
| 10 | 66001 海盜登陸 | 5 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 6 |
| 11 | 66002 倒賣的疑惑 | 5 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 6 |
| 12 | 66003 芳香的陸上勇者 | 5 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 13 | 66004 海盜往事 | 5 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 8 |
| 14 | 65849 豪傑的試練與責任 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 15 | 65848 豪邁的大斧 | 1 | class | y | n | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 66005 背叛的代價 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 65933 前往天梯 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65938 土地的希望 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 10 |
| 19 | 65939 燈塔異狀 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 10 |
| 20 | 65942 前往莫拉比造船廠 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 21 | 65948 杳無音訊的造船師 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 22 | 65951 不見蹤影的造船師 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 23 | 65949 警惕海盜的目光 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 24 | 65850 斧術的基石 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 25 | 65851 斧術的基石 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 26 | 65950 烈火中的勝利號 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 27 | 66225 藍色的刺青 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 28 | 66080 雨燕塔殖民地的黑暗 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 29 | 66226 紳士淑女的嗜好 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 30 | 66081 後桅塔晚餐會 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 31 | 66082 森都與沙都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 32 | 66210 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66210), travel to (report) @None | 15 |
| 33 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 34 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 35 | 65852 斧刃之聲 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 36 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 37 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 38 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 39 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 40 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 17 |
| 41 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 42 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 43 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 44 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 45 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 46 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 48 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 49 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 50 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 54 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 55 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 56 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 57 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 58 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 59 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 60 | 65853 移動山脈庫加塔 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 61 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 63 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 64 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 65 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 66 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 67 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 68 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 69 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 70 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 71 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 72 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 73 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 74 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 75 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 76 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 77 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 78 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 79 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 80 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 81 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 82 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 83 | 65854 突破阻隔 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 84 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 85 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 86 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 87 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 88 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 89 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 90 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 91 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 92 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 93 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 94 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 95 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 96 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 97 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 101 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 102 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 103 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 104 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 105 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 106 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 107 | 65855 斬斷宿怨之日 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 108 | 66585 責任與使命 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 110 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 111 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 112 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 113 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 114 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 115 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 117 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 118 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 119 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 120 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 123 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 124 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 125 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 126 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 127 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 128 | 66586 破壁 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 129 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 130 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 131 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 132 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 133 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 134 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 135 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 136 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 137 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 138 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 140 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 141 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 142 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 143 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 144 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 145 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 146 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66587 原始熔岩 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 149 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 150 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 151 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 152 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 153 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 154 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 155 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 158 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 159 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 160 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 161 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 162 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 163 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 164 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 165 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 166 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 168 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 169 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 170 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 171 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 66588 英雄巡禮 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 66589 較量 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 175 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 176 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 179 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 180 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 181 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 182 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 183 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 184 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 185 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 186 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 187 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 188 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 189 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 190 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 191 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 192 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 193 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 194 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 195 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 197 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 198 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 199 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 200 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 201 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 202 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 203 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 204 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 205 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 206 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 207 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 208 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 209 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 210 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 211 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 212 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 213 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 214 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 215 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 216 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 217 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 218 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 219 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 220 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 221 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 222 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 224 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 225 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 226 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 227 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 228 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 230 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 231 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 232 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 233 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 234 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 235 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 236 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 237 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 238 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 239 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 240 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 241 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 242 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 243 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 244 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 245 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 246 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 248 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 249 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 250 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 251 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 252 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 253 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 254 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 255 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 256 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 257 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 258 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 260 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 261 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 262 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 263 | 66590 頂級戰士 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 264 | 66121 傳說中的戰技 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 265 | 66655 復甦的上古武器（勇悍斧） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |

## LNC

Start: {"city": "gridania", "classJob": 4, "startTerritory": 132, "openingTerritory": 183, "entered": {"territory": 183, "level": 1, "jobId": "LNC", "characterId": "walk-lnc"}, "catalogueSize": 193, "targets": 266}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 65575 歡迎來到森林之都 | 1 | msq | y | n | y | y | y |  | 2 |
| 2 | 65621 冒險者入門 | 1 | msq | y | n | y | y | y |  | 3 |
| 3 | 65559 開拓進取的槍術士 | 1 | class | y | n | y | y | y |  | 5 |
| 4 | 65716 如何加入槍術士行會 | 1 | class-join | y | y | y | y | y |  | 5 |
| 5 | 65668 開拓進取的槍術士 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 65564 前往烤餅練兵所 | 4 | msq | y | y | y | y | y |  | 6 |
| 7 | 65737 傭兵之道 | 4 | msq | y | y | y | y | y |  | 6 |
| 8 | 65981 追蹤可疑者 | 5 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 6 |
| 9 | 69390 沙蚤的卵袋 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 8 |
| 10 | 65711 尋找測量器材 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 11 | 69391 森林面對的威脅 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 12 | 65583 無懼的尖槍 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 13 | 65659 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 8 |
| 14 | 65660 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 8 |
| 15 | 65754 第一槍 | 1 | class | y | n | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 65665 牢獄之影 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 65712 彎枝牧場的邀請 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65912 制裁侵略者！ | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 19 | 65913 蒼月茸的威脅 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 20 | 65915 潛入牧場的黑影 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 21 | 65916 傳閱傳令信 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 22 | 65917 調查飛行的魔物 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 23 | 65920 無聲的警鐘 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 24 | 65923 取回遺留的貨物 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 25 | 65571 勇氣之卵石 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 26 | 65679 勇氣之卵石 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None (accepted although the local previous-quest records say a prerequisite is missing) | 13 |
| 27 | 65697 蕾亞的遺物 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 28 | 65982 不安的預兆 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 29 | 65983 大樹之蔭下蠢動的黑暗 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 30 | 65984 祭典的準備 | 14 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65984) @None | 14 |
| 31 | 65985 大御靈祭典 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 32 | 66043 海都與沙都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 33 | 66210 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 34 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 35 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 15 |
| 36 | 65591 實力的證明 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 37 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 38 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 39 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 40 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 41 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 17 |
| 42 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 43 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 44 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 45 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 46 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 49 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 50 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 55 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 56 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 57 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 58 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 59 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 60 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 61 | 65592 命運的長槍 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 64 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 65 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 67 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 68 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (talk) @None | 23 |
| 70 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 71 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 72 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 73 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 75 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 76 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 77 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 79 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 80 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 81 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 82 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 84 | 65974 功勳卓越之人 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 85 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 86 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 88 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 89 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 90 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 92 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 94 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 95 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 96 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 97 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 102 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 103 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 105 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 106 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 107 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 108 | 65975 勇氣的證明 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 66603 龍眼 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 111 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 113 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 114 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 115 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 118 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 119 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 120 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 124 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 126 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 127 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 128 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 129 | 66604 戰神之槍 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 131 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 132 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 133 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 134 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 135 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 136 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 137 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 138 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 141 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 142 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 143 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 144 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 145 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 146 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66605 無法抹消的爪痕 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 150 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 151 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 152 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 153 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 154 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 155 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 159 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 160 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 161 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 162 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 163 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 164 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 165 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 166 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 168 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 169 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 170 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 171 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 66606 雙龍邂逅 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66607 邪龍之聲 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 176 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 179 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 180 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 181 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 182 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 183 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 184 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 185 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 186 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 187 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 188 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 189 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 190 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 191 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 192 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 193 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 194 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 195 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 197 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 198 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 199 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 200 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 201 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 202 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 203 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 204 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 205 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 206 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 207 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 208 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 209 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 210 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 211 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 212 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 213 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 214 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 215 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 216 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 217 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 218 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 219 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 220 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 221 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 222 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 224 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 225 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 226 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 227 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 228 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 230 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 231 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 232 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 233 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 234 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 235 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 236 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 237 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 238 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 239 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 240 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 241 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 242 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 243 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 244 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 245 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 246 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 248 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 249 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 250 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 251 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 252 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 253 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 254 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 255 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 256 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 257 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 258 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 260 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 261 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 262 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 263 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 264 | 66658 復甦的上古武器（穿心槍蓋博爾格） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 265 | 67225 飛躍極限 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 266 | 66608 蒼天之龍騎士 | 50 | job | y | n | n | n | ? | accept: host: class @None (walk stalled here; walker order hint: class) | 50 |

## ARC

Start: {"city": "gridania", "classJob": 5, "startTerritory": 132, "openingTerritory": 183, "entered": {"territory": 183, "level": 1, "jobId": "ARC", "characterId": "walk-arc"}, "catalogueSize": 193, "targets": 266}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 65575 歡迎來到森林之都 | 1 | msq | y | n | y | y | y |  | 2 |
| 2 | 65659 冒險者入門 | 1 | msq | y | n | y | y | y |  | 3 |
| 3 | 65557 百步穿楊的弓術士 | 1 | class | y | n | y | y | y |  | 5 |
| 4 | 65717 如何加入弓術士行會 | 1 | class-join | y | y | y | y | y |  | 5 |
| 5 | 65667 百步穿楊的弓術士 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 65564 前往烤餅練兵所 | 4 | msq | y | y | y | y | y |  | 6 |
| 7 | 65737 傭兵之道 | 4 | msq | y | y | y | y | y |  | 6 |
| 8 | 65981 追蹤可疑者 | 5 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 6 |
| 9 | 69390 沙蚤的卵袋 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 8 |
| 10 | 65711 尋找測量器材 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 11 | 69391 森林面對的威脅 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 12 | 65582 雙眼與單弓 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 13 | 65621 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 8 |
| 14 | 65660 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 8 |
| 15 | 65755 緊繃的弓弦 | 1 | class | y | n | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 65665 牢獄之影 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 65712 彎枝牧場的邀請 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65912 制裁侵略者！ | 10 | msq | y | n | n | n | y | kill: not-full-in-budget @2 | 11 |
| 19 | 65913 蒼月茸的威脅 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 20 | 65915 潛入牧場的黑影 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 21 | 65916 傳閱傳令信 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 22 | 65917 調查飛行的魔物 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 23 | 65920 無聲的警鐘 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 24 | 65923 取回遺留的貨物 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 25 | 65603 蕾伊・阿里亞珀的弓術訓練 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 26 | 65670 蕾伊・阿里亞珀的弓術訓練 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None (accepted although the local previous-quest records say a prerequisite is missing) | 12 |
| 27 | 65697 蕾亞的遺物 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 28 | 65982 不安的預兆 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 29 | 65983 大樹之蔭下蠢動的黑暗 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 30 | 65984 祭典的準備 | 14 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65984) @None | 14 |
| 31 | 65985 大御靈祭典 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 32 | 66043 海都與沙都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 33 | 66210 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 34 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 35 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 15 |
| 36 | 65604 西爾瓦爾的弓術訓練 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 37 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 38 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 39 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 40 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 41 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 17 |
| 42 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 43 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 44 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 45 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 46 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 49 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 50 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 55 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 56 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 57 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 58 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 59 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 60 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 61 | 65606 射向黑暗之箭 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 64 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 65 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 67 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 68 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (talk) @None | 23 |
| 70 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 71 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 23 |
| 72 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 73 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 75 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 76 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 77 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 79 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 80 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 81 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 82 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 84 | 65607 霧中的歧路 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 85 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 86 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 88 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 89 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 90 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 92 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 94 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 95 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 96 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 97 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 102 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 103 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 105 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 106 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 107 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 108 | 65612 毫無迷惘的眼瞳 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 66621 詩與弓交織的旋律 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 111 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 113 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 114 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 115 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 118 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 119 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 120 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 124 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 126 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 127 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 128 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 129 | 66622 弓兵的戰歌 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 131 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 132 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 133 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 134 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 135 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 136 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 137 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 138 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 141 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 142 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 143 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 144 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 145 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 146 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66623 光陰神的境地 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 150 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 151 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 152 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 153 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 154 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 155 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 159 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 160 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 161 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 162 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 163 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 164 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 165 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 166 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 168 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 169 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 170 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 171 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 66624 罪孽深重的愚者 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66625 渴求淨罪之地 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 176 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 179 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 180 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 181 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 182 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 183 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 184 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 185 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 186 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 187 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 188 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 189 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 190 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 191 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 192 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 193 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 194 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 195 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 197 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 198 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 199 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 200 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 201 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 202 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 203 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 204 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 205 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 206 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 207 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 208 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 209 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 210 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 211 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 212 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 213 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 214 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 215 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 216 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 217 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 218 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 219 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 220 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 221 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 222 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 224 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 225 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 226 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 227 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 228 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 230 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 231 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 232 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 233 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 234 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 235 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 236 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 237 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 238 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 239 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 240 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 241 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 242 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 243 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 244 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 245 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 246 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 248 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 249 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 250 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 251 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 252 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 253 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 254 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 255 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 256 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 257 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 258 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 260 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 261 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 262 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 263 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 264 | 66626 生命的讚歌 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 265 | 66661 復甦的上古武器（月神之弓） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 266 | 67249 一路向西 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |

## CNJ

Start: {"city": "gridania", "classJob": 6, "startTerritory": 132, "openingTerritory": 183, "entered": {"territory": 183, "level": 1, "jobId": "CNJ", "characterId": "walk-cnj"}, "catalogueSize": 193, "targets": 266}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 65575 歡迎來到森林之都 | 1 | msq | y | n | y | y | y |  | 2 |
| 2 | 65660 冒險者入門 | 1 | msq | y | n | y | y | y |  | 3 |
| 3 | 65558 融入自然的幻術士 | 1 | class | y | n | y | y | y |  | 5 |
| 4 | 65718 如何加入幻術士行會 | 1 | class-join | y | y | y | y | y |  | 5 |
| 5 | 65669 融入自然的幻術士 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 65564 前往烤餅練兵所 | 4 | msq | y | y | y | y | y |  | 6 |
| 7 | 65737 傭兵之道 | 4 | msq | y | y | y | y | y |  | 6 |
| 8 | 65981 追蹤可疑者 | 5 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 6 |
| 9 | 69390 沙蚤的卵袋 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 10 | 65711 尋找測量器材 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 11 | 69391 森林面對的威脅 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 12 | 65584 土之試煉 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 13 | 65621 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 14 | 65659 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 15 | 65747 引導之杖 | 1 | class | y | n | n | n | y | kill: not-full-in-budget @1 (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 65665 牢獄之影 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 65712 彎枝牧場的邀請 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65912 制裁侵略者！ | 10 | msq | y | n | n | n | y | kill: not-full-in-budget @2 | 11 |
| 19 | 65913 蒼月茸的威脅 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 20 | 65915 潛入牧場的黑影 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 21 | 65916 傳閱傳令信 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 22 | 65917 調查飛行的魔物 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 23 | 65920 無聲的警鐘 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 24 | 65923 取回遺留的貨物 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 25 | 65627 風之試煉 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 12 |
| 26 | 65683 風之試煉 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None (accepted although the local previous-quest records say a prerequisite is missing) | 12 |
| 27 | 65697 蕾亞的遺物 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 28 | 65982 不安的預兆 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 29 | 65983 大樹之蔭下蠢動的黑暗 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 30 | 65984 祭典的準備 | 14 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65984) @None | 14 |
| 31 | 65985 大御靈祭典 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 32 | 66043 海都與沙都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 33 | 66210 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 34 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 35 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 15 |
| 36 | 65628 水之試煉 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 37 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 38 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 39 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 40 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 41 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 17 |
| 42 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 43 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 44 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 45 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 46 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 49 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 50 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 55 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 56 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 57 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 58 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 59 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 60 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 61 | 65629 希爾菲的試煉 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 64 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 65 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 67 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 68 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (talk) @None | 23 |
| 70 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 71 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 23 |
| 72 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 73 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 75 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 76 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 77 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 79 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 80 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 81 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 82 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 84 | 65976 心為森所惑 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 85 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 86 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 88 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 89 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 90 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 92 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 94 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 95 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 96 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 97 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 102 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 103 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 105 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 106 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 107 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 108 | 65977 領悟自然 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 66615 偉人的後繼者 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 111 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 113 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 114 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 115 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 118 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 119 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 120 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 124 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 126 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 127 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 128 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 129 | 66616 森林的哀嘆 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 131 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 132 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 133 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 134 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 135 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 136 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 137 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 138 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 141 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 142 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 143 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 144 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 145 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 146 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66617 角尊的榮譽 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 150 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 151 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 152 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 153 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 154 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 155 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 159 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 160 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 161 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 162 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 163 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 164 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 165 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 166 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 168 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 169 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 170 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 171 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 66618 偉人的足跡 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66619 惡徒的報應 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 176 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 179 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 180 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 181 | 69408 士氣如火 | 49 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 182 | 69409 南方堡死戰 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 183 | 70058 超越幻想，究極武器 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 184 | 66711 拂曉之所在 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 185 | 69410 追星 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 186 | 69411 母與子 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 187 | 69412 前往喪靈鐘 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 188 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 189 | 66725 善王駕到 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 190 | 66726 大逆不道 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 191 | 66727 邪惡的引路人 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 192 | 66728 白與黑 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 193 | 69414 前往石之家 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 194 | 69415 拂曉的使命 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 195 | 66882 水晶失竊事件 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 196 | 66883 異邦的來訪者 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 197 | 69416 安身之處 | 50 | msq | y | y | ? | ? | ? | walk: deadline @None | 49 |
| 198 | 69417 多瑪的孩子們 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 199 | 66888 前往烏爾達哈 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 200 | 69418 新的開拓者 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 201 | 66892 兩位領袖 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 202 | 66894 逝於海中的生命 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 203 | 66895 超越之力與不滅之人 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 204 | 66896 利維坦討伐戰 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 205 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 206 | 66898 海都的地下組織 | 50 | msq | y | y | ? | ? | ? | walk: deadline @None | 49 |
| 207 | 66899 混沌的漩渦 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 208 | 66978 暴雨將至 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 209 | 66979 追查難民暴動的原因 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 210 | 69419 手握武器的人們 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 211 | 69420 黑手的下場 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 212 | 66982 前線計畫 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 213 | 66983 無盡的紛爭 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 214 | 66984 雷神拉姆 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 215 | 69421 制裁之雷 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 216 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 217 | 66992 絕不倒下 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 218 | 66993 先鋒組織 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 219 | 66994 喧囂的街角 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 220 | 66995 風霜驟臨 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 221 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 222 | 65588 抄寫師的陰影 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 223 | 65589 第四分隊的危機 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 224 | 65590 來自皇都的特使 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 225 | 65593 生還者的證言 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 226 | 65598 嚴寒中的合作 | 50 | msq | y | y | ? | ? | ? | walk: deadline @None | 49 |
| 227 | 65605 追蹤內鬼 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 228 | 65610 剿滅特別行動隊 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 229 | 65611 別有洞天 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 230 | 65613 雪原追擊 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 231 | 65614 交織的陰謀 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 232 | 69422 隱蹤匿跡 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 233 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 234 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 235 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 236 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 237 | 65623 雲開霧散 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 238 | 65624 大鬥將的末路 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 239 | 65625 寒冰的幻想 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 240 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 241 | 65900 黑市交易 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 242 | 65901 收繳來的武器 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 243 | 65902 前往密約之塔 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 244 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 245 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 246 | 65905 迎戰尊嚴王 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 247 | 65965 犧牲與誓言 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 248 | 65906 伊達的決心 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 249 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 250 | 65908 邪龍狂嘯 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 251 | 65909 投身戰場 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 252 | 65927 召集義勇兵 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 253 | 65954 交錯的思緒 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 254 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 255 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 256 | 65957 進擊的塔塔露 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 257 | 65958 大家都愛塔塔露 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 258 | 65959 臨時護衛 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 259 | 65960 乙太學者的再次調查 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 260 | 65961 慶功會為誰而開 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 261 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 262 | 65963 漫長的慶功會 | 50 | msq | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 263 | 65964 希望的燈火 | 50 | msq | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 264 | 66620 鎮撫的儀式 | 50 | job | y | n | ? | ? | ? | walk: deadline @None | 49 |
| 265 | 66660 復甦的上古武器（酒神杖） | 50 | job | n | n | ? | ? | ? | walk: deadline @None | 49 |
| 266 | 67255 不淨之物 | 50 | job | n | n | ? | ? | ? | walk: deadline @None | 49 |

## THM

Start: {"city": "uldah", "classJob": 7, "startTerritory": 130, "openingTerritory": 182, "entered": {"territory": 182, "level": 1, "jobId": "THM", "characterId": "walk-thm"}, "catalogueSize": 193, "targets": 267}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 66130 歡迎來到沙漠之都 | 1 | msq | y | n | y | y | y |  | 2 |
| 2 | 66106 冒險者入門 | 1 | msq | y | n | y | y | y |  | 3 |
| 3 | 65881 瀕臨深淵的咒術士 | 1 | class | y | y | y | y | y |  | 5 |
| 4 | 65719 如何加入咒術士行會 | 1 | class-join | y | y | y | y | y |  | 5 |
| 5 | 65880 瀕臨深淵的咒術士 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 66131 前往烏爾達哈調車庫 | 4 | msq | y | y | y | y | y |  | 6 |
| 7 | 66207 美味的慰勞品 | 4 | msq | y | n | y | y | y |  | 6 |
| 8 | 66086 大霸王樹下 | 4 | msq | y | n | y | n | y | battle-enter: quest-battle-entry-not-served @2 | 6 |
| 9 | 65839 預約的禮品 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 10 | 69388 備戰 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 11 | 65843 礦石狂 | 4 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 12 | 65883 迫近之危 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 13 | 66104 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 14 | 66105 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 7 |
| 15 | 65882 釋放破壞的衝動 | 1 | class | y | y | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 65856 成功的兩面 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 66159 前往地平關 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65864 寶石商人的憂鬱 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 19 | 66039 奪回娜夏孔雀石！ | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 20 | 65865 嗡嗡嗡的傢伙們 | 10 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 21 | 65866 貧民區的聯隊長 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 22 | 69389 其名為屈伊伯龍男爵 | 10 | msq | y | n | n | n | y | kill: event-enemy-without-placement @1 | 12 |
| 23 | 65868 世代相傳的護身刀 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 12 |
| 24 | 65869 前往足跡谷 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 25 | 65870 下酒還得有魚肉 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 13 |
| 26 | 65884 凋零之危 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 27 | 65885 凋零之危 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 13 |
| 28 | 65872 銅刃之中的正義 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 29 | 66164 落日下的銀胄團 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 30 | 66087 至寶的暗影 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 31 | 66177 籌備晚餐會 | 14 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66177) @None | 15 |
| 32 | 66088 王宮的晚餐會 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 33 | 66064 海都與森都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 34 | 66209 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 35 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 36 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 15 |
| 37 | 65886 狂猛之危 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 38 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 39 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 40 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 41 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 42 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 17 |
| 43 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 44 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 45 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 46 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 49 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 50 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 55 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 56 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 57 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 58 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 59 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 60 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 61 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 65887 圍困之危 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 64 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 65 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 67 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 68 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 70 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (talk) @None | 23 |
| 71 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 72 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 73 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 75 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 76 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 77 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 79 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 80 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 81 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 82 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 84 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 85 | 65888 射向深淵的光 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 86 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 88 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 89 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 90 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 92 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 94 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 95 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 96 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 97 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 102 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 103 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 105 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 106 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 107 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 108 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 65889 膽小之人的勇氣 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66609 罪人的低語，命運的神諭 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 111 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 113 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 114 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 115 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 118 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 119 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 120 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 124 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 126 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 127 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 128 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 129 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66610 預言的時刻，獻祭的鮮血 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 131 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 132 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 133 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 134 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 135 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 136 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 137 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 138 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 139 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 141 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 142 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 143 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 144 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 145 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 146 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 147 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66611 他鄉的知己，異族的友人 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 150 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 151 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 152 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 153 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 154 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 155 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 156 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 157 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 159 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 160 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 161 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 162 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 163 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 164 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 165 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 166 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 167 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 168 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 169 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 170 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 171 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 172 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 173 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66612 勸誘的迷霧，陰沉的門扉 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 66613 求索的旅途，綢繆的出路 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 176 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 177 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 178 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 179 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 180 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 181 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 182 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 183 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 184 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 185 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 186 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 187 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 188 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 189 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 190 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 191 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 192 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 193 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 194 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 195 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 197 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 198 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 199 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 200 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 201 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 202 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 203 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 204 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 205 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 206 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 207 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 208 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 209 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 210 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 211 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 212 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 213 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 214 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 215 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 216 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 217 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 218 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 219 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 220 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 221 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 222 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 224 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 225 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 226 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 227 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 228 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 230 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 231 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 232 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 233 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 234 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 235 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 236 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 237 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 238 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 239 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 240 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 241 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 242 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 243 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 244 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 245 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 246 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 248 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 249 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 250 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 251 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 252 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 253 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 254 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 255 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 256 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 257 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 258 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 260 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 261 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 262 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 263 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 264 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 265 | 66614 黑魔的引導，法師的真實 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 266 | 66659 復甦的上古武器（星塵杖） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 267 | 67214 塵封的禁書，黑色的秘術 | 50 | job | y | y | n | n | ? | accept: host: class @None (walk stalled here; walker order hint: class) | 50 |

## ACN

Start: {"city": "limsa", "classJob": 26, "startTerritory": 129, "openingTerritory": 181, "entered": {"territory": 181, "level": 1, "jobId": "ACN", "characterId": "walk-acn"}, "catalogueSize": 193, "targets": 274}

| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 65643 歡迎來到海洋之都 | 1 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 1 |
| 2 | 65645 冒險者入門 | 1 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 1 |
| 3 | 65989 戰場上的謀略 | 1 | class | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 65989) @None | 5 |
| 4 | 65987 如何加入巴術士行會 | 1 | class-join | y | y | n | n | y | normal flow already broken earlier (aided history) | 5 |
| 5 | 65988 戰場上的謀略 | 1 | class | y | y | n | n | ? | accept: alias-taken @0 (alternative not applicable to this character) | 5 |
| 6 | 65998 前往盛夏農莊 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 6 |
| 7 | 65999 猛者的風度 | 4 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 8 | 66079 海詞石窟的潛伏者 | 5 | msq | y | n | n | n | y | battle-enter: quest-battle-entry-not-served @2 | 7 |
| 9 | 66001 海盜登陸 | 5 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 7 |
| 10 | 66002 倒賣的疑惑 | 5 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 7 |
| 11 | 66003 芳香的陸上勇者 | 5 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 8 |
| 12 | 66004 海盜往事 | 5 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 8 |
| 13 | 65991 創造現實的魔紋 | 5 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 8 |
| 14 | 65644 冒險者入門 | 1 | msq | y | n | n | n | ? | accept: class @0 (not applicable to this character (host refusal)) | 8 |
| 15 | 65990 魔導書與魔紋 | 1 | class | y | y | n | n | y | normal flow already broken earlier (aided history) (accepted although the local previous-quest records say a prerequisite is missing) | 9 |
| 16 | 66005 背叛的代價 | 9 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 9 |
| 17 | 65933 前往天梯 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 10 |
| 18 | 65938 土地的希望 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 10 |
| 19 | 65939 燈塔異狀 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 10 |
| 20 | 65942 前往莫拉比造船廠 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 21 | 65948 杳無音訊的造船師 | 10 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 11 |
| 22 | 65951 不見蹤影的造船師 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 23 | 65949 警惕海盜的目光 | 10 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 24 | 65992 策劃戰術的關鍵 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 25 | 65993 策劃戰術的關鍵 | 10 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 11 |
| 26 | 65950 烈火中的勝利號 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 27 | 66225 藍色的刺青 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 28 | 66080 雨燕塔殖民地的黑暗 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 29 | 66226 紳士淑女的嗜好 | 14 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 14 |
| 30 | 66081 後桅塔晚餐會 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 31 | 66082 森都與沙都 | 14 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 14 |
| 32 | 66210 海都的工作 | 14 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66210), travel to (report) @None | 15 |
| 33 | 65781 挑戰沙斯塔夏之人 | 15 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 15 |
| 34 | 66212 森都的工作 | 15 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 15 |
| 35 | 66639 黃玉的魔紋 | 15 | class | y | n | n | n | y | normal flow already broken earlier (aided history) | 16 |
| 36 | 65994 淒慘的臨檢戰術 | 15 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 37 | 66213 在塔姆塔拉的深處 | 16 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 16 |
| 38 | 66214 沙都的工作 | 16 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66214) @None | 16 |
| 39 | 66196 消失在銅鈴中的夢 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 40 | 66045 拂曉血盟 | 17 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 17 |
| 41 | 66046 前往枯骨營地 | 17 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 17 |
| 42 | 66154 背後的同謀 | 17 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 17 |
| 43 | 66155 窮人的想法 | 18 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 18 |
| 44 | 66156 救濟之光 | 18 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 18 |
| 45 | 66157 同謀之影 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 46 | 66158 空虛的財富 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 47 | 66110 消失之人的下落 | 19 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 19 |
| 48 | 65808 生命、魔晶石，萬物的答案 | 19 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65808), travel to (report) @None | 19 |
| 49 | 65879 凶猛火神伊弗利特 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 50 | 66047 英雄之卵 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 51 | 66216 前行之路（雙蛇黨） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 52 | 66217 前行之路（黑渦團） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 53 | 66218 前行之路（不滅隊） | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 20 |
| 54 | 66219 森林的意志給我指引 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 55 | 66220 直至大海吞噬一切 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66220), travel to (report) @None | 20 |
| 56 | 66221 為了財富為了國家 | 20 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 20 |
| 57 | 66049 青葉的思考 | 20 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 58 | 69392 花蜜之路 | 20 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (report) @None | 21 |
| 59 | 66245 另類的招呼 | 20 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 60 | 66246 誘人的特產 | 20 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 61 | 65995 固執的夾擊戰術 | 20 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 62 | 66251 初次接觸 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 63 | 69393 輕快的問候 | 21 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 21 |
| 64 | 69394 林中摯友 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 65 | 66255 陌生人 | 21 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 21 |
| 66 | 66260 克拉克希奧的決心 | 22 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 22 |
| 67 | 66261 飄蕩的族長 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 68 | 69395 巴斯卡隆的規矩 | 22 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 22 |
| 69 | 69396 永不忘懷 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 70 | 69397 佳釀 | 23 | msq | y | n | n | n | y | kill: not-full-in-budget @1 | 23 |
| 71 | 66273 成熟的友情 | 23 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 23 |
| 72 | 66274 穿針引線 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 73 | 69398 浮出水面的犯人 | 23 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 23 |
| 74 | 66050 千獄深處的響聲 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 75 | 66279 巴斯卡隆的禮物 | 24 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 76 | 66280 蠻神拉姆 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 77 | 66282 從森林歸來 | 24 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 24 |
| 78 | 66283 不祥的感覺 | 24 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66283) @None | 24 |
| 79 | 66284 橋上的證言 | 24 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 24 |
| 80 | 66292 佯動的狼煙 | 25 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 81 | 66293 向小阿拉米格出發 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 82 | 66297 外來者的奮鬥 | 25 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 25 |
| 83 | 66298 故鄉之土重於金 | 25 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 25 |
| 84 | 65996 灑脫的佯攻戰術 | 25 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 25 |
| 85 | 66299 阿拉米格解放軍 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 86 | 66301 冷酷的森林聖靈 | 26 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 26 |
| 87 | 66310 獸角製藥帶來的緣份 | 27 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 27 |
| 88 | 66311 異邦的羈絆 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 89 | 66312 再次光臨小阿拉米格 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 90 | 66313 秘密企圖 | 27 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 27 |
| 91 | 66314 威爾雷德的邀請 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 92 | 66318 小阿拉米格的大麻煩 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 93 | 66319 瞬間的返回 | 27 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 27 |
| 94 | 69399 浮村怪事 | 27 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 27 |
| 95 | 69400 席茲之亂 | 28 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 28 |
| 96 | 66323 怨念之岩 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 97 | 66322 眼中的災禍之光 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 98 | 66335 推理的熱情 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 99 | 66336 白百合的秘密 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 100 | 66337 達爾坦庫爾家的悲劇 | 28 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 28 |
| 101 | 66052 海都的仇敵 | 30 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66052), travel to (talk) @None | 30 |
| 102 | 66345 泰蛋討伐勇武傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 103 | 66346 泰蛋討伐勇武後傳 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 104 | 66347 憤怒的風車看守人 | 30 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 105 | 66348 維斯凱特的考驗 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 106 | 66350 艾奧傑亞的珍味 | 30 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 107 | 69401 堅鋼龜的巨蛋 | 30 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 108 | 65997 巴術最高級命題的證明 | 30 | class | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 109 | 66627 業火的召喚 | 30 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 30 |
| 110 | 66633 被遺忘的學問 | 30 | job | y | n | n | n | y | normal flow already broken earlier (aided history) | 30 |
| 111 | 66357 烏氏的試煉 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 112 | 66358 蟲肉很美味 | 31 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 31 |
| 113 | 66367 回憶的土產酒 | 31 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 31 |
| 114 | 66368 布雷福洛克斯的乳酪 | 32 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 32 |
| 115 | 69402 美酒配佳餚 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 116 | 66376 夏馬尼・洛馬尼所追求的酒香 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 117 | 66379 酒神傳說 | 32 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 32 |
| 118 | 66381 密林中的男人 | 33 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 33 |
| 119 | 66382 蟲音繞梁 | 33 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 33 |
| 120 | 66384 友情之果 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 121 | 66386 人的命運，酒的命運 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 122 | 66391 永遠的海雄旅團 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 123 | 66392 口哨隨風 | 33 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 33 |
| 124 | 66393 憤怒土神泰坦 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 125 | 66053 陰雲籠罩 | 34 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 34 |
| 126 | 69403 靜止的時間 | 35 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69403) @None | 35 |
| 127 | 66412 寂靜的葬送 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 128 | 66414 落葉歸根 | 35 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 35 |
| 129 | 66054 遠方來客 | 35 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 130 | 66628 大地的召喚 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 131 | 66634 找回失去的記憶 | 35 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 35 |
| 132 | 66419 尋找企業號 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 133 | 66420 越過那座高山 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 134 | 66422 冰雪大地 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 135 | 66423 狄蘭達爾家的作風 | 36 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 36 |
| 136 | 66425 回收遺失的貨物 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 137 | 66426 艾因哈特家遇難 | 36 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 36 |
| 138 | 66433 四大名門 | 37 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 37 |
| 139 | 66446 洗清嫌疑 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 140 | 66447 線索 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 141 | 66448 異端審問 | 38 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 38 |
| 142 | 69404 天上飛過之物 | 38 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 38 |
| 143 | 66460 冷淡的前哨 | 39 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 39 |
| 144 | 66463 炊事前線 | 39 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 39 |
| 145 | 69405 技術進步 | 39 | msq | y | y | n | n | y | kill: not-full-in-budget @1 | 39 |
| 146 | 66474 異端審問官的側面 | 40 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 40 |
| 147 | 66475 埋藏在雪中的真相 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 148 | 66476 雪夜的回憶 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 149 | 66477 對抗巨龍的歷史 | 40 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 150 | 66629 黑色召喚士的暗影 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 151 | 66635 現實化的怨恨 | 40 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 40 |
| 152 | 66488 石衛塔霸主 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 153 | 66489 暴風突破口 | 41 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 154 | 66491 首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 155 | 66492 翻越火牆 | 41 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 41 |
| 156 | 66495 真首席弟子 | 41 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 41 |
| 157 | 66496 停滯的航船 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 158 | 66497 幻影群島怪談 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 159 | 66498 才、才不怕鬼！ | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 160 | 66499 波濤之間 | 42 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 42 |
| 161 | 66503 瘋狂的歌聲 | 42 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 42 |
| 162 | 69406 最後的偏屬性水晶 | 43 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 43 |
| 163 | 66511 企業號準備就緒！ | 43 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 66511) @None | 43 |
| 164 | 66055 暴虐風神迦樓羅 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 165 | 66056 星星之火 | 44 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 44 |
| 166 | 66514 反攻的佈局 | 44 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 167 | 66516 帝國的動向 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 168 | 66517 雪中的腳印 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 169 | 66518 尋找畢格斯 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 170 | 66519 重振旗鼓 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 171 | 66520 兵聚中央堡 | 44 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 44 |
| 172 | 66522 變裝潛入作戰 | 44 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 44 |
| 173 | 66537 帝國頻道阻塞干擾 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 174 | 66538 另一類軍禮 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 175 | 69407 另一類軍裝 | 45 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 176 | 66630 亞拉戈裝束 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 177 | 66631 烈風的召喚 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 178 | 66636 還原古代設計 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 179 | 66637 軍事學治療法 | 45 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 45 |
| 180 | 66540 奪取魔導裝甲 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 181 | 66541 魔導兵器所見之夢 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 182 | 66057 逃離中央堡 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 183 | 66058 王狼的最後通牒 | 46 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 46 |
| 184 | 70057 賢者行軍行動 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 185 | 66573 通往決戰地點 | 49 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 49 |
| 186 | 69408 士氣如火 | 49 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 49 |
| 187 | 69409 南方堡死戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 188 | 70058 超越幻想，究極武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 189 | 66711 拂曉之所在 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 66711) @None | 50 |
| 190 | 69410 追星 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 191 | 69411 母與子 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 192 | 69412 前往喪靈鐘 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 193 | 69413 黑衣森林的覺醒者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 194 | 66725 善王駕到 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 195 | 66726 大逆不道 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 196 | 66727 邪惡的引路人 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (report) @None | 50 |
| 197 | 66728 白與黑 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 198 | 69414 前往石之家 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 199 | 69415 拂曉的使命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 200 | 66882 水晶失竊事件 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 201 | 66883 異邦的來訪者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 202 | 69416 安身之處 | 50 | msq | y | y | n | n | y | aid: aid inside the quest: travel to (after accept 69416) @None | 50 |
| 203 | 69417 多瑪的孩子們 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 204 | 66888 前往烏爾達哈 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 205 | 69418 新的開拓者 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 206 | 66892 兩位領袖 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 207 | 66894 逝於海中的生命 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 208 | 66895 超越之力與不滅之人 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 209 | 66896 利維坦討伐戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 210 | 66897 決戰利姆薩・羅敏薩 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 211 | 66898 海都的地下組織 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 212 | 66899 混沌的漩渦 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 213 | 66978 暴雨將至 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 214 | 66979 追查難民暴動的原因 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 215 | 69419 手握武器的人們 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 216 | 69420 黑手的下場 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 217 | 66982 前線計畫 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 218 | 66983 無盡的紛爭 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 219 | 66984 雷神拉姆 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 220 | 69421 制裁之雷 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 221 | 66989 神靈歸位、靈魂輪迴 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk), travel to (talk), travel to (report) @None | 50 |
| 222 | 66992 絕不倒下 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 223 | 66993 先鋒組織 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 224 | 66994 喧囂的街角 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 225 | 66995 風霜驟臨 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 226 | 66996 艾奧傑亞的守護者 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 227 | 65588 抄寫師的陰影 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 228 | 65589 第四分隊的危機 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 229 | 65590 來自皇都的特使 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65590) @None | 50 |
| 230 | 65593 生還者的證言 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 231 | 65598 嚴寒中的合作 | 50 | msq | y | y | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 232 | 65605 追蹤內鬼 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 233 | 65610 剿滅特別行動隊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 234 | 65611 別有洞天 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 235 | 65613 雪原追擊 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 236 | 65614 交織的陰謀 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 237 | 69422 隱蹤匿跡 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 238 | 69423 抄寫師捕捉作戰 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 239 | 65618 賢人穆恩布瑞達 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 240 | 65620 冷若霜雪的冰神濕婆 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 241 | 65622 銀白的女神殿騎士 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 242 | 65623 雲開霧散 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 243 | 65624 大鬥將的末路 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 244 | 65625 寒冰的幻想 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 245 | 65899 艾奧傑亞的支柱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 246 | 65900 黑市交易 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 247 | 65901 收繳來的武器 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 248 | 65902 前往密約之塔 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 249 | 69424 穆恩布瑞達的秘策 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 250 | 65904 帝國軍迎擊作戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 251 | 65905 迎戰尊嚴王 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 252 | 65965 犧牲與誓言 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 253 | 65906 伊達的決心 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65906), travel to (report) @None | 50 |
| 254 | 65907 來自伊修加爾德的請求 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 255 | 65908 邪龍狂嘯 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (talk) @None | 50 |
| 256 | 65909 投身戰場 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (report) @None | 50 |
| 257 | 65927 召集義勇兵 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 258 | 65954 交錯的思緒 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 259 | 70127 皇都伊修加爾德保衛戰 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 260 | 65956 塔塔露的憂鬱 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 261 | 65957 進擊的塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 262 | 65958 大家都愛塔塔露 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 263 | 65959 臨時護衛 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 264 | 65960 乙太學者的再次調查 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 265 | 65961 慶功會為誰而開 | 50 | msq | y | n | n | n | y | aid: aid inside the quest: travel to (after accept 65961), travel to (report) @None | 50 |
| 266 | 65962 廢棄月臺的偶遇 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 267 | 65963 漫長的慶功會 | 50 | msq | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 268 | 65964 希望的燈火 | 50 | msq | y | n | n | n | y | normal flow already broken earlier (aided history) | 50 |
| 269 | 66632 邪道與正道 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 270 | 66662 復甦的上古武器（綠瞳列傳） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 271 | 66638 新時代的學者 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 272 | 66663 復甦的上古武器（萬辭全書） | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 273 | 67207 再會石綠湖 | 50 | job | n | n | n | n | y | accept: not-registered (host: unknown-quest) @None | 50 |
| 274 | 67636 亞拉戈的遺物 | 50 | job | y | n | n | n | ? | accept: host: class @None (walk stalled here; walker order hint: class) | 50 |

