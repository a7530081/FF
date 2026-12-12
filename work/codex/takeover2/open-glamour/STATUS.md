# open-glamour 第二波替代修補

**已修複查所列路徑，待整合審查**。對照原 STATUS、WAVE2-SUMMARY.md 與 REVIEW.md，原修補第 81 行使用固定安裝路徑。替代版只交 dossier 與 register，不附原建置器或其匯入者，靜態核對不依賴安裝磁碟位置。

**MEASURED**　66957、66958、68553、68554 的名稱、等級、授受者、互斥欄位符合本機任務。四件 offer 均關閉。兩筆商店資料 262459、262901 各有 19 項。投影台 2009439 的 CustomTalk 721347 對照 data/story/scenes/custom/cmndefprismbox_00451.json，REWARD_PROJECTION 值為 15 且含 OpenPrismBox，登記檔 defaultOn 為 false。

**INFERRED**　GeneralAction 22、25 的欄 4 同為 15，欄位語意與授予效果仍需驗證。

**OPEN**　投影台擺放、商店門檻、投影資料儲存、道具交付與客戶端顯示待證。

## 離線核對

僅替代 work/e27/lanes/open-glamour 原修補，兩份不可併套。獨立驗證器比對原補丁雜湊與展開資料、核查內容並重算輸出。從儲存庫根目錄可執行

```powershell
py -3 -I -B -X utf8 work/codex/takeover2/open-glamour/verify.py
git apply --check --whitespace=error-all work/codex/takeover2/open-glamour/replacement.patch
```

**MEASURED**　以上核對與 SHA256SUMS 比對通過。雜湊對應 UTF-8、LF；verify.py 預設唯讀，加 --write 只重產同目錄的修補、雜湊與 verified.json。不匯入原線程式，未套用、建置、啟動伺服器或實機驗證。
