# 能力放行模擬

來源：`work/e27/lanes/arr-quest-status-v2.json`（表上日期 2026-12-12，521 筆）。全部是由狀態表分類推算的 INFERRED-static，沒有啟動遊戲。

主樹現在的 playable.json 有 189 筆，狀態表當時記 187 筆；表做完後才進清單的：66086、66284。

已套用主樹補正（--tree-overlay）：30 筆 missing-data 依主樹上的 e27 定義檔重新歸類。
- 65583 無懼的尖槍：missing-data → needs-live-measurement（data/original-client/quests/e27-class-LNC/65583.json）
- 65592 命運的長槍：missing-data → needs-live-measurement（data/original-client/quests/e27-class-LNC/65592.json）
- 65610 剿滅特別行動隊：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/65610.json）
- 65612 毫無迷惘的眼瞳：missing-data → needs-live-measurement（data/original-client/quests/e27-job-BRD/65612.json）
- 65628 水之試煉：missing-data → needs-live-measurement（data/original-client/quests/e27-class-CNJ/65628.json）
- 65684 不動搖的決意：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-gap-data-6/65684.json）
- 65800 利劍與鐵拳的交鋒：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-job-PLD/65800.json）
- 65801 納爾札爾雙劍：missing-data → waiting-capability:event-enemies,quest-battle（data/original-client/quests/e27-blk-msq-missing/65801.json）
- 65854 突破阻隔：missing-data → needs-live-measurement（data/original-client/quests/e27-class-MRD/65854.json）
- 65855 斬斷宿怨之日：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/65855.json）
- 65887 圍困之危：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-gap-order-3/65887.json）
- 65889 膽小之人的勇氣：missing-data → needs-live-measurement（data/original-client/quests/e27-job-BLM/65889.json）
- 65975 勇氣的證明：missing-data → needs-live-measurement（data/original-client/quests/e27-class-LNC/65975.json）
- 66053 陰雲籠罩：missing-data → waiting-capability:eobj-interact（data/original-client/quests/e27-blk-msq-missing/66053.json）
- 66098 點燃鬥魂：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-class-PGL/66098.json）
- 66102 烈火光明星，馳騁奔流星：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-class-PGL/66102.json）
- 66103 拳聖：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-class-PGL/66103.json）
- 66280 蠻神拉姆：missing-data → waiting-capability:emote（data/original-client/quests/e27-blk-msq-missing/66280.json）
- 66282 從森林歸來：missing-data → waiting-capability:eobj-interact（data/original-client/quests/e27-blk-msq-missing/66282.json）
- 66585 責任與使命：missing-data → needs-live-measurement（data/original-client/quests/e27-job-WAR/66585.json）
- 66587 原始熔岩：missing-data → needs-live-measurement（data/original-client/quests/e27-job-WAR/66587.json）
- 66601 無明的內地：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/66601.json）
- 66611 他鄉的知己，異族的友人：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/66611.json）
- 66613 求索的旅途，綢繆的出路：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/66613.json）
- 66614 黑魔的引導，法師的真實：missing-data → needs-live-measurement（data/original-client/quests/e27-job-BLM/66614.json）
- 66617 角尊的榮譽：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/66617.json）
- 66627 業火的召喚：missing-data → definition-ready-pending-integration（data/original-client/quests/e27-job-SMN/66627.json）
- 66629 黑色召喚士的暗影：missing-data → needs-live-measurement（data/original-client/quests/e27-blk-msq-missing/66629.json）
- 66894 逝於海中的生命：missing-data → needs-live-measurement（data/original-client/quests/e27-gap-data-3/66894.json）
- 70127 皇都伊修加爾德保衛戰：missing-data → needs-live-measurement（data/original-client/quests/e27-gap-data-3/70127.json）

## 各能力代號卡住的任務數（一個任務可同時缺多種）

| 能力代號 | 任務數 |
| --- | --- |
| eobj-interact | 169 |
| event-enemies | 112 |
| quest-battle | 78 |
| instance-duty | 52 |
| emote | 11 |
| grand-company | 9 |
| equip-check | 4 |
| duty-unlock-effect | 4 |
| hand-over-multi | 2 |
| event-npc | 2 |
| combo-credit | 2 |
| wait-at-location | 1 |
| use-action | 1 |

## 嚴格算法（只有 playable-* 與缺的能力都開放的任務算能力齊備）

現況：能力齊備 178，可自然到達 46（主線 11）。
- uldah：3／242，停在第 4 站：66207 美味的慰勞品〔缺 hand-over-multi〕
- gridania：4／241，停在第 5 站：65981 追蹤可疑者〔缺 eobj-interact,quest-battle〕
- limsa：0／241，停在第 1 站：65643 歡迎來到海洋之都〔needs-live-measurement〕

### 只開一種能力

| 開放 | 放行的等待任務 | 可自然到達 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |
| --- | --- | --- | --- | --- | --- |
| hand-over-multi | 1 | 47 | 4 | 4 | 0 |
| eobj-interact | 40 | 49 | 3 | 4 | 0 |
| grand-company | 3 | 49 | 3 | 4 | 0 |
| duty-unlock-effect | 4 | 48 | 3 | 4 | 0 |
| event-enemies | 40 | 46 | 3 | 4 | 0 |
| instance-duty | 25 | 46 | 3 | 4 | 0 |
| quest-battle | 21 | 46 | 3 | 4 | 0 |
| emote | 4 | 46 | 3 | 4 | 0 |
| equip-check | 4 | 46 | 3 | 4 | 0 |
| combo-credit | 0 | 46 | 3 | 4 | 0 |
| event-npc | 0 | 46 | 3 | 4 | 0 |
| use-action | 0 | 46 | 3 | 4 | 0 |
| wait-at-location | 0 | 46 | 3 | 4 | 0 |

### 依序累加（每一步挑讓三城連續站數合計最大的那一種）

| 步 | 加開 | 放行的等待任務累計 | 可自然到達 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | hand-over-multi | 1 | 47 | 4 | 4 | 0 |
| 2 | quest-battle | 23 | 50 | 7 | 4 | 0 |
| 3 | event-enemies | 65 | 57 | 14 | 4 | 0 |
| 4 | eobj-interact | 205 | 89 | 22 | 7 | 0 |
| 5 | equip-check | 209 | 92 | 25 | 7 | 0 |
| 6 | instance-duty | 255 | 119 | 47 | 7 | 0 |
| 7 | emote | 266 | 134 | 49 | 7 | 0 |
| 8 | grand-company | 275 | 143 | 49 | 7 | 0 |
| 9 | combo-credit | 277 | 146 | 49 | 7 | 0 |
| 10 | event-npc | 279 | 149 | 49 | 7 | 0 |
| 11 | duty-unlock-effect | 283 | 151 | 49 | 7 | 0 |
| 12 | use-action | 284 | 151 | 49 | 7 | 0 |
| 13 | wait-at-location | 285 | 151 | 49 | 7 | 0 |

四種主要能力全開後：
- uldah：3／242，停在第 4 站：66207 美味的慰勞品〔缺 hand-over-multi〕
- gridania：7／241，停在第 8 站：69391 森林面對的威脅〔needs-live-measurement〕
- limsa：0／241，停在第 1 站：65643 歡迎來到海洋之都〔needs-live-measurement〕

所有能力代號全開後（剩下的就是缺資料、待整合、需量測）：
- uldah：49／242，停在第 50 站：69394 林中摯友〔needs-live-measurement〕
- gridania：7／241，停在第 8 站：69391 森林面對的威脅〔needs-live-measurement〕
- limsa：0／241，停在第 1 站：65643 歡迎來到海洋之都〔needs-live-measurement〕

## 寬鬆算法（待整合與需量測也算能力齊備）

現況：能力齊備 227，可自然到達 54（主線 16）。
- uldah：3／242，停在第 4 站：66207 美味的慰勞品〔缺 hand-over-multi〕
- gridania：4／241，停在第 5 站：65981 追蹤可疑者〔缺 eobj-interact,quest-battle〕
- limsa：4／241，停在第 5 站：66079 海詞石窟的潛伏者〔缺 eobj-interact,quest-battle〕

### 只開一種能力

| 開放 | 放行的等待任務 | 可自然到達 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |
| --- | --- | --- | --- | --- | --- |
| hand-over-multi | 1 | 55 | 4 | 4 | 4 |
| eobj-interact | 40 | 57 | 3 | 4 | 4 |
| grand-company | 3 | 57 | 3 | 4 | 4 |
| duty-unlock-effect | 4 | 56 | 3 | 4 | 4 |
| event-enemies | 40 | 54 | 3 | 4 | 4 |
| instance-duty | 25 | 54 | 3 | 4 | 4 |
| quest-battle | 21 | 54 | 3 | 4 | 4 |
| emote | 4 | 54 | 3 | 4 | 4 |
| equip-check | 4 | 54 | 3 | 4 | 4 |
| combo-credit | 0 | 54 | 3 | 4 | 4 |
| event-npc | 0 | 54 | 3 | 4 | 4 |
| use-action | 0 | 54 | 3 | 4 | 4 |
| wait-at-location | 0 | 54 | 3 | 4 | 4 |

### 依序累加（每一步挑讓三城連續站數合計最大的那一種）

| 步 | 加開 | 放行的等待任務累計 | 可自然到達 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | hand-over-multi | 1 | 55 | 4 | 4 | 4 |
| 2 | quest-battle | 23 | 58 | 7 | 4 | 4 |
| 3 | eobj-interact | 100 | 78 | 7 | 14 | 6 |
| 4 | event-enemies | 205 | 122 | 22 | 21 | 6 |
| 5 | emote | 216 | 146 | 22 | 21 | 21 |
| 6 | equip-check | 220 | 154 | 25 | 24 | 24 |
| 7 | instance-duty | 266 | 274 | 103 | 102 | 102 |
| 8 | event-npc | 268 | 335 | 161 | 160 | 160 |
| 9 | combo-credit | 270 | 347 | 161 | 160 | 160 |
| 10 | wait-at-location | 271 | 357 | 161 | 160 | 160 |
| 11 | grand-company | 280 | 366 | 161 | 160 | 160 |
| 12 | duty-unlock-effect | 284 | 368 | 161 | 160 | 160 |
| 13 | use-action | 285 | 368 | 161 | 160 | 160 |

四種主要能力全開後：
- uldah：3／242，停在第 4 站：66207 美味的慰勞品〔缺 hand-over-multi〕
- gridania：21／241，停在第 22 站：65985 大御靈祭典〔缺 equip-check〕
- limsa：6／241，停在第 7 站：66002 倒賣的疑惑〔缺 emote,eobj-interact,event-enemies〕

所有能力代號全開後（剩下的就是缺資料、待整合、需量測）：
- uldah：161／242，停在第 162 站：70058 超越幻想，究極武器〔missing-data〕
- gridania：160／241，停在第 161 站：70058 超越幻想，究極武器〔missing-data〕
- limsa：160／241，停在第 161 站：70058 超越幻想，究極武器〔missing-data〕

## 各能力在三城主線上第一次出現的站

| 能力代號 | 烏爾達哈 | 格里達尼亞 | 利姆薩 |
| --- | --- | --- | --- |
| eobj-interact | 第 15 站 69389 其名為屈伊伯龍男爵（Lv10） | 第 5 站 65981 追蹤可疑者（Lv5） | 第 5 站 66079 海詞石窟的潛伏者（Lv5） |
| event-enemies | 第 8 站 65843 礦石狂（Lv4） | 第 15 站 65917 調查飛行的魔物（Lv10） | 第 7 站 66002 倒賣的疑惑（Lv5） |
| quest-battle | 第 5 站 66086 大霸王樹下（Lv4） | 第 5 站 65981 追蹤可疑者（Lv5） | 第 5 站 66079 海詞石窟的潛伏者（Lv5） |
| instance-duty | 第 26 站 65781 挑戰沙斯塔夏之人（Lv15） | 第 25 站 65781 挑戰沙斯塔夏之人（Lv15） | 第 25 站 65781 挑戰沙斯塔夏之人（Lv15） |
| emote | 第 48 站 66251 初次接觸（Lv21） | 第 47 站 66251 初次接觸（Lv21） | 第 7 站 66002 倒賣的疑惑（Lv5） |
| grand-company | — | — | — |
| equip-check | 第 23 站 66088 王宮的晚餐會（Lv14） | 第 22 站 65985 大御靈祭典（Lv14） | 第 22 站 66081 後桅塔晚餐會（Lv14） |
| duty-unlock-effect | — | — | — |
| hand-over-multi | 第 4 站 66207 美味的慰勞品（Lv4） | — | — |
| event-npc | 第 104 站 66391 永遠的海雄旅團（Lv33） | 第 103 站 66391 永遠的海雄旅團（Lv33） | 第 103 站 66391 永遠的海雄旅團（Lv33） |
| combo-credit | — | — | — |
| wait-at-location | — | — | — |
| use-action | — | — | — |

## 只缺單一能力、前置已可玩的最早任務（各列前 6 筆）

### eobj-interact

- 65711 尋找測量器材（main，Lv4）定義檔未列
- 65582 雙眼與單弓（class，Lv5）定義檔未列
- 65913 蒼月茸的威脅（main，Lv10）定義檔未列
- 66156 救濟之光（main，Lv18）定義檔未列
- 66323 怨念之岩（main，Lv28）定義檔未列
- 66384 友情之果（main，Lv33）定義檔在主樹

### event-enemies

- 65843 礦石狂（main，Lv4）定義檔未列
- 65938 土地的希望（main，Lv10）定義檔未列
- 65951 不見蹤影的造船師（main，Lv10）定義檔在主樹
- 66039 奪回娜夏孔雀石！（main，Lv10）定義檔在主樹
- 66246 誘人的特產（main，Lv20）定義檔在主樹
- 66311 異邦的羈絆（main，Lv27）定義檔未列

### quest-battle

- 66005 背叛的代價（main，Lv9）定義檔在主樹
- 65872 銅刃之中的正義（main，Lv14）定義檔在主樹
- 66080 雨燕塔殖民地的黑暗（main，Lv14）定義檔未列
- 65624 大鬥將的末路（main，Lv50）定義檔在主樹
- 66992 絕不倒下（main，Lv50）定義檔在主樹

### instance-duty

- 65781 挑戰沙斯塔夏之人（main，Lv15）定義檔在主樹
- 66213 在塔姆塔拉的深處（main，Lv16）定義檔未列
- 66368 布雷福洛克斯的乳酪（main，Lv32）定義檔在主樹
- 66055 暴虐風神迦樓羅（main，Lv44）定義檔在主樹
- 65899 艾奧傑亞的支柱（main，Lv50）定義檔在主樹
- 66897 決戰利姆薩・羅敏薩（main，Lv50）定義檔在主樹

### emote

- 66280 蠻神拉姆（main，Lv24）定義檔在主樹
- 69408 士氣如火（main，Lv49）定義檔未列

### grand-company

- 66236 我的專屬陸行鳥（雙蛇黨）（other，Lv20）定義檔在主樹
- 66237 我的專屬陸行鳥（黑渦團）（other，Lv20）定義檔不在主樹：data/original-client/quests/e27-gap-unlock-1/66237.json
- 66238 我的專屬陸行鳥（不滅隊）（other，Lv20）定義檔未列

### equip-check

- 65985 大御靈祭典（main，Lv14）定義檔未列
- 66081 後桅塔晚餐會（main，Lv14）定義檔未列
- 66088 王宮的晚餐會（main，Lv14）定義檔未列

### duty-unlock-effect

- 66515 調查澤梅爾要塞（other，Lv41）定義檔不在主樹：data/original-client/quests/e27-gap-unlock-2/66515.json
- 66406 古神殿的陰影（other，Lv47）定義檔不在主樹：data/original-client/quests/e27-gap-unlock-2/66406.json

### hand-over-multi

- 66207 美味的慰勞品（main，Lv4）定義檔未列

## 三座城主線前 25 站的安裝現況

正式＝在 playable.json；試玩＝有 trial/<id>.json；e27＝主樹上有 e27-*/<id>.json；基準＝definitions-e25d.json 有這筆。

### uldah

| 站 | 任務 | Lv | 狀態表 | 正式 | 試玩 | e27 | 基準 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 66130 歡迎來到沙漠之都 | 1 | playable-live-verified | 是 |  |  | 是 |
| 2 | 66104 冒險者入門 | 1 | playable-live-verified | 是 |  |  | 是 |
| 2 | 66105 冒險者入門 | 1 | playable-live-verified | 是 |  |  | 是 |
| 2 | 66106 冒險者入門 | 1 | playable-untested | 是 |  | e27-gap-cap-3 | 是 |
| 3 | 66131 前往烏爾達哈調車庫 | 4 | playable-untested | 是 |  |  | 是 |
| 4 | 66207 美味的慰勞品 | 4 | 缺 hand-over-multi |  | 是 |  | 是 |
| 5 | 66086 大霸王樹下 | 4 | 缺 quest-battle | 是 |  | e27-gap-data-1 | 是 |
| 6 | 65839 預約的禮品 | 4 | playable-untested | 是 |  |  | 是 |
| 7 | 69388 備戰 | 4 | playable-untested | 是 |  |  | 是 |
| 8 | 65843 礦石狂 | 4 | 缺 event-enemies |  |  |  | 是 |
| 9 | 65856 成功的兩面 | 9 | 缺 hand-over-multi,quest-battle |  | 是 | e27-gap-data-5 | 是 |
| 10 | 66159 前往地平關 | 10 | playable-untested | 是 |  |  | 是 |
| 11 | 65864 寶石商人的憂鬱 | 10 | playable-untested | 是 |  |  | 是 |
| 12 | 66039 奪回娜夏孔雀石！ | 10 | 缺 event-enemies |  |  | e27-gap-data-3 | 是 |
| 13 | 65865 嗡嗡嗡的傢伙們 | 10 | playable-untested | 是 |  |  | 是 |
| 14 | 65866 貧民區的聯隊長 | 10 | playable-untested | 是 |  |  | 是 |
| 15 | 69389 其名為屈伊伯龍男爵 | 10 | 缺 eobj-interact,event-enemies |  | 是 | e27-gap-cap-3 | 是 |
| 16 | 65868 世代相傳的護身刀 | 10 | playable-untested | 是 |  |  | 是 |
| 17 | 65869 前往足跡谷 | 10 | playable-untested | 是 |  |  | 是 |
| 18 | 65870 下酒還得有魚肉 | 10 | playable-untested | 是 |  |  | 是 |
| 19 | 65872 銅刃之中的正義 | 14 | 缺 quest-battle |  |  | e27-gap-order-4 | 是 |
| 20 | 66164 落日下的銀胄團 | 14 | playable-untested | 是 |  |  | 是 |
| 21 | 66087 至寶的暗影 | 14 | 缺 eobj-interact,quest-battle |  |  | e27-gap-cap-3 | 是 |
| 22 | 66177 籌備晚餐會 | 14 | playable-untested | 是 |  |  | 是 |
| 23 | 66088 王宮的晚餐會 | 14 | 缺 equip-check |  |  |  | 是 |
| 24 | 66064 海都與森都 | 14 | 缺 eobj-interact |  |  | e27-gap-order-5 | 是 |
| 25 | 66209 海都的工作 | 14 | playable-untested | 是 |  |  | 是 |

### gridania

| 站 | 任務 | Lv | 狀態表 | 正式 | 試玩 | e27 | 基準 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 65575 歡迎來到森林之都 | 1 | playable-untested | 是 |  |  | 是 |
| 2 | 65621 冒險者入門 | 1 | playable-untested | 是 |  | e27-gap-cap-3 | 是 |
| 2 | 65659 冒險者入門 | 1 | playable-untested | 是 |  | e27-gap-cap-3 | 是 |
| 2 | 65660 冒險者入門 | 1 | playable-untested | 是 |  |  | 是 |
| 3 | 65564 前往烤餅練兵所 | 4 | playable-untested | 是 |  |  | 是 |
| 4 | 65737 傭兵之道 | 4 | playable-untested | 是 |  |  | 是 |
| 5 | 65981 追蹤可疑者 | 5 | 缺 eobj-interact,quest-battle |  |  |  | 是 |
| 6 | 69390 沙蚤的卵袋 | 4 | playable-untested | 是 |  |  | 是 |
| 7 | 65711 尋找測量器材 | 4 | 缺 eobj-interact |  |  |  | 是 |
| 8 | 69391 森林面對的威脅 | 4 | needs-live-measurement |  |  |  | 是 |
| 9 | 65665 牢獄之影 | 9 | 缺 quest-battle |  |  | e27-gap-data-3、e27-gap-order-4 | 是 |
| 10 | 65712 彎枝牧場的邀請 | 10 | playable-untested | 是 |  |  | 是 |
| 11 | 65912 制裁侵略者！ | 10 | playable-untested | 是 |  |  | 是 |
| 12 | 65913 蒼月茸的威脅 | 10 | 缺 eobj-interact |  | 是 |  | 是 |
| 13 | 65915 潛入牧場的黑影 | 10 | 缺 eobj-interact |  | 是 | e27-gap-cap-1 | 是 |
| 14 | 65916 傳閱傳令信 | 10 | playable-untested | 是 |  |  | 是 |
| 15 | 65917 調查飛行的魔物 | 10 | 缺 eobj-interact,event-enemies |  |  | e27-gap-cap-2 | 是 |
| 16 | 65920 無聲的警鐘 | 10 | playable-untested | 是 |  |  | 是 |
| 17 | 65923 取回遺留的貨物 | 10 | 缺 eobj-interact,event-enemies |  |  | e27-gap-cap-3 | 是 |
| 18 | 65697 蕾亞的遺物 | 14 | 缺 quest-battle |  |  | e27-gap-data-2、e27-gap-order-4 | 是 |
| 19 | 65982 不安的預兆 | 14 | playable-untested | 是 |  |  | 是 |
| 20 | 65983 大樹之蔭下蠢動的黑暗 | 14 | 缺 eobj-interact,quest-battle |  |  | e27-gap-cap-2 | 是 |
| 21 | 65984 祭典的準備 | 14 | playable-untested | 是 |  |  | 是 |
| 22 | 65985 大御靈祭典 | 14 | 缺 equip-check |  |  |  | 是 |
| 23 | 66043 海都與沙都 | 14 | 缺 eobj-interact |  |  |  | 是 |
| 24 | 66210 海都的工作 | 14 | playable-untested | 是 |  |  | 是 |
| 25 | 65781 挑戰沙斯塔夏之人 | 15 | 缺 instance-duty |  |  | e27-gap-cap-2 | 是 |

### limsa

| 站 | 任務 | Lv | 狀態表 | 正式 | 試玩 | e27 | 基準 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 65643 歡迎來到海洋之都 | 1 | needs-live-measurement |  | 是 |  | 是 |
| 2 | 65644 冒險者入門 | 1 | playable-untested | 是 |  |  | 是 |
| 2 | 65645 冒險者入門 | 1 | definition-ready-pending-integration |  |  | e27-gap-data-2 | 是 |
| 3 | 65998 前往盛夏農莊 | 4 | playable-untested | 是 |  |  | 是 |
| 4 | 65999 猛者的風度 | 4 | playable-untested | 是 |  |  | 是 |
| 5 | 66079 海詞石窟的潛伏者 | 5 | 缺 eobj-interact,quest-battle | 是 |  |  | 是 |
| 6 | 66001 海盜登陸 | 5 | playable-untested | 是 |  |  | 是 |
| 7 | 66002 倒賣的疑惑 | 5 | 缺 emote,eobj-interact,event-enemies |  |  |  | 是 |
| 8 | 66003 芳香的陸上勇者 | 5 | 缺 eobj-interact |  | 是 | e27-gap-order-6 | 是 |
| 9 | 66004 海盜往事 | 5 | playable-untested | 是 |  |  | 是 |
| 10 | 66005 背叛的代價 | 9 | 缺 quest-battle |  |  | e27-gap-data-2 | 是 |
| 11 | 65933 前往天梯 | 10 | playable-untested | 是 |  |  | 是 |
| 12 | 65938 土地的希望 | 10 | 缺 event-enemies |  | 是 |  | 是 |
| 13 | 65939 燈塔異狀 | 10 | 缺 eobj-interact,event-enemies |  |  |  | 是 |
| 14 | 65942 前往莫拉比造船廠 | 10 | playable-untested | 是 |  |  | 是 |
| 15 | 65948 杳無音訊的造船師 | 10 | playable-untested | 是 |  |  | 是 |
| 16 | 65951 不見蹤影的造船師 | 10 | 缺 event-enemies |  | 是 | e27-gap-order-3 | 是 |
| 17 | 65949 警惕海盜的目光 | 10 | definition-ready-pending-integration |  | 是 | e27-a | 是 |
| 18 | 65950 烈火中的勝利號 | 14 | 缺 eobj-interact,quest-battle |  |  | e27-gap-data-1 | 是 |
| 19 | 66225 藍色的刺青 | 14 | playable-untested | 是 |  |  | 是 |
| 20 | 66080 雨燕塔殖民地的黑暗 | 14 | 缺 quest-battle |  |  |  | 是 |
| 21 | 66226 紳士淑女的嗜好 | 14 | playable-untested | 是 |  |  | 是 |
| 22 | 66081 後桅塔晚餐會 | 14 | 缺 equip-check |  |  |  | 是 |
| 23 | 66082 森都與沙都 | 14 | 缺 eobj-interact |  |  |  | 是 |
| 24 | 66210 海都的工作 | 14 | playable-untested | 是 |  |  | 是 |
| 25 | 65781 挑戰沙斯塔夏之人 | 15 | 缺 instance-duty |  |  | e27-gap-cap-2 | 是 |
