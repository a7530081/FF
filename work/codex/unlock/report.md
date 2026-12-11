# 解鎖排序

結論：保留原工具輸出並另算前置 any/all 與前端能力閘門。下列增加數是模型中的靜態可達增量，尚未實機驗收。

## standard

- cutscene：在前面項目已補齊的條件下增加 2 個，累計 37 個。INFERRED。

- data：在前面項目已補齊的條件下增加 10 個，累計 47 個。INFERRED。

- scene-order：在前面項目已補齊的條件下增加 9 個，累計 56 個。INFERRED。

## main_first

- cutscene：在前面項目已補齊的條件下增加 2 個，累計 37 個。INFERRED。

- data：在前面項目已補齊的條件下增加 10 個，累計 47 個。INFERRED。

- scene-order：在前面項目已補齊的條件下增加 9 個，累計 56 個。INFERRED。

## 清單自我檢查

輸入 521 筆，其中 main 298、class 183。missing 空集合 164，與現行 playable.json 的 164 筆相同。

從 coverage 補入 definitions 缺少的任務 [66053, 66280, 66282]，保守標 data。

quests.json 的 missing 按現行清單定義，以完成指定自我檢查。semantic-rank.json 另納入 listed-held 的前端閘門，避免開場清單列入即視為能玩。

rank.md/rank-main-first.md 是原工具輸出，其 Graph 會忽略未知前置並把 any 當 all。semantic-rank.json 由本任務的 SemanticGraph 修正，未知前置不算已完成，any 至少要有一項真的可達。

本任務以兩個小型回歸案例檢查 any/all、未知前置及循環前置。未修改原工具。

## 三城

- 烏爾達哈：從第一個主線起可連續完成 0 個；停在 66130 歡迎來到沙漠之都，缺 ['cutscene']。MEASURED-static 閘門，非實機測試。

- 格里達尼亞：從第一個主線起可連續完成 0 個；停在 65575 歡迎來到森林之都，缺 ['cutscene']。MEASURED-static 閘門，非實機測試。

- 利姆薩・羅敏薩：從第一個主線起可連續完成 0 個；停在 65643 歡迎來到海洋之都，缺 ['scene-order']。MEASURED-static 閘門，非實機測試。

## 未決與資料來源

分類為 data 的項目含缺欄位、尚未映射能力及缺少定義，詳細 unknown_requires 見 semantic-rank.json，不能將這個代號當作單一可交付功能。

排序不模擬職業、等級、前置物品等所有條件，故非新角色完整遊玩保證。任務名採來源 JSON 原文。

來源全為 data/original-client/quests/{playable,definitions-e25d,data-ready-e25d,playable-blocked-e25d,coverage-arr-e25d}.json，證據等級 MEASURED-static；live_verified 沿用原覆蓋紀錄。
