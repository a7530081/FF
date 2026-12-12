# open-chocobo 第二波替代修補

**待確認**。原線缺少 REVIEW.md，已讀 STATUS 與 WAVE2-SUMMARY.md，摘要明列兩處路徑與一處呼叫建置器的子程序，其他複查細項截斷。替代版只交四份資料，清空 register.tools。原始 build、check 及 gate 程式不隨包交付，沒有可執行門檻。

**MEASURED**　五件任務逐筆核對本機名稱、等級、授受者、互斥與軍團欄位。六份 Buddy 表只驗證筆數與資料長度。91 個有路線的驛站中，九個可在 transports 對到 NPC 基底和目的地，七個具有該檔的實例，八個可對到 npcs 的驛站處理器。porters.json 增加 placementAudit 說明這三種數字的差異。

- 1179661 白銀市集在 data/territories/transports/w1f1.json:1124–1167 有 1002295、3976242；本機 npcs/140.json 未找到對應處理器。
- 1179669、1179650 的 transports 實例陣列為空，npcs/129.json、132.json 各有相符處理器。九筆都不能直接宣稱已能乘坐。

**OPEN**　軍階、購買與交付、陸行鳥命名、同伴召喚、驛站開通與實際到達點待證。

## 離線核對

僅替代 work/e27/lanes/open-chocobo 原修補，兩份不可併套。獨立驗證器比對原補丁雜湊與展開資料、核查內容並重算輸出。從儲存庫根目錄可執行

```powershell
py -3 -I -B -X utf8 work/codex/takeover2/open-chocobo/verify.py
git apply --check --whitespace=error-all work/codex/takeover2/open-chocobo/replacement.patch
```

**MEASURED**　以上核對與 SHA256SUMS 比對通過。雜湊對應 UTF-8、LF；verify.py 預設唯讀，加 --write 只重產同目錄的修補、雜湊與 verified.json。不匯入原線程式，未套用、建置、啟動伺服器或實機驗證。
