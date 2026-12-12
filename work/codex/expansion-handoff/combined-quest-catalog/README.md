# 一次重跑新生至 7.3 的任務目錄

正式 QuestCatalog.Load 已在同一個獨立副本載入 **1,258 個不同的任務**。包含本輪指定的新生 521 個任務，以及蒼天到黃金 7.3 的 737 個主線任務。現行 playable.json 的 187 個任務優先採用現行版本；逐筆比對原 JSON 和正式載入後的物件，以及正式目錄的 16 個別名鍵。增補的 1,071 個任務皆標記為停用。

驗證器先套用 [新生 521 筆投影](../arr-catalog-521/report.md)，再依版本順序讀入蒼天兩份、後四版各一份主線定義。逐版核對任務 ID 集合。最後明確套用 [單人入口規則](../solo-entry-progress/README.md)：33 場仍可辨識來源，未套用前有 30 場在普通交談或物件互動就進階，套用後為 0。這 33 場都在新增範圍內。

在儲存庫根目錄執行：

```powershell
py -3 -B -X utf8 work/codex/expansion-handoff/combined-quest-catalog/verify.py
```

預設只在本層的暫存副本建置、載入與重播，並重建 [驗證摘要](verified.json)。需要一份可交給 Claude Code 檢閱的完整 JSON 時，在同一指令末尾加入 `--export work/codex/expansion-handoff/combined-quest-catalog/candidate.json`。輸出路徑必須是 work/codex 裡尚不存在的檔案。本次已在暫存目錄驗證輸出 SHA-256 與拒絕覆寫的行為。儲存庫只保存重建程式與摘要。

**使用邊界。** 正式載入器會解析檔中所有任務；registered 與 enabled 在這份輸出用來標示交接狀態。宿主應繼續使用現行 playable.json，候選檔僅供離線審查。目錄載入通過，仍未證實 1,258 個任務可在原版客戶端逐站完成。70058 第 6 段的勝敗、返回與推進仍待同場證據。
