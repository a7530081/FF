# 70000「曉月之終途」第二場返區後的單人戰鬥

**MEASURED-static** 第 5 段的單人戰鬥入口是區域 1026 的芝諾斯・維托爾・加爾烏斯 1041179，Level 8961301。第 4、5 段都有監聽列的藍色的鳥 1041180 不能替代他。**OPEN** 本機文字能確定目標為「打倒芝諾斯」，但沒有一條已核實的結果指令將某次擊殺、戰鬥演出或導演回覆直接轉為勝利。此處只補來源與互動檢查，不寫入任務階段、勝利或移動。

## 原生資料與 R10 的差異

- 第 3 段 CFC 796「終結之戰」結算後，沿用[第二場結果](../../expansion-handoff/duty-return/STATUS.md)與第 4 段地圖條件。區域 1026 的標點是 8962247，Type 51，與芝諾斯的實體位置不同。R10 的 modules/quest_execution/data/quest_progress_execution.jsonl.gz 第 4465 行略過第 4 與第 6 段。
- R10 第 5 段先列 1041180、Q4 與目標區 1026。原生 Level 8961298 在區域 960。960 是鳥的原生擺位區，1026 是路線指向的目的地及芝諾斯的所在區，實際單人場區域另為 1013。場景 15 用本機任務表 AktKmg115_04464 第 95 列詢問前往天際。**INFERRED** 這條可作移動或重入提示，尚不能確認是必經步驟。第 4 段第 14 槽在 UI8AL 小於 1 時接受互動，第 5 段第 16 槽直接接受，兩段均不提示。
- 第 5 段主目標是監聽槽 15。IsAcceptEvent 與 IsAnnounce 分別從 179、131 位置開始比較，在 UI8AL 小於 1 且旗標 1 未設時均回真。既有 SEQ_0 前置比較須先由宿主解明，不能假定常數為零。
- 場景 16 檢查目前職業等級，未達 90 時有系統提示和 CancelEventScene。原生位置 2 將常數 90 載入暫存器 4，位置 6 比較目前等級與該暫存器，位置 14 才有 YesNoQuestBattle，第一個參數為 QUESTBATTLE0。選否走取消場景，選是沒有回傳勝利值。CFC 798、InstanceContent 5047、區域 1013、職業類別 142、一人席。實際分派到 16 尚未確認。
- [早前單人目標盤點](../../expansion-handoff/solo-objectives/README.md)只在 31200–31215 場內文字範圍找到對話。這次另從任務文字表第 28、29 列確認兩段待辦都有「打倒芝諾斯」。入口 NPC 編號不等於戰鬥敵人編號。IsAcceptDirectorResult 從第 50 處檢查 SEQ_5，只讀結果家族與第一個可變參數 5047，無勝敗欄位。
- 第 6 段 IsAcceptEvent 第 209 處開始，比對地圖來源、玩家種類、區域 351 及旗標 1 未設，Type 51 標點為 8961365。第 17 槽 ConditionBool 為假，是否派送待查。第 7 段要與八名同伴對話，不能跳到交件。

## 宿主使用界線

1. 同角色、同次接取取得第 3 段有效勝利回執及第 4 段可信返區事件之後，才按實際活動階段呼叫 [source.patch](source.patch) 新增的 tools/quest-duty-return/solo_70000.py。contact 是唯讀的互動和提示判斷，request 只認已實際觀察到的場景及選是。
2. request 通過才可交給[同場流程](../../expansion-handoff/solo-session/README.md)。抵達時沿用[當前職業與編隊複核](../../expansion-handoff/solo-registration/README.md)，確認相同角色、互動編號、場次與區域。場景 15、已在同區、旗標未知或未觀察答覆都不能代替。
3. [結果辨識](../../expansion-handoff/solo-outcomes/README.md)不決定勝利。第 5 段勝敗、取消、離場與寫入仍待獨立證據，不得自動進入第 6 段。只有另行確認第 6 段已生效且有真實地圖事件時才能再核對 [返區判斷](../../expansion-handoff/territory-branches/STATUS.md)。

執行 `py -3 -B -X utf8 work/codex/ew-base/70000-follow/verify.py`，基準 f383b35。預設關閉，獨立副本套用，輸出 [verified.json](verified.json) 的雜湊、位置、監聽列與合成檢查。

主代理已重播 159 項合成檢查，涵蓋 42 個職業各三個等級、缺失證據、錯誤場景與兩名角色的互動差異。未啟動遊戲。
