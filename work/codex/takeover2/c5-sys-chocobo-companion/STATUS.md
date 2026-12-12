# 陸行鳥搭檔掛接修訂

MEASURED　STATUS.redacted.md 可取代原線說明。舊行僅在記憶體試套。proposal.patch 修訂 HOOKS.md 的 H3，任務快照發生 RuleException 時回傳空集合，拒絕未核實的解鎖。只有開關啟用且用到 4868 時才應查詢，查詢會寫快照回執。

OPEN　未接程式。召喚仍不放行。整合時清除 OF_E27_CHOCOBO_COMPANION，核對拒絕處理及側效應。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/c5-sys-chocobo-companion/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
