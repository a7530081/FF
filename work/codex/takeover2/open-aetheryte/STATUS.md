# open-aetheryte 第二波替代修補

**待確認**。原線缺少 REVIEW.md，WAVE2-SUMMARY.md 的修正內容已截斷。已讀原 STATUS；不能由摘要推定已通過完整複查。原檔未見固定磁碟機路徑，原檢查器會匯入建置器。替代版只含資料表與 register.json，清空 checks，無執行入口。

**MEASURED**　與 data/original-client/travel/aetherytes.json 及 npcs 的水晶列比對，68 筆中 27 筆列入傳送，41 筆為都市傳送點。45 筆有擺放，逐筆比對位置、實例及 handlerId 等於 0x50000 加水晶 ID。23 筆缺擺放，其中 10 筆也缺到達資料。

**OPEN**　傳送費公式、原始傳送與返回連結授予條件、主水晶能否連動解鎖其他傳送點，均未驗。

## 離線核對

僅替代 work/e27/lanes/open-aetheryte 原修補，兩份不可併套。獨立驗證器比對原補丁雜湊與展開資料、核查內容並重算輸出。從儲存庫根目錄可執行

```powershell
py -3 -I -B -X utf8 work/codex/takeover2/open-aetheryte/verify.py
git apply --check --whitespace=error-all work/codex/takeover2/open-aetheryte/replacement.patch
```

**MEASURED**　以上核對與 SHA256SUMS 比對通過。雜湊對應 UTF-8、LF；verify.py 預設唯讀，加 --write 只重產同目錄的修補、雜湊與 verified.json。不匯入原線程式，未套用、建置、啟動伺服器或實機驗證。
