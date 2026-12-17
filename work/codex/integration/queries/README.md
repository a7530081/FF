# 本機服務狀態查詢

查詢預設關閉。主機和前端均須明確設定 `OF_SERVICE_INDEX=1`，分項另需下表所列開關都設為 `1`。處理現有聊天入口傳入的 `services` 或 `services <項目>`，只在本機前端日誌產生 `SERVICES` 摘要。沒有新增遊戲視窗或封包。

`accepted=1` 只代表主機接受這次讀取。顯示的模組代表主機已載入服務，`reference_rows` 表示可查資料筆數。是否能自然解鎖、進場、完成及領獎要另行驗證。

| 項目 | 額外開關 | 主機訊息及操作 | 可記錄的摘要 |
| --- | --- | --- | --- |
| 省略或 `index` | 無 | `service-index` / `status` | 任務、副本、製作與採集職業、活動數量，以及 21 個服務的掛接狀態 |
| `activities` | 無 | `service-index` / `status` | 16 個活動處理器各自是否已掛接，含成就、收藏、卡片、金碟遊藝、幻化、理符、狩獵與飛行進度 |
| `jobs` | 無 | `service-index` / `status` | 已登錄戰鬥職業、僅供審查的職業、製作與採集職業分開計數，另列換職與靈魂水晶處理器 |
| `progress` | 無 | `service-index` / `progress` | 當前角色的進度統計，僅顯示主機有提供的整數 |
| `estate` | `OF_HOUSING`、`OF_ESTATE` | `estate-op` / `status` | 受理與否 |
| `saucer` | `OF_SAUCER` | `saucer-op` / `mgp-sync` | 受理與否 |
| `artisan` | `OF_DOH` | `artisan-op` / `actions` | 行動數量 |
| `company` | `OF_E27_GC` | `company-op` / `status` | 受理與否 |
| `weather` | `OF_E27_WEATHER_TIME` | `weather-op` / `status` | 天氣編號 |
| `flight` | `OF_FLIGHT_PROGRESS` | `flight-op` / `status` | 目前區域編號、是否適用、任務和野外條件的需求數、核實數及證據是否完整 |
| `retainer` | `OF_E27_RETAINERS` | `retainer-op` / `status` | 候選資料數量 |
| `fishing` | `OF_E27_FISHING` | `fishing-op` / `sync` | 當區釣點與提示數量 |
| `chapters` | `OF_CHAPTERS` | `chapters-op` / `status` | 全部、當前已登錄與可進一步核對的主線筆數 |
| `appearance` | `OF_APPEARANCE` | `appearance-op` / `status` | 理髮資格預檢回覆 |
| `fates` | `OF_E27_FATES` | `fates-op` / `status` | 當區危命定義查詢回覆 |
| `blue-book` | `OF_E27_BLUE_MAGE` | `blue-book-op` / `status` | 青魔圖鑑預檢回覆 |
| `duties`、`extreme`、`savage`、`ultimate` | `OF_DUTY`、`OF_DUTY_DIFFICULTY` | `duty-difficulty` / `list` | 全部或指定難度的參考數量。固定只要求第一筆 |
| `expansions` | `OF_DUTY`、`OF_EXPANSION_DUTIES` | `duty-op` / `expansion-list` | 資料片參考數量 |

## 安全邊界

`services activities` 與 `services jobs` 都讀取主機註冊表，不會呼叫活動或執行轉職。掛接欄位的 `1` 表示已載入，`0` 表示未載入。活動清單遺失、格式錯誤或有重複列時，略過掛接欄位。註冊表中的職業數量與角色已取得的職業數量分開。

`services progress` 只接受 `achievements`、`titles`、`pendingRewards`、`emotes`、`songs`、`leves`、`cards`、`questsCompleted`、`questsActive`、`jobs` 十個統計欄位。缺失值、空值、布林、非整數、負數和超過一百萬的值都略過。待處理獎勵只顯示數量，不提供領取入口。

`services flight` 只由主機判斷當前區域，不能附加區域編號、其他角色、`inspect` 或自訂欄位。不適用時只列 `applicable=0` 和區域編號。適用時若尚無野外記錄，就略過 `verifiedField`，不推定為零。只列數量與 `evidenceComplete` 狀態，不列座標或點位明細。這個查詢不會呼叫 `flight-sync`、寫入解鎖或嘗試起飛。

- [查詢模組](../../../original-client-run/service_queries.py)只用固定訊息與欄位，不轉送聊天原文。沒有接受角色編號、任務狀態、交易數量、結果或自訂 JSON 的參數。拒絕與異常只記固定標記，略過身分、餘額、票券、原始回覆及錯誤說明。
- [前端](../../../original-client-run/bridge_front.py)的 `BridgeConn.on_client_ipc` 在一般聊天日誌前呼叫查詢入口，`on_rules` 先核對回覆。保留既有背包號碼作低 32 位，加入序號後的 `ctx` 範圍為 2⁵² 至 2⁵³−1。重連後即使背包號碼重用，也不會直接沿用前一筆查詢上下文。正常的副本及金蝶回覆繼續走原流程。
- 每個主題同時僅一筆，核對同一連線與角色、專用 `ctx`、回覆類型、動作及開關。收到進場或換區訊息立即取消，超過 10 秒在下一次訊息或查詢清除。重複、錯配與遲到的專用回覆不會落入原文日誌。
- [主機註冊表](../../../../src/Reimagined.OriginalFront/BridgeServices.cs)提供各活動的掛接狀態。收藏同步可能建立動作票券，卡片同步發回操作驗證碼，金碟桌遊狀態會清除失效的桌局，理符、狩獵與幻化檢查也可能改變待處理交易，成就同步會要求寫回。查詢清單均未採用這些操作。

## 離線重跑

於專案根目錄執行以下命令。

```powershell
work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/original-client-run/test_service_queries.py -v
```

2026-12-17 的[合成測試](../../../original-client-run/test_service_queries.py)共 21 項通過，涵蓋 21 個查詢、開關組合、欄位限制、切角、過期、亂序、連續重送、拒絕、傳送失敗，以及靜態核對兩處前端呼叫順序。特別測試三個摘要同時查詢、回覆順序顛倒、同一序號收到錯誤日誌、飛行條件不適用、野外核實數未知及禁止指定區域。這組測試沒有啟動服務、遊戲或讀取角色存檔。

[主機整合檢查](../verify_host.py)另行核對實際掛接的活動、角色統計的 10 個鍵、拒絕指定其他角色，以及重複讀取後儲存版本不變。未建立的紀錄省略數值。活動個數和已建立的角色紀錄各自統計。

下次既有實機驗證若需核對掛接，可在進區後查一次 `services`，由測試人員核對本機日誌即可。這個查詢本身不要求額外遊玩場次。
