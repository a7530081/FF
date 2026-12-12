# 紅蓮多人交談至戰後交件

MEASURED　基準 26eea7f6，從根目錄依序執行本目錄 verify.py、rollup.py。獨立副本 2,262 項檢查。規則層 24＋6 種排列，服務層以固定順序測首人後重開、重複接觸、勝利、返區、7 次自選結算（含 5 次 HQ）、背包重開與 2 次過期拒付。每個分支用獨立角色，直接設定前置與等級。統計只計兩筆。

|任務|交談驗收|戰鬥與返區|
|---|---|---|
|68051|第 1 段，622 的四名目標，AH 合計 4，個別 BL／CH／AL／BH|IC 5008／246，返 622，槽 45|
|68064|第 2 段，635 的三名目標，逐人 BL／AL／BH|QB 160／466，返 612，槽 25|

68051 的 6940179 是 type 51 共用範圍。另核四筆 type 8 的物件及區域。IsAnnounce PC 74、137、164、185 對上個別讀值，GetTodoArgs PC 13、16 對 AH 及 4。場景 9、18、21、23 是候選，兩場選單僅核對宿主確認的非取消分支，不指定答案。

68064 第一次合驗在首人被拒。合冊的三個 ToDo 原缺 counter，載入後 Qty 為零。重播在隔離的 complete.json 補第 2 段 ToDo 1／2／3 的 UI8BL／UI8AL／UI8BH，保留每項數量 1，再委派既有 CheckedConversation。若已套用 multi-talk-rules/counters.patch，保留一致值。見 verify.py 的 setup。

OPEN　依 verified.json 順序審查，既有依賴只套一次。普通交談先經 GuardGroup 和 BattleTransition.Protect，交件不得另開一般入口。宿主須驗證同角色與嘗試、當前互動版本、選單、實際結束、旗標與轉段。RecordGroup 的 Before／After 為已核人數，個別欄位的寫法與場景順序待實測。未註冊、未啟動遊戲。
