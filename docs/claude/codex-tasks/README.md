# 交給 Codex 的任務

每個 .txt 是一段純文字提示詞。00 是共用規則，每次都要放在最前面。

| 檔案 | 內容 | 建議強度 | 會不會建置或跑測試 |
| --- | --- | --- | --- |
| 01-inventory | 盤點中斷的那條線 | medium | 不會 |
| 02-baseline | 建置與測試基線 | medium | 會 |
| 03-test-fixes | 測試裡的三個老問題 | medium | 會 |
| 04-paths | 寫死的磁碟路徑 | medium | 不會 |
| 05-pack10-data | 怪物技能表與沙斯塔夏時間軸 | high | 不會 |
| 06-pack11-offline | 戰鬥時序與職業量表的離線修正 | high | 不會 |
| 07-kill-binding | 擊殺目標綁定 | high | 不會 |
| 08-docs-split | 文件拆分與現況檔草稿 | medium | 不會 |
| 09-save-backup | 存檔備份工具的審查與接法 | medium | 不會 |
| 10-store-tests | 商城的兩個測試 | medium | 會 |
| 11-cleanup-list | 可以刪除的東西清單 | medium | 不會 |
| 12-unlock-rank | 解鎖排序：整理每個任務還缺什麼，算出先做哪一項能多走到最多任務 | medium | 不會，只跑工具自己的測試 |
| 13-sheet-lookups | 靜態查表：技能解鎖、血量公式、離開開場區域、任務戰鬥對照等八項 | medium | 不會 |
| 14-data-config-inventory | data、config、state 的上傳前盤點：大小、分類、機密掃描、建議清單。只盤點，提交要等擁有者回覆 | medium | 不會 |
| 15-data-config-upload | 擁有者同意後把 config 與主線會讀的 data 提交到 main，並量測主線會讀的轉換快取 | medium | 不會 |
| 16-cache-cleanup-list | 轉換快取與 state 的可刪除清單：主線會讀哪些、哪些只有舊用戶端用。只列清單，擁有者自己刪 | medium | 不會 |
| 17-reference-index | 擁有者的參考資料夾的索引與十條抽查。只讀，裡面的內容當線索不當事實 | high | 不會 |
| 18-event-enemy-wiring | 事件敵人的規則端接線，做成修補檔，在獨立的工作副本裡建置並只跑 Quests.Checks | high | 會，只在 work/codex 底下的副本 |
| 19-takeover-prep | Claude Code 連不上時的接手準備：在獨立副本裡把小修正、過場動畫能力、事件敵人接線做成一疊驗證過的修補檔，外加實機檢查表 | high | 會，只在 work/codex 底下的副本 |
| 20-next-round | 下一輪：修正兩個修補檔的套用問題（BOM、換行），商城兩個測試與測試流程老問題的靜態判讀與修補檔，存檔備份工具審查，等 Claude Code 提交後重新對基準 | high | 只在 work/codex 底下的副本，不監聽連接埠 |
| 21-systems-batch | 系統功能大批次：用擁有者的參考資料夾畫出還沒接上的系統地圖，再替房屋、金蝶遊樂場與另外 6 個系統各做一份離線開發包（規格、資料腳本、規則端修補檔、實機檢查表） | high | 只在 work/codex 底下的副本，不監聽連接埠 |
| 22-arr-base | 2.0 基礎優先（排在 21 前面）：算出三城連續主線長度的路線圖，再照順序把 scene-order、eobj、event-enemy 能力開關、quest-battle、instance-duty 等一層一層做成驗證過的修補檔 | high | 只在 work/codex 底下的副本，不監聽連接埠 |
| 23-arr-complete | 2.0 完工（取代舊順序）：做完剩下三層能力，再把每一項能力補齊到整個 521 個任務的範圍（含主線要求的 23 個副本與討伐戰），交出套用順序、合併的實機清單與逐任務狀態表；之後才是 20 的 B 到 D、21，最後替 3.0 做靜態路線圖 | high 或最高 | 只在 work/codex 底下的副本，不監聽連接埠 |
| 24-arr-round2 | 2.0 完工第二輪：對齊新主線、17 個副本與討伐戰、351 個 OPEN、第 12 到 14 層、蒼天第一層 | high 或最高 | 只在 work/codex 下的副本做，不開監聽 |
| 25-round3 | 一路做到最新版本：2.0 收尾與交接包；8 包單人系統交接、房屋與金碟補完整、其餘 39 個系統；蒼天到黃金 7.3 逐一做路線圖、定義、十項能力、副本、新職業與新系統。進度記在 work/codex/PROGRESS.md，貼「繼續任務 25」即可接續 | high 或最高 | 只在 work/codex 下的副本做，不開監聽 |
| 26-takeover | 接手：擁有者有空時才貼。先唯讀回報現況；擁有者沒明講就只寫 work/codex，明講「由你接手整棵樹」且 Claude Code 沒在寫才成為唯一寫入者，照各波摘要整合修補線 | high 或最高 | 不啟動遊戲、不刪檔、不搬遷；實機要擁有者在場 |
| 27-takeover-b | 任務 26 的補充：Claude Code 週額度用完後由 Codex 接手整棵樹。先分清未提交的修補線產出與改到一半的主程式，再修第三場實機的 12 項缺陷、照整合清單整合 | high 或最高 | 同任務 26；未提交的主程式修改不挑、不還原、不丟棄 |
| 28-full-scope | 任務 26、27 的補充：擁有者決定全部交給 Codex 之後，3.0 到 7.3 與其餘單人系統的提案也由 Codex 自己整合進主樹（預設關閉），每段交逐任務狀態表與實機清單；Claude Code 未提交的工作留在本機、不另外備份 | high 或最高 | 同任務 26；整合不等於開放，實機要擁有者在場 |

用工具執行：`python tools/claude/run_codex.py --tasks 1 2`。它會把 00 和選定的任務接起來，用 gpt-6.1-sol 執行。
手動執行：把 00 的內容和任務的內容依序貼進 Codex。
今晚的順序見 ../now.md（最新），舊的分批在 ../tonight.md，模型的選擇見 ../dispatch.md。
