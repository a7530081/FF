# 第五波 A · G1 尋寶

**兩項複查意見已納入 hooks-review.patch，未套用。** 僅修改 work/e27/lanes/c5-sys-treasure-hunt/HOOKS.md 整合說明。OF_TREASURE_HUNT 預設關閉，正式程式、原線修補與資料不變。

- H2 只有解鎖查詢捕捉 RuleException 並回傳 false，其他例外不吞掉。比照 Program.cs 的 duty-who 查詢。原提案兩處 questComplete 拒絕分支均回 not-unlocked，不會把查詢遭拒當成任務已完成。後續整合須測開關關閉、未解鎖、查詢遭拒與已完成四條路徑。
- 原行號標為當時工作樹，移除過時 HEAD 說法。audit.json 列明 d1e77a40 與並行工作樹的 H1–H4、F1–F3、project、例外處理先例與 QuestSnapshot 位置。以唯一文字錨點為準。
- 自寫靜態檢查通過 git apply --check、10 份 TC 來源頁 SHA256、Item 6688 與 45 筆不同 Level 座標的逐筆比對。另核對提案資料內 G1、重要物品 2001087、任務 66747、一般動作 19/20 對應 1694/1695。頁雜湊一致不代表每一個欄位的解釋已驗證。
- OPEN：道具查詢與消耗尚未綁定，解讀應拒絕。解讀封包、寶箱生成及內容、敵人、時限、標記與實機流程待補。30 米採三維距離、均勻抽點與類型 1/5 的取捨待擁有者決定。未執行原線程式、自測、建置或遊戲。

本目錄執行 `py -3 -B -X utf8 verify.py` 只核對。EXD_ROOT 可指定台服 EXD 目錄，SHA256SUMS 以 UTF-8 LF 計。
