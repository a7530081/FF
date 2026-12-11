# 第一次上傳前確認
結論：尚未提交或推送，依附件停在第一次上傳的清單確認點。數量、最大檔案及排除大小見 ../precommit.md。
- MEASURED-static：原始專案 main 尚無提交，已設定附件指定 origin，僅取出 docs/claude 與 tools/claude。
- 工具測試 31 項，29 項通過、2 項略過，結束碼 0。日誌 tool-tests.txt。
- 排除整個 data、state、證據、遊戲副本、二進位與建置下載物；保守排除來源不明的 config、研究原文、反組譯與參考文件。
- work 保留原版前端、各輪工具及任務產出，尚未審查的其他 work 頂層目錄先排除。
- 疑似權杖的兩個商城測試及另一份 drop 副本暫時排除，未修改其內容，待擁有者或 Claude Code 審查。
- MEASURED-static：data/jobs/curated/auto-rotation-models.json 自述為職業自動循環模型規約，是人工規則候選，仍維持 data 全部排除。作者來源未完整驗證，標 OPEN。
- MEASURED-static：data/original-client/gauge-wire.json 自述由工具依本機 exe 分析生成，維持排除。
- 附件提及的 data/jobs/derived-rotations.json 不存在，屬文件與磁碟差異。
- AGENTS.md 的舊 Roguelike 段落由其後 2026-12-08 修訂取消，本輪僅做離線工作。
需要決定：批准清單後才建立第一個還原點並處理遠端 main。使用者資料夾路徑的檔案數見預檢，報告不列實際使用者名稱。