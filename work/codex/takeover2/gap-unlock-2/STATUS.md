# 第三波副本解鎖第二組

MEASURED　以 71cdfea5 的基準表按同一條件重新選取 20 筆。對照四份定義與 unlock-facts 並查本機場景中的 ScreenImage、LogMessage 與 3702。原線生成腳本依賴台服安裝路徑。改交六份 JSON 的資料替代版，沒有安裝路徑及原生成或檢查腳本。登記陣列為空。原本只有清單與事實表明列關閉，四份候選定義也各加 enabled=false。

OPEN　清單與場景資料不能證明實際解鎖。未確認儲存位元、場景 4 互動與 66718 後繼，無讀取者前不放行。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/gap-unlock-2/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
