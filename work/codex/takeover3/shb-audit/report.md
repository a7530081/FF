# SHB 161–168 離線驗證

八步新增檔的資料檢查通過。沒有開啟功能或新增正式登記，沒有啟動服務、讀存檔或實機測試。下表的 NPC 覆蓋只表示地圖檔存在。190 張新增圖預設關閉，僅有檔案不能推論執行時有 NPC。

|步驟|離線核對|OPEN|
|---|---|---|
|161 x-shb-1|主線 40 筆，46 項測試，地圖 13/14|68835 待互動與流程實測，1 筆任務戰鬥|
|162 x-shb-2|主線 39 筆，29 項測試，地圖 8/11|68857 待實測，3 筆任務戰鬥|
|163 x-shb-3|主線 39 筆，30 項測試，地圖 21/22|69158、69298 待實測，3 筆任務戰鬥|
|164 x-shb-4|主線 39 筆，39 項測試，地圖 37/40|69310、69552、69594 待實測，4 筆任務戰鬥。69546、69549、69550 僅保留原候選，registered、enabled、live 仍為 false|
|165 c5-shb-jobs|59 任務、17 職業、91 招式、53 關聯與 60 特性，兩組各 9 個變異皆抓到。地圖 35/48|register 空。12 筆任務戰鬥，職業、前置與未核實敵人等依各筆 blockerKinds 保留|
|166 c5-shb-duties|11 個副本檔核對表格，18/18 變異、8 個單元測試通過|尾王死亡綁定與實際通關未驗，維持關閉|
|167 c5-shb-currents|對本機表格重播 96 例，零失敗|實際解鎖與飛行未驗|
|168 c5-shb-optional|570 筆支線，13 項測試通過，地圖 43/102|16 筆任務戰鬥，重疊職業任務仍歸原分工，未登記|

四段主線共 157 筆。原本僅缺 NPC 檔的七筆改為 live-verification-open。未把地圖檔出現當作解除實機阻擋。支線與職業有重疊，表中數量不可直接加總。

能力快照取自 src/Reimagined.Runs/ClientQuests.cs 的 FrontServedCapabilities 與 work/original-client-run/event_flow.py 的 SUPPORTED_CAPABILITIES。兩端靜態集合均為七項，quest-var-sync、quest-battle、event-abort-cleanup 仍受開關限制。任務戰鬥入口、完成、返回獨立列為 OPEN。職業 ID 以預設 CombatClassIds 為準。六個 register 的 coverageNote 說明此口徑。

## 重跑方式

以本機 Python -I -B -X utf8 執行各步新增檢查器，將 TEMP、TMP、TMPDIR 指向專用暫存目錄。此次隔離限制暫存外寫入、存檔存取、子程序與網路連線。未執行 NPC 產生器或先前受限的 NPC 檢查器。

- 161 至 164 分別在 data/original-client/quests/e27-x-shb-1/checker、tools/original-client/quests/e27_x_shb_2 至 e27_x_shb_4，執行 check.py 與 test_check.py，參數為儲存庫根目錄。
- 165 執行 check_shb_abilities.py 與 check_shb_jobs.py，各加 --selftest。
- 166 執行 check_e27_shb.py --selftest 與 test_e27_shb.py。可用 E27_TABLES 指向本機表格。
- 167 執行 check_shb_currents.py，保留表格核對。
- 168 執行 check_e27_shb_optional.py 與 test_e27_shb_optional.py。
