# 建置與測試基線
結論：三個檢查套件建置成功；Quests 42/42，結束碼 0，符合附件已知基線。Runs、Server 未執行，原因是原測試會違反本輪 state 唯讀或禁止複製真實存檔的要求；不將未執行誤記為通過或新失敗。

| 套件 | 建置 | 實跑 | 結束碼與耗時 |
| --- | --- | --- | --- |
| Quests | 成功 | 42/42 | 見 Quests-result.json |
| Runs | 成功 | 未跑 | OPEN，非測試失敗 |
| Server | 成功 | 未跑 | OPEN，非測試失敗 |
| Python 前端 | 未跑 | 逐檔寫入邊界尚待稽核 | OPEN |
| handbook 工具 | 不需建置 | 29 通過、2 略過 | 0，見 ../preflight/tool-tests.txt |

## 適用範圍
MEASURED：本次實際程序結果是離線引擎檢查，無原版客戶端驗收。
MEASURED-static：tests/Reimagined.Runs.Checks/PersistenceChecks.cs:278–292 會讀真實存檔並複製；Program.cs:54,713 會寫 evidence，761–762 會建 state/run-checks。
MEASURED-static：tests/Reimagined.Server.Checks/Program.cs:22–23 會建立 state/server-checks。
因此尚未重現附件所列 Runs 計時失敗及 Server 401，不推測為已修或新增失敗。Python 商城兩項已知失敗也未重跑。
Quests 全部測試暫存導向本任務 tmp/lane-events/quests，沿用測試既有環境變數，未改測試。
新增建置配置清除套件網路來源，未安裝或下載套件，全部建置輸出與暫存在本任務。
build-results.json 記錄每個建置的結束碼及耗時。各 build-*.log 與 Quests.log 為完整原始日誌，僅留本機；含使用者資料夾的原始訊息不納入報告或上傳。
## 下一步
需要測試輸出隔離的修補檔，交由擁有者或 Claude Code 審核套用，再完整跑 Runs、Server、Python。本任務沒有修改現有程式或 state。