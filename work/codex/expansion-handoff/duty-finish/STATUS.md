# 最後一場與交件

**MEASURED-static** [前表](../duty-return/matrix.md)缺少相鄰地圖的兩列，都能從原生待辦、監聽列、IsAcceptEvent、IsAnnounce 及 5,239 筆提案目錄核對到下一個既有階段為 255。未找到需要新增的數字階段。**INFERRED** 以已核實的最後勝利推進至交件，仍需實機確認實際觸發時機。沒有自動傳送、跳過過場或自動發獎。

|任務與起點|交件者與區域、Level|交件候選場景，領獎及完成指令|合成重播|
|---|---|---|---|
|67881 呼喚土神之聲第 8 段，CFC 60|阿爾菲諾 1017744，180、6433133|49，472 與 478|淨增 1,500 Gil，接取 67882 繁星之下|
|69179 熄滅最後的光第 5 段，CFC 666|琳 1030303，880、7955854|30，75 與 81|淨增 7,632 Gil，接取 69180 舞臺上最悲慘的演員|

R10 的 quest_progress_execution.jsonl.gz 第 2346、3644 行提供交件者線索，回到本機 Quest、Level 與回呼核對。兩個場景都在 QuestReward 後判斷是否進入 QuestCompleted。兩個交件分支都經過 SEQ_0，查無已證實數值。測試明示以 0 合成不衝突情形。

## 驗證與交接

1. 基準 9524bd0。執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-finish/verify.py`。另起副本套用[風脈提案](../flight-currents/flight-currents.patch)和 [finish.patch](finish.patch)，後者只新增 src/Reimagined.Runs/FinalDuty.cs。Fixture.cs.in 僅在副本建立最後一場的合成起點，未放入修補。兩位角色互相獨立。
2. 正式目錄載入器與隔離服務合計 178 個斷言。各拒絕 16 組錯誤場次及 16 組錯誤交件。確認早交、缺少勝利、取消、重試、重開與單次給獎。69179 透過 AetherCurrent 2818233 使 814 區從 0／9 變成 1／9，67881 不增加此風脈。兩者都未開放飛行。[逐筆證據](verified.json)
3. 宿主確認同次任務與同一實例後才可啟用 FinalDutyObserved。驗明交件觀察後呼叫 FinalDutyReward，再由既有 QuestComplete 檢查進度和給獎。啟用時須避免從其他入口繞過觀察條件。沒有註冊或更動主程式。
4. **OPEN** 起點之前的流程、SEQ_0 實值、實際勝利、離場和返區位置、交件場景選擇、旗標及發獎時間。下一步核對 R10 的副本啟用註記和現有提案各自的範圍。
