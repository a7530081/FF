# 70392 第 4 段至回報

MEASURED　基準 ebdf5ee4。接在 job-range-rescue/link.patch 後試套 [drop.patch](drop.patch)。根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-drop-report/verify.py` 和同目錄的 rollup.py。未登記，新增兩個觀測入口均預設關閉。

- 區域 155。第 4 段監聽列 14 觸發範圍 10386763，待辦搜尋標記 10386796。列 15 指向配置 10401949、基底 17628。IsAcceptEvent 指令 155 查第一旗標、169 查 UI8AL，IsTodoChecked 指令 45 讀第一旗標。
- GetEventItems 指令 29–30 與 40–41 在第 4 段和回報段均列 ITEM0 2003499、UI8BH。getNpcTradeItemInfo 指令 23–31 指定回報時給 ACTOR3 1049800 一件。場景 25 有 NpcTrade，26 有 QuestReward 與 QuestCompleted。[腳本雜湊](verified.json)

INFERRED　須另由宿主證實同次遭遇、歸屬、成功取得一件及旗標變更。到 255 後保存待交付紀錄，重開或停用觀測入口也不放行未交付的紀錄。未產生紀錄的舊進度不變。只在宿主證實同次物品已交付後清除紀錄，再走原 QuestComplete。若有未交付的測試進度，須保留提案直至該次交付完成。

MEASURED　從合成第 4 段重播，46 項檢查含 33 個錯誤事件。重開後拒絕提前回報，取消不清除紀錄，成功交付後重開可回報，同操作重試成功，新操作不能再領。未核實獎勵金額。原 240 個缺規則階段剩 11。

OPEN　未驗正式宿主、掉落時機、背包、場景控制、獎勵畫面及實機。修補涉及 ClientQuests.cs，整合前須由主程式負責人重驗相容性。
