# 第四波 2.x 副本 A

MEASURED　重新生成原線 12 個檔案，檢查器改用 E27_EXD 指向本機既有 named_tables/exd，未設或不存在即拒絕。九份資料原樣保留。原 register.json 未標候選，因此另標 20、24 的 bossIdentity 為 candidate 及版本分段為 INFERRED，不改狀態。未變更現有資料庫。

INFERRED　版本分段仍為推定。20、24 為候選，21、23、25 擱置，沒有任何已核實通關觸發。OPEN　整合後仍需重跑原線檢查與測試。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/duty2x-a/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
