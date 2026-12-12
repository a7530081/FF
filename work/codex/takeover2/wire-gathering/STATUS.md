# 採集接線修訂

MEASURED　STATUS.redacted.md 可取代原線說明。檔案路徑所在的整行已匿名化。舊行只在記憶體組成差異並核對可套用性。proposal.patch 取代原線程式修補，僅改 FSH 註解為漁師，未加入 hooks-reference。

OPEN　先有 sys-gathering 才可接線。仍待整合者核實七個入口及測試，未確認採集點、次數、產量或重生規則。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/wire-gathering/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
