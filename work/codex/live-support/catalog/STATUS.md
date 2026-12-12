# B5–B7　試驗載入與能力邊界

**正式清單與放棄條件維持現況。** [filter.patch](filter.patch) 僅為 B5 提供獨立的資料檢查入口，預設與嚴格載入相同。以 6f32a13 正式 Runs 在全新副本重播，[21 項檢查通過](verified.json)。現有 187 個 playable 任務、順序和別名都保留。

## B5　不完整擊殺列

- 額外入口 QuestCatalog.LoadStationReview 只有顯式 enabled=true 且附診斷函式時才逐件排除。紀錄僅含任務編號和原因。兩種排列都隔離 65843（缺計數器及事件位置）、66039（缺 BNpcName），保留 66079、65938、66004。65938 的合法事件敵人會合併同位置，不能因 counter 為空就一律略過。
- 原 QuestCatalog.Load 和新入口未開啟時仍會拋例外。破損 JSON、缺 steps、重複 ID 仍失敗，不吞其他例外。未改名單、前置、存檔或實機讀取路徑。OPEN 仍要先確認兩件完整定義與出場規則，載入隔離不會自動補資料。

## B6　放棄

主線 QuestHost.cs 第 99 行仍要求 EventEnemiesOn。未當作一般操作開放。需要擁有者決定是否放寬。上線前另需證明放棄後場上物件與追蹤、事件物品、未結算收據一併清除，重接後舊擊殺不計。沒有第一場實機證據支持改預設。

## B7　能力

前端 event_flow.py 第 370 行、規則端 ClientQuests.cs 的 FrontServedCapabilities 與 station-trial.json 同為四項。第一場只量到入門的交付回傳，沒有驗證一般 eobj-interact、quest-battle、event-enemies、emote。**本次正式新增 0 項**。各自需量物件點擊與完成、真實進出與勝敗、生成和移除與本人擊殺、指定表情及錯目標拒絕，才能再評估。

重跑 `py -3 -B -X utf8 work/codex/live-support/catalog/verify.py`。本批的隔離工具以 LF 匯出 Git 來源，避免 Windows 自動換行導致差異無法套用。調整後一併重驗 A1、A16 的 73 項。
