結論：任務 4 已完成可審閱提案，未套用主線，交由 root 依任務順序提交。

完成：沿用既有聚焦結果1080筆／699檔；17檔Git基準補丁＋1檔本機SHA基準小補丁；集中外部路徑設定；主線／工具／OS／合成值分類與搬家清單。

檢查：13 Python AST、2 PowerShell Parser、2 sh -n、兩份補丁Codex before apply-check通過；沒有執行入口、生成器、遊戲或監聽。

產出：report.md、兩份patch、source-paths.csv、source-scan-scope.json、inventory-summary.json、current-use.json、patch-base.json、proposed-files.json、validation.json、powershell-syntax.json及提案／驗證腳本。

OPEN：實際搬家、venv／SDK、game連結、未覆蓋1047筆靜態命中、同名檔Claude併行修改。原scan/source-scan與before/proposed留本機不上傳。沒有讀state內容或帳密；沒有Git暫存／提交。


任務20 A1：完成BOM修正與Git乾淨簽出canonical LF實際套用。兩PS BOM與Parser通過，12個Python AST通過；未修改主目錄或index。證據見apply-notes/bom-report.md與bom-results.json；root統一正式提交後核對canonical SHA。
