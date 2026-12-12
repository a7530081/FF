# 紅蓮以前的第七星曆主線範圍核對

**第七星曆 80 個主線任務全部已包含在 521 筆 ARR 提案，亦全部存在於原生 Quest、ScenarioTree、專案 msq-arr.json 與 definitions-e25d.json。預設 QuestCatalog 的 playable.json 只收錄其中 37 個，缺 43 個。** 這是資料納入差額；沒有完整連跑的證據。

## 2.0 至蒼天的前置鏈

由台服 ScenarioTree 篩 Expansion 0、JournalGenre 2，再由 65964「希望的燈火」沿 Quest.PreviousQuest 三欄往前回溯。兩種方法所得都是同一組 80 個任務。唯一外部前置是 70058，接本段第一個任務 66711「拂曉之所在」。唯一分岔如下。

- 65956 → 65957 → 65958 → 65961
- 65956 → 65959 → 65960 → 65961
- 65961 的 PreviousQuestJoin 為 1（all），必須完成 65958 與 65960。匯流後沿 65962 → 65963 → 65964 → 67116「前往伊修加爾德」銜接蒼天。67116 的原生前置僅 65964。

scope.json 依 ScenarioTree 序號列出 80 筆，逐列保留完整前置、join、後繼及預設定義狀態。另列 msq-arr 中的 QST_ACCEPT_CHECK 常數；常數的控制流與是否強制需另外取證，未計入直接前置。

## 已有提案與預設目錄

| ARR 提案狀態 | 預設目錄已有 | 預設目錄未收錄 |
|---|---:|---:|
| 等實機 | 37 | 6 |
| OPEN | 0 | 37 |

六個列「等實機」而預設目錄缺少的 ID 為 69415、66979、66993、66996、65614、65963。65964 在預設目錄內，但其唯一直接前置 65963 缺少。其餘缺口見 scope.json 的 missingFromDefault。預設載入入口見 src/Reimagined.OriginalFront/Program.cs 的 questData 與 src/Reimagined.Runs/ClientQuests.cs 的 QuestCatalog.Load、Reachable；僅有定義不能確認可接取或完成。本次未改動任何提案狀態，亦未新增重複的任務定義。

## 重跑

在此目錄執行 py -3 -B -X utf8 audit.py。腳本檢查台服 Quest.exh 雜湊、具名欄位、缺頁、Scope 與反向圖，逐筆對照專案前置和 join。只寫本目錄的 scope.json。此次為靜態核對，未啟動主機或用戶端。逐筆載入發現的六個拒載任務均在第 10c 層有對應紀錄。十組「任務、階段、Level」全部沒有 exactPoints；原生 BNpcBase 與區域可核對，但還缺同一生成實例到敵名的對應。scope.json 的 rejectedNameSlots 逐列提供定位。外部前置 70058「超越幻想，究極武器」也未進入預設可玩清單，任務戰鬥 5061 的入口只依順序推定，第 6 段沒有場景映射。
