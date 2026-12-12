# 第五波 A · 戰利品寶箱

**已完成兩項複查修正提案，預設關閉，未套用。** 基準 d1e77a40。原線 work/e27/lanes/c5-sys-loot-coffers 的服務修補保持原樣。

- portable-repro.patch 只新增未註冊的 JSON 變更清單，不會改原線或啟用服務。一般 diff 的刪除行會再次公開私人路徑，因此清單只記檔案相對路徑、修改前後 LF SHA256 與新行。整合時先核對來源雜湊，以原檔行號一次替換整行，再核對結果雜湊。原檔及歷史的路徑仍須由整合者處理。
- STATUS.md 第 102 行改用 `<scratchpad>/loot-repro`。repro-coffer-consume/Program.cs 第 5 行從單一引數或 E27_COFFER_ROOT 取根目錄。repro.csproj 第 3、4 行改用同一環境變數，預設按專案相對目錄往上五層。若移到外部副本，建置與執行需共用 E27_COFFER_ROOT。
- 自寫 verify.py 在記憶體產生三檔差異並作 git apply --check，同時核對提案 patch、XML 的三個引用、H1 至 H3 及 F1 在基準和工作目錄的唯一位置。TC Item 欄 9、20、21 對上 7 池全部 48 筆，共 31 種物品。原線 repro 的三份歷史文字紀錄顯示 31423 在原版、修補關閉、修補開啟後分別持有 0、0、1 件。本輪未執行該程式。
- OPEN：整合 H1–H3 與 F1 後才可驗證袋滿或堆疊滿時保留箱子，與已持有唯一物品的拒絕區分。OF_E27_LOOT_COFFERS 維持關閉。Duty checks、已開蓋的第二次 383 點擊、實機物品欄、機率與數量未驗。

本目錄執行 `py -3 -B -X utf8 verify.py` 只核對。EXD_ROOT 可指定台服 EXD 目錄。audit.json 記錄來源與錨點，SHA256SUMS 以 UTF-8 LF 計。未建置或啟動遊戲。
