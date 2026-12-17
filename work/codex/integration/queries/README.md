# 本機服務狀態查詢

查詢預設關閉。主機和前端均須明確設定 `OF_SERVICE_INDEX=1`，分項另需下表所列開關都設為 `1`。處理現有聊天入口傳入的 `services` 或 `services <項目>`，只在本機前端日誌產生 `SERVICES` 摘要。沒有新增遊戲視窗或封包。

`accepted=1` 只代表主機接受這次讀取。顯示的模組代表主機已載入服務，`reference_rows` 表示可查資料筆數。是否能自然解鎖、進場、完成及領獎要另行驗證。

| 項目 | 額外開關 | 主機訊息及操作 | 可記錄的摘要 |
| --- | --- | --- | --- |
| 省略或 `index` | 無 | `service-index` / `status` | 任務、副本、製作與採集職業、活動數量及部分服務開關 |
| `estate` | `OF_HOUSING`、`OF_ESTATE` | `estate-op` / `status` | 受理與否 |
| `saucer` | `OF_SAUCER` | `saucer-op` / `mgp-sync` | 受理與否 |
| `artisan` | `OF_DOH` | `artisan-op` / `actions` | 行動數量 |
| `company` | `OF_E27_GC` | `company-op` / `status` | 受理與否 |
| `weather` | `OF_E27_WEATHER_TIME` | `weather-op` / `status` | 天氣編號 |
| `retainer` | `OF_E27_RETAINERS` | `retainer-op` / `status` | 候選資料數量 |
| `fishing` | `OF_E27_FISHING` | `fishing-op` / `sync` | 當區釣點與提示數量 |
| `appearance` | `OF_APPEARANCE` | `appearance-op` / `status` | 理髮資格預檢回覆 |
| `fates` | `OF_E27_FATES` | `fates-op` / `status` | 當區危命定義查詢回覆 |
| `blue-book` | `OF_E27_BLUE_MAGE` | `blue-book-op` / `status` | 青魔圖鑑預檢回覆 |
| `duties`、`extreme`、`savage`、`ultimate` | `OF_DUTY`、`OF_DUTY_DIFFICULTY` | `duty-difficulty` / `list` | 全部或指定難度的參考數量。固定只要求第一筆 |
| `expansions` | `OF_DUTY`、`OF_EXPANSION_DUTIES` | `duty-op` / `expansion-list` | 資料片參考數量 |

## 安全邊界

- [查詢模組](../../../original-client-run/service_queries.py)只用固定訊息與欄位，不轉送聊天原文。沒有接受角色編號、任務狀態、交易數量、結果或自訂 JSON 的參數。拒絕與異常只記固定標記，略過身分、餘額、票券、原始回覆及錯誤說明。
- [前端](../../../original-client-run/bridge_front.py)的 `BridgeConn.on_client_ipc` 在一般聊天日誌前呼叫查詢入口，`on_rules` 先核對回覆。保留既有背包號碼作低 32 位，加入序號後的 `ctx` 範圍為 2⁵² 至 2⁵³−1。重連後即使背包號碼重用，也不會直接沿用前一筆查詢上下文。正常的副本及金蝶回覆繼續走原流程。
- 每個主題同時僅一筆，核對同一連線與角色、專用 `ctx`、回覆類型、動作及開關。收到進場或換區訊息立即取消，超過 10 秒在下一次訊息或查詢清除。重複、錯配與遲到的專用回覆不會落入原文日誌。
- [主機註冊表](../../../../src/Reimagined.OriginalFront/BridgeServices.cs)可查活動數量。分項只納入已驗明的讀取。收藏同步可能建立動作票券，卡片同步發回操作驗證碼，金蝶桌遊狀態會清除失效的桌局，委託、狩獵與外觀檢查也可能改變待處理交易，成就同步會要求寫回。這些操作均不在查詢清單中。

## 離線重跑

於專案根目錄執行以下命令。

```powershell
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/test_service_queries.py -v
```

2026-12-17 的[合成測試](../../../original-client-run/test_service_queries.py)共 14 項通過，涵蓋 16 個查詢、開關組合、欄位限制、切角、過期、亂序、連續重送、拒絕、傳送失敗，以及靜態核對兩處前端呼叫順序。這組測試沒有啟動服務、遊戲或讀取角色存檔。

下次既有實機驗證若需核對掛接，可在進區後查一次 `services`，由測試人員核對本機日誌即可。這個查詢本身不要求額外遊玩場次。
