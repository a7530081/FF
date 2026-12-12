# 五版主線固定獎勵複核

以 dt-base/lab-objects 的重播總表為基準。對 737 件任務逐列交叉比對本機 Quest 的 Reward、ItemCountReward 與任務目錄，按 Item.CanBeHq 找出需補證的品質。只核固定物品，不將 OptionalItemIsHQReward 的選獎旗標套到固定欄。

- 178 筆固定物品的編號和數量與任務目錄相符。唯一數量為零的是 70493 的 41759，仍拒絕付款。
- 21 筆固定物品本身可為 HQ。可有 HQ 不代表會發 HQ。現有 15 站條件式領獎涉及 16 筆可為 HQ 的物品，仍缺實際品質證據。其餘五筆屬於既有待補證站，部分另有流程問題。詳見 [逐筆清單](audit.json) 的 reference。
- 條件式領獎統計只代表合成流程可結算，不能據此直接套用普通品質。正式啟用前需有可對回任務編號、獎勵品項、數量與品質的同場領獎或明確欄位證據。

## 驗證

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/fixed-awards/audit.py --check-progress`。額外檢查 PROGRESS.md 摘要六個件數與整份重播狀態一致。日後換統計基準後，省略該參數可單獨重算本次快照。
