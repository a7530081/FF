# 紅蓮 152–159 離線核對

八份 register 的 enabled、registered、live 都是 false。僅第三份保留原有九個 disabled 且有 blockedBy 的候選。162 個不同主線 ID 均未列入 playable。沒有執行客戶端或服務，實機一律 OPEN。

| 步驟 | 已驗證 | OPEN |
|---|---|---|
| 152 | x-sb-1，41 筆，含表格檢查 15/15 | 41 未登記，11 區缺預設 NPC 覆蓋 |
| 153 | x-sb-2，41 筆，8 個自測命中 | 41 未登記 |
| 154 | x-sb-3，41 筆，9 個負例命中 | 9 份停用定義、32 未登記，21 區缺預設 NPC 覆蓋 |
| 155 | x-sb-4，40 筆，38 個檢查通過 | 40 未登記。分段規則不同，第三段 ceil 與第四段 divmod 重複第 123 筆 68498，按任務 ID 去重 |
| 156 | 15 職業、112 動作、33 特性，16 個 JSON 重建一致，12 個負例命中 | 僅 6 個動作有實作標示。89 份定義均未登記，另 61 筆缺定義 |
| 157 | 8 份副本資料，14/14 變異與 8/8 測試通過 | 未加入 DutyCatalog。另 4 項保留與 15 場單人戰鬥待核對 |
| 158 | 6 區 30 任務與 24 野外風脈，重建一致，7 個負例命中，flight.json 54/54 與 flight-e17 6/6 一致 | 六區缺 travel、spawns，NPC 檔受旗標控制，未驗飛行 |
| 159 | 選修 430 筆，含表格檢查 27/27 | 430 未登記、59 區缺預設 NPC 覆蓋。蠻族與製作系統有檔案線索，未證明可用 |

## 範圍與重跑

在專案根目錄用專案 Python 執行 `python -B -X utf8 work/codex/takeover3/sb-audit/verify.py`。需預先設 E27_TC_EXD 指向唯讀 named_tables/exd。驗證器會在 work/e27/suite/tmp 下隔離測試，檢查 24 個誤開旗標變異。只重建能力與風脈，任務使用既有 checker 與原表核對，沒有執行引用外部工具或依賴 Git 的生成器。

兩端宣告共七項能力。依 work/original-client-run/event_flow.py 第 431 行起，quest-var-sync 需 OF_QUEST_VARS，event-abort-cleanup 需 OF_EVENT_ABORT，quest-battle 需 OF_QB_PROMPT、OF_QUEST_BATTLE=instance 與 OF_DUTY。保留原四項作舊候選篩選，交付還需 OF_QUEST_ALLOW_HANDOVER，未推定無條件有效。

served 的地圖欄只指預設旗標下可見的 NPC 放置檔覆蓋。依 event_flow.py 第 361–365 行，排除 OF_E27_EXPANSION_NPCS 控制的 190 區與 OF_BLK_TERRITORIES_ARR 的 6 區後剩 37 份檔案。這不證明能進區、能與 NPC 互動或能完成任務。
