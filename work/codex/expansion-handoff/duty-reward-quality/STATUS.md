# 高品質獎勵與發獎交易

**前版驗收有缺口。** 前一批 [42 件交件](../duty-turn-in/STATUS.md) 只檢查品項和數量。使用舊服務從最後一場重新跑後，68005、68068、68080、70284 共 13 個高品質選項在重開後全部成了普通品質。新提案保留這 13 項的品質。另 4 件只先核對靜態獎勵，需另外確認交談及交件。

- **MEASURED-static** 基準 4ddda22。ClientQuests.cs 第 43 行只記物品與數量，RunService.Quests.cs 的 QuestComplete 呼叫 Add 時未帶品質，ClientInventory.cs 第 322 行預設為普通品質。舊有庫存交易本身能區分兩種品質。
- 用本機 Quest 的 OptionalItemIsHQReward、品項、數量及染色槽，逐一核對 [46 件清單](verified.json) 和原生 Item.CanBeHq。R10 的欄位提示先經 EXH 位移與型別檢查。這批固定獎勵都不可為高品質，固定品質未知欄不作判準。沒有任何染色槽值。68025 另有 4 個高品質選項，本次不放入直接交件入口。
- **合成重播** 1,513 項檢查。逐一驗 74 條已知獎勵路徑，同時檢查變更槽及重開後高品質、普通品質各自的淨數量。13 條另製造滿倉，全部拒絕且 Gil、物品與進度不變。9 筆風脈進度各增加一項，另 7 件未能確認交件，保持拒絕。這些檢查沒有修復或讀取任何真實角色資料。

## 交接

1. 在專案根執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-reward-quality/verify.py`。按序套用 [副本](../duty-service/duty-service.patch)、[交件證據](../duty-turn-in/turn-in.patch)、[品質](quality.patch)。重播風脈時加上 [區域條件](../flight-currents/flight-currents.patch)。測試用容量和角色設定都不包含在修補內。
2. 預設停用。直接交件的 42 件改用 QualityDutyReward。領獎的可信觀察與選擇須匹配原任務，再以同一請求提交背包、金錢、經驗及完成狀態。任一不符不回退舊入口。已領過的任務不能再付。
3. **OPEN** 選項編碼、實際可交件場景、服務重試與顯示、正式經驗及帳務。尚未註冊到主程式。
