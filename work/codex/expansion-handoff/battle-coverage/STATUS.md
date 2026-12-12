# 五版戰鬥合編

MEASURED　基準 9e230bfa，從根目錄執行 `py -3 -B work/codex/expansion-handoff/battle-coverage/verify.py`。在獨立副本試套 214 份提案，載入 5,239 筆任務，逐欄比對全部 45 筆戰鬥計畫，其他任務未命中該查表。RunService 公開實例方法有 315 個 enabled 布林參數，4 個必填，其餘預設 false。

首次合編發現 seven-returns 的 DuskReturn(int) 遮蔽另一提案的類別，DuskReceipts.cs 第 47、64、76 行報 CS0119。最後一份 qualify.patch 僅限定三個型別名稱，合編複驗通過。順序見 [apply-order](apply-order.md)，雜湊以 LF 計。

INFERRED　[逐站表](quest-status.json) 依各包既有離線結果記錄 38 筆條件式領獎、7 筆待補證。此次合編不重播全部領獎，也不注入 68064 測試限定的計數欄。剩餘 294 站見 [queue](queue.json)。

OPEN　未整合、未實機。[現場核對表](live-batch.md) 列出每站缺口。
